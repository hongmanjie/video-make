"""Receipt and provenance checks for the user-supplied X workflow."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

POLICY_START_DATE = "2026-09-09"
POLICY = "user-supplied-only"
BASIS = "user-supplied-screenshot"


def is_user_x_source(source: dict) -> bool:
    return source.get("verificationBasis") == BASIS and source.get("sourceOrigin") == "user-x-screenshot"


def is_user_x_evidence(evidence: dict) -> bool:
    return (evidence.get("assetKind") == "x-screenshot"
            and evidence.get("captureMethod") == "user-provided-reference"
            and evidence.get("verificationBasis") == BASIS)


def attachment_url_matches(url: object, record: dict) -> bool:
    sid = record.get("screenshotId")
    return (isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9_-]+", sid) is not None
            and url == f"user-attachment://{sid}")


def validate_user_x_translation(evidence: dict, cue_id: str, errors: list[str]) -> None:
    strategy = evidence.get("translationStrategy")
    if not isinstance(strategy, dict):
        errors.append(f"{cue_id}: user screenshot needs an observed translationStrategy")
        return
    if evidence.get("translationMode") != "original" or strategy.get("mode") != "original":
        errors.append(f"{cue_id}: preserve the supplied screenshot state with translationMode=original")
    if strategy.get("method") != BASIS or strategy.get("uiCheckStatus") != "not-checked-by-user-policy":
        errors.append(f"{cue_id}: record screenshot inspection, not a live translation UI check")
    if strategy.get("attempted") is not False or strategy.get("attempts") != []:
        errors.append(f"{cue_id}: do not fabricate translation attempts for user-supplied X images")
    for field in ("xNativeTranslationChecked", "browserTranslationChecked", "nativeChinesePageChecked"):
        if strategy.get(field) is not False:
            errors.append(f"{cue_id}: {field} must be false for the supplied-image route")
    if not strategy.get("sourceLanguage") or strategy.get("targetLanguage") != "zh-CN":
        errors.append(f"{cue_id}: record sourceLanguage and targetLanguage=zh-CN")
    if not isinstance(strategy.get("visibleChinese"), bool) or not str(strategy.get("observation", "")).strip():
        errors.append(f"{cue_id}: describe the language actually visible in the supplied image")
    if strategy.get("visibleChinese") is True:
        excerpt = str(strategy.get("visibleChineseExcerpt", ""))
        if not any("\u4e00" <= char <= "\u9fff" for char in excerpt):
            errors.append(f"{cue_id}: record Chinese actually visible in the supplied image")
    elif not str(strategy.get("fallbackReason", "")).strip():
        errors.append(f"{cue_id}: explain preservation of the supplied original-language image")


def validate_user_x_receipt(evidence: dict, source: dict, asset: Path,
                            public_dir: Path, cue_id: str, errors: list[str]) -> None:
    if not attachment_url_matches(f"user-attachment://{evidence.get('screenshotId', '')}", evidence):
        errors.append(f"{cue_id}: screenshotId must be a stable ASCII attachment identifier")
    if not is_user_x_source(source) or source.get("screenshotId") != evidence.get("screenshotId"):
        errors.append(f"{cue_id}: user screenshot must match its source receipt and screenshotId")
    receipt = evidence.get("userScreenshot")
    if not isinstance(receipt, dict):
        errors.append(f"{cue_id}: userScreenshot receipt is required")
        return
    for field in ("originalFilename", "receivedAt", "originalAsset", "originalSha256"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            errors.append(f"{cue_id}: userScreenshot.{field} is required")
    try:
        datetime.fromisoformat(str(receipt.get("receivedAt", "")).replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{cue_id}: receivedAt must be the actual receipt timestamp")
    if not isinstance(evidence.get("captureProvenance"), str) or not evidence["captureProvenance"].strip():
        errors.append(f"{cue_id}: record the actual user-attachment provenance")
    try:
        original = (public_dir / receipt.get("originalAsset", "")).resolve()
        original.relative_to(public_dir.resolve())
        original_hash = hashlib.sha256(original.read_bytes()).hexdigest()
        if original_hash != receipt.get("originalSha256"):
            raise ValueError("original screenshot hash mismatch")
        if evidence.get("assetRole") == "crop":
            lineage = evidence.get("cropLineage")
            if isinstance(lineage, str):
                import json
                lineage_path = (public_dir / lineage).resolve()
                lineage_path.relative_to(public_dir.resolve())
                lineage = json.loads(lineage_path.read_text(encoding="utf-8"))
            if not isinstance(lineage, dict) or lineage.get("sourceAsset") != receipt.get("originalAsset"):
                raise ValueError("crop lineage must reference the retained original screenshot")
        elif hashlib.sha256(asset.read_bytes()).hexdigest() != original_hash:
            raise ValueError("full evidence differs from the supplied original")
    except (OSError, ValueError, TypeError) as error:
        errors.append(f"{cue_id}: invalid user screenshot receipt: {error}")
