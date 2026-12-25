"""Run measured daily audio QA and record unavailable perception without inventing a listen."""
from __future__ import annotations

import argparse
import array
import io
import json
import math
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

from episode_paths import resolve_episode_dir
from narration_review import load_content
from narration_approval import narration_digest
from process_voiceover import find_binary
from voice_naturalness import check_episode_naturalness
from voice_review import (
    OBJECTIVE_REVIEW_POLICY, SIGNAL_LIMITS, read_json, sha256_file,
    review_policy, review_configuration_sha256, objective_input_paths,
    confirmed_review_failures, check_alignment_for_objective, check_signal_metrics,
)


def measure_signal(audio: Path) -> tuple[dict, list[str]]:
    """Decode the whole actual file, including decoder errors; this is not listening."""
    ffmpeg = find_binary("ffmpeg.exe")
    result = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-v", "error", "-xerror", "-i", str(audio),
         "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-f", "wav", "pipe:1"],
        capture_output=True, timeout=60,
    )
    if result.returncode != 0 or not result.stdout:
        return {"decodeCompleted": False, "decoder": str(ffmpeg)}, [
            "Final audio decode failed: " + result.stderr.decode("utf-8", errors="replace")[:1200]]
    # The bundled Remotion ffmpeg has a restricted muxer set. WAV/PCM is
    # already used by this project's processing pipeline and needs no install.
    with wave.open(io.BytesIO(result.stdout), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getframerate() != 16000:
            return {"decodeCompleted": False}, ["Decoder returned an unexpected PCM format."]
        frames = wav.readframes(wav.getnframes())
    if not frames or len(frames) % 2:
        return {"decodeCompleted": False}, ["Decoded audio has no complete PCM samples."]
    samples = array.array("h")
    samples.frombytes(frames)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(abs(sample) for sample in samples) / 32768
    mean_square = math.fsum(sample * sample for sample in samples) / len(samples) / (32768 ** 2)
    signal = {
        "decodeCompleted": True, "decoder": str(ffmpeg),
        "decoderSha256": sha256_file(ffmpeg), "sampleRate": 16000,
        "sampleCount": len(samples), "nonFiniteSamples": 0,
        "durationSec": round(len(samples) / 16000, 6),
        "rmsDbfs": round(10 * math.log10(max(mean_square, 1e-20)), 6),
        "peakAmplitude": round(peak, 8),
        "clippedFraction": sum(abs(sample) >= 32765 for sample in samples) / len(samples),
    }
    return signal, check_signal_metrics(signal)


def backup_review(episode: Path, path: Path) -> None:
    if path.is_file():
        archive = episode / "qa/voice-review-history" / f"{path.stem}-{sha256_file(path)}.json"
        archive.parent.mkdir(parents=True, exist_ok=True)
        if not archive.exists():
            archive.write_bytes(path.read_bytes())


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_not_performed_record(episode: Path, final_audio: Path, reason: str,
                              objective_path: Path, prosody_path: Path,
                              capability_evidence: Path | None = None) -> dict:
    capability = {"audioPerceptionAvailable": False, "reason": reason}
    if capability_evidence is not None:
        capability["evidence"] = {"path": str(capability_evidence.resolve()),
                                  "sha256": sha256_file(capability_evidence)}
    return {
        "version": 2, "status": "not-performed", "episodeDate": episode.name,
        "variant": "upset-girl-icl", "recordedAt": datetime.now().astimezone().isoformat(),
        "finalAudio": str(final_audio.resolve()), "finalSha256": sha256_file(final_audio),
        "fullListenCompleted": False, "comparedWithReference": False,
        "capability": capability, "checks": {}, "chunkReviews": [], "boundaryReviews": [],
        "confirmedDefects": [], "objectiveReviewSha256": sha256_file(objective_path),
        "naturalnessReview": {"diagnosticSha256": sha256_file(prosody_path),
                              "playbackMethod": "not-performed", "sentenceReviews": [], "flagReviews": []},
        "limitations": "Objective checks passed only if the separate report passes. No subjective pronunciation, emotion or listening approval is claimed.",
    }


def run_objective_review(episode: Path, content: dict, reason: str,
                          capability_evidence: Path | None = None) -> dict:
    from daily_minimax_tts import is_minimax, run_review
    if is_minimax(content):
        return run_review(episode, content, reason)
    from release_check import validate_local_qwen_icl
    if review_policy(content, episode.name) != OBJECTIVE_REVIEW_POLICY:
        raise ValueError("This episode does not use the objective-with-optional-listening policy.")
    paths = objective_input_paths(episode, content)
    variant_dir = episode / "variants/upset-girl-icl"
    listen_paths = (episode / "data/voice_listen_review.json", variant_dir / "voice_listen_review.json")
    for listen_path in listen_paths:
        if listen_path.exists():
            existing = read_json(listen_path)
            failures = confirmed_review_failures(existing)
            if failures:
                raise ValueError("; ".join(failures) + " Keep the failure and repair its cause before recording a new review.")
            if existing.get("status") == "passed" and existing.get("finalSha256") == sha256_file(paths["final"]):
                raise ValueError("A real passed listen already covers this audio. Reuse it; do not overwrite it with unavailable perception.")
    # Establish all inputs before writing anything; missing assets are real blockers.
    inputs = {label: {"path": str(path.resolve()), "sha256": sha256_file(path)} for label, path in paths.items()}
    signal, errors = measure_signal(paths["final"])
    analysis, chunks = read_json(paths["analysis"]), read_json(paths["chunks"])
    artifact_errors, _ = validate_local_qwen_icl(
        episode, content, analysis, chunks, require_listening_review=False)
    errors.extend(artifact_errors)
    errors.extend(check_alignment_for_objective(read_json(paths["boundaries"]), content, inputs["final"]["sha256"]))
    prosody = read_json(paths["prosody"])
    flags = prosody.get("flags", [])
    if not isinstance(flags, list) or any(not isinstance(flag, dict) or not flag.get("id") for flag in flags):
        errors.append("Prosody candidate records are invalid.")
        flags = []
    report = {
        "version": 1, "policy": OBJECTIVE_REVIEW_POLICY, "episodeDate": episode.name,
        "status": "failed" if errors else "passed", "checkedAt": datetime.now().astimezone().isoformat(),
        "narrationSha256": narration_digest(content),
        "voiceConfigurationSha256": review_configuration_sha256(content),
        "inputs": inputs, "signal": signal, "signalLimits": SIGNAL_LIMITS,
        "candidateFlagIds": [flag["id"] for flag in flags],
        "candidateDisposition": "unconfirmed-warning; no listening disposition invented",
        "errors": errors,
        "limitations": "Full ICL/reference/seed, identity/continuity, decoding, actual ASR and timed prosody are checked. These measurements do not certify subtle subjective pronunciation or emotion.",
    }
    objective_path = episode / "data/voice_objective_review.json"
    backup_review(episode, objective_path)
    for path in listen_paths:
        backup_review(episode, path)
    write_json(objective_path, report)
    final_variant = episode / "public/voiceover/upset-girl-icl/final_voice.mp3"
    record = make_not_performed_record(episode, final_variant, reason, objective_path,
                                        paths["prosody"], capability_evidence)
    for path in listen_paths:
        write_json(path, record)
    # Run exactly the same hash/window/fallback gate used by rendering, rather
    # than trusting a manually entered 'passed' string in any of the files.
    errors.extend(check_episode_naturalness(episode, content))
    if errors:
        report["errors"] = sorted(set(errors))
        report["status"] = "failed"
        write_json(objective_path, report)
        record["objectiveReviewSha256"] = sha256_file(objective_path)
        for path in listen_paths:
            write_json(path, record)
    return {"status": report["status"], "audioPerceptionStatus": "not-performed",
            "objectiveReport": str(objective_path), "candidateWarnings": len(flags),
            "errors": report["errors"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--not-listened", action="store_true", help="Explicitly record that this runtime cannot perceive audio.")
    action.add_argument("--check", action="store_true", help="Read-only check of current audio QA; does not generate a perception claim.")
    parser.add_argument("--reason", help="Actual missing-audio-perception reason, required for --not-listened.")
    parser.add_argument("--capability-evidence", type=Path, help="Optional real tool response record, relative to this episode.")
    args = parser.parse_args()
    episode = resolve_episode_dir(date_value=args.date)
    content = load_content(episode / "script/content.py")
    try:
        if args.check:
            errors = check_episode_naturalness(episode, content)
            result = {"status": "failed" if errors else "passed", "errors": errors}
        else:
            if not args.reason or not args.reason.strip():
                parser.error("--not-listened requires the actual --reason; never pretend to have listened.")
            evidence = args.capability_evidence
            if evidence is not None and not evidence.is_absolute():
                evidence = episode / evidence
            result = run_objective_review(episode, content, args.reason.strip(), evidence)
    except (OSError, ValueError, KeyError, TypeError, wave.Error, EOFError, subprocess.SubprocessError) as exc:
        result = {"status": "failed", "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
