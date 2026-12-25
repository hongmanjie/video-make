from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, resolve_episode_dir


def find_binary(name: str) -> Path:
    candidates = []
    env_name = "AI_FFMPEG" if name == "ffmpeg.exe" else "AI_FFPROBE"
    env_value = __import__("os").environ.get(env_name)
    if env_value:
        candidates.append(Path(env_value))
    package_root = PROJECT_DIR / "node_modules" / ".pnpm"
    candidates.extend(package_root.glob(f"@remotion+compositor-win32-x64-msvc@*/node_modules/@remotion/compositor-win32-x64-msvc/{name}"))
    candidates.extend(package_root.glob(f"@remotion+compositor-win32-x64-msvc@*/node_modules/@remotion/compositor-win32-x64-msvc/{name}"))
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    system_binary = shutil.which(name)
    if system_binary:
        return Path(system_binary).resolve()
    raise SystemExit(
        f"Could not find {name}. Set AI_FFMPEG/AI_FFPROBE or install a compatible media runtime."
    )


def run(command: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )


def probe_duration(ffprobe: Path, path: Path) -> float:
    result = run(
        [
            str(ffprobe),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture=True,
    )
    return float(result.stdout.strip())


def detect_silences(ffmpeg: Path, path: Path, threshold_db: float, min_duration: float) -> list[tuple[float, float]]:
    result = subprocess.run(
        [
            str(ffmpeg),
            "-hide_banner",
            "-i",
            str(path),
            "-af",
            f"silencedetect=noise={threshold_db}dB:d={min_duration}",
            "-f",
            "null",
            "NUL",
        ],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    log = result.stdout + "\n" + result.stderr
    starts = [float(value) for value in re.findall(r"silence_start:\s*([0-9.]+)", log)]
    ends = [float(value) for value in re.findall(r"silence_end:\s*([0-9.]+)", log)]
    silences: list[tuple[float, float]] = []
    for index, start in enumerate(starts):
        if index < len(ends) and ends[index] > start:
            silences.append((start, ends[index]))
    return silences


def build_pause_compression_filter(
    duration: float,
    silences: list[tuple[float, float]],
    target_duration: float,
    speed: float,
    preserve_ends: bool = False,
) -> str | None:
    intervals: list[tuple[float, float]] = []
    cursor = 0.0
    for start, end in silences:
        start = max(cursor, min(duration, start))
        end = max(start, min(duration, end))
        if end - start <= target_duration:
            continue
        if start > cursor:
            intervals.append((cursor, start))
        if preserve_ends:
            # Keep the original release and next onset. Remove only the middle
            # of a measured genuinely quiet overlong gap, never its two edges.
            half = target_duration / 2
            intervals.extend(((start, start+half), (end-half, end)))
        else:
            intervals.append((start, min(end, start + target_duration)))
        cursor = end
    if cursor < duration:
        intervals.append((cursor, duration))
    if not intervals:
        return None

    labels = []
    pieces = []
    for index, (start, end) in enumerate(intervals):
        if end <= start:
            continue
        label = f"p{index}"
        labels.append(f"[{label}]")
        pieces.append(
            f"[0:a]atrim=start={start:.6f}:end={end:.6f},"
            f"asetpts=PTS-STARTPTS[{label}]"
        )
    if len(labels) == 1:
        return f"{pieces[0]};[p0]atempo={speed:.6f},aresample=async=1:first_pts=0[out]"
    return (
        ";".join(pieces)
        + ";"
        + "".join(labels)
        + f"concat=n={len(labels)}:v=0:a=1,atempo={speed:.6f},"
        + "aresample=async=1:first_pts=0[out]"
    )


def process_chunk(
    ffmpeg: Path,
    ffprobe: Path,
    source: Path,
    destination: Path,
    *,
    speed: float,
    pause_threshold_ms: int,
    pause_target_ms: int,
    loudness_target_lufs: float,
    loudness_true_peak_db: float,
    pause_policy: str = "legacy-compress-v1",
) -> dict[str, Any]:
    if pause_policy not in {"legacy-compress-v1", "breath-preserving-v1"}:
        raise ValueError("Unknown pause policy: " + pause_policy)
    preserve_breath = pause_policy == "breath-preserving-v1"
    before = probe_duration(ffprobe, source)
    silences = detect_silences(
        ffmpeg,
        source,
        threshold_db=-50.0 if preserve_breath else -38.0,
        min_duration=pause_threshold_ms / 1000,
    )
    filter_graph = build_pause_compression_filter(
        before,
        silences,
        pause_target_ms / 1000,
        speed,
        preserve_ends=preserve_breath,
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [str(ffmpeg), "-y", "-hide_banner", "-i", str(source)]
    chunk_loudnorm = (
        f"loudnorm=I={loudness_target_lufs}:"
        f"TP={loudness_true_peak_db}:LRA=11"
    )
    if filter_graph:
        filter_graph = filter_graph.replace(
            "[out]",
            f"[out_pre];[out_pre]{chunk_loudnorm}[out]",
            1,
        )
        command.extend(["-filter_complex", filter_graph, "-map", "[out]"])
    else:
        command.extend(
            [
                "-af",
                f"atempo={speed:.6f},aresample=async=1:first_pts=0,{chunk_loudnorm}",
            ]
        )
    command.extend(["-vn", "-c:a", "libmp3lame", "-b:a", "128k", str(destination)])
    run(command)
    after = probe_duration(ffprobe, destination)
    return {
        "source": source.name,
        "processed": destination.name,
        "durationBeforeMs": round(before * 1000),
        "durationAfterMs": round(after * 1000),
        "silencesDetected": [
            {"startMs": round(start * 1000), "endMs": round(end * 1000)}
            for start, end in silences
        ],
        "filterApplied": bool(filter_graph),
        "pausePolicy": pause_policy,
        "silenceThresholdDb": -50.0 if preserve_breath else -38.0,
        "pauseEdgesPreserved": preserve_breath,
    }


def resolve_pause_settings(namespace, policy_override=None, threshold_override=None, target_override=None):
    policy = str(policy_override or namespace.get('VOICE_PAUSE_POLICY', 'legacy-compress-v1'))
    if policy not in {'legacy-compress-v1', 'breath-preserving-v1'}:
        raise ValueError('Unknown pause policy: ' + policy)
    defaults = (900, 650) if policy == 'breath-preserving-v1' else (380, 220)
    threshold = int(threshold_override if threshold_override is not None else namespace.get('PAUSE_THRESHOLD_MS', defaults[0]))
    target = int(target_override if target_override is not None else namespace.get('PAUSE_TARGET_MS', defaults[1]))
    migrated = policy == 'breath-preserving-v1' and (threshold, target) in {(350, 250), (380, 220)}
    if migrated:
        threshold, target = defaults
    if threshold <= 0 or target <= 0 or target >= threshold:
        raise ValueError('Pause target must be positive and shorter than the detection threshold')
    return policy, threshold, target, migrated


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Edit locally generated TTS chunks and concatenate a final voiceover."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--speed", type=float, default=None)
    parser.add_argument("--pause-policy", choices=['legacy-compress-v1','breath-preserving-v1'], default=None)
    parser.add_argument("--pause-threshold-ms", type=int, default=None)
    parser.add_argument("--pause-target-ms", type=int, default=None)
    parser.add_argument("--raw-dir", default=None, help="Raw chunk directory, relative to the episode when not absolute.")
    parser.add_argument("--processed-dir", default=None, help="Processed chunk directory, relative to the episode when not absolute.")
    parser.add_argument("--audio-file", default="voiceover/final_voice.mp3", help="Final audio path relative to public.")
    parser.add_argument("--analysis-file", default="data/audio_analysis.json", help="Audio analysis path relative to the episode.")
    parser.add_argument("--voice-source", default=None)
    parser.add_argument("--voice-label", default=None)
    parser.add_argument("--voice-id", default=None)
    parser.add_argument("--voice-version", default=None)
    parser.add_argument("--voice-origin", default=None)
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    content_path = episode_dir / "script" / "content.py"
    namespace: dict[str, Any] = {}
    exec(compile(content_path.read_text(encoding="utf-8"), str(content_path), "exec"), namespace)
    speed = float(args.speed or namespace.get("AUDIO_SPEED", 1.06))
    pause_policy, pause_threshold_ms, pause_target_ms, pause_settings_migrated = resolve_pause_settings(
        namespace, args.pause_policy, args.pause_threshold_ms, args.pause_target_ms)
    if namespace.get("VOICE_SOURCE") == "minimax-audio-turbo":
        raise SystemExit("MiniMax audio preserves source timing; use daily_minimax_tts.py --import-audio instead of Qwen chunk processing.")
    loudness_target_lufs = float(namespace.get("LOUDNESS_TARGET_LUFS", -16.0))
    loudness_true_peak_db = float(namespace.get("LOUDNESS_TRUE_PEAK_DB", -1.5))
    ffmpeg = find_binary("ffmpeg.exe")
    ffprobe = find_binary("ffprobe.exe")

    manifest_path = episode_dir / "input" / "tts_chunks.json"
    if not manifest_path.exists():
        raise SystemExit(f"Missing TTS chunk manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    chunks = manifest.get("chunks", [])
    if not chunks:
        raise SystemExit("TTS chunk manifest has no chunks")

    raw_dir = Path(args.raw_dir) if args.raw_dir else episode_dir / "input" / "raw_voice_chunks"
    processed_dir = Path(args.processed_dir) if args.processed_dir else episode_dir / "input" / "processed_voice_chunks"
    if not raw_dir.is_absolute():
        raw_dir = episode_dir / raw_dir
    if not processed_dir.is_absolute():
        processed_dir = episode_dir / processed_dir
    processed_dir.mkdir(parents=True, exist_ok=True)
    processed_records: list[dict[str, Any]] = []
    for chunk in chunks:
        chunk_id = str(chunk["chunkId"])
        source = next(
            (
                candidate
                for candidate in (
                    raw_dir / f"{chunk_id}.wav",
                    raw_dir / f"{chunk_id}.mp3",
                )
                if candidate.exists()
            ),
            None,
        )
        if source is None:
            raise SystemExit(
                f"Missing raw audio for {chunk_id}: expected {chunk_id}.wav or {chunk_id}.mp3"
            )
        destination = processed_dir / f"{chunk_id}.mp3"
        record = process_chunk(
            ffmpeg,
            ffprobe,
            source,
            destination,
            speed=speed,
            pause_threshold_ms=pause_threshold_ms,
            pause_target_ms=pause_target_ms,
            pause_policy=pause_policy,
            loudness_target_lufs=loudness_target_lufs,
            loudness_true_peak_db=loudness_true_peak_db,
        )
        record.update(
            {
                "chunkId": chunk_id,
                "sentenceIndexes": chunk["sentenceIndexes"],
                "chapters": chunk.get("chapters", []),
                "charCount": chunk["charCount"],
                "sourceFile": str(source.resolve()),
                "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "chunkLoudnessNormalization": {
                    "targetLufs": loudness_target_lufs,
                    "truePeakDb": loudness_true_peak_db,
                    "reason": "Normalize each news segment before concatenation to prevent chapter-boundary loudness jumps.",
                },
            }
        )
        processed_records.append(record)

    concat_list = processed_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{record['processed']}'" for record in processed_records) + "\n",
        encoding="utf-8",
    )
    audio_file = Path(args.audio_file)
    if audio_file.is_absolute() or ".." in audio_file.parts:
        raise SystemExit("--audio-file must be a path relative to public and cannot contain '..'.")
    final_audio = episode_dir / "public" / audio_file
    final_audio.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            str(ffmpeg),
            "-y",
            "-hide_banner",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-af",
            (
                f"loudnorm=I={loudness_target_lufs}:"
                f"TP={loudness_true_peak_db}:LRA=11"
            ),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(final_audio),
        ]
    )
    final_duration = probe_duration(ffprobe, final_audio)
    final_duration_ms = round(final_duration * 1000)
    chunk_boundaries = []
    cursor_ms = 0
    for record in processed_records:
        end_ms = cursor_ms + int(record["durationAfterMs"])
        chunk_boundaries.append(
            {
                "chunkId": record["chunkId"],
                "sentenceIndexes": record["sentenceIndexes"],
                "chapters": record.get("chapters", []),
                "startMs": cursor_ms,
                "endMs": end_ms,
            }
        )
        cursor_ms = end_ms
    if chunk_boundaries:
        # MP3 frame padding can make the concatenated file differ by a few
        # milliseconds from the sum of independently probed chunk durations.
        chunk_boundaries[-1]["endMs"] = final_duration_ms

    analysis = {
        "version": 2,
        "episodeDate": episode_dir.name,
        "audioFile": audio_file.as_posix(),
        "voiceSource": args.voice_source or namespace.get("VOICE_SOURCE", "local-tts"),
        "voiceLabel": args.voice_label or namespace.get("VOICE_LABEL", ""),
        "voiceId": args.voice_id or namespace.get("VOICE_ID", ""),
        "voiceVersion": args.voice_version or namespace.get("VOICE_VERSION", ""),
        "voiceOrigin": args.voice_origin or namespace.get("VOICE_ORIGIN", namespace.get("VOICE_SOURCE", "")),
        "speed": speed,
        "pauseThresholdMs": pause_threshold_ms,
        "pauseTargetMs": pause_target_ms,
        "pausePolicy": pause_policy,
        "legacyPauseSettingsMigrated": pause_settings_migrated,
        "rawDirectory": str(raw_dir.resolve()),
        "loudnessTargetLufs": loudness_target_lufs,
        "loudnessTruePeakDb": loudness_true_peak_db,
        "finalDurationMs": final_duration_ms,
        "timestampNote": "Chunk boundaries are not sentence timestamps; forced alignment is still required.",
        "processedAt": datetime.now().astimezone().isoformat(),
        "chunks": processed_records,
        "chunkBoundaries": chunk_boundaries,
    }
    analysis_file = Path(args.analysis_file)
    if analysis_file.is_absolute() or ".." in analysis_file.parts:
        raise SystemExit("--analysis-file must be a path relative to the episode and cannot contain '..'.")
    data_path = episode_dir / analysis_file
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    boundary_path = final_audio.with_name(f"{final_audio.stem}-chunk-boundaries.json")
    boundary_path.parent.mkdir(parents=True, exist_ok=True)
    boundary_path.write_text(
        json.dumps(
            {
                "version": 1,
                "audioFile": audio_file.as_posix(),
                "chunks": chunk_boundaries,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"audio": str(final_audio), "durationMs": final_duration_ms, "chunks": len(processed_records)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
