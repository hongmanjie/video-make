from __future__ import annotations

# Keep this validator byte-identical in both video projects.  The packet reader
# accepts both projects' historical manifest field names (file/path and
# samples/frames), while binding the report to the current MP4 and source JSON.

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from episode_paths import resolve_episode_dir


REQUIRED_CUE_CHECKS = (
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
)
REQUIRED_GLOBAL_CHECKS = (
    "fullVideoWatched",
    "videoStartClean",
    "videoEndClean",
    "allCueTransitionsChecked",
    "allCueSourceAssetsCompared",
    "allIssuesRepairedOrAcceptedMinor",
)
ALLOWED_CHECK_VALUES = {"pass", "fail", "not-applicable", "uncertain"}
BLOCKING_SEVERITIES = {"critical", "major"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def entry_path(entry: dict[str, Any]) -> str:
    return str(entry.get("file") or entry.get("path") or "")


def resolve_packet_file(episode_dir: Path, manifest_path: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        resolved = candidate.resolve()
    elif value.replace("\\", "/").startswith("frames/"):
        resolved = (manifest_path.parent / candidate).resolve()
    else:
        resolved = (episode_dir / candidate).resolve()
    try:
        resolved.relative_to(episode_dir.resolve())
    except ValueError as error:
        raise ValueError(f"Review-bound file escapes the episode directory: {resolved}") from error
    return resolved


def cue_frames(cue: dict[str, Any]) -> list[dict[str, Any]]:
    values = cue.get("samples")
    if not isinstance(values, list):
        values = cue.get("frames")
    return [item for item in values or [] if isinstance(item, dict)]


def validate_review(
    episode_dir: Path,
    manifest_path: Path | None = None,
    report_path: Path | None = None,
) -> tuple[list[str], dict[str, Any]]:
    manifest_path = manifest_path or episode_dir / "qa" / "visual-draft" / "manifest.json"
    report_path = report_path or episode_dir / "data" / "visual_draft_review.json"
    errors: list[str] = []
    facts: dict[str, Any] = {"manifest": str(manifest_path), "report": str(report_path)}
    if not manifest_path.is_file():
        return [f"Missing visual draft manifest: {manifest_path}"], facts
    if not report_path.is_file():
        return [f"Missing fresh-context visual draft report: {report_path}"], facts
    try:
        manifest = read_json(manifest_path)
        report = read_json(report_path)
    except (OSError, json.JSONDecodeError) as error:
        return [f"Cannot read visual draft review data: {error}"], facts
    if not isinstance(manifest, dict) or not isinstance(report, dict):
        return ["Visual draft manifest and report must both be JSON objects."], facts
    manifest_sha = sha256(manifest_path)
    facts["manifestSha256"] = manifest_sha
    if str(manifest.get("mode", "")) != "draft-review" or manifest.get("blocking") is not True:
        errors.append("Visual draft manifest is not a blocking draft-review packet.")
    if report.get("kind") != "visual-ai-draft-review" or report.get("status") != "passed":
        errors.append("visual_draft_review.json must be a passed visual-ai-draft-review.")
    if report.get("overallVerdict") != "pass":
        errors.append("Fresh-context visual review overallVerdict must be pass.")
    if str(report.get("episodeDate", "")) != episode_dir.name:
        errors.append("Visual draft report episodeDate does not match the episode directory.")
    if str(report.get("manifestSha256", "")).upper() != manifest_sha:
        errors.append("Visual draft report is stale: manifestSha256 does not match.")
    if not str(report.get("reviewedAt", "")).strip():
        errors.append("Visual draft report reviewedAt is required.")
    iteration = report.get("repairIteration")
    if not isinstance(iteration, int) or isinstance(iteration, bool) or iteration < 1:
        errors.append("Visual draft report repairIteration must be an integer of at least 1.")
    isolation = report.get("reviewerIsolation")
    if not isinstance(isolation, dict):
        errors.append("Visual draft report must record reviewerIsolation.")
    else:
        if isolation.get("freshContext") is not True:
            errors.append("Visual draft reviewer must use a fresh context.")
        if str(isolation.get("forkTurns", "")) != "none":
            errors.append("Visual draft reviewer must be launched with fork_turns='none'.")
        if isolation.get("authoringContextRead") is not False:
            errors.append("Fresh reviewer must not read the authoring conversation/context.")
    final_video = manifest.get("finalVideo")
    if not isinstance(final_video, dict):
        errors.append("Visual draft manifest has no finalVideo binding.")
    else:
        video_value = entry_path(final_video)
        if not video_value:
            errors.append("Visual draft manifest finalVideo has no path.")
        else:
            try:
                video_path = resolve_packet_file(episode_dir, manifest_path, video_value)
                if not video_path.is_file():
                    errors.append(f"Reviewed MP4 is missing: {video_path}")
                else:
                    current_video_sha = sha256(video_path)
                    facts["videoSha256"] = current_video_sha
                    if str(final_video.get("sha256", "")).upper() != current_video_sha:
                        errors.append("Visual draft manifest is stale after the MP4 was rerendered.")
                    if str(report.get("reviewedVideoSha256", "")).upper() != current_video_sha:
                        errors.append("Visual draft report does not bind the current rendered MP4.")
            except ValueError as error:
                errors.append(str(error))
    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict):
        errors.append("Visual draft manifest inputs are missing.")
    else:
        for name in ("cue", "captions", "sources"):
            entry = inputs.get(name)
            if not isinstance(entry, dict):
                errors.append(f"Visual draft manifest input {name} is missing.")
                continue
            value = entry_path(entry)
            try:
                path = resolve_packet_file(episode_dir, manifest_path, value)
            except ValueError as error:
                errors.append(str(error))
                continue
            if not path.is_file():
                errors.append(f"Visual draft input {name} is missing: {path}")
            elif str(entry.get("sha256", "")).upper() != sha256(path):
                errors.append(f"Visual draft packet is stale: {name} changed after preparation.")
    manifest_cues = [item for item in manifest.get("cues", []) if isinstance(item, dict)]
    report_items = [item for item in report.get("items", []) if isinstance(item, dict)]
    manifest_ids = [str(item.get("cueId", "")) for item in manifest_cues]
    report_by_id = {str(item.get("cueId", "")): item for item in report_items}
    if not manifest_ids or any(not value for value in manifest_ids):
        errors.append("Visual draft manifest contains no complete cue list.")
    if len(report_by_id) != len(report_items):
        errors.append("Visual draft report contains a blank or duplicate cueId.")
    if set(report_by_id) != set(manifest_ids):
        errors.append("Visual draft report must review every manifest cue exactly once.")
    frame_count = 0
    for cue in manifest_cues:
        cue_id = str(cue.get("cueId", ""))
        frames = cue_frames(cue)
        expected_frame_ids = {str(frame.get("frameId", "")) for frame in frames}
        frame_count += len(frames)
        for frame in frames:
            frame_value = entry_path(frame)
            try:
                frame_path = resolve_packet_file(episode_dir, manifest_path, frame_value)
            except ValueError as error:
                errors.append(str(error))
                continue
            if not frame_path.is_file():
                errors.append(f"Review frame is missing for {cue_id}: {frame_path}")
            elif str(frame.get("sha256", "")).upper() != sha256(frame_path):
                errors.append(f"Review frame hash mismatch for {cue_id}: {frame_path.name}")
        item = report_by_id.get(cue_id)
        if not isinstance(item, dict):
            continue
        reviewed_ids = item.get("reviewedFrameIds")
        if not isinstance(reviewed_ids, list) or set(map(str, reviewed_ids)) != expected_frame_ids:
            errors.append(f"{cue_id}: reviewedFrameIds must cover every prepared frame exactly.")
        checks = item.get("checks")
        if not isinstance(checks, dict):
            errors.append(f"{cue_id}: checks must be an object.")
        else:
            missing = [name for name in REQUIRED_CUE_CHECKS if name not in checks]
            if missing:
                errors.append(f"{cue_id}: missing cold-review checks: {', '.join(missing)}")
            for name in REQUIRED_CUE_CHECKS:
                value = checks.get(name)
                if value not in ALLOWED_CHECK_VALUES:
                    errors.append(f"{cue_id}.{name} has invalid value {value!r}.")
                elif value in {"fail", "uncertain"}:
                    errors.append(f"{cue_id}.{name} is {value}; repair and rerun the fresh review.")
        issues = item.get("issues")
        if not isinstance(issues, list):
            errors.append(f"{cue_id}: issues must be an array.")
        else:
            for issue_index, issue in enumerate(issues):
                if not isinstance(issue, dict):
                    errors.append(f"{cue_id}: issue {issue_index} must be an object.")
                    continue
                severity = str(issue.get("severity", ""))
                if severity not in {"critical", "major", "minor"}:
                    errors.append(f"{cue_id}: issue {issue_index} has invalid severity.")
                if severity in BLOCKING_SEVERITIES and issue.get("resolved") is not True:
                    errors.append(f"{cue_id}: unresolved {severity} visual issue remains.")
    global_checks = report.get("globalChecks")
    if not isinstance(global_checks, dict):
        errors.append("Visual draft report globalChecks are missing.")
    else:
        for name in REQUIRED_GLOBAL_CHECKS:
            if global_checks.get(name) is not True:
                errors.append(f"Visual draft global check must be true: {name}")
    facts.update({"cueCount": len(manifest_cues), "frameCount": frame_count})
    return errors, facts


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the blocking fresh-context visual draft review.")
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--manifest")
    parser.add_argument("--report")
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date).resolve()
    manifest_path = Path(args.manifest).resolve() if args.manifest else None
    report_path = Path(args.report).resolve() if args.report else None
    errors, facts = validate_review(episode_dir, manifest_path, report_path)
    payload = {"status": "failed" if errors else "passed", "errors": errors, "facts": facts}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
