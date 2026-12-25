from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
import uuid
from fractions import Fraction
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, resolve_episode_dir
from process_voiceover import find_binary


CHECKLIST = [
    "evidenceMatchesNarration",
    "preferredSourceAppropriate",
    "sourceIdentityVisible",
    "keyContentReadable",
    "translationAppropriate",
    "cropContextSufficient",
    "singleVisualFocus",
    "motionEndsAtFact",
    "annotationComplete",
    "annotationTargetsFact",
    "transitionOverlap",
]
FORMAL_DRAFT_CHECKLIST = [
    "evidenceMatchesNarration",
    "singleVisualFocus",
    "criticalContentReadable",
    "translationUsedWhenAvailable",
    "xPostAndRelevantCommentsReadable",
    "noExcessWhitespace",
    "sourceResolutionAdequate",
    "subjectCenteredAndDominant",
    "annotationDoesNotCoverText",
    "annotationTargetsCurrentFact",
    "annotationComplete",
    "textEvidenceStaticAndFullyVisible",
    "motionPreservesIdentityAndEdges",
    "sourceIdentityAndContextVisible",
    "captionAndTransitionClean",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def deterministic_run_id(
    episode_date: str,
    final_video_sha: str,
    cue_sha: str,
    captions_sha: str,
    sources_sha: str,
) -> str:
    material = {
        "episodeDate": episode_date,
        "finalVideoSha256": final_video_sha,
        "inputs": {
            "captions": captions_sha,
            "cue": cue_sha,
            "sources": sources_sha,
        },
    }
    digest = hashlib.sha256(
        json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return f"{episode_date}-{digest[:16]}"


def assert_existing_run_bindings(
    episode_dir: Path, manifest_sha: str, *, reset_human_review: bool = False
) -> None:
    bindings = (
        (episode_dir / "data" / "visual_ai_shadow_review.json", "AI shadow report"),
        (episode_dir / "data" / "visual_ai_shadow_comparison.json", "shadow comparison"),
    )
    for path, label in bindings:
        if not path.is_file():
            continue
        if reset_human_review:
            raise SystemExit(
                f"Cannot reset the human blind review while {label} is present; archive the entire old run first: {path}"
            )
        human_path = episode_dir / "qa" / "visual-shadow" / "human-blind-review.json"
        if not human_path.is_file():
            raise SystemExit(
                f"Cannot recreate a human blind review after {label} exists; archive the entire old run first: {path}"
            )
        try:
            payload = load_json(path)
        except (OSError, json.JSONDecodeError) as error:
            raise SystemExit(f"Existing {label} is unreadable; archive it before preparing another run: {path}: {error}") from error
        if not isinstance(payload, dict) or payload.get("manifestSha256") != manifest_sha:
            raise SystemExit(
                f"Existing {label} binds another manifest; archive it before preparing another run: {path}"
            )


def first_json(paths: list[Path], label: str) -> tuple[Path, Any]:
    for path in paths:
        if path.is_file():
            return path, load_json(path)
    raise SystemExit(f"Missing {label}: checked {', '.join(str(path) for path in paths)}")


def relative_path(path: Path, episode_dir: Path) -> str:
    try:
        return path.resolve().relative_to(episode_dir.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def resolve_episode_path(value: str, episode_dir: Path) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate.resolve()
    for base in (episode_dir, episode_dir / "public", PROJECT_DIR):
        resolved = (base / candidate).resolve()
        if resolved.is_file():
            return resolved
    return (episode_dir / candidate).resolve()


def resolve_evidence_path(value: str, episode_dir: Path) -> Path:
    path = resolve_episode_path(value, episode_dir)
    try:
        path.relative_to(episode_dir.resolve())
    except ValueError as error:
        raise SystemExit(f"Evidence path must stay inside the episode directory: {path}") from error
    return path


def find_video(episode_dir: Path, explicit: str | None) -> Path:
    output_dir = (episode_dir / "output").resolve()

    def require_episode_output(path: Path) -> Path:
        resolved = path.resolve()
        try:
            resolved.relative_to(output_dir)
        except ValueError as error:
            raise SystemExit(
                f"Formal video must stay inside the episode output directory: {resolved}"
            ) from error
        return resolved

    if explicit:
        path = resolve_episode_path(explicit, episode_dir)
        if not path.is_file():
            raise SystemExit(f"Final video does not exist: {path}")
        return require_episode_output(path)
    compact_date = episode_dir.name.replace("-", "")
    candidates = [
        episode_dir / "output" / f"final-ai-news-{compact_date}.mp4",
        episode_dir / "output" / "final.mp4",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return require_episode_output(candidate)
    final_candidates = sorted((episode_dir / "output").glob("final*.mp4"))
    if len(final_candidates) == 1:
        return require_episode_output(final_candidates[0])
    raise SystemExit("Could not resolve one formal final MP4; pass --video explicitly")


def probe_video(ffprobe: Path, video: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            str(ffprobe),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames,duration:format=duration",
            "-of",
            "json",
            str(video),
        ],
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    payload = json.loads(result.stdout)
    streams = payload.get("streams") or []
    if not streams:
        raise SystemExit(f"No video stream found: {video}")
    stream = streams[0]
    avg_rate_text = str(stream.get("avg_frame_rate") or "0/1")
    real_rate_text = str(stream.get("r_frame_rate") or "0/1")
    avg_fps = float(Fraction(avg_rate_text))
    real_fps = float(Fraction(real_rate_text))
    if abs(avg_fps - 30.0) > 0.001 or abs(real_fps - 30.0) > 0.001:
        raise SystemExit(
            "Visual shadow review requires CFR30: "
            f"avg_frame_rate={avg_rate_text}, r_frame_rate={real_rate_text}"
        )
    width = int(stream.get("width") or 0)
    height = int(stream.get("height") or 0)
    if (width, height) != (1080, 1920):
        raise SystemExit(f"Formal video must be 1080x1920, got {width}x{height}")
    duration_value = stream.get("duration") or payload.get("format", {}).get("duration", 0)
    duration_seconds = float(duration_value)
    duration_ms = int(round(duration_seconds * 1000))
    if duration_ms <= 0:
        raise SystemExit(f"Invalid video duration: {video}")
    raw_frame_count = str(stream.get("nb_frames") or "")
    if not raw_frame_count.isdigit():
        raise SystemExit("Formal MP4 must expose nb_frames so CFR30 can be verified")
    frame_count = int(raw_frame_count)
    if frame_count <= 0:
        raise SystemExit("Formal MP4 nb_frames must be a positive integer")
    expected_frames = duration_seconds * 30
    if abs(frame_count - expected_frames) > 1.0:
        raise SystemExit(
            "Video frame count is inconsistent with CFR30 duration: "
            f"frames={frame_count}, durationSeconds={duration_seconds:.6f}, expected={expected_frames:.3f}"
        )
    return {
        "fps": 30,
        "frameRateMode": "cfr",
        "avgFrameRate": avg_rate_text,
        "realFrameRate": real_rate_text,
        "durationMs": duration_ms,
        "width": width,
        "height": height,
        "frameCount": frame_count,
    }


def captions_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("captions"), list):
        return [item for item in payload["captions"] if isinstance(item, dict)]
    return []


def spoken_text(cue: dict[str, Any], captions: list[dict[str, Any]]) -> str:
    start_ms = int(cue.get("startMs", 0))
    end_ms = int(cue.get("endMs", start_ms))
    fragments = []
    for caption in captions:
        caption_start = int(caption.get("startMs", 0))
        caption_end = int(caption.get("endMs", caption_start))
        if caption_end > start_ms and caption_start < end_ms:
            text = str(caption.get("text", "")).strip()
            if text:
                fragments.append(text)
    return "".join(fragments) or str(cue.get("text") or cue.get("keyword") or "")


def values_differ(value: Any) -> bool:
    if isinstance(value, dict):
        for left, right in (("from", "to"), ("start", "end"), ("initial", "final")):
            if left in value and right in value and value[left] != value[right]:
                return True
        if isinstance(value.get("keyframes"), list):
            return values_differ(value["keyframes"])
        return any(values_differ(nested) for nested in value.values())
    if isinstance(value, list) and len(value) >= 2:
        normalized = [json.dumps(item, ensure_ascii=False, sort_keys=True) for item in value]
        return len(set(normalized)) > 1
    return False


def valid_scroll(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    start = value.get("from")
    end = value.get("to")
    return (
        isinstance(start, (int, float))
        and not isinstance(start, bool)
        and isinstance(end, (int, float))
        and not isinstance(end, bool)
        and 0 <= float(start) <= 1
        and 0 <= float(end) <= 1
        and float(start) != float(end)
    )


def animation_timing_values(cue: dict[str, Any]) -> list[float] | None:
    evidence = cue.get("evidence") if isinstance(cue.get("evidence"), dict) else {}
    timing = cue.get("animationTiming") or evidence.get("animationTiming")
    if not isinstance(timing, dict):
        return None
    cue_start = int(cue.get("startMs", 0))
    cue_end = int(cue.get("endMs", cue_start))
    absolute_keys = ("settledStartMs", "focusMs", "settledEndMs")
    offset_keys = ("settledStartOffsetMs", "focusOffsetMs", "settledEndOffsetMs")
    if all(isinstance(timing.get(key), (int, float)) and not isinstance(timing.get(key), bool) for key in absolute_keys):
        values = [float(timing[key]) for key in absolute_keys]
    elif all(isinstance(timing.get(key), (int, float)) and not isinstance(timing.get(key), bool) for key in offset_keys):
        values = [cue_start + float(timing[key]) for key in offset_keys]
    else:
        return None
    if not (cue_start <= values[0] <= values[1] <= values[2] < cue_end):
        return None
    return values


def dynamic_reasons(cue: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    evidence = cue.get("evidence") if isinstance(cue.get("evidence"), dict) else {}
    if valid_scroll(evidence.get("scroll")):
        reasons.append("evidence.scroll")
    if isinstance(cue.get("focusMarks"), list) and cue["focusMarks"]:
        reasons.append("focusMarks")
    if animation_timing_values(cue) is not None:
        reasons.append("cue.animationTiming")

    watched = {"camera", "pan", "zoom", "motion", "animation", "keyframes"}

    def walk(value: Any, prefix: str) -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                child = f"{prefix}.{key}" if prefix else key
                if key in watched and values_differ(nested):
                    reasons.append(child)
                walk(nested, child)
        elif isinstance(value, list):
            for index, nested in enumerate(value):
                walk(nested, f"{prefix}[{index}]")

    walk(cue, "cue")
    return list(dict.fromkeys(reasons))


def frame_plan(cue: dict[str, Any], total_frames: int, fps: int) -> list[tuple[str, int]]:
    start_ms = int(cue.get("startMs", 0))
    end_ms = int(cue.get("endMs", start_ms))
    first_frame = max(0, min(total_frames - 1, int(math.ceil(start_ms * fps / 1000))))
    last_frame = max(first_frame, min(total_frames - 1, int(math.ceil(end_ms * fps / 1000)) - 1))
    midpoint = (first_frame + last_frame) // 2
    if dynamic_reasons(cue):
        authored = authored_animation_plan(cue, total_frames, fps)
        if authored is not None:
            return authored
        duration_ms = max(0, end_ms - start_ms)
        # Do not review the transition boundary itself. Use a settled frame at
        # each side while keeping exact absolute-frame extraction. Very short
        # cues cannot fit two honest settled margins, so they degrade to one
        # focus frame instead of pretending boundary frames are stable states.
        margin_ms = min(500, max(250, int(round(duration_ms * 0.08))))
        if duration_ms <= margin_ms * 2:
            return [("focus", midpoint)]
        settled_start = max(first_frame, min(last_frame, int(math.ceil((start_ms + margin_ms) * fps / 1000))))
        settled_end = max(settled_start, min(last_frame, int(math.ceil((end_ms - margin_ms) * fps / 1000)) - 1))
        return [("settled-start", settled_start), ("focus", midpoint), ("settled-end", settled_end)]
    return [("midpoint", midpoint)]


def cue_frame_plans(
    cues: list[dict[str, Any]], total_frames: int, fps: int
) -> list[list[tuple[str, int]]]:
    plans: list[list[tuple[str, int]]] = []
    for cue_index, cue in enumerate(cues):
        plan = frame_plan(cue, total_frames, fps)
        if cue_index > 0:
            transition_in = int(math.ceil(int(cue.get("startMs", 0)) * fps / 1000))
            if not 0 <= transition_in < total_frames:
                raise SystemExit(
                    f"Cue transition-in frame is outside the formal video: cue={cue.get('id')}, frame={transition_in}"
                )
            plan.insert(0, ("transition-in", transition_in))
        if cue_index + 1 < len(cues):
            transition_out = int(math.ceil(int(cue.get("endMs", 0)) * fps / 1000)) - 1
            if not 0 <= transition_out < total_frames:
                raise SystemExit(
                    f"Cue transition-out frame is outside the formal video: cue={cue.get('id')}, frame={transition_out}"
                )
            plan.append(("transition-out", transition_out))
        plans.append(plan)
    return plans


def authored_animation_plan(
    cue: dict[str, Any], total_frames: int, fps: int
) -> list[tuple[str, int]] | None:
    values = animation_timing_values(cue)
    if values is None:
        return None
    roles = ("settled-start", "focus", "settled-end")
    frames = [max(0, min(total_frames - 1, int(round(value * fps / 1000)))) for value in values]
    if len(set(frames)) != 3:
        return None
    return list(zip(roles, frames, strict=True))


def safe_id(value: str) -> str:
    safe = "".join(character if character.isalnum() or character in "-_" else "-" for character in value)
    return safe.strip("-") or "cue"


def extract_absolute_frames(ffmpeg: Path, video: Path, frames: list[int], destination: Path) -> dict[int, Path]:
    unique_frames = sorted(set(frames))
    if not unique_frames:
        return {}
    destination.mkdir(parents=True, exist_ok=True)
    # Remotion's compact Windows ffmpeg build intentionally omits the select
    # filter. split + trim(start_frame/end_frame) still addresses decoded
    # frames by absolute index, and all branches share one decode pass.
    split_outputs = "".join(f"[v{index}]" for index in range(len(unique_frames)))
    filters = [f"[0:v]split={len(unique_frames)}{split_outputs}"]
    for index, frame in enumerate(unique_frames):
        filters.append(f"[v{index}]trim=start_frame={frame}:end_frame={frame + 1}[o{index}]")
    command = [
        str(ffmpeg),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video),
        "-filter_complex",
        ";".join(filters),
    ]
    outputs: dict[int, Path] = {}
    for index, frame in enumerate(unique_frames):
        path = destination / f"selected-f{frame:06d}.png"
        command.extend(["-map", f"[o{index}]", "-frames:v", "1", str(path)])
        outputs[frame] = path
    subprocess.run(command, check=True)
    missing = [str(path) for path in outputs.values() if not path.is_file()]
    if missing:
        raise SystemExit(f"ffmpeg did not write exact requested frames: {missing}")
    return outputs


def source_map(payload: Any) -> dict[str, dict[str, Any]]:
    values = payload.get("sources", []) if isinstance(payload, dict) else payload
    if not isinstance(values, list):
        return {}
    return {
        str(item.get("source_id")): item
        for item in values
        if isinstance(item, dict) and item.get("source_id")
    }


def minimal_source(source_id: str, source: dict[str, Any]) -> dict[str, Any]:
    return {
        "sourceId": source_id,
        "name": str(source.get("name") or source.get("title") or ""),
        "sourceType": str(source.get("type") or ""),
        "sourceUrl": str(source.get("url") or ""),
        "assetUrl": str(source.get("assetUrl") or ""),
        "originalUrl": str(source.get("originalUrl") or ""),
    }


def evidence_files(cue: dict[str, Any], episode_dir: Path) -> list[dict[str, Any]]:
    evidence = cue.get("evidence")
    if not isinstance(evidence, dict) or not evidence.get("asset"):
        return []
    results: list[dict[str, Any]] = []
    asset_path = resolve_evidence_path(str(evidence["asset"]), episode_dir)
    if asset_path.is_file():
        results.append(
            {
                "role": "rendered-evidence",
                "path": relative_path(asset_path, episode_dir),
                "sha256": sha256_file(asset_path),
            }
        )
    lineage_value = evidence.get("cropLineage")
    lineage: dict[str, Any] | None = lineage_value if isinstance(lineage_value, dict) else None
    if isinstance(lineage_value, str):
        lineage_path = resolve_evidence_path(lineage_value, episode_dir)
        if lineage_path.is_file():
            loaded = load_json(lineage_path)
            lineage = loaded if isinstance(loaded, dict) else None
    if lineage and lineage.get("sourcePath"):
        source_path = resolve_evidence_path(str(lineage["sourcePath"]), episode_dir)
        if source_path.is_file() and source_path.resolve() != asset_path.resolve():
            results.append(
                {
                    "role": "crop-source",
                    "path": relative_path(source_path, episode_dir),
                    "sha256": sha256_file(source_path),
                }
            )
    return results


def evidence_metadata(
    cue: dict[str, Any], *, include_current_reviews: bool = False
) -> dict[str, Any] | None:
    evidence = cue.get("evidence")
    if not isinstance(evidence, dict):
        return None
    strategy = evidence.get("translationStrategy")
    clean_strategy: dict[str, Any] = {}
    if isinstance(strategy, dict):
        strategy_keys = ["mode", "attempted", "targetLanguage", "method", "visibleChinese"]
        if include_current_reviews:
            strategy_keys.extend(
                (
                    "sourceLanguage", "nativeChinesePageChecked",
                    "xNativeTranslationChecked", "browserTranslationChecked",
                    "availableMethod", "usedAvailableTranslation",
                )
            )
        for key in strategy_keys:
            if key in strategy:
                clean_strategy[key] = strategy[key]
        clean_strategy["fallbackUsed"] = bool(
            strategy.get("fallbackReason") or str(strategy.get("method") or "").startswith("fallback")
        )
    result = {
        "sourceId": str(evidence.get("sourceId") or ""),
        "assetKind": str(evidence.get("assetKind") or ""),
        "assetRole": str(evidence.get("assetRole") or ""),
        "captureMethod": str(evidence.get("captureMethod") or ""),
        "translationMode": str(evidence.get("translationMode") or ""),
        "translationStrategy": clean_strategy,
        "imageWidth": int(evidence.get("imageWidth") or 0),
        "imageHeight": int(evidence.get("imageHeight") or 0),
    }
    if include_current_reviews:
        result["framingReview"] = evidence.get("framingReview")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare a sealed visual review package in shadow or blocking draft mode."
    )
    parser.add_argument("--date")
    parser.add_argument("--episode-dir")
    parser.add_argument("--video", help="Formal MP4 path; defaults to the dated final output.")
    parser.add_argument(
        "--workflow-mode",
        choices=("shadow", "draft"),
        default="shadow",
        help="draft creates the blocking internal review packet without a user JSON form",
    )
    parser.add_argument("--reset-human-review", action="store_true")
    args = parser.parse_args()

    draft_mode = args.workflow_mode == "draft"
    checklist = FORMAL_DRAFT_CHECKLIST if draft_mode else CHECKLIST

    episode_dir = resolve_episode_dir(args.episode_dir, args.date).resolve()
    if not episode_dir.is_dir():
        raise SystemExit(f"Episode directory does not exist: {episode_dir}")
    video = find_video(episode_dir, args.video)
    cue_path, cue_payload = first_json(
        [episode_dir / "public" / "cue.json", episode_dir / "data" / "cue.json", episode_dir / "output" / "cue.json"],
        "cue.json",
    )
    captions_path, captions_payload = first_json(
        [episode_dir / "public" / "captions.json", episode_dir / "data" / "captions.json", episode_dir / "output" / "captions.json"],
        "captions.json",
    )
    sources_path, sources_payload = first_json(
        [episode_dir / "public" / "sources.json", episode_dir / "data" / "sources.json", episode_dir / "output" / "sources.json"],
        "sources.json",
    )
    cues = cue_payload.get("cues", []) if isinstance(cue_payload, dict) else []
    if not cues or not all(isinstance(cue, dict) for cue in cues):
        raise SystemExit(f"Invalid cues in {cue_path}")

    ffmpeg = find_binary("ffmpeg.exe")
    ffprobe = find_binary("ffprobe.exe")
    media = probe_video(ffprobe, video)
    fps = int(media["fps"])
    total_frames = int(media["frameCount"])
    output_dir = (
        episode_dir / "qa" / ("visual-draft" if draft_mode else "visual-shadow")
    ).resolve()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            prefix=".visual-draft-" if draft_mode else ".visual-shadow-",
            dir=output_dir.parent,
        )
    )
    try:
        requested: list[int] = [0, total_frames - 1]
        cue_plans = cue_frame_plans(cues, total_frames, fps)
        cue_sampling_bases: list[str] = []
        for cue, plan in zip(cues, cue_plans, strict=True):
            cue_sampling_bases.append(
                "authored-animation-timing"
                if dynamic_reasons(cue) and authored_animation_plan(cue, total_frames, fps) is not None
                else "representative-settled-sampling"
                if dynamic_reasons(cue)
                else "static-midpoint-sampling"
            )
            requested.extend(frame for _, frame in plan)
        temporary_frames = extract_absolute_frames(ffmpeg, video, requested, staging / "_selected")

        captions = captions_list(captions_payload)
        sources = source_map(sources_payload)
        manifest_cues = []
        frames_dir = staging / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        whole_video_frames = []
        for role, frame_number in (("frame0", 0), ("last", total_frames - 1)):
            destination = frames_dir / f"full-video-{role}-f{frame_number:06d}.png"
            shutil.copy2(temporary_frames[frame_number], destination)
            whole_video_frames.append(
                {
                    "frameId": f"full-video:{role}",
                    "role": role,
                    "absoluteFrame": frame_number,
                    "timeMs": int(round(frame_number * 1000 / fps)),
                    "path": f"frames/{destination.name}",
                    "sha256": sha256_file(destination),
                }
            )
        for cue_index, (cue, plan, sampling_basis) in enumerate(
            zip(cues, cue_plans, cue_sampling_bases, strict=True)
        ):
            cue_id = str(cue.get("id") or f"cue-{len(manifest_cues) + 1}")
            frame_entries = []
            for role, frame_number in plan:
                frame_id = f"{cue_id}:{role}"
                destination = frames_dir / f"{safe_id(cue_id)}-{role}-f{frame_number:06d}.png"
                shutil.copy2(temporary_frames[frame_number], destination)
                frame_entries.append(
                    {
                        "frameId": frame_id,
                        "role": role,
                        "absoluteFrame": frame_number,
                        "timeMs": int(round(frame_number * 1000 / fps)),
                        "path": f"frames/{destination.name}",
                        "sha256": sha256_file(destination),
                    }
                )
            source_ids = [str(value) for value in cue.get("sourceIds", [])]
            evidence = cue.get("evidence") if isinstance(cue.get("evidence"), dict) else {}
            evidence_source_id = str(evidence.get("sourceId") or "")
            if evidence_source_id and evidence_source_id not in source_ids:
                source_ids.append(evidence_source_id)
            source_entries = [minimal_source(source_id, sources.get(source_id, {})) for source_id in source_ids]
            reasons = dynamic_reasons(cue)
            current_asset = str(evidence.get("asset") or "")
            previous_evidence = cues[cue_index - 1].get("evidence") if cue_index > 0 else None
            next_evidence = cues[cue_index + 1].get("evidence") if cue_index + 1 < len(cues) else None
            previous_asset = str(previous_evidence.get("asset") or "") if isinstance(previous_evidence, dict) else ""
            next_asset = str(next_evidence.get("asset") or "") if isinstance(next_evidence, dict) else ""
            manifest_cues.append(
                {
                    "cueId": cue_id,
                    "startMs": int(cue.get("startMs", 0)),
                    "endMs": int(cue.get("endMs", 0)),
                    "spokenText": spoken_text(cue, captions),
                    "sourceIds": source_ids,
                    "sourceUrls": [entry["sourceUrl"] for entry in source_entries if entry["sourceUrl"]],
                    "sources": source_entries,
                    "dynamic": bool(reasons),
                    "motionReasons": reasons,
                    "frameSampling": {
                        "basis": sampling_basis,
                        "exactAnimationLandmark": sampling_basis == "authored-animation-timing",
                    },
                    "evidenceContinuity": {
                        "sameAssetFromPreviousCue": bool(current_asset and current_asset == previous_asset),
                        "sameAssetToNextCue": bool(current_asset and current_asset == next_asset),
                        "reviewAsNewEntry": not bool(current_asset and current_asset == previous_asset),
                    },
                    "evidenceMetadata": evidence_metadata(
                        cue, include_current_reviews=draft_mode
                    ),
                    "evidenceFiles": evidence_files(cue, episode_dir),
                    "frames": frame_entries,
                }
            )

        final_video_sha = sha256_file(video)
        cue_sha = sha256_file(cue_path)
        captions_sha = sha256_file(captions_path)
        sources_sha = sha256_file(sources_path)
        run_id = deterministic_run_id(
            episode_dir.name,
            final_video_sha,
            cue_sha,
            captions_sha,
            sources_sha,
        )
        manifest = {
            "schemaVersion": 1,
            "mode": "draft-review" if draft_mode else "shadow",
            "blocking": draft_mode,
            "kind": "visual-ai-draft-review-packet" if draft_mode else "visual-shadow-review-package",
            "runId": run_id,
            "episodeDate": episode_dir.name,
            "releaseGateIntegration": "final" if draft_mode else "none",
            "generator": "scripts/prepare_visual_shadow_review.py",
            "finalVideo": {
                "path": relative_path(video, episode_dir),
                "sha256": final_video_sha,
                **media,
            },
            "inputs": {
                "cue": {"path": relative_path(cue_path, episode_dir), "sha256": cue_sha},
                "captions": {"path": relative_path(captions_path, episode_dir), "sha256": captions_sha},
                "sources": {"path": relative_path(sources_path, episode_dir), "sha256": sources_sha},
            },
            "reviewerReadAllowlist": [
                "manifest.json",
                "frames/*.png",
                "cue.evidenceFiles[].path",
                (
                    "skills/ai-news-video-production/references/visual-draft-review-contract.md"
                    if draft_mode
                    else "skills/ai-news-video-production/references/visual-shadow-review-contract.md"
                ),
                (
                    "scripts/validate_visual_draft_review.py"
                    if draft_mode
                    else "skills/ai-news-video-production/references/visual-shadow-report.schema.json"
                ),
            ],
            "reviewerIsolation": {
                "requiredTool": "spawn_agent",
                "requiredForkTurns": "none",
                "authoringContextForbidden": True,
            },
            "reportFile": (
                "data/visual_draft_review.json"
                if draft_mode
                else "data/visual_ai_shadow_review.json"
            ),
            "checklist": checklist,
            "wholeVideoFrames": whole_video_frames,
            "cues": manifest_cues,
        }
        manifest_path = staging / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest_sha = sha256_file(manifest_path)
        (staging / "manifest.sha256").write_text(f"{manifest_sha}  manifest.json\n", encoding="utf-8")
        shutil.rmtree(staging / "_selected")

        # Shadow comparison records remain immutable. Draft packets are
        # intentionally replaceable after each repair/rerender; their report
        # becomes stale automatically because it binds this manifest and MP4.
        if not draft_mode:
            assert_existing_run_bindings(
                episode_dir,
                manifest_sha,
                reset_human_review=args.reset_human_review,
            )

        human_path = output_dir / "human-blind-review.json"
        human_template = {
            "schemaVersion": 1,
            "mode": "human-blind",
            "manifestSha256": manifest_sha,
            "status": "pending",
            "submittedAt": "",
            "sawAiReportBeforeSubmission": False,
            "reviewerNote": "先独立看正式 MP4、manifest 帧和原始证据；不要先打开 AI 影子报告。",
            "issues": [],
        }
        if not draft_mode and human_path.is_file() and not args.reset_human_review:
            existing = load_json(human_path)
            if not isinstance(existing, dict) or existing.get("manifestSha256") != manifest_sha:
                raise SystemExit(
                    f"Existing human blind review binds another manifest: {human_path}. "
                    "Archive it or rerun with --reset-human-review."
                )
        if not draft_mode:
            staged_human_path = staging / "human-blind-review.json"
            if human_path.is_file() and not args.reset_human_review:
                shutil.copy2(human_path, staged_human_path)
            else:
                staged_human_path.write_text(
                    json.dumps(human_template, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

        # Swap the complete package directory so a failure cannot leave a mix
        # of old frames and a new manifest. The old directory remains available
        # for rollback until the new package is in place.
        backup_dir = output_dir.with_name(
            f".{output_dir.name}-backup-{uuid.uuid4().hex}"
        )
        had_output = output_dir.is_dir()
        try:
            if had_output:
                output_dir.replace(backup_dir)
            staging.replace(output_dir)
        except Exception:
            if had_output and backup_dir.is_dir() and not output_dir.exists():
                backup_dir.replace(output_dir)
            raise
        else:
            if backup_dir.is_dir():
                shutil.rmtree(backup_dir)

        print(
            json.dumps(
                {
                    "status": "passed",
                    "mode": "draft-review" if draft_mode else "shadow",
                    "blocking": draft_mode,
                    "releaseGateIntegration": "final" if draft_mode else "none",
                    "manifest": relative_path(output_dir / "manifest.json", episode_dir),
                    "manifestSha256": manifest_sha,
                    "runId": run_id,
                    "humanBlindReview": None if draft_mode else relative_path(human_path, episode_dir),
                    "cueCount": len(manifest_cues),
                    "frameCount": len(whole_video_frames) + sum(len(item["frames"]) for item in manifest_cues),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        if staging and staging.is_dir():
            shutil.rmtree(staging)


if __name__ == "__main__":
    main()
