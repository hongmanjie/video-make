"""Measure local Qwen3-TTS voice identity without changing generation mode.

The speaker embedding is used only as a QA signal. Production synthesis must
remain full ICL; this script never enables x-vector-only generation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

_NUMBA_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "numba"
os.environ.setdefault("NUMBA_CACHE_DIR", str(_NUMBA_CACHE_DIR))
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

import torch

import sys

sys.path.insert(0, str(Path('D:/CodexProject/models/speaker-encoder')))
from local_speaker_encoder import LocalSpeakerEncoder as FasterQwen3TTS


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_file(path: Path, label: str) -> Path:
    resolved = path.resolve()
    if not resolved.is_file() or resolved.stat().st_size == 0:
        raise SystemExit(f"{label} is missing or empty: {resolved}")
    return resolved


def normalized_embedding(model: FasterQwen3TTS, path: Path) -> torch.Tensor:
    prompt = model.model.create_voice_clone_prompt(
        ref_audio=str(path),
        ref_text="",
        x_vector_only_mode=True,
    )[0]
    value = prompt.ref_spk_embedding.detach().float().cpu().flatten()
    norm = torch.linalg.vector_norm(value)
    if not torch.isfinite(norm) or float(norm) <= 0:
        raise SystemExit(f"Speaker encoder returned an invalid embedding for {path}")
    return value / norm


def cosine(left: torch.Tensor, right: torch.Tensor) -> float:
    return round(float(torch.dot(left, right)), 6)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare a full-ICL Qwen voiceover with its reference and audition."
    )
    parser.add_argument("--synthesis-engine", default="qwen3-tts-full-icl")
    parser.add_argument("--episode-date", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--reference-audio", type=Path, required=True)
    parser.add_argument("--audition-audio", type=Path, required=True)
    parser.add_argument("--final-audio", type=Path, required=True)
    parser.add_argument("--negative-reference-audio", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--min-reference-similarity", type=float, default=0.95)
    parser.add_argument("--min-audition-similarity", type=float, default=0.97)
    parser.add_argument("--min-identity-margin", type=float, default=0.005)
    args = parser.parse_args()

    model_path = args.model.resolve()
    if not model_path.is_dir():
        raise SystemExit(f"Model directory is missing: {model_path}")
    reference = require_file(args.reference_audio, "Reference audio")
    audition = require_file(args.audition_audio, "Audition audio")
    final_audio = require_file(args.final_audio, "Final audio")
    negative = (
        require_file(args.negative_reference_audio, "Negative reference audio")
        if args.negative_reference_audio
        else None
    )

    model = FasterQwen3TTS.from_pretrained(
        str(model_path),
        device="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        max_seq_len=2048,
    )
    embeddings = {
        "reference": normalized_embedding(model, reference),
        "audition": normalized_embedding(model, audition),
        "final": normalized_embedding(model, final_audio),
    }
    if negative is not None:
        embeddings["negativeReference"] = normalized_embedding(model, negative)

    metrics: dict[str, float] = {
        "referenceToAudition": cosine(embeddings["reference"], embeddings["audition"]),
        "referenceToFinal": cosine(embeddings["reference"], embeddings["final"]),
        "auditionToFinal": cosine(embeddings["audition"], embeddings["final"]),
    }
    if negative is not None:
        metrics["negativeReferenceToFinal"] = cosine(
            embeddings["negativeReference"], embeddings["final"]
        )
        metrics["identityMargin"] = round(
            metrics["referenceToFinal"] - metrics["negativeReferenceToFinal"], 6
        )

    errors: list[str] = []
    if metrics["referenceToFinal"] < args.min_reference_similarity:
        errors.append(
            "Final voice is below the reference-identity floor: "
            f"{metrics['referenceToFinal']} < {args.min_reference_similarity}"
        )
    if metrics["auditionToFinal"] < args.min_audition_similarity:
        errors.append(
            "Final voice drifted from the audition baseline: "
            f"{metrics['auditionToFinal']} < {args.min_audition_similarity}"
        )
    if negative is not None and metrics["identityMargin"] < args.min_identity_margin:
        errors.append(
            "Final voice is not sufficiently closer to its own reference than the comparison voice: "
            f"{metrics['identityMargin']} < {args.min_identity_margin}"
        )

    files: dict[str, Any] = {
        "model": str(model_path),
        "referenceAudio": str(reference),
        "auditionAudio": str(audition),
        "finalAudio": str(final_audio),
        "referenceSha256": sha256_file(reference),
        "auditionSha256": sha256_file(audition),
        "finalSha256": sha256_file(final_audio),
    }
    if negative is not None:
        files["negativeReferenceAudio"] = str(negative)
        files["negativeReferenceSha256"] = sha256_file(negative)

    payload = {
        "version": 1,
        "episodeDate": args.episode_date,
        "variant": args.variant,
        "status": "passed" if not errors else "failed",
        "method": "Qwen3-TTS speaker-encoder cosine similarity (evaluation only)",
        "generationMode": args.synthesis_engine,
        "files": files,
        "metrics": metrics,
        "thresholds": {
            "minReferenceSimilarity": args.min_reference_similarity,
            "minAuditionSimilarity": args.min_audition_similarity,
            "minIdentityMargin": args.min_identity_margin,
        },
        "errors": errors,
        "limitations": (
            "This catches obvious speaker-identity drift and stale/cross-voice files. "
            "It does not measure emotion, prosody, pronunciation, or overall naturalness; "
            "the short audition remains required."
        ),
        "checkedAt": datetime.now().astimezone().isoformat(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
