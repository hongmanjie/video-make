"""Prepare a one-pass demo asset; video speed never implicitly changes audio.

Use the resulting asset at playbackRate=1 in source_inserts.json. That insertion
pauses narration; this helper only prepares media and records technical evidence.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from typing import Any
import uuid

from process_voiceover import find_binary


VERSION = 1
FPS = 30


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, encoding="utf-8",
                          errors="replace", capture_output=True, timeout=600)


def probe(ffprobe: Path, path: Path, *, count_frames: bool = False) -> dict[str, Any]:
    command = [str(ffprobe), "-v", "error"]
    if count_frames:
        command.append("-count_frames")
    command += ["-show_streams", "-show_format", "-of", "json", str(path)]
    return json.loads(_run(command).stdout)


def _finite(value: float, name: str) -> float:
    if isinstance(value, bool) or not math.isfinite(float(value)):
        raise ValueError(f"{name} must be finite.")
    return float(value)


def atempo_filters(speed: float) -> str:
    """Keep each factor in [0.5, 2]; never use asetrate (which shifts pitch)."""
    factors: list[float] = []
    remainder = speed
    while remainder > 2:
        factors.append(2.0)
        remainder /= 2
    while remainder < 0.5:
        factors.append(0.5)
        remainder /= 0.5
    factors.append(remainder)
    return ",".join(f"atempo={factor:.12g}" for factor in factors)


def _bounded_paths(source: Path, output: Path, receipt: Path, root: Path):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("output_root must be an existing directory.")
    source = source.resolve(strict=True)
    if not source.is_file():
        raise ValueError("Source must be a real file.")
    output, receipt = output.resolve(), receipt.resolve()
    for label, path in (("output", output), ("receipt", receipt)):
        if not path.is_relative_to(root):
            raise ValueError(f"{label} must stay inside output_root: {root}")
        if path == source or (path.exists() and path.samefile(source)):
            raise ValueError(f"{label} cannot overwrite the original source.")
        if path.exists() and not path.is_file():
            raise ValueError(f"{label} must be a regular file path.")
    if output == receipt or (output.exists() and receipt.exists()
                             and output.samefile(receipt)):
        raise ValueError("Output and receipt must be different files.")
    if output.suffix.lower() != ".mp4" or receipt.suffix.lower() != ".json":
        raise ValueError("Use an .mp4 output and a separate .json receipt.")
    return source, output, receipt, root


@contextmanager
def _output_lock(output: Path):
    """OS lock releases on crash; an existing lock file is not a reservation."""
    lock = output.with_name(output.name + ".prepare.lock")
    with lock.open('a+b') as handle:
        handle.seek(0,2)
        if handle.tell()==0:
            handle.write(b'0');handle.flush()
        handle.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError(f'Another process is preparing this output; inspect its process/log: {output}') from error
        try:
            handle.seek(1);handle.truncate()
            handle.write(json.dumps({'pid':os.getpid(),'output':str(output)}).encode('utf-8'));handle.flush()
            yield
        finally:
            handle.seek(0)
            if os.name=='nt':msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(handle,fcntl.LOCK_UN)


def _encode(ffmpeg: Path, source: Path, destination: Path, *, start_ms: float,
            end_ms: float, speed: float, audio: str, frames: int) -> list[str]:
    selected = (end_ms - start_ms) / 1000
    duration = frames / FPS
    video_filter = (
        f"trim=duration={selected:.9f},setpts=(PTS-STARTPTS)/{speed:.12g},"
        f"fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},"
        f"setpts=N/({FPS}*TB),scale=ceil(iw/2)*2:ceil(ih/2)*2,setsar=1"
    )
    command = [str(ffmpeg), "-hide_banner", "-loglevel", "error", "-xerror",
               "-nostdin", "-y", "-ss", f"{start_ms / 1000:.9f}",
               "-t", f"{selected:.9f}", "-i", str(source), "-map", "0:v:0",
               "-vf", video_filter, "-c:v", "libx264", "-preset", "fast",
               "-crf", "18", "-pix_fmt", "yuv420p", "-video_track_timescale", "30000"]
    if audio == "mute":
        command.append("-an")
    else:
        audio_filter = f"atrim=duration={selected:.9f},asetpts=PTS-STARTPTS"
        if audio == "time-stretch":
            audio_filter += "," + atempo_filters(speed)
        audio_filter += (f",aresample=48000,apad,atrim=duration={duration:.9f},"
                         "asetpts=PTS-STARTPTS")
        command += ["-map", "0:a:0", "-af", audio_filter,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    command += ["-map_metadata", "-1", "-movflags", "+faststart", "-f", "mp4",
                str(destination)]
    _run(command)
    return command


def _technical_validation(ffmpeg: Path, ffprobe: Path, path: Path, *,
                          frames: int, audio: str) -> dict[str, Any]:
    metadata = probe(ffprobe, path, count_frames=True)
    videos = [stream for stream in metadata["streams"] if stream["codec_type"] == "video"]
    audios = [stream for stream in metadata["streams"] if stream["codec_type"] == "audio"]
    if len(videos) != 1 or int(videos[0].get("nb_read_frames", 0)) != frames:
        raise ValueError("Prepared video does not contain the expected decoded frame count.")
    video = videos[0]
    if Fraction(video["avg_frame_rate"]) != FPS:
        raise ValueError("Prepared video is not 30 fps.")
    if (audio == "mute" and audios) or (audio != "mute" and len(audios) != 1):
        raise ValueError("Prepared audio streams do not match the explicit audio policy.")
    measured = float(video.get("duration") or metadata["format"]["duration"])
    if abs(measured - frames / FPS) > 1 / FPS + 0.001:
        raise ValueError("Prepared duration does not match measured frame timing.")
    decode_command = [str(ffmpeg), "-v", "error", "-xerror", "-i", str(path),
                      "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"]
    _run(decode_command)
    return {"videoDurationMs": round(measured * 1000, 6),
            "containerDurationMs": round(float(metadata["format"]["duration"]) * 1000, 6),
            "videoFrames": int(video["nb_read_frames"]), "fps": FPS,
            "width": int(video["width"]), "height": int(video["height"]),
            "audioStreamCount": len(audios), "containsAudio": bool(audios),
            "fullDecode": "passed", "decodeCommand": decode_command}


def prepare(source: Path, *, start_ms: float, end_ms: float, speed: float,
            output: Path, receipt: Path, audio: str = "mute",
            output_root: Path | None = None) -> dict[str, Any]:
    """Prepare inside an explicit root (the current project directory by default)."""
    source, output, receipt, root = _bounded_paths(
        Path(source), Path(output), Path(receipt), Path(output_root or Path.cwd()))
    start_ms = _finite(start_ms, "start_ms")
    end_ms = _finite(end_ms, "end_ms")
    speed = _finite(speed, "speed")
    if start_ms < 0 or end_ms <= start_ms:
        raise ValueError("Use a nonnegative start and a strictly later end.")
    if not 0.1 <= speed <= 16:
        raise ValueError("Speed must be between 0.1 and 16.")
    if audio not in ("mute", "original", "time-stretch"):
        raise ValueError("audio must be mute, original, or time-stretch.")
    if audio == "original" and speed != 1.0:
        raise ValueError("Original audio is allowed only at 1x. Choose mute or explicit time-stretch.")
    target_duration = (end_ms - start_ms) / 1000 / speed
    if target_duration + 1e-9 < 1 / FPS:
        raise ValueError("Prepared interval must contain at least one frame at 30 fps.")
    frames = math.floor(target_duration * FPS + 0.5)
    ffmpeg, ffprobe = find_binary("ffmpeg.exe"), find_binary("ffprobe.exe")
    metadata = probe(ffprobe, source)
    video = next((s for s in metadata.get("streams", [])
                  if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError("Source has no video stream.")
    source_duration = _finite(video.get("duration") or metadata["format"]["duration"],
                              "source duration")
    if end_ms / 1000 > source_duration + 1e-6:
        raise ValueError("Selected interval extends past the measured source video.")
    if audio != "mute" and not any(s.get("codec_type") == "audio"
                                   for s in metadata.get("streams", [])):
        raise ValueError("Selected audio mode requires an actual source audio stream.")
    dependencies = {"sourcePath": str(source), "sourceSha256": sha256(source),
                    "outputRoot": str(root),
                    "startMs": start_ms, "endMs": end_ms, "videoSpeed": speed,
                    "audioPolicy": audio, "fps": FPS, "expectedFrames": frames,
                    "helperSha256": sha256(Path(__file__)),
                    "ffmpegSha256": sha256(ffmpeg), "ffprobeSha256": sha256(ffprobe)}
    cache_key = hashlib.sha256(json.dumps(dependencies, sort_keys=True).encode()).hexdigest().upper()
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    with _output_lock(output):
        if output.is_file() and receipt.is_file():
            try:
                existing = json.loads(receipt.read_text(encoding="utf-8-sig"))
                if (existing.get("version") == VERSION and existing.get("cacheKey") == cache_key
                        and existing.get("outputPath") == str(output)
                        and existing.get("outputSha256") == sha256(output)
                        and existing.get("technicalValidation", {}).get("fullDecode") == "passed"):
                    return dict(existing, cacheReused=True)
            except (ValueError, TypeError, AttributeError):
                pass
        temporary = output.with_name(f".{output.stem}.prepare-{uuid.uuid4().hex}.mp4")
        receipt_temporary = receipt.with_name(f".{receipt.name}.{uuid.uuid4().hex}.tmp")
        try:
            command = _encode(ffmpeg, source, temporary, start_ms=start_ms, end_ms=end_ms,
                              speed=speed, audio=audio, frames=frames)
            validation = _technical_validation(ffmpeg, ffprobe, temporary, frames=frames, audio=audio)
            if sha256(source) != dependencies["sourceSha256"]:
                raise ValueError("Source changed while preparing; do not reuse this result.")
            output_sha = sha256(temporary)
            # Keep the exact command, including its staging output, for an honest receipt.
            payload = {"version": VERSION, "status": "prepared",
                       "createdAt": datetime.now(timezone.utc).isoformat(),
                       "cacheKey": cache_key, "dependencies": dependencies,
                       "outputRoot": str(root), "outputPath": str(output),
                       "outputSha256": output_sha, "ffmpegCommand": command,
                       "sourceDurationMs": round(source_duration * 1000, 6),
                       "sourceMetadata": {"width": int(video["width"]),
                                          "height": int(video["height"]),
                                          "averageFrameRate": video.get("avg_frame_rate"),
                                          "videoCodec": video.get("codec_name"),
                                          "audioStreamCount": sum(s.get("codec_type") == "audio"
                                                                  for s in metadata.get("streams", []))},
                       "requestedDurationMs": round(target_duration * 1000, 6),
                       "preparedPlaybackRate": 1.0,
                       "insertion": {"playbackRate": 1.0, "trimStartMs": 0,
                                     "trimEndMs": round(frames / FPS * 1000),
                                     "loop": False, "keepOriginalAudio": audio != "mute"},
                       "technicalValidation": validation,
                       "qualityReview": {"visual": "not-performed", "listening": "not-performed"}}
            receipt_temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
            temporary.replace(output)
            receipt_temporary.replace(receipt)
            return dict(payload, cacheReused=False)
        finally:
            temporary.unlink(missing_ok=True)
            receipt_temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--start-ms", required=True, type=float)
    parser.add_argument("--end-ms", required=True, type=float)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--audio", choices=("mute", "original", "time-stretch"), default="mute")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--output-root", type=Path, default=Path.cwd(),
                        help="Existing project/episode directory that bounds both outputs.")
    args = parser.parse_args()
    try:
        payload = prepare(args.source, start_ms=args.start_ms, end_ms=args.end_ms,
                          speed=args.speed, audio=args.audio, output=args.output,
                          receipt=args.receipt, output_root=args.output_root)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Demo preparation failed: {error}\n")
    print(json.dumps({key: payload[key] for key in
                     ("status", "cacheReused", "outputPath", "outputSha256",
                      "preparedPlaybackRate", "insertion", "technicalValidation")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
