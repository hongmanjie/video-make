"""Generate source-bound previews and validate actual evidence inspection records."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

from PIL import Image
from evidence_pan import display_scale, position
from episode_paths import PROJECT_DIR, validate_date
from user_x_materials import is_user_x_evidence, validate_user_x_translation
from research_x_materials import is_research_x_evidence, validate_research_x_translation
from selected_x_materials import METHOD as SELECTED_X_METHOD, validate_translation as validate_selected_x_translation
from daily_layout import evidence_slot, phone_size, profile_name, LANDSCAPE

POLICY_START_DATE = "2026-09-06"
LAYOUT = json.loads((PROJECT_DIR / "src/visual-layout.json").read_text(encoding="utf-8"))
SLOT = (LAYOUT["evidenceContentWidth"], LAYOUT["evidenceContentHeight"])


def digest_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def presentation_digest(evidence: dict, asset: Path) -> str:
    readability = evidence.get("readability")
    readability = readability if isinstance(readability, dict) else {}
    payload = {"assetSha256": digest_file(asset), "slot": evidence_slot(evidence),
               "scroll": evidence.get("scroll"), "targetText": readability.get("targetText")}
    # A historical presentation without these fields keeps its original proof hash.
    reading = {"contentKind": evidence.get("contentKind"), "readingPolicy": readability.get("policy"),
               "readingStrategy": readability.get("readingStrategy")}
    if any(value is not None for value in reading.values()):
        payload.update(reading)
    if profile_name(evidence) == LANDSCAPE:
        payload.update(layoutProfile=LANDSCAPE, visualLayout=evidence.get("visualLayout", "split"))
    from chinese_evidence import overlay_render_payload
    overlay = overlay_render_payload(evidence)
    if overlay is not None: payload['translationOverlay'] = overlay
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def preview_slots(evidence: dict, asset: Path) -> list[Image.Image]:
    SLOT = evidence_slot(evidence)
    with Image.open(asset) as source:
        source = source.convert("RGB")
        evidence = {**evidence, "imageWidth": source.width, "imageHeight": source.height}
        scroll = None if evidence.get("contentKind") in {"chart", "table"} else evidence.get("scroll")
        scale = display_scale(evidence, *SLOT)
        width, height = round(source.width * scale), round(source.height * scale)
        scaled = source.resize((width, height), Image.Resampling.LANCZOS)
        fractions = [0] if not isinstance(scroll, dict) else [0, .5, 1]
        if isinstance(scroll, dict) and scroll.get('path'):
            fractions = sorted(set(fractions + [p['t'] for p in scroll['path']]))
        frames = []
        for fraction in fractions:
            frame = Image.new("RGB", SLOT, "#fafbfd")
            x, y = position(evidence, *SLOT, fraction)
            frame.paste(scaled, (round(x), round(y)))
            frames.append(frame)
        return frames


def validate_quality_review(evidence: dict, asset: Path, episode: Path, cue_id: str, errors: list[str]) -> None:
    review = evidence.get("qualityReview")
    if not isinstance(review, dict) or review.get("status") != "passed":
        errors.append(f"{cue_id}: inspect the original plus phone-size proof; qualityReview is not passed")
        return
    if review.get("assetSha256") != digest_file(asset) or review.get("presentationSha256") != presentation_digest(evidence, asset):
        errors.append(f"{cue_id}: qualityReview is stale after an asset, target text or presentation change")
    for field in ("sourceSharp", "sourceComplete", "phoneReadable", "identityAndContextVisible"):
        if review.get(field) is not True:
            errors.append(f"{cue_id}: qualityReview.{field} must pass actual image inspection")
    try:
        datetime.fromisoformat(str(review.get("viewedAt", "")).replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{cue_id}: qualityReview needs the actual viewedAt timestamp")
    if not str(review.get("inspectionNotes", "")).strip():
        errors.append(f"{cue_id}: record what was checked in the source and phone preview")
    try:
        expected = preview_slots(evidence, asset)
    except (ValueError, TypeError, KeyError) as error:
        errors.append(f"{cue_id}: cannot produce evidence presentation proof: {error}")
        return
    proofs = review.get("proofs", [])
    if not isinstance(proofs, list) or len(proofs) != len(expected):
        errors.append(f"{cue_id}: require the complete static or scroll start/mid/end proof set")
        return
    for index, (proof, frame) in enumerate(zip(proofs, expected)):
        try:
            path = (episode / proof["path"]).resolve()
            path.relative_to(episode.resolve())
            if proof.get("sha256") != digest_file(path):
                raise ValueError("proof hash changed")
            with Image.open(path) as image:
                if image.size != frame.size or image.convert("RGB").tobytes() != frame.tobytes():
                    raise ValueError("proof does not reproduce the actual source at the final slot size")
            phone_path = (episode / proof["phonePreview"]).resolve()
            phone_path.relative_to(episode.resolve())
            phone = frame.resize(phone_size(evidence, frame.size), Image.Resampling.LANCZOS)
            if proof.get("phoneSha256") != digest_file(phone_path):
                raise ValueError("phone preview hash changed")
            with Image.open(phone_path) as image:
                if image.size != phone.size or image.convert("RGB").tobytes() != phone.tobytes():
                    raise ValueError("phone preview does not match the final evidence scale")
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f"{cue_id}: invalid evidence proof {index}: {error}")


def validate_translation_attempts(evidence: dict, cue_id: str, errors: list[str]) -> None:
    from chinese_evidence import validate_parallel_metadata
    if validate_parallel_metadata(evidence,cue_id,errors):return
    if evidence.get('captureMethod')==SELECTED_X_METHOD:
        validate_selected_x_translation(evidence,cue_id,errors)
        return
    if is_user_x_evidence(evidence):
        validate_user_x_translation(evidence, cue_id, errors)
        return
    if is_research_x_evidence(evidence):
        validate_research_x_translation(evidence, cue_id, errors)
        return
    if evidence.get("assetKind") not in {"x-screenshot", "news-screenshot"}:
        return
    strategy = evidence.get("translationStrategy", {})
    if not isinstance(strategy, dict):
        return
    if str(strategy.get("sourceLanguage", "")).lower() in {"zh", "zh-cn", "zh-hans"}:
        return
    # An available native translation cannot be silently relabelled as unavailable.
    methods = ["x-display-translation", "browser-translation"] if evidence.get("assetKind") == "x-screenshot" else ["native-page", "browser-translation"]
    attempts = strategy.get("attempts", [])
    if not isinstance(attempts, list):
        attempts = []
    by_method = {item.get("method"): item for item in attempts if isinstance(item, dict)}
    chosen = strategy.get("method")
    for method in methods:
        attempt = by_method.get(method, {})
        if attempt.get("status") not in {"available", "unavailable"} or not attempt.get("checkedAt") or not str(attempt.get("observation", "")).strip():
            errors.append(f"{cue_id}: record actual {method} availability, checkedAt and observed UI/result")
            return
        if attempt.get("status") == "available":
            if chosen != method:
                errors.append(f"{cue_id}: use available {method} before any fallback")
            visible = str(strategy.get("visibleChineseExcerpt", ""))
            if sum("\u4e00" <= char <= "\u9fff" for char in visible) < 4:
                errors.append(f"{cue_id}: record an actually visible Chinese excerpt from the translated capture")
            return
    if chosen != "fallback-original" or not str(strategy.get("fallbackReason", "")).strip():
        errors.append(f"{cue_id}: all translation attempts failed; record the specific original-language fallback")


def validate_phone_text(evidence: dict, width: int, height: int, cue_id: str, errors: list[str]) -> None:
    SLOT = evidence_slot(evidence)
    readability = evidence.get("readability")
    readability = readability if isinstance(readability, dict) else {}
    text_required = evidence.get("assetKind") == "x-screenshot" or evidence.get("contentKind") in {"text", "chart", "table"}
    if text_required and readability.get("mode") not in {"text", "mixed"}:
        errors.append(f"{cue_id}: text/chart evidence cannot bypass text-size checks by declaring image mode")
    if readability.get("mode") not in {"text", "mixed"}:
        return
    source_height = readability.get("sourceTextHeightPx")
    if isinstance(source_height, bool) or not isinstance(source_height, (int, float)) or not math.isfinite(source_height) or source_height <= 0:
        errors.append(f"{cue_id}: measure the actual key text height in the source image")
        return
    # width/height are measured from the current source, not optional cached metadata.
    scale = display_scale({**evidence, "imageWidth": width, "imageHeight": height}, *SLOT)
    if readability.get("policy") == "content-aware-v2":
        if not str(readability.get("readingStrategy", "")).strip():
            errors.append(f"{cue_id}: describe what the viewer reads in the actual frame")
        if (evidence.get("qualityReview") or {}).get("phoneReadable") is not True:
            errors.append(f"{cue_id}: inspect final phone-size key content; pixel size is diagnostic only")
    elif source_height * scale < 36:
        errors.append(f"{cue_id}: key text is {source_height * scale:.1f}px in the video; new episodes need at least 36px and a readable phone preview")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create evidence previews for inspection; never writes a passed review.")
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode = PROJECT_DIR / validate_date(args.date)
    cues = json.loads((episode / "public/cue.json").read_text(encoding="utf-8-sig"))["cues"]
    output = episode / "qa/evidence-proofs"
    output.mkdir(parents=True, exist_ok=True)
    records, seen = [], set()
    for cue in cues:
        evidence = cue.get("evidence")
        if not isinstance(evidence, dict) or not evidence.get("asset"):
            continue
        asset = (episode / "public" / evidence["asset"]).resolve()
        asset.relative_to((episode / "public").resolve())
        presentation = presentation_digest(evidence, asset)
        if presentation in seen:
            continue
        seen.add(presentation)
        proofs = []
        for index, frame in enumerate(preview_slots(evidence, asset)):
            path = output / f"{presentation[:16]}-{index}.png"
            frame.save(path)
            phone = output / f"{presentation[:16]}-{index}-phone.png"
            frame.resize(phone_size(evidence, frame.size), Image.Resampling.LANCZOS).save(phone)
            proofs.append({"path": path.relative_to(episode).as_posix(), "sha256": digest_file(path), "phonePreview": phone.relative_to(episode).as_posix(), "phoneSha256": digest_file(phone)})
        records.append({"cueId": cue["id"], "asset": evidence["asset"], "status": "needs_review", "assetSha256": digest_file(asset),
                        "presentationSha256": presentation, "proofs": proofs,
                        "sourceSharp": None, "sourceComplete": None, "phoneReadable": None,
                        "identityAndContextVisible": None, "viewedAt": None, "inspectionNotes": None})
    report = output / "review-template.json"
    report.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
