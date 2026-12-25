"""Generate episode TTS chunks with the locally deployed faster-qwen3-tts model."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from generation_checkpoint import signature, reusable, atomic_write
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from voiceover_pipeline import exclusive_run

_NUMBA_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "numba"
os.environ.setdefault("NUMBA_CACHE_DIR", str(_NUMBA_CACHE_DIR))
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

_IMPORT_STARTED = time.perf_counter()


def _import_log(message: str) -> None:
    elapsed = time.perf_counter() - _IMPORT_STARTED
    print(f"[qwen-import +{elapsed:7.1f}s] {message}", flush=True)


_import_log("importing numpy")
import numpy as np
_import_log("importing soundfile")
import soundfile as sf
_import_log("importing torch")
import torch
_import_log("importing faster_qwen3_tts wrapper")

from faster_qwen3_tts import FasterQwen3TTS
_import_log("imports complete")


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


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def cuda_snapshot() -> dict[str, object]:
    """Return lightweight CUDA state for diagnosing cold-start stalls."""
    try:
        if not torch.cuda.is_available():
            return {"available": False}
        free_bytes, total_bytes = torch.cuda.mem_get_info()
        return {
            "available": True,
            "device": torch.cuda.get_device_name(0),
            "freeMiB": round(free_bytes / (1024 * 1024), 1),
            "totalMiB": round(total_bytes / (1024 * 1024), 1),
        }
    except Exception as exc:  # pragma: no cover - diagnostic fallback
        return {"available": "error", "error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--ref-audio", type=Path, required=True)
    reference_group = parser.add_mutually_exclusive_group(required=True)
    reference_group.add_argument(
        "--ref-text",
        help="Accurate transcript of the reference audio; enables Qwen3-TTS ICL cloning.",
    )
    reference_group.add_argument(
        "--ref-text-file",
        type=Path,
        help="UTF-8 file containing the exact reference transcript. Prefer this on Windows.",
    )
    parser.add_argument("--max-new-tokens", type=int, default=4096)
    parser.add_argument("--language", default="Chinese")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=None,
        help="Alternate output directory for raw chunks",
    )
    parser.add_argument(
        "--chunk-id",
        action="append",
        dest="chunk_ids",
        help="Generate only this chunk ID. Repeat for multiple changed chunks.",
    )
    parser.add_argument(
        "--xvec-only",
        action="store_true",
        help="Use speaker embedding only. Disabled by default because ICL cloning preserves prosody better.",
    )
    parser.add_argument("--temperature", type=float, default=0.72)
    parser.add_argument("--top-k", type=int, default=50)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument(
        "--seed-base",
        type=int,
        default=None,
        help="Deterministic base seed. Defaults to input/tts_chunks.json seedBase.",
    )
    parser.add_argument(
        "--non-streaming-mode",
        action="store_true",
        help="Generate each chunk as one utterance for more stable long-form delivery.",
    )
    parser.add_argument("--greedy", action="store_true", help="Use greedy decoding instead of sampling.")
    parser.add_argument("--force", action="store_true", help="Regenerate selected chunks even when their inputs and WAV hashes match. Use only for a diagnosed defect.")
    parser.add_argument(
        "--min-chars-per-sec",
        type=float,
        default=4.0,
        help="Generation-time plausibility floor. Healthy chunks in this project run 6.6-8.1 chars/sec; "
        "the 2026-09-21/22 degenerate generations (looped phrase, swallowed sentence) ran >=12.7.",
    )
    parser.add_argument(
        "--max-chars-per-sec",
        type=float,
        default=10.0,
        help="Generation-time plausibility ceiling; above this the model rushed and dropped content.",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        choices=(1, 2, 3),
        default=3,
        help="Total deterministic attempts per chunk. Retries use seed + 1000*attempt and are recorded.",
    )
    instruction_group = parser.add_mutually_exclusive_group()
    instruction_group.add_argument(
        "--instruct",
        default="",
        help="Optional style guidance. ICL cloning is required for reliable use.",
    )
    instruction_group.add_argument(
        "--instruct-file",
        type=Path,
        help="UTF-8 style-instruction file. Prefer this for background jobs on Windows.",
    )
    args = parser.parse_args()
    args.episode_dir = args.episode_dir.resolve()
    with exclusive_run(args.episode_dir / 'qa/audio-pipeline.lock'):
        return generate(args)


def generate(args) -> int:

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

    if args.xvec_only:
        raise SystemExit(
            "Production cloning refuses --xvec-only: it drops the acoustic ICL prompt and "
            "has already caused poor voice/style similarity in this project."
        )
    if args.greedy:
        raise SystemExit(
            "Production cloning refuses --greedy: use controlled sampling for natural delivery."
        )

    manifest_path = args.episode_dir / "input" / "tts_chunks.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    all_chunks = manifest.get("chunks", [])
    if not all_chunks:
        raise SystemExit(f"No chunks in {manifest_path}")
    seed_base = int(args.seed_base if args.seed_base is not None else manifest.get("seedBase", 451830))
    seed_strategy = manifest.get("seedStrategy", "fixed")
    if seed_strategy not in {"fixed", "increment"}:
        raise SystemExit("Unknown seed strategy")
    seed_overrides = {
        str(chunk_id): int(seed)
        for chunk_id, seed in manifest.get("seedOverrides", {}).items()
    }
    chunk_order = {str(chunk["chunkId"]): index for index, chunk in enumerate(all_chunks)}
    seed_lock = manifest.get("seedLock")
    if seed_lock is not None:
        if seed_lock != 451830 or seed_base != seed_lock or seed_strategy != "fixed" or any(value != seed_lock for value in seed_overrides.values()):
            raise SystemExit("Seed-locked production requires 451830 for every chunk; alternate seed overrides are forbidden.")
        args.max_attempts = 1
    chunks = list(all_chunks)
    requested_chunk_ids = set(args.chunk_ids or [])
    if requested_chunk_ids:
        available_chunk_ids = {str(chunk["chunkId"]) for chunk in chunks}
        missing_chunk_ids = sorted(requested_chunk_ids - available_chunk_ids)
        if missing_chunk_ids:
            raise SystemExit(f"Unknown --chunk-id values: {', '.join(missing_chunk_ids)}")
        chunks = [chunk for chunk in chunks if str(chunk["chunkId"]) in requested_chunk_ids]
    raw_dir = args.raw_dir or (args.episode_dir / "input" / "raw_voice_chunks")
    if not raw_dir.is_absolute():
        raw_dir = args.episode_dir / raw_dir
    raw_dir.mkdir(parents=True, exist_ok=True)
    startup_path = raw_dir / "qwen-startup.json"
    startup_started = time.perf_counter()
    startup_state: dict[str, object] = {
        "version": 1,
        "status": "starting",
        "episodeDir": str(args.episode_dir),
        "model": str(args.model),
        "rawDir": str(raw_dir),
        "referenceAudio": str(args.ref_audio),
        "nonStreamingMode": args.non_streaming_mode,
        "maxNewTokens": args.max_new_tokens,
        "startedAt": now_iso(),
    }

    def log_startup(message: str) -> None:
        elapsed = time.perf_counter() - startup_started
        print(f"[qwen-startup +{elapsed:7.1f}s] {message}", flush=True)

    def write_startup(status: str, **extra: object) -> None:
        startup_state.update(extra)
        startup_state["status"] = status
        startup_state["updatedAt"] = now_iso()
        startup_path.write_text(
            json.dumps(startup_state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    write_startup("preparing")
    log_startup(
        f"script ready; episode={args.episode_dir.name}, chunks={len(chunks)}, "
        f"nonStreamingMode={args.non_streaming_mode}"
    )
    generation_path = raw_dir / "qwen-generation.json"
    previous_records: dict[str, dict[str, object]] = {}
    if generation_path.is_file():
        try:
            previous = json.loads(generation_path.read_text(encoding="utf-8"))
            previous_records = {
                str(record.get("chunkId")): record
                for record in previous.get("chunks", [])
                if isinstance(record, dict) and record.get("chunkId")
            }
        except (OSError, json.JSONDecodeError):
            previous_records = {}
    # Model weights are large: track their file identity/size/mtime, and hash configs and runtime code.
    import inspect
    wrapper_root = Path(inspect.getfile(FasterQwen3TTS)).parent
    config = {
        "model": str(args.model.resolve()),
        "modelFiles": {str(p.relative_to(args.model)): [p.stat().st_size, p.stat().st_mtime_ns]
                       for p in sorted(args.model.rglob("*")) if p.is_file()},
        "modelConfigs": {p.name: sha256_file(p) for p in sorted(args.model.glob("*.json"))},
        "runtimeCode": {str(p.relative_to(wrapper_root)): sha256_file(p)
                        for p in sorted(wrapper_root.rglob("*.py"))},
        "generatorSha256": sha256_file(Path(__file__)),
        "checkpointSha256": sha256_file(Path(__file__).with_name("generation_checkpoint.py")),
        "torchVersion": str(torch.__version__), "referenceSha256": sha256_file(args.ref_audio),
        "referenceText": ref_text, "instruct": instruct, "language": args.language,
        "temperature": args.temperature, "topK": args.top_k,
        "repetitionPenalty": args.repetition_penalty, "maxNewTokens": args.max_new_tokens,
        "nonStreamingMode": args.non_streaming_mode, "appendSilence": True,
        "minCharsPerSec": args.min_chars_per_sec, "maxCharsPerSec": args.max_chars_per_sec,
        "maxAttempts": args.max_attempts,
    }
    if seed_lock is not None:
        config["seedLock"] = seed_lock
    signatures = {str(c["chunkId"]): signature(config, c, seed_overrides.get(str(c["chunkId"]),
        seed_base + (0 if seed_strategy == "fixed" else chunk_order[str(c["chunkId"])]))) for c in all_chunks}
    def save_checkpoint():
        completed_records = []
        for chunk in all_chunks:
            chunk_id = str(chunk["chunkId"])
            output = raw_dir / f"{chunk_id}.wav"
            record = previous_records.get(chunk_id)
            if not output.is_file() or output.stat().st_size == 0 or not isinstance(record, dict):
                continue
            if not reusable(record, output, signatures[chunk_id], require_pass=False):
                continue
            completed_records.append(record)
        completed_chunk_ids = [str(record["chunkId"]) for record in completed_records]
        failed_rate_chunks = [
            str(record["chunkId"])
            for record in completed_records
            if isinstance(record.get("rateCheck"), dict) and record["rateCheck"].get("status") != "passed"
        ]
        atomic_write(generation_path,
                {
                    "version": 4,
                    "generationConfig": config,
                    "model": str(args.model),
                    "referenceAudio": str(args.ref_audio),
                    "referenceText": ref_text,
                    "referenceTextSha256": sha256_bytes(ref_text.encode("utf-8")),
                    "referenceTextFile": str(args.ref_text_file) if args.ref_text_file else None,
                    "language": args.language,
                    "xvecOnly": args.xvec_only,
                    "doSample": not args.greedy,
                    "greedy": args.greedy,
                    "nonStreamingMode": args.non_streaming_mode,
                    "temperature": args.temperature,
                    "topK": args.top_k,
                    "repetitionPenalty": args.repetition_penalty,
                    "seedBase": seed_base,
                    "seedLock": seed_lock,
                    "seedStrategy": seed_strategy,
                    "seedOverrides": seed_overrides,
                    "seedRetryLadder": (
                        "disabled: every chunk uses the locked seed; no alternate-seed retry"
                        if seed_lock is not None else
                        "retry attempt n uses chunk base seed + 1000*n; every attempt is recorded per chunk in seedAttempts"
                    ),
                    "maxAttempts": max(1, args.max_attempts),
                    "minCharsPerSec": args.min_chars_per_sec,
                    "maxCharsPerSec": args.max_chars_per_sec,
                    "maxNewTokens": args.max_new_tokens,
                    "startupLog": str(startup_path),
                    "appendSilence": True,
                    "instruct": instruct,
                    "instructSha256": sha256_bytes(instruct.encode("utf-8")),
                    "instructFile": str(args.instruct_file) if args.instruct_file else None,
                    "modelReuse": "one model instance for every episode chunk",
                    "generatedChunkIds": completed_chunk_ids,
                    "failedSpeechRateChunkIds": failed_rate_chunks,
                    "chunks": completed_records,
                }
        )
        return completed_chunk_ids, failed_rate_chunks

    pending = []
    # Reconcile all stale/missing chunks even in a targeted repair. Otherwise
    # changing two inputs but selecting only one leaves a partial checkpoint.
    chunks = [c for c in all_chunks if not requested_chunk_ids or str(c["chunkId"]) in requested_chunk_ids
              or not reusable(previous_records.get(str(c["chunkId"])), raw_dir / f"{c['chunkId']}.wav", signatures[str(c["chunkId"])])]
    for chunk in chunks:
        cid = str(chunk["chunkId"])
        force_this = args.force and (not requested_chunk_ids or cid in requested_chunk_ids)
        if not force_this and reusable(previous_records.get(cid), raw_dir / f"{cid}.wav", signatures[cid]):
            log_startup(f"REUSE {cid}: generation settings, text and WAV hash unchanged")
        else:
            pending.append(chunk)
    chunks = pending
    if not chunks:
        completed_chunk_ids, failed_rate_chunks = save_checkpoint()
        write_startup("reused", completedChunkIds=completed_chunk_ids, completedAt=now_iso())
        log_startup("All requested chunks reused; no model load or generation.")
        return 1 if failed_rate_chunks else 0
    cuda_before = cuda_snapshot()
    write_startup("loading-model", cudaBefore=cuda_before)
    log_startup(f"CUDA before model load: {json.dumps(cuda_before, ensure_ascii=False)}")
    log_startup("calling FasterQwen3TTS.from_pretrained()")
    try:
        model = FasterQwen3TTS.from_pretrained(
            str(args.model),
            device="cuda",
            dtype=torch.bfloat16,
        )
    except Exception as exc:
        write_startup(
            "model-load-failed",
            errorType=type(exc).__name__,
            error=str(exc),
            failedAt=now_iso(),
        )
        log_startup(f"model load failed: {type(exc).__name__}: {exc}")
        raise
    cuda_after = cuda_snapshot()
    write_startup("model-loaded", modelLoadedAt=now_iso(), cudaAfter=cuda_after)
    log_startup(f"model load returned; CUDA after model load: {json.dumps(cuda_after, ensure_ascii=False)}")

    for chunk in chunks:
        chunk_id = str(chunk["chunkId"])
        output = raw_dir / f"{chunk_id}.wav"
        text = str(chunk["text"])
        base_seed = seed_overrides.get(chunk_id, seed_base + (0 if seed_strategy == "fixed" else chunk_order[chunk_id]))
        attempts: list[dict[str, object]] = []
        final_seed: int | None = None
        final_duration = 0.0
        final_rate = 0.0
        for attempt in range(max(1, args.max_attempts)):
            seed = base_seed + 1000 * attempt
            write_startup(
                "generating",
                currentChunkId=chunk_id,
                currentChunkChars=len(text),
                currentSeed=seed,
                currentAttempt=attempt + 1,
                currentStartedAt=now_iso(),
            )
            set_seed(seed)
            print(f"generating {chunk_id}: {len(text)} chars, seed {seed} (attempt {attempt + 1}) -> {output}", flush=True)
            audio_list, sample_rate = model.generate_voice_clone(
                text=text,
                language=args.language,
                ref_audio=str(args.ref_audio),
                ref_text=ref_text,
                max_new_tokens=args.max_new_tokens,
                temperature=args.temperature,
                top_k=args.top_k,
                do_sample=not args.greedy,
                repetition_penalty=args.repetition_penalty,
                xvec_only=args.xvec_only,
                non_streaming_mode=args.non_streaming_mode,
                append_silence=True,
                instruct=instruct or None,
            )
            temporary_wav = output.with_suffix('.tmp.wav')
            sf.write(temporary_wav, audio_list[0], sample_rate)
            os.replace(temporary_wav, output)
            if not output.exists() or output.stat().st_size == 0:
                raise SystemExit(f"TTS did not create a non-empty output: {output}")
            duration_sec = len(audio_list[0]) / sample_rate
            chars_per_sec = len(text) / duration_sec if duration_sec > 0 else float("inf")
            plausible = args.min_chars_per_sec <= chars_per_sec <= args.max_chars_per_sec
            attempts.append(
                {
                    "attempt": attempt + 1,
                    "seed": seed,
                    "durationSec": round(duration_sec, 3),
                    "charsPerSec": round(chars_per_sec, 2),
                    "speechRatePlausible": plausible,
                }
            )
            final_seed, final_duration, final_rate = seed, duration_sec, chars_per_sec
            if plausible:
                break
            print(
                f"{chunk_id}: {chars_per_sec:.1f} chars/sec is outside "
                f"{args.min_chars_per_sec}-{args.max_chars_per_sec}; "
                + ("retrying with next deterministic seed." if attempt + 1 < max(1, args.max_attempts) else "no attempts left."),
                flush=True,
            )
        rate_passed = bool(attempts[-1]["speechRatePlausible"])
        previous_records[chunk_id] = {
            "chunkId": chunk_id,
            "generationSignature": signatures[chunk_id],
            "seed": final_seed,
            "seedAttempts": attempts,
            "rateCheck": {
                "status": "passed" if rate_passed else "failed",
                "charsPerSec": round(final_rate, 2),
                "minCharsPerSec": args.min_chars_per_sec,
                "maxCharsPerSec": args.max_chars_per_sec,
                "note": "Generation-time plausibility check replacing downstream ASR re-review (audio policy 3).",
            },
            "sentenceIndexes": chunk.get("sentenceIndexes", []),
            "chapters": chunk.get("chapters", []),
            "textSha256": sha256_bytes(text.encode("utf-8")),
            "outputFile": str(output),
            "outputSha256": sha256_file(output),
            "sampleRate": sample_rate,
            "durationSec": round(final_duration, 3),
        }
        save_checkpoint()
        write_startup(
            "chunk-complete",
            completedChunkId=chunk_id,
            completedDurationSec=round(final_duration, 3),
            completedSeed=final_seed,
            completedAttempts=len(attempts),
            speechRatePlausible=rate_passed,
            completedAt=now_iso(),
        )
    completed_chunk_ids, failed_rate_chunks = save_checkpoint()
    if failed_rate_chunks:
        write_startup("rate-check-failed", failedChunkIds=failed_rate_chunks, completedAt=now_iso())
        log_startup(f"speech-rate check failed after all attempts: {', '.join(failed_rate_chunks)}")
        print(
            "Chunks still outside the plausible speech-rate band after "
            f"{max(1, args.max_attempts)} attempts: {', '.join(failed_rate_chunks)}. "
            "Inspect the chunk text (numbers, uncommon names, over-long input), adjust the chunking "
            + ("while keeping the locked seed; regenerate changed inputs with --chunk-id. Do not try alternative seeds."
               if seed_lock is not None else
               "or register a manual TTS_SEED_OVERRIDES value, then regenerate with --chunk-id."),
            flush=True,
        )
        return 1
    write_startup("completed", completedChunkIds=completed_chunk_ids, completedAt=now_iso())
    log_startup(f"all chunks completed: {', '.join(completed_chunk_ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
