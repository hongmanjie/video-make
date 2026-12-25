from __future__ import annotations

import argparse
import json
import math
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
    runtime_path = PROJECT_DIR / "runtime.paths.json"
    if runtime_path.is_file():
        runtime = json.loads(runtime_path.read_text(encoding="utf-8"))
        configured = runtime.get("ffmpegExecutable" if name == "ffmpeg.exe" else "ffprobeExecutable")
        if configured:
            candidates.append(Path(configured))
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
    *,
    preserve_edges: bool = False,
    deep_silences: list[tuple[float, float]] | None = None,
) -> str | None:
    intervals, _ = pause_compression_intervals(
        duration, silences, target_duration, preserve_edges=preserve_edges,
        deep_silences=deep_silences)
    if intervals is None:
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


def pause_compression_intervals(
    duration: float,
    silences: list[tuple[float, float]],
    target_duration: float,
    *,
    preserve_edges: bool = False,
    deep_silences: list[tuple[float, float]] | None = None,
) -> tuple[list[tuple[float, float]] | None, list[dict[str, float]]]:
    """Cut only measured non-speech; v3 retains quiet signal islands and joins.

    This is energy-based pause compression, not a semantic English classifier.
    v3 candidates come from -38dB; deletions must lie within independently
    measured -42dB safe islands. Quiet breaths/consonants above -42dB survive,
    even inside a candidate. Both candidate-edge pads and chunk breath room
    remain intact. Historical v1 retains leading-only behavior.
    """
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Audio duration must be finite and positive.')
    if not math.isfinite(target_duration) or target_duration <= 0:
        raise ValueError('Pause target must be finite and positive.')
    if preserve_edges and deep_silences is None:
        raise ValueError('The bounded pause policy requires measured deep-safe silence intervals.')
    safe_intervals: list[tuple[float, float]] = []
    for start, end in sorted(deep_silences or []):
        if not all(math.isfinite(value) for value in (start, end)):
            raise ValueError('Deep-silence boundaries must be finite.')
        start, end = max(0.0, start), min(duration, end)
        if end <= start:
            continue
        if safe_intervals and start <= safe_intervals[-1][1]:
            safe_intervals[-1] = (safe_intervals[-1][0], max(safe_intervals[-1][1], end))
        else:
            safe_intervals.append((start, end))
    removed: list[dict[str, float]] = []
    cursor = 0.0
    for start, end in sorted(silences):
        if not all(math.isfinite(value) for value in (start, end)):
            raise ValueError('Silence boundaries must be finite.')
        start = max(cursor, min(duration, start))
        end = max(start, min(duration, end))
        if end - start <= target_duration + .000001:
            continue
        if preserve_edges and (start <= .010 or end >= duration-.010):
            continue
        if preserve_edges:
            before = after = target_duration/2
            allowed_start, allowed_end = start+before, end-after
            budget = end-start-target_duration
            candidates = [(max(allowed_start,a), min(allowed_end,b))
                          for a,b in safe_intervals
                          if min(allowed_end,b)-max(allowed_start,a) > .000001]
            # Longest-first central removal also stays bounded when future
            # profiles leave more safe silence than their requested reduction.
            for a,b in sorted(candidates, key=lambda pair: pair[1]-pair[0], reverse=True):
                take = min(b-a,budget)
                if take <= .000001:
                    break
                midpoint=(a+b)/2
                cut_start,cut_end=midpoint-take/2,midpoint+take/2
                removed.append({'startSeconds':cut_start,'endSeconds':cut_end,
                                'durationSeconds':take,
                                'candidateStartSeconds':start,'candidateEndSeconds':end})
                budget-=take
            cursor = end
        else:
            cut_start,cut_end=start+target_duration,end
            removed.append({'startSeconds':cut_start,'endSeconds':cut_end,
                            'durationSeconds':cut_end-cut_start})
            cursor = cut_end
    if not removed:
        return None, []
    removed.sort(key=lambda cut:cut['startSeconds'])
    intervals: list[tuple[float,float]] = []
    cursor = 0.0
    for cut in removed:
        if cut['startSeconds'] > cursor:
            intervals.append((cursor,cut['startSeconds']))
        cursor=max(cursor,cut['endSeconds'])
    if cursor < duration:
        intervals.append((cursor, duration))
    return intervals, removed


def process_chunk(
    ffmpeg: Path,
    ffprobe: Path,
    source: Path,
    destination: Path,
    *,
    speed: float,
    pause_threshold_ms: int,
    pause_target_ms: int,
    preserve_native_pauses: bool = False,
) -> dict[str, Any]:
    from audio_defaults import pause_profile
    policy = pause_profile(pause_threshold_ms, pause_target_ms)
    preserve_edges = policy == 'balanced-safe-islands-v3'
    detection_db = -38.0
    before = probe_duration(ffprobe, source)
    silences = detect_silences(
        ffmpeg,
        source,
        threshold_db=detection_db,
        min_duration=pause_threshold_ms / 1000,
    )
    deep_silences = (detect_silences(ffmpeg, source, threshold_db=-42.0,
                                   min_duration=.020) if preserve_edges else None)
    filter_graph = build_pause_compression_filter(
        before,
        silences,
        pause_target_ms / 1000,
        speed,
        preserve_edges=preserve_edges,
        deep_silences=deep_silences,
    )
    _, removed = pause_compression_intervals(
        before, silences, pause_target_ms/1000, preserve_edges=preserve_edges,
        deep_silences=deep_silences)
    if preserve_native_pauses:
        policy='preserve-native-pauses';filter_graph=None;removed=[]
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [str(ffmpeg), "-y", "-hide_banner", "-i", str(source)]
    if filter_graph:
        command.extend(["-filter_complex", filter_graph, "-map", "[out]"])
    else:
        command.extend(["-af", (f"atempo={speed:.6f}," if speed!=1.0 else "")+"aresample=async=1:first_pts=0"])
    command.extend(["-vn", "-c:a", "pcm_s16le", str(destination)])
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
        "pauseCompressionPolicy": policy,
        "pauseDetectionDb": detection_db,
        "deepSilenceDetectionDb": -42.0 if preserve_edges else None,
        "deepSilenceMinimumMs": 20 if preserve_edges else None,
        "deepSilencesDetected": [
            {"startMs":round(a*1000),"endMs":round(b*1000)} for a,b in deep_silences or []
        ],
        "removedNonSpeech": [
            {"startMs": round(cut['startSeconds']*1000),
             "endMs": round(cut['endSeconds']*1000),
             "durationMs": round(cut['durationSeconds']*1000),
             **({"candidateStartMs":round(cut['candidateStartSeconds']*1000),
                 "candidateEndMs":round(cut['candidateEndSeconds']*1000)}
                if 'candidateStartSeconds' in cut else {})} for cut in removed
        ],
    }


def keep_native_chunk(ffprobe: Path, source: Path, destination: Path) -> dict[str, Any]:
    """Keep the model PCM byte for byte; delivery encoding happens once later."""
    if source.suffix.lower() != '.wav':
        raise ValueError('Native-pace narration must come from the model’s original WAV.')
    if source.resolve() == destination.resolve():
        raise ValueError('Processed directory must be separate from the raw model recordings.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    duration = round(probe_duration(ffprobe, source) * 1000)
    return {'source': source.name, 'processed': destination.name, 'durationBeforeMs': duration,
            'durationAfterMs': duration, 'filterApplied': False,
            'pauseCompressionPolicy': 'preserve-native-pauses', 'removedNonSpeech': []}


def pitch_shift_file(ffmpeg: Path, source: Path, semitones: float, destination: Path) -> Path:
    """Compatibility entry: production voice pitch must never be adjusted."""
    raise ValueError('Per-chunk pitch shifting is forbidden. Repair affected synthesis with the approved parameters; do not tune a voice to pass a seam threshold.')


def resolve_postprocess_speed(namespace,override=None):
    speed=float(override if override is not None else namespace.get('AUDIO_SPEED',1.06))
    if not math.isfinite(speed) or speed<=0:raise ValueError('AUDIO_SPEED must be finite and positive')
    if namespace.get('TTS_SPEED_MODE') in ('model','instruction') and speed!=1.0:
        # 2026-11-01：模型侧仍只有文字指令（无可用数值倍率），用户授权在后期统一加速一次；
        # 未声明授权的期仍按原规则拒绝双重加速。
        if not str(namespace.get('AUDIO_POST_SPEED_AUTHORIZATION') or '').strip():
            raise ValueError('Model-speed narration requires postprocess speed 1.0; double acceleration is forbidden')
    return speed

def final_audio_filter(target_lufs: float, peak_db: float, gain: float) -> str:
    if not math.isfinite(gain) or gain <= 0:
        raise ValueError("AUDIO_VOLUME_GAIN must be finite and positive.")
    filters = f"loudnorm=I={target_lufs}:TP={peak_db}:LRA=11"
    if gain != 1.0:
        # Gain follows normalization; limiting only catches peaks. Disable
        # automatic makeup gain and compensate lookahead to retain timing.
        limit = 10 ** (peak_db / 20)
        filters += f",volume={gain},alimiter=limit={limit:.9f}:level=false:latency=true"
    return filters


def supports_audio_filter(ffmpeg: Path, filter_name: str) -> bool:
    try:
        result = subprocess.run(
            [str(ffmpeg), "-hide_banner", "-h", f"filter={filter_name}"],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0 and f"Filter {filter_name}" in (result.stdout + result.stderr)


def whole_track_tempo_filter(ffmpeg: Path, speed: float) -> str:
    """Use formant-preserving rubberband when available to keep voice timbre faithful."""
    if supports_audio_filter(ffmpeg, "rubberband"):
        return f"rubberband=tempo={speed:.6f}:formant=preserved:pitchq=quality:transients=crisp"
    return f"atempo={speed:.6f}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Edit locally generated TTS chunks and concatenate a final voiceover."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--speed", type=float, default=None)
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
    from episode_content import load_namespace
    namespace = load_namespace(content_path)
    from audio_parameter_lock import validate_parameters
    validate_parameters(namespace, speed_override=args.speed, episode_date=episode_dir.name)
    from audio_defaults import pause_profile, validate_pause_settings
    import narration_pace
    from tts_direction import FISH, LEGACY_ROUTE, enabled as directed
    from routed_audio import generation_path
    generation = json.loads(generation_path(episode_dir).read_text(encoding="utf-8")) if directed(namespace) else {}
    backend = generation.get("engine")
    if directed(namespace):
        from audio_quality import generation_record_errors
        problems = generation_record_errors(episode_dir, namespace)
        if problems:
            raise SystemExit("\n".join(problems))
    target_pace = narration_pace.enabled(namespace)
    native_pace = narration_pace.native(namespace)
    whole_track = narration_pace.whole_track(namespace)
    keep_raw = narration_pace.keeps_raw_chunks(namespace)
    speed = 1.0 if native_pace else (None if target_pace else resolve_postprocess_speed(namespace,args.speed))
    # Old episodes without this field retain their original volume.
    volume_gain = float(namespace.get("AUDIO_VOLUME_GAIN", 1.0))
    pause_threshold_ms = int(
        args.pause_threshold_ms
        if args.pause_threshold_ms is not None
        # Historical files with no explicit pause fields retain v1. The new
        # scaffold explicitly writes its current 300ms/200ms profile.
        else namespace.get("PAUSE_THRESHOLD_MS", 350)
    )
    pause_target_ms = int(
        args.pause_target_ms
        if args.pause_target_ms is not None
        else namespace.get("PAUSE_TARGET_MS", 250)
    )
    validate_pause_settings(pause_threshold_ms, pause_target_ms)
    loudness_target_lufs = float(namespace.get("LOUDNESS_TARGET_LUFS", -16.0))
    loudness_true_peak_db = float(namespace.get("LOUDNESS_TRUE_PEAK_DB", -1.5))
    output_filter = final_audio_filter(loudness_target_lufs, loudness_true_peak_db, volume_gain)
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
    from tts_engine import prepare_acronym_flow
    runtime=json.loads((PROJECT_DIR/'runtime.paths.json').read_text(encoding='utf-8-sig'))
    inputs = []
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
        original_source=source
        source, acronym_flow = (source, None) if keep_raw else prepare_acronym_flow(source, processed_dir/'.acronym-flow', runtime)
        inputs.append((chunk, original_source, source, acronym_flow))

    if target_pace:
        source_ms = sum(round(probe_duration(ffprobe, source)*1000) for _, _, source, _ in inputs)
        speed = 1.0 if backend == FISH else narration_pace.multiplier(namespace, source_ms)
        if whole_track and speed != 1.0:
            output_filter = f"{whole_track_tempo_filter(ffmpeg, speed)}," + output_filter

    processed_records: list[dict[str, Any]] = []
    chunk_tempo_leveling: dict[str, Any] | None = None
    # Retain the original processing only when reproducing an episode on the historical route.
    legacy_fish_leveling = whole_track and backend == FISH and namespace.get("TTS_ROUTING_POLICY") == LEGACY_ROUTE
    fish_target_sps = narration_pace.fish_target_syllables_per_sec(namespace) if legacy_fish_leveling else None
    tempo_entries: list[dict[str, Any]] = []
    for chunk, original_source, source, acronym_flow in inputs:
        chunk_id = chunk["chunkId"]
        destination = processed_dir / f"{chunk_id}.wav"
        if keep_raw:
            record = keep_native_chunk(ffprobe, source, destination)
            if fish_target_sps is not None:
                before_s = record["durationBeforeMs"] / 1000.0
                ratio = narration_pace.chunk_pace_ratio(chunk.get("text", ""), before_s, fish_target_sps)
                if ratio != 1.0:
                    tempo_filter = whole_track_tempo_filter(ffmpeg, ratio)
                    leveled = processed_dir / f"{chunk_id}.leveled.wav"
                    run([str(ffmpeg), "-y", "-hide_banner", "-i", str(destination), "-af", tempo_filter,
                         "-c:a", "pcm_s16le", str(leveled)])
                    leveled.replace(destination)
                    after_ms = round(probe_duration(ffprobe, destination) * 1000)
                    record["durationAfterMs"] = after_ms
                    record["filterApplied"] = tempo_filter
                    record["tempoRatio"] = ratio
                    tempo_entries.append({
                        "chunkId": chunk_id,
                        "beforeMs": record["durationBeforeMs"],
                        "afterMs": after_ms,
                        "tempoRatio": ratio,
                    })
                else:
                    record["tempoRatio"] = 1.0
        else:
            record = process_chunk(
                ffmpeg,
                ffprobe,
                source,
                destination,
                speed=speed,
                pause_threshold_ms=pause_threshold_ms,
                pause_target_ms=pause_target_ms,
                preserve_native_pauses=namespace.get("TTS_PAUSE_EDITING")=="preserve-native",
            )
        record.update(
            {
                "chunkId": chunk_id,
                "originalRawFile": str(original_source),
                "processingInput": str(source),
                "pitchShiftSemitones": 0.0,
                "acronymFlow": acronym_flow,
                "sentenceIndexes": chunk["sentenceIndexes"],
                "chapters": chunk.get("chapters", []),
                "charCount": chunk["charCount"],
            }
        )
        processed_records.append(record)
    if fish_target_sps is not None and tempo_entries:
        chunk_tempo_leveling = {
            "method": "bounded-rubberband-chunk-pace",
            "targetSyllablesPerSec": fish_target_sps,
            "adjustedChunks": tempo_entries,
        }

    leveling = None
    if (not keep_raw or whole_track) and int(namespace.get("AUDIO_POSTPROCESS_POLICY_VERSION", 1)) >= 2:
        from voice_leveling import match_chunks
        adjustments = namespace.get("AUDIO_CHUNK_LEVEL_ADJUST_DB") or {}
        leveling = match_chunks(
            ffmpeg,
            [processed_dir / record["processed"] for record in processed_records],
            adjustments=adjustments,
        )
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
            output_filter,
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
    timeline_speed = speed if whole_track else 1.0
    for record in processed_records:
        end_ms = cursor_ms + int(record["durationAfterMs"])
        chunk_boundaries.append(
            {
                "chunkId": record["chunkId"],
                "sentenceIndexes": record["sentenceIndexes"],
                "chapters": record.get("chapters", []),
                "startMs": round(cursor_ms / timeline_speed),
                "endMs": round(end_ms / timeline_speed),
            }
        )
        cursor_ms = end_ms
    if chunk_boundaries:
        # MP3 frame padding can make the concatenated file differ by a few
        # milliseconds from the sum of independently probed chunk durations.
        chunk_boundaries[-1]["endMs"] = final_duration_ms

    if backend == FISH and not legacy_fish_leveling:
        pause_note = "Fish gateway timing is preserved through gain matching, loudness and peak protection."
    elif keep_raw:
        pause_note = "The source pauses receive the episode's declared tempo and mix preparation."
    else:
        pause_note = (
            "Energy-based non-speech compression. v3 finds -38dB candidates and removes -42dB safe islands, "
            "preserving quiet signal islands, candidate edges and leading/trailing breath room."
        )
    analysis = {
        "version": 2,
        "episodeDate": episode_dir.name,
        "audioFile": audio_file.as_posix(),
        "voiceSource": backend or args.voice_source or namespace.get("VOICE_SOURCE", "local-tts"),
        "voiceLabel": args.voice_label or namespace.get("VOICE_LABEL", ""),
        "voiceId": args.voice_id or namespace.get("VOICE_ID", ""),
        "voiceVersion": args.voice_version or namespace.get("VOICE_VERSION", ""),
        "voiceOrigin": args.voice_origin or namespace.get("VOICE_ORIGIN", namespace.get("VOICE_SOURCE", "")),
        "speed": speed,
        "postprocessSpeed": speed,
        "modelSpeed": float(namespace.get("TTS_INFERENCE_SPEED",1.0)),
        "effectiveSpeed": None if namespace.get("TTS_SPEED_MODE")=="instruction" else speed*float(namespace.get("TTS_INFERENCE_SPEED",1.0)),
        **({"gatewaySpeed": generation["chunks"][0]["gatewaySpeed"]} if backend == FISH else {}),
        "speedMode": "gateway" if backend == FISH else namespace.get("TTS_SPEED_MODE"), "controlInstruction": namespace.get("TTS_CONTROL_INSTRUCTION"), "speedTarget": namespace.get("TTS_SPEED_TARGET"),
        "volumeGain": volume_gain,
        "chunkLeveling": leveling,
        "chunkTempoLeveling": chunk_tempo_leveling,
        "volumeGainDb": 20 * math.log10(volume_gain),
        "finalAudioFilter": output_filter,
        "pauseThresholdMs": pause_threshold_ms,
        "pauseTargetMs": pause_target_ms,
        "pauseCompressionPolicy": "preserve-native-pauses" if namespace.get("TTS_PAUSE_EDITING")=="preserve-native" else pause_profile(pause_threshold_ms,pause_target_ms),
        "pauseDetectionDb": -38.0,
        "deepSilenceDetectionDb": -42.0 if pause_profile(pause_threshold_ms,pause_target_ms) == 'balanced-safe-islands-v3' else None,
        "deepSilenceMinimumMs": 20 if pause_profile(pause_threshold_ms,pause_target_ms) == 'balanced-safe-islands-v3' else None,
        "pauseProcessingNote": pause_note,
        "loudnessTargetLufs": loudness_target_lufs,
        "loudnessTruePeakDb": loudness_true_peak_db,
        "finalDurationMs": final_duration_ms,
        "timestampNote": "Chunk boundaries are not sentence timestamps; forced alignment is still required.",
        "acronymFlowPolicy": None if namespace.get("TTS_PAUSE_EDITING")=="preserve-native" else "acronym-flow-20261029",
        "nativePausesPreserved": namespace.get("TTS_PAUSE_EDITING")=="preserve-native",
        "processedAt": datetime.now().astimezone().isoformat(),
        "chunks": processed_records,
        "chunkBoundaries": chunk_boundaries,
    }
    if target_pace or native_pace:
        analysis['narrationPace'] = narration_pace.receipt(namespace, processed_records, final_duration_ms, final_audio, backend=backend)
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
