from __future__ import annotations

import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
from typing import Any

from episode_paths import resolve_episode_dir


CATEGORIES = {
    "evidence-match",
    "source-choice",
    "source-identity",
    "text-readability",
    "translation",
    "crop-context",
    "single-focus",
    "scroll-target",
    "annotation-completeness",
    "annotation-target",
    "transition-overlap",
    "other",
}
SEVERITIES = {"critical", "major", "minor"}
CHECKS = {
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
}
CHECK_RESULTS = {"pass", "fail", "not-applicable", "uncertain"}
CATEGORY_TO_CHECK = {
    "evidence-match": "evidenceMatchesNarration",
    "source-choice": "preferredSourceAppropriate",
    "source-identity": "sourceIdentityVisible",
    "text-readability": "keyContentReadable",
    "translation": "translationAppropriate",
    "crop-context": "cropContextSufficient",
    "single-focus": "singleVisualFocus",
    "scroll-target": "motionEndsAtFact",
    "annotation-completeness": "annotationComplete",
    "annotation-target": "annotationTargetsFact",
    "transition-overlap": "transitionOverlap",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_object(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"Missing {label}: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} must be a JSON object: {path}")
    return payload


def resolve_path(value: str | None, episode_dir: Path, default: Path) -> Path:
    if not value:
        return default.resolve()
    path = Path(value)
    return (path if path.is_absolute() else episode_dir / path).resolve()


def validate_sha(value: Any, label: str, errors: list[str]) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(character not in "0123456789abcdef" for character in value):
        errors.append(f"{label} must be a lowercase SHA-256")


def validate_manifest(episode_dir: Path, manifest_path: Path) -> tuple[dict[str, Any], str, list[str]]:
    errors: list[str] = []
    manifest = load_object(manifest_path, "visual shadow manifest")
    manifest_sha = sha256_file(manifest_path)
    sha_sidecar = manifest_path.with_name("manifest.sha256")
    if not sha_sidecar.is_file():
        errors.append(f"missing manifest SHA sidecar: {sha_sidecar}")
    else:
        expected = sha_sidecar.read_text(encoding="utf-8").strip().split()[0].lower()
        if expected != manifest_sha:
            errors.append("manifest.sha256 does not match manifest.json")
    if manifest.get("schemaVersion") != 1:
        errors.append("manifest.schemaVersion must be 1")
    if manifest.get("episodeDate") != episode_dir.name:
        errors.append("manifest.episodeDate must match the episode directory")
    if manifest.get("mode") != "shadow" or manifest.get("blocking") is not False:
        errors.append("manifest must use mode=shadow and blocking=false")
    if manifest.get("kind") != "visual-shadow-review-package":
        errors.append("manifest.kind must be visual-shadow-review-package")
    if manifest.get("releaseGateIntegration") != "none":
        errors.append("manifest.releaseGateIntegration must be none")

    final_video = manifest.get("finalVideo")
    if not isinstance(final_video, dict):
        errors.append("manifest.finalVideo must be an object")
    else:
        if final_video.get("fps") != 30:
            errors.append("manifest.finalVideo.fps must be 30")
        if final_video.get("frameRateMode") != "cfr":
            errors.append("manifest.finalVideo.frameRateMode must be cfr")
        for key in ("avgFrameRate", "realFrameRate"):
            try:
                if abs(float(Fraction(str(final_video.get(key)))) - 30.0) > 0.001:
                    errors.append(f"manifest.finalVideo.{key} must equal 30fps")
            except (ValueError, ZeroDivisionError):
                errors.append(f"manifest.finalVideo.{key} is invalid")
        validate_sha(final_video.get("sha256"), "manifest.finalVideo.sha256", errors)
        video_path = resolve_path(str(final_video.get("path") or ""), episode_dir, episode_dir / "missing.mp4")
        try:
            video_path.relative_to((episode_dir / "output").resolve())
        except ValueError:
            errors.append("manifest.finalVideo.path must stay inside the episode output directory")
        if not video_path.is_file():
            errors.append(f"formal MP4 is missing: {video_path}")
        elif final_video.get("sha256") != sha256_file(video_path):
            errors.append("formal MP4 SHA no longer matches manifest")
        for key in ("durationMs", "width", "height", "frameCount"):
            if not isinstance(final_video.get(key), int) or final_video[key] <= 0:
                errors.append(f"manifest.finalVideo.{key} must be a positive integer")
        if (final_video.get("width"), final_video.get("height")) != (1080, 1920):
            errors.append("manifest final video must be 1080x1920")
        if isinstance(final_video.get("frameCount"), int) and isinstance(final_video.get("durationMs"), int):
            expected_frames = final_video["durationMs"] * 30 / 1000
            if abs(final_video["frameCount"] - expected_frames) > 1.0:
                errors.append("manifest frameCount/durationMs is inconsistent with CFR30")

    inputs = manifest.get("inputs")
    if not isinstance(inputs, dict) or set(inputs) != {"cue", "captions", "sources"}:
        errors.append("manifest.inputs must lock cue, captions and sources")
    else:
        for name in ("cue", "captions", "sources"):
            item = inputs.get(name)
            prefix = f"manifest.inputs.{name}"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be an object")
                continue
            validate_sha(item.get("sha256"), f"{prefix}.sha256", errors)
            input_path = resolve_path(str(item.get("path") or ""), episode_dir, episode_dir / f"missing-{name}.json")
            if not input_path.is_file():
                errors.append(f"missing locked {name} input: {input_path}")
            elif item.get("sha256") != sha256_file(input_path):
                errors.append(f"locked {name} input SHA mismatch: {input_path}")

    if isinstance(final_video, dict) and isinstance(inputs, dict):
        locked = [inputs.get(name) for name in ("cue", "captions", "sources")]
        if all(isinstance(item, dict) for item in locked):
            material = {
                "episodeDate": str(manifest.get("episodeDate") or ""),
                "finalVideoSha256": final_video.get("sha256"),
                "inputs": {
                    "captions": inputs["captions"].get("sha256"),
                    "cue": inputs["cue"].get("sha256"),
                    "sources": inputs["sources"].get("sha256"),
                },
            }
            digest = hashlib.sha256(
                json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            expected_run_id = f"{material['episodeDate']}-{digest[:16]}"
            if manifest.get("runId") != expected_run_id:
                errors.append("manifest.runId does not deterministically match its locked inputs")

    cues = manifest.get("cues")
    if not isinstance(cues, list) or not cues:
        errors.append("manifest.cues must be a non-empty array")
        cues = []
    cue_ids: set[str] = set()
    frame_ids: set[str] = set()

    def validate_frame(frame: Any, prefix: str) -> None:
        if not isinstance(frame, dict):
            errors.append(f"{prefix} must be an object")
            return
        frame_id = frame.get("frameId")
        if not isinstance(frame_id, str) or not frame_id:
            errors.append(f"{prefix}.frameId is required")
        elif frame_id in frame_ids:
            errors.append(f"duplicate frameId: {frame_id}")
        else:
            frame_ids.add(frame_id)
        if not isinstance(frame.get("absoluteFrame"), int) or frame["absoluteFrame"] < 0:
            errors.append(f"{prefix}.absoluteFrame must be a non-negative integer")
        validate_sha(frame.get("sha256"), f"{prefix}.sha256", errors)
        frame_path = (manifest_path.parent / str(frame.get("path") or "")).resolve()
        try:
            frame_path.relative_to(manifest_path.parent.resolve())
        except ValueError:
            errors.append(f"{prefix}.path escapes the shadow package")
            return
        if not frame_path.is_file():
            errors.append(f"missing extracted frame: {frame_path}")
        elif frame.get("sha256") != sha256_file(frame_path):
            errors.append(f"frame SHA mismatch: {frame_path}")

    whole_frames = manifest.get("wholeVideoFrames")
    if not isinstance(whole_frames, list) or {item.get("role") for item in whole_frames if isinstance(item, dict)} != {"frame0", "last"}:
        errors.append("manifest.wholeVideoFrames must contain frame0 and last")
    else:
        for index, frame in enumerate(whole_frames):
            validate_frame(frame, f"wholeVideoFrames[{index}]")

    for cue_index, cue in enumerate(cues):
        prefix = f"cues[{cue_index}]"
        if not isinstance(cue, dict):
            errors.append(f"{prefix} must be an object")
            continue
        cue_id = cue.get("cueId")
        if not isinstance(cue_id, str) or not cue_id:
            errors.append(f"{prefix}.cueId is required")
            continue
        if cue_id in cue_ids:
            errors.append(f"duplicate cueId: {cue_id}")
        cue_ids.add(cue_id)
        if not isinstance(cue.get("spokenText"), str):
            errors.append(f"{prefix}.spokenText must be a string")
        for forbidden_field in ("fact", "factDetails", "points"):
            if forbidden_field in cue:
                errors.append(f"{prefix}.{forbidden_field} must not expose the author's expected conclusion")
        if not isinstance(cue.get("sourceUrls"), list):
            errors.append(f"{prefix}.sourceUrls must be an array")
        if not isinstance(cue.get("motionReasons"), list):
            errors.append(f"{prefix}.motionReasons must be an array")
        frame_sampling = cue.get("frameSampling")
        if (
            not isinstance(frame_sampling, dict)
            or frame_sampling.get("basis")
            not in {"authored-animation-timing", "representative-settled-sampling", "static-midpoint-sampling"}
            or not isinstance(frame_sampling.get("exactAnimationLandmark"), bool)
        ):
            errors.append(f"{prefix}.frameSampling is invalid")
        continuity = cue.get("evidenceContinuity")
        if not isinstance(continuity, dict) or not all(isinstance(continuity.get(key), bool) for key in ("sameAssetFromPreviousCue", "sameAssetToNextCue", "reviewAsNewEntry")):
            errors.append(f"{prefix}.evidenceContinuity is incomplete")
        metadata = cue.get("evidenceMetadata")
        if metadata is not None:
            if not isinstance(metadata, dict):
                errors.append(f"{prefix}.evidenceMetadata must be an object or null")
            else:
                allowed_metadata = {
                    "sourceId",
                    "assetKind",
                    "assetRole",
                    "captureMethod",
                    "translationMode",
                    "translationStrategy",
                    "imageWidth",
                    "imageHeight",
                }
                if set(metadata) - allowed_metadata:
                    errors.append(f"{prefix}.evidenceMetadata contains fields outside the minimal allowlist")
                for key in ("captureMethod", "translationMode"):
                    if not isinstance(metadata.get(key), str) or not metadata[key].strip():
                        errors.append(f"{prefix}.evidenceMetadata.{key} must be a non-empty string")
                for key in ("imageWidth", "imageHeight"):
                    if not isinstance(metadata.get(key), int) or isinstance(metadata.get(key), bool) or metadata[key] <= 0:
                        errors.append(f"{prefix}.evidenceMetadata.{key} must be a positive integer")
                strategy = metadata.get("translationStrategy")
                if not isinstance(strategy, dict):
                    errors.append(f"{prefix}.evidenceMetadata.translationStrategy must be an object")
                else:
                    allowed_strategy = {
                        "mode",
                        "attempted",
                        "targetLanguage",
                        "method",
                        "visibleChinese",
                        "fallbackUsed",
                    }
                    if set(strategy) - allowed_strategy:
                        errors.append(
                            f"{prefix}.evidenceMetadata.translationStrategy contains non-allowlisted fields"
                        )
                    if not isinstance(strategy.get("fallbackUsed"), bool):
                        errors.append(
                            f"{prefix}.evidenceMetadata.translationStrategy.fallbackUsed must be boolean"
                        )

                def reject_rationale_fields(value: Any, field_prefix: str) -> None:
                    if isinstance(value, dict):
                        for key, nested in value.items():
                            if key in {"whyThisFrame", "reason", "note", "selectionReason", "fallbackReason"}:
                                errors.append(f"{field_prefix} contains forbidden rationale field {key}")
                            reject_rationale_fields(nested, f"{field_prefix}.{key}")
                    elif isinstance(value, list):
                        for index, nested in enumerate(value):
                            reject_rationale_fields(nested, f"{field_prefix}[{index}]")

                reject_rationale_fields(metadata, f"{prefix}.evidenceMetadata")
        frames = cue.get("frames")
        if not isinstance(frames, list) or not frames:
            errors.append(f"{prefix}.frames must be non-empty")
        else:
            frames_by_role: dict[str, dict[str, Any]] = {}
            for frame_index, frame in enumerate(frames):
                validate_frame(frame, f"{prefix}.frames[{frame_index}]")
                if not isinstance(frame, dict):
                    continue
                role = frame.get("role")
                if not isinstance(role, str) or not role:
                    errors.append(f"{prefix}.frames[{frame_index}].role is required")
                    continue
                if role in frames_by_role:
                    errors.append(f"{prefix}.frames has duplicate role {role}")
                else:
                    frames_by_role[role] = frame
                if frame.get("frameId") != f"{cue_id}:{role}":
                    errors.append(
                        f"{prefix}.frames[{frame_index}].frameId must belong to cue {cue_id} and role {role}"
                    )
                if (
                    isinstance(final_video, dict)
                    and isinstance(final_video.get("frameCount"), int)
                    and isinstance(frame.get("absoluteFrame"), int)
                    and frame["absoluteFrame"] >= final_video["frameCount"]
                ):
                    errors.append(f"{prefix}.frames[{frame_index}].absoluteFrame exceeds the formal video")

            start_ms = cue.get("startMs")
            end_ms = cue.get("endMs")
            if not isinstance(start_ms, int) or isinstance(start_ms, bool) or start_ms < 0:
                errors.append(f"{prefix}.startMs must be a non-negative integer")
            if not isinstance(end_ms, int) or isinstance(end_ms, bool) or end_ms <= 0:
                errors.append(f"{prefix}.endMs must be a positive integer")
            elif isinstance(start_ms, int) and not isinstance(start_ms, bool) and end_ms <= start_ms:
                errors.append(f"{prefix}.endMs must be greater than startMs")

            def validate_transition(role: str, required: bool, expected_frame: int | None) -> None:
                transition = frames_by_role.get(role)
                if not required:
                    if transition is not None:
                        errors.append(f"{prefix}.frames must not contain {role} at an outer video edge")
                    return
                if transition is None:
                    errors.append(f"{prefix}.frames must contain {role} for every internal cue boundary")
                    return
                if expected_frame is not None and transition.get("absoluteFrame") != expected_frame:
                    errors.append(
                        f"{prefix}.{role} must use exact absolute frame {expected_frame}, "
                        f"got {transition.get('absoluteFrame')}"
                    )

            expected_in = (
                int(math.ceil(start_ms * 30 / 1000))
                if isinstance(start_ms, int) and not isinstance(start_ms, bool)
                else None
            )
            expected_out = (
                int(math.ceil(end_ms * 30 / 1000)) - 1
                if isinstance(end_ms, int) and not isinstance(end_ms, bool)
                else None
            )
            validate_transition("transition-in", cue_index > 0, expected_in)
            validate_transition("transition-out", cue_index + 1 < len(cues), expected_out)
        evidence_files = cue.get("evidenceFiles")
        if not isinstance(evidence_files, list):
            errors.append(f"{prefix}.evidenceFiles must be an array")
        else:
            if metadata is not None and not evidence_files:
                errors.append(f"{prefix}.evidenceFiles must include the rendered evidence asset")
            for evidence_index, evidence_file in enumerate(evidence_files):
                evidence_prefix = f"{prefix}.evidenceFiles[{evidence_index}]"
                if not isinstance(evidence_file, dict):
                    errors.append(f"{evidence_prefix} must be an object")
                    continue
                validate_sha(evidence_file.get("sha256"), f"{evidence_prefix}.sha256", errors)
                evidence_path = resolve_path(str(evidence_file.get("path") or ""), episode_dir, episode_dir / "missing-evidence")
                try:
                    evidence_path.relative_to(episode_dir.resolve())
                except ValueError:
                    errors.append(f"raw evidence escapes the episode directory: {evidence_path}")
                    continue
                if not evidence_path.is_file():
                    errors.append(f"missing raw evidence: {evidence_path}")
                elif evidence_file.get("sha256") != sha256_file(evidence_path):
                    errors.append(f"raw evidence SHA mismatch: {evidence_path}")
    return manifest, manifest_sha, errors


def validate_issue(issue: Any, prefix: str, cue_ids: set[str], frame_ids: set[str], errors: list[str], *, ai: bool) -> None:
    if not isinstance(issue, dict):
        errors.append(f"{prefix} must be an object")
        return
    if issue.get("category") not in CATEGORIES:
        errors.append(f"{prefix}.category is invalid")
    if issue.get("severity") not in SEVERITIES:
        errors.append(f"{prefix}.severity is invalid")
    if not isinstance(issue.get("description"), str) or not issue["description"].strip():
        errors.append(f"{prefix}.description is required")
    frames = issue.get("frameIds")
    if not isinstance(frames, list) or any(frame not in frame_ids for frame in frames):
        errors.append(f"{prefix}.frameIds must reference manifest frames")
    if ai and not isinstance(issue.get("recommendedAction"), str):
        errors.append(f"{prefix}.recommendedAction must be a string")


def validate_ai_report(
    report: dict[str, Any],
    manifest_sha: str,
    cue_ids: set[str],
    frame_ids: set[str],
    cue_frame_ids: dict[str, set[str]],
) -> list[str]:
    errors: list[str] = []
    if report.get("schemaVersion") != 1:
        errors.append("report.schemaVersion must be 1")
    if report.get("mode") != "shadow" or report.get("blocking") is not False:
        errors.append("report must use mode=shadow and blocking=false")
    if report.get("visibility") != "sealed-until-human-review":
        errors.append("report.visibility must be sealed-until-human-review")
    validate_sha(report.get("manifestSha256"), "report.manifestSha256", errors)
    if report.get("manifestSha256") != manifest_sha:
        errors.append("report binds a different manifest SHA")
    status = report.get("status")
    if status not in {"completed", "skipped", "blocked"}:
        errors.append("report.status is invalid")
    automation = report.get("automation")
    if not isinstance(automation, dict) or any(automation.get(key) is not False for key in ("mayModifyAssets", "mayBlockRelease", "mayTriggerRerender")):
        errors.append("report automation permissions must all be false")
    reviewer = report.get("reviewer")
    items = report.get("items")
    if not isinstance(reviewer, dict):
        errors.append("report.reviewer must be an object")
        reviewer = {}
    if not isinstance(items, list):
        errors.append("report.items must be an array")
        items = []
    if status == "completed":
        if (
            reviewer.get("type") != "subagent"
            or reviewer.get("freshContext") is not True
            or reviewer.get("forkTurns") != "none"
            or reviewer.get("authorContextReceived") is not False
        ):
            errors.append("completed report requires a fresh-context subagent, forkTurns=none and authorContextReceived=false")
        item_cues: set[str] = set()
        for item_index, item in enumerate(items):
            prefix = f"items[{item_index}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be an object")
                continue
            cue_id = item.get("cueId")
            if cue_id not in cue_ids:
                errors.append(f"{prefix}.cueId is not in the manifest")
            elif cue_id in item_cues:
                errors.append(f"duplicate report cueId: {cue_id}")
            else:
                item_cues.add(cue_id)
            if item.get("verdict") not in {"pass", "revise", "replace", "uncertain"}:
                errors.append(f"{prefix}.verdict is invalid")
            reviewed_frame_ids = item.get("reviewedFrameIds")
            if not isinstance(reviewed_frame_ids, list) or any(not isinstance(value, str) for value in reviewed_frame_ids):
                errors.append(f"{prefix}.reviewedFrameIds must be a string array")
            elif set(reviewed_frame_ids) != cue_frame_ids.get(str(cue_id), set()) or len(reviewed_frame_ids) != len(set(reviewed_frame_ids)):
                errors.append(f"{prefix}.reviewedFrameIds must cover exactly this cue's extracted frames")
            checks = item.get("checks")
            if not isinstance(checks, dict) or set(checks) != CHECKS or any(value not in CHECK_RESULTS for value in checks.values()):
                errors.append(f"{prefix}.checks must contain the complete diagnostic checklist")
            issues = item.get("issues")
            if not isinstance(issues, list):
                errors.append(f"{prefix}.issues must be an array")
            else:
                for issue_index, issue in enumerate(issues):
                    validate_issue(issue, f"{prefix}.issues[{issue_index}]", cue_ids, frame_ids, errors, ai=True)
                    if isinstance(issue, dict):
                        issue_frames = issue.get("frameIds")
                        if isinstance(issue_frames, list) and any(
                            frame_id not in cue_frame_ids.get(str(cue_id), set()) for frame_id in issue_frames
                        ):
                            errors.append(f"{prefix}.issues[{issue_index}].frameIds must stay within this cue")
            has_fail = isinstance(checks, dict) and any(value == "fail" for value in checks.values())
            has_issues = isinstance(issues, list) and bool(issues)
            if item.get("verdict") == "pass" and (has_fail or has_issues):
                errors.append(f"{prefix}: verdict=pass requires no failed checks and no issues")
            if (item.get("verdict") != "pass" or has_fail) and not has_issues:
                errors.append(f"{prefix}: non-pass verdict or failed check requires at least one issue")
            if isinstance(checks, dict) and isinstance(issues, list):
                mapped_issue_checks = {
                    CATEGORY_TO_CHECK[issue["category"]]
                    for issue in issues
                    if isinstance(issue, dict) and issue.get("category") in CATEGORY_TO_CHECK
                }
                for issue_index, issue in enumerate(issues):
                    if not isinstance(issue, dict):
                        continue
                    mapped_check = CATEGORY_TO_CHECK.get(str(issue.get("category")))
                    if mapped_check and checks.get(mapped_check) not in {"fail", "uncertain"}:
                        errors.append(
                            f"{prefix}.issues[{issue_index}].category contradicts passing/not-applicable check {mapped_check}"
                        )
                for check_name, result in checks.items():
                    if result == "fail" and check_name not in mapped_issue_checks:
                        errors.append(f"{prefix}.checks.{check_name}=fail requires a matching issue category")
        if item_cues != cue_ids:
            errors.append("completed report must review every manifest cue exactly once")
    else:
        if (
            reviewer.get("type") != "unavailable"
            or reviewer.get("freshContext") is not False
            or reviewer.get("forkTurns") != "not-applicable"
            or reviewer.get("authorContextReceived") is not False
        ):
            errors.append("skipped/blocked report must identify the reviewer as unavailable")
        if items:
            errors.append("skipped/blocked report must not fabricate review items")
        if not isinstance(report.get("reason"), str) or not report["reason"].strip():
            errors.append("skipped/blocked report requires a reason")
    return errors


def validate_human_review(human: dict[str, Any], manifest_sha: str, cue_ids: set[str], frame_ids: set[str]) -> list[str]:
    errors: list[str] = []
    if human.get("schemaVersion") != 1 or human.get("mode") != "human-blind":
        errors.append("human review schemaVersion/mode is invalid")
    if human.get("manifestSha256") != manifest_sha:
        errors.append("human review binds a different manifest SHA")
    status = human.get("status")
    if status not in {"pending", "completed"}:
        errors.append("human review status is invalid")
    if status == "completed" and (not isinstance(human.get("submittedAt"), str) or not human["submittedAt"].strip()):
        errors.append("completed human review requires submittedAt")
    if status == "completed" and human.get("sawAiReportBeforeSubmission") is not False:
        errors.append("completed human review requires sawAiReportBeforeSubmission=false")
    issues = human.get("issues")
    if not isinstance(issues, list):
        errors.append("human review issues must be an array")
    else:
        for index, issue in enumerate(issues):
            if isinstance(issue, dict) and issue.get("cueId") not in cue_ids:
                errors.append(f"human issues[{index}].cueId is not in the manifest")
            validate_issue(issue, f"human issues[{index}]", cue_ids, frame_ids, errors, ai=False)
    return errors


def collect_ids(manifest: dict[str, Any]) -> tuple[set[str], set[str], dict[str, set[str]]]:
    cue_ids = {str(cue.get("cueId")) for cue in manifest.get("cues", []) if isinstance(cue, dict)}
    frame_ids = {
        str(frame.get("frameId"))
        for cue in manifest.get("cues", [])
        if isinstance(cue, dict)
        for frame in cue.get("frames", [])
        if isinstance(frame, dict)
    }
    frame_ids.update(
        str(frame.get("frameId"))
        for frame in manifest.get("wholeVideoFrames", [])
        if isinstance(frame, dict)
    )
    cue_frame_ids = {
        str(cue.get("cueId")): {
            str(frame.get("frameId"))
            for frame in cue.get("frames", [])
            if isinstance(frame, dict)
        }
        for cue in manifest.get("cues", [])
        if isinstance(cue, dict)
    }
    return cue_ids, frame_ids, cue_frame_ids


def unavailable_report(status: str, reason: str, manifest_sha: str) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "mode": "shadow",
        "blocking": False,
        "visibility": "sealed-until-human-review",
        "manifestSha256": manifest_sha,
        "status": status,
        "reason": reason,
        "reviewer": {
            "type": "unavailable",
            "model": "",
            "freshContext": False,
            "forkTurns": "not-applicable",
            "authorContextReceived": False,
        },
        "automation": {"mayModifyAssets": False, "mayBlockRelease": False, "mayTriggerRerender": False},
        "items": [],
    }


def issue_map(issues: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for issue in issues:
        result.setdefault((str(issue.get("cueId")), str(issue.get("category"))), issue)
    return result


def compare_reviews(report: dict[str, Any], human: dict[str, Any], manifest_sha: str) -> dict[str, Any]:
    ai_issues = [issue | {"cueId": item["cueId"]} for item in report["items"] for issue in item["issues"]]
    human_issues = human["issues"]
    ai_map = issue_map(ai_issues)
    human_map = issue_map(human_issues)
    shared = sorted(set(ai_map) & set(human_map))
    ai_only = sorted(set(ai_map) - set(human_map))
    human_only = sorted(set(human_map) - set(ai_map))

    def entries(keys: list[tuple[str, str]], mapping: dict[tuple[str, str], dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "cueId": key[0],
                "category": key[1],
                "severity": mapping[key].get("severity"),
                "description": mapping[key].get("description"),
            }
            for key in keys
        ]

    true_positives = len(shared)
    false_positives = len(ai_only)
    false_negatives = len(human_only)
    precision_denominator = true_positives + false_positives
    recall_denominator = true_positives + false_negatives
    critical_human = {key for key, issue in human_map.items() if issue.get("severity") == "critical"}
    critical_shared = critical_human & set(ai_map)
    critical_false_negative_keys = sorted(critical_human - set(ai_map))

    by_category: dict[str, Any] = {}
    for category in sorted(CATEGORIES):
        category_shared = [key for key in shared if key[1] == category]
        category_ai_only = [key for key in ai_only if key[1] == category]
        category_human_only = [key for key in human_only if key[1] == category]
        tp = len(category_shared)
        fp = len(category_ai_only)
        fn = len(category_human_only)
        by_category[category] = {
            "truePositives": tp,
            "falsePositives": fp,
            "falseNegatives": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        }
    return {
        "schemaVersion": 1,
        "mode": "visual-shadow-comparison",
        "blocking": False,
        "releaseGateIntegration": "none",
        "manifestSha256": manifest_sha,
        "humanDeclaredBlind": human.get("sawAiReportBeforeSubmission") is False,
        "matchingMethod": "coarse-cue-category",
        "aiStatus": report["status"],
        "humanStatus": human["status"],
        "summary": {
            "truePositives": true_positives,
            "falsePositives": false_positives,
            "falseNegatives": false_negatives,
            "precision": round(true_positives / precision_denominator, 4) if precision_denominator else None,
            "recall": round(true_positives / recall_denominator, 4) if recall_denominator else None,
            "criticalHumanIssues": len(critical_human),
            "criticalTruePositives": len(critical_shared),
            "criticalFalseNegatives": len(critical_false_negative_keys),
            "criticalRecall": round(len(critical_shared) / len(critical_human), 4) if critical_human else None,
        },
        "byCategory": by_category,
        "criticalFalseNegativeIssues": entries(critical_false_negative_keys, human_map),
        "matchedIssues": entries(shared, human_map),
        "aiOnlyIssues": entries(ai_only, ai_map),
        "humanOnlyIssues": entries(human_only, human_map),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate sealed visual shadow review records without joining release gates.")
    parser.add_argument("--date")
    parser.add_argument("--episode-dir")
    parser.add_argument("--manifest")
    parser.add_argument("--report")
    parser.add_argument("--human-review")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--record-status", choices=("skipped", "blocked"))
    parser.add_argument("--reason")
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date).resolve()
    manifest_path = resolve_path(args.manifest, episode_dir, episode_dir / "qa" / "visual-shadow" / "manifest.json")
    report_path = resolve_path(args.report, episode_dir, episode_dir / "data" / "visual_ai_shadow_review.json")
    human_path = resolve_path(args.human_review, episode_dir, episode_dir / "qa" / "visual-shadow" / "human-blind-review.json")
    manifest, manifest_sha, manifest_errors = validate_manifest(episode_dir, manifest_path)
    errors = list(manifest_errors)
    cue_ids, frame_ids, cue_frame_ids = collect_ids(manifest)

    if args.record_status:
        if not args.reason or not args.reason.strip():
            errors.append("--record-status requires a concrete --reason")
        if report_path.is_file():
            errors.append(f"refusing to overwrite existing shadow report: {report_path}")
        if not errors:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                json.dumps(unavailable_report(args.record_status, args.reason.strip(), manifest_sha), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    report: dict[str, Any] | None = None
    report_errors: list[str] = []
    if report_path.is_file():
        report = load_object(report_path, "visual AI shadow report")
        report_errors.extend(validate_ai_report(report, manifest_sha, cue_ids, frame_ids, cue_frame_ids))
    else:
        report_errors.append(f"missing visual AI shadow report: {report_path}")
    errors.extend(report_errors)

    human: dict[str, Any] | None = None
    if human_path.is_file():
        human = load_object(human_path, "human blind review")
        errors.extend(validate_human_review(human, manifest_sha, cue_ids, frame_ids))
    elif args.compare:
        errors.append(f"missing human blind review: {human_path}")

    comparison_path = episode_dir / "data" / "visual_ai_shadow_comparison.json"
    if args.compare and not errors:
        if not human or human.get("status") != "completed":
            errors.append("--compare requires a completed human blind review")
        elif not report or report.get("status") != "completed":
            errors.append("--compare requires a completed fresh-context AI report")
        else:
            comparison = compare_reviews(report, human, manifest_sha)
            comparison_path.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    details_withheld = not human or human.get("status") != "completed"
    visible_errors = errors
    if details_withheld and report_errors:
        visible_errors = [error for error in errors if error not in report_errors]
        visible_errors.append("sealed AI report failed validation; diagnostic details are withheld until human review")
    result = {
        "status": "failed" if errors else "passed",
        "mode": "shadow",
        "blocking": False,
        "releaseGateIntegration": "none",
        "sealed": details_withheld,
        "detailsWithheldUntilHumanReview": details_withheld,
        "manifestSha256": manifest_sha,
        "reportStatus": report.get("status") if report else "missing",
        "comparison": str(comparison_path) if args.compare and not errors else None,
        "errors": visible_errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
