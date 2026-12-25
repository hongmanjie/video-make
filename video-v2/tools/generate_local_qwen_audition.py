"""Generate one local Qwen3-TTS ICL voice-clone audition."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
from pathlib import Path

_NUMBA_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "numba"
os.environ.setdefault("NUMBA_CACHE_DIR", str(_NUMBA_CACHE_DIR))
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

import numpy as np
import soundfile as sf
import torch

from faster_qwen3_tts import FasterQwen3TTS


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed % (2**32))
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--ref-audio", type=Path, required=True)
    reference_group = parser.add_mutually_exclusive_group(required=True)
    reference_group.add_argument("--ref-text")
    reference_group.add_argument("--ref-text-file", type=Path)
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--language", default="Chinese")
    parser.add_argument("--temperature", type=float, default=0.72)
    parser.add_argument("--top-k", type=int, default=50)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument("--seed", type=int, default=380627)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument(
        "--non-streaming-mode",
        action="store_true",
        help="Prefill the complete target text. Leave disabled for the upstream clone default.",
    )
    instruction_group = parser.add_mutually_exclusive_group()
    instruction_group.add_argument("--instruct", default="")
    instruction_group.add_argument("--instruct-file", type=Path)
    args = parser.parse_args()

    ref_text = (
        args.ref_text_file.read_text(encoding="utf-8").strip()
        if args.ref_text_file is not None
        else str(args.ref_text).strip()
    )
    if not ref_text:
        raise SystemExit("Reference transcript is empty; full ICL cloning requires exact text.")
    instruct = (
        args.instruct_file.read_text(encoding="utf-8").strip()
        if args.instruct_file is not None
        else str(args.instruct).strip()
    )
    set_seed(args.seed)

    model = FasterQwen3TTS.from_pretrained(
        str(args.model),
        device="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        max_seq_len=2048,
    )
    audio_list, sample_rate = model.generate_voice_clone(
        text=args.text,
        language=args.language,
        ref_audio=str(args.ref_audio),
        ref_text=ref_text,
        xvec_only=False,
        non_streaming_mode=args.non_streaming_mode,
        append_silence=True,
        instruct=instruct or None,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_k=args.top_k,
        do_sample=True,
        repetition_penalty=args.repetition_penalty,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, audio_list[0], sample_rate)
    metadata = {
        "model": str(args.model),
        "referenceAudio": str(args.ref_audio),
        "referenceText": ref_text,
        "referenceTextFile": str(args.ref_text_file) if args.ref_text_file else None,
        "targetText": args.text,
        "language": args.language,
        "mode": "full-icl",
        "xvecOnly": False,
        "appendSilence": True,
        "nonStreamingMode": args.non_streaming_mode,
        "temperature": args.temperature,
        "topK": args.top_k,
        "repetitionPenalty": args.repetition_penalty,
        "instruct": instruct,
        "instructFile": str(args.instruct_file) if args.instruct_file else None,
        "referenceTextSha256": sha256_bytes(ref_text.encode("utf-8")),
        "instructSha256": sha256_bytes(instruct.encode("utf-8")),
        "seed": args.seed,
        "sampleRate": sample_rate,
        "durationSec": round(len(audio_list[0]) / sample_rate, 3),
        "outputSha256": sha256_file(args.output),
    }
    args.output.with_suffix(args.output.suffix + ".json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
