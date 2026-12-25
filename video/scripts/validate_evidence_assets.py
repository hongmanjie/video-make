from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from urllib.parse import urlparse

from episode_paths import PROJECT_DIR, validate_date
from evidence_quality import validate_quality_review, validate_translation_attempts, validate_phone_text
from daily_layout import evidence_slot, profile_name, LANDSCAPE
from daily_video_media import validate_video_media
from user_x_materials import (is_user_x_evidence, is_user_x_source, attachment_url_matches,
                             validate_user_x_translation, validate_user_x_receipt)
from research_x_materials import (is_research_x_evidence, is_research_x_source, canonical_post,
                                 validate_research_x_translation, validate_research_x_receipt)
from selected_x_materials import selected as is_selected_x_source, validate_receipt as validate_selected_x_receipt, validate_translation as validate_selected_x_translation, METHOD as SELECTED_X_METHOD


ALLOWED_KINDS = {"x-screenshot", "news-screenshot", "real-image"}
ALLOWED_METHODS = {
    SELECTED_X_METHOD,
    "browser-screenshot",
    "source-download",
    "video-frame",
    # User X images use receipt-based provenance; other images retain their
    # existing source-verification requirements.
    "user-provided-reference",
    "research-provided-reference",
}
ALLOWED_TRANSLATION_MODES = {"native", "browser-translated", "original"}
ALLOWED_TRANSLATION_METHODS = {
    "native-page",
    "x-display-translation",
    "browser-translation",
    "fallback-original",
    "not-needed",
    "user-supplied-screenshot",
}
ALLOWED_FOCUS_MARK_TYPES = {"rect", "circle", "underline", "line", "arrow"}
ALLOWED_ASSET_ROLES = {"full", "crop"}
ALLOWED_READABILITY_MODES = {"text", "image", "mixed"}
EVIDENCE_POLICY_START_DATE = "2026-08-27"
STRICT_VISUAL_FRAMING_START_DATE = "2026-09-01"
# 自 2026-09-06 起：文字证据禁止任何放大（只允许缩小），图表/表格必须声明
# contentKind 并通过完整性审查（四边/标题/坐标轴图例/表头末行）。
SHARP_EVIDENCE_START_DATE = "2026-09-05"
CHART_TABLE_FACT_TYPES = {"performance", "benchmark"}
CHART_TABLE_KEYWORDS = (
    "chart", "table", "leaderboard", "matrix", "柱状", "折线", "曲线",
    "坐标", "图例", "表格", "榜单", "对比表", "数据表", "排行榜",
)
EVIDENCE_POLICY_VERSION = 2
ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
MIN_BYTES = 20_000
MIN_WIDTH = 640
MIN_HEIGHT = 360
# Must mirror EVIDENCE_CONTENT_WIDTH/HEIGHT in src/Composition.tsx: the real
# image area inside the fixed evidence card. A scroll presentation is only
# meaningful for captures taller than this viewport.
_VISUAL_LAYOUT = json.loads((PROJECT_DIR / "src" / "visual-layout.json").read_text(encoding="utf-8"))
EVIDENCE_CONTENT_WIDTH = _VISUAL_LAYOUT["evidenceContentWidth"]
EVIDENCE_CONTENT_HEIGHT = _VISUAL_LAYOUT["evidenceContentHeight"]
SCROLL_CHAIN_TOLERANCE = 0.02
MIN_SUBJECT_CENTER = 0.42
MAX_SUBJECT_CENTER = 0.58
MIN_X_SUBJECT_WIDTH_RATIO = 0.45
MAX_X_BOTTOM_WHITESPACE_RATIO = 0.14
MAX_TEXT_SOURCE_UPSCALE = 1.25
FACT_SOURCE_ROUTES = {
    "x-statement": {"x-original-post"},
    "official-release": {"official-page", "official-doc", "x-original-post", "reliable-media"},
    "product-update": {"official-page", "official-doc", "real-product-ui", "x-original-post", "reliable-media"},
    "product-workflow": {"official-page", "official-doc", "real-product-ui", "reliable-media"},
    "model-weights": {"official-hf", "official-modelscope", "official-repository"},
    "model-version": {"official-hf", "official-modelscope", "official-repository", "official-page"},
    "model-files": {"official-hf", "official-modelscope", "official-repository"},
    "api-price": {"official-pricing", "official-doc", "reliable-media"},
    "plan-limit": {"official-pricing", "official-doc", "real-product-ui", "reliable-media"},
    "availability": {"official-page", "official-doc", "official-pricing", "reliable-media"},
    "performance": {"official-benchmark", "credible-benchmark"},
    "benchmark": {"official-benchmark", "credible-benchmark"},
    "regulation": {"government-notice", "official-faq", "official-pdf", "reliable-media"},
    "legal": {"government-notice", "official-faq", "official-pdf", "reliable-media"},
    "policy": {"government-notice", "official-faq", "official-pdf", "official-page", "reliable-media"},
    "media-report": {"reliable-media"},
    "attributed-report": {"reliable-media", "original-report", "x-original-post"},
    "product-trace": {"real-product-ui", "official-repository", "official-doc", "original-report"},
    "prediction": {"x-original-post", "original-report", "reliable-media"},
}
FALLBACK_SOURCE_ROLES = {"reliable-media", "credible-benchmark"}


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_focus_marks(
    cue: dict,
    evidence: object,
    cue_id: str,
    errors: list[str],
    *,
    strict: bool,
    strict_frame_review: bool = False,
) -> None:
    marks = cue.get("focusMarks")
    required = cue.get("focusMarkRequired") is True
    if marks is None:
        if required:
            errors.append(f"{cue_id}: focusMarkRequired is true but focusMarks is missing")
        return
    if not isinstance(marks, list):
        errors.append(f"{cue_id}: focusMarks must be an array")
        return
    if len(marks) > 4:
        errors.append(f"{cue_id}: focusMarks may contain at most 4 annotations")
    if required and not marks:
        errors.append(f"{cue_id}: focusMarkRequired is true but focusMarks is empty")
    if marks and not isinstance(evidence, dict):
        errors.append(f"{cue_id}: focusMarks require a real evidence object")
    if marks and strict_frame_review:
        review = cue.get("focusMarkReview")
        if not isinstance(review, dict):
            errors.append(
                f"{cue_id}: focusMarks require focusMarkReview from a rendered frame; "
                "omit the marks when their position was not verified"
            )
        else:
            for field in (
                "coordinatesCheckedInRenderedFrame", "targetTextVisible",
                "doesNotCoverText", "doesNotPointToWhitespace", "fullShapeVisible",
            ):
                if review.get(field) is not True:
                    errors.append(f"{cue_id}: focusMarkReview.{field} must be true")
            if review.get("status") != "passed" or not _nonempty_string(review.get("reviewedAt")):
                errors.append(f"{cue_id}: focusMarkReview must be passed and dated")
    cue_source_ids = cue.get("sourceIds", [])
    if not isinstance(cue_source_ids, list):
        cue_source_ids = []
    evidence_source_id = evidence.get("sourceId") if isinstance(evidence, dict) else None
    seen_ids: set[str] = set()
    for index, mark in enumerate(marks):
        prefix = f"{cue_id}.focusMarks[{index}]"
        if not isinstance(mark, dict):
            errors.append(f"{prefix} must be an object")
            continue
        mark_type = mark.get("type")
        if mark_type not in ALLOWED_FOCUS_MARK_TYPES:
            errors.append(f"{prefix}.type must be one of {sorted(ALLOWED_FOCUS_MARK_TYPES)}")
        mark_id = mark.get("id")
        if not isinstance(mark_id, str) or not mark_id.strip():
            errors.append(f"{prefix}.id is required")
        elif mark_id in seen_ids:
            errors.append(f"{prefix}.id must be unique within the cue")
        else:
            seen_ids.add(mark_id)
        for field in ("x", "y"):
            if not _is_number(mark.get(field)) or not 0 <= float(mark[field]) <= 1:
                errors.append(f"{prefix}.{field} must be a number from 0 to 1")
        if mark_type in {"rect", "circle"}:
            for field in ("width", "height"):
                if not _is_number(mark.get(field)) or not 0 < float(mark[field]) <= 1:
                    errors.append(f"{prefix}.{field} must be a positive number no greater than 1")
            if _is_number(mark.get("x")) and _is_number(mark.get("width")) and float(mark["x"]) + float(mark["width"]) > 1:
                errors.append(f"{prefix} extends past the right edge of the evidence frame")
            if _is_number(mark.get("y")) and _is_number(mark.get("height")) and float(mark["y"]) + float(mark["height"]) > 1:
                errors.append(f"{prefix} extends past the bottom edge of the evidence frame")
        else:
            for field in ("x2", "y2"):
                if not _is_number(mark.get(field)) or not 0 <= float(mark[field]) <= 1:
                    errors.append(f"{prefix}.{field} must be a number from 0 to 1")
        source_id = mark.get("sourceId") or mark.get("factSourceId")
        if not isinstance(source_id, str) or not source_id.strip():
            errors.append(f"{prefix} needs sourceId/factSourceId")
        elif strict and source_id != evidence_source_id:
            errors.append(
                f"{prefix} sourceId {source_id!r} must equal evidence.sourceId "
                f"{evidence_source_id!r} for the v2 evidence policy"
            )
        elif source_id not in cue_source_ids and source_id != evidence_source_id:
            errors.append(f"{prefix} sourceId {source_id!r} is not bound to this cue/evidence")
        if not isinstance(mark.get("targetText"), str) or not mark.get("targetText", "").strip():
            errors.append(f"{prefix}.targetText is required")
        if strict and (not isinstance(mark.get("reason"), str) or not mark.get("reason", "").strip()):
            errors.append(f"{prefix}.reason is required for new episodes")


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot parse JSON {path}: {error}") from error


def load_cue_file(episode_dir: Path) -> tuple[Path, dict]:
    for path in (episode_dir / "public" / "cue.json", episode_dir / "data" / "cue.json"):
        if path.exists():
            value = load_json(path)
            if isinstance(value, dict):
                return path, value
    raise ValueError(f"Missing or invalid cue.json under {episode_dir}")


def load_sources(episode_dir: Path) -> tuple[Path, dict[str, dict]]:
    for path in (
        episode_dir / "public" / "sources.json",
        episode_dir / "data" / "sources.json",
    ):
        if not path.exists():
            continue
        payload = load_json(path)
        values = payload.get("sources", []) if isinstance(payload, dict) else payload
        if not isinstance(values, list):
            raise ValueError(f"sources.json must contain a sources array: {path}")
        result: dict[str, dict] = {}
        for index, source in enumerate(values):
            if not isinstance(source, dict):
                raise ValueError(f"Source {index} is not an object: {path}")
            source_id = source.get("source_id") or source.get("sourceId")
            if not isinstance(source_id, str) or not source_id:
                raise ValueError(f"Source {index} has no source_id: {path}")
            if source_id in result:
                raise ValueError(f"Duplicate source_id {source_id}: {path}")
            result[source_id] = source
        return path, result
    raise ValueError(f"Missing sources.json under {episode_dir}")


def jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    if not data.startswith(b"\xff\xd8"):
        return None
    cursor = 2
    while cursor + 9 < len(data):
        if data[cursor] != 0xFF:
            cursor += 1
            continue
        marker = data[cursor + 1]
        cursor += 2
        if marker in {0xD8, 0xD9}:
            continue
        if cursor + 2 > len(data):
            return None
        length = struct.unpack(">H", data[cursor : cursor + 2])[0]
        if length < 2 or cursor + length > len(data):
            return None
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            height, width = struct.unpack(">HH", data[cursor + 3 : cursor + 7])
            return width, height
        cursor += length
    return None


def webp_dimensions(data: bytes) -> tuple[int, int] | None:
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    cursor = 12
    while cursor + 8 <= len(data):
        chunk_type = data[cursor : cursor + 4]
        chunk_size = int.from_bytes(data[cursor + 4 : cursor + 8], "little")
        start = cursor + 8
        chunk = data[start : start + chunk_size]
        if chunk_type == b"VP8X" and len(chunk) >= 10:
            width = 1 + int.from_bytes(chunk[4:7], "little")
            height = 1 + int.from_bytes(chunk[7:10], "little")
            return width, height
        if chunk_type == b"VP8 " and len(chunk) >= 10 and chunk[3:6] == b"\x9d\x01\x2a":
            width = int.from_bytes(chunk[6:8], "little") & 0x3FFF
            height = int.from_bytes(chunk[8:10], "little") & 0x3FFF
            return width, height
        if chunk_type == b"VP8L" and len(chunk) >= 5 and chunk[0] == 0x2F:
            bits = int.from_bytes(chunk[1:5], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        cursor = start + chunk_size + (chunk_size % 2)
    return None


def image_dimensions(path: Path) -> tuple[str, int, int]:
    data = path.read_bytes()
    if data.lstrip().startswith((b"<svg", b"<?xml", b"<!DOCTYPE", b"<html")):
        raise ValueError("file contains markup instead of a raster image")
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        return "png", width, height
    dimensions = jpeg_dimensions(data)
    if dimensions:
        return "jpeg", dimensions[0], dimensions[1]
    dimensions = webp_dimensions(data)
    if dimensions:
        return "webp", dimensions[0], dimensions[1]
    raise ValueError("file signature is not a decodable PNG/JPEG/WEBP image")


def _nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_v2_evidence_metadata(
    evidence: dict,
    cue_id: str,
    width: int,
    height: int,
    errors: list[str],
) -> None:
    """Validate author-facing evidence intent and finished-frame readability."""
    EVIDENCE_CONTENT_WIDTH, EVIDENCE_CONTENT_HEIGHT = evidence_slot(evidence)

    policy_version = evidence.get("evidencePolicyVersion")
    if policy_version != EVIDENCE_POLICY_VERSION:
        errors.append(
            f"{cue_id}: evidencePolicyVersion must be {EVIDENCE_POLICY_VERSION} "
            f"for v2 evidence, got {policy_version!r}"
        )
    asset_role = evidence.get("assetRole")
    if asset_role not in ALLOWED_ASSET_ROLES:
        errors.append(f"{cue_id}: assetRole must be one of {sorted(ALLOWED_ASSET_ROLES)}")

    evidence_use = evidence.get("evidenceUse")
    if not isinstance(evidence_use, dict):
        errors.append(f"{cue_id}: v2 evidence requires evidenceUse")
    else:
        for field in ("factType", "sourceRole", "selectionReason"):
            if not _nonempty_string(evidence_use.get(field)):
                errors.append(f"{cue_id}: evidenceUse.{field} is required")
        if evidence_use.get("preferredSourceChecked") is not True:
            errors.append(f"{cue_id}: evidenceUse.preferredSourceChecked must be true")
        fact_type = str(evidence_use.get("factType", ""))
        source_role = str(evidence_use.get("sourceRole", ""))
        if fact_type not in FACT_SOURCE_ROUTES:
            errors.append(
                f"{cue_id}: evidenceUse.factType must be one of {sorted(FACT_SOURCE_ROUTES)}"
            )
        elif source_role not in FACT_SOURCE_ROUTES[fact_type]:
            errors.append(
                f"{cue_id}: sourceRole {source_role!r} cannot prove {fact_type!r}; "
                f"use one of {sorted(FACT_SOURCE_ROUTES[fact_type])}"
            )
        # Original reporting/forecasts are the primary source for what they say;
        # their missing official confirmation is not a fallback to explain away.
        if source_role in FALLBACK_SOURCE_ROLES and fact_type not in {"attributed-report", "prediction"} and not _nonempty_string(
            evidence_use.get("fallbackReason")
        ):
            errors.append(
                f"{cue_id}: fallback sourceRole {source_role!r} requires fallbackReason"
            )

    readability = evidence.get("readability")
    if not isinstance(readability, dict):
        errors.append(f"{cue_id}: v2 evidence requires readability")
        return
    mode = readability.get("mode")
    if mode not in ALLOWED_READABILITY_MODES:
        errors.append(f"{cue_id}: readability.mode must be one of {sorted(ALLOWED_READABILITY_MODES)}")
        return
    for field in ("contextVisible", "identityVisible"):
        if readability.get(field) is not True:
            errors.append(f"{cue_id}: readability.{field} must be true")
    if mode not in {"text", "mixed"}:
        return
    target_text = readability.get("targetText")
    source_text_height = readability.get("sourceTextHeightPx")
    if not _nonempty_string(target_text):
        errors.append(f"{cue_id}: readability.targetText is required for text evidence")
    if not _is_number(source_text_height) or float(source_text_height) <= 0:
        errors.append(f"{cue_id}: readability.sourceTextHeightPx must be positive for text evidence")
        return

    scroll = evidence.get("scroll")
    if isinstance(scroll, dict) and _is_number(scroll.get("from")) and _is_number(scroll.get("to")):
        # Scroll mode uses a world div whose width is exactly the evidence slot.
        display_scale = EVIDENCE_CONTENT_WIDTH / width * float(scroll.get('zoom', 1))
    else:
        # Static mode mirrors object-fit: contain in the fixed evidence slot.
        display_scale = min(EVIDENCE_CONTENT_WIDTH / width, EVIDENCE_CONTENT_HEIGHT / height)
    expected_height = float(source_text_height) * display_scale
    if expected_height < 28 and readability.get("policy") != "content-aware-v2":
        errors.append(
            f"{cue_id}: key evidence text is estimated at {expected_height:.1f}px "
            "in the finished evidence slot; minimum is 28px"
        )


def validate_chart_completeness(evidence: dict, cue_id: str, errors: list[str]) -> None:
    """图表/表格必须声明 contentKind 并通过完整性审查，防止截图时截断。

    performance/benchmark 类事实必须用 chart/table 声明；正文或理由中出现
    图表措辞却标为普通文本的，同样打回（否则完整性审查会被绕过）。
    """

    content_kind = str(evidence.get("contentKind", "") or "")
    evidence_use = evidence.get("evidenceUse")
    fact_type = str(evidence_use.get("factType", "")) if isinstance(evidence_use, dict) else ""
    selection_reason = str(evidence_use.get("selectionReason", "")) if isinstance(evidence_use, dict) else ""
    readability = evidence.get("readability")
    target_text = str(readability.get("targetText", "")) if isinstance(readability, dict) else ""
    if fact_type in CHART_TABLE_FACT_TYPES and content_kind not in {"chart", "table"}:
        errors.append(
            f"{cue_id}: {fact_type} evidence must declare contentKind chart/table "
            "with a passed completenessReview, not plain text"
        )
        return
    if content_kind not in {"chart", "table"}:
        haystack = f"{selection_reason} {target_text} {evidence.get('asset', '')}".lower()
        if any(keyword in haystack for keyword in CHART_TABLE_KEYWORDS):
            errors.append(
                f"{cue_id}: describes a chart/table but declares contentKind={content_kind!r}; "
                "declare chart/table with a passed completenessReview"
            )
        return
    if evidence.get("scroll") is not None:
        errors.append(f"{cue_id}: chart/table must stay fully visible and stable; remove scroll/zoom/path")
    review = evidence.get("completenessReview")
    if not isinstance(review, dict) or review.get("status") != "passed":
        errors.append(f"{cue_id}: {content_kind} needs a passed completenessReview")
        return
    if review.get("allContentEdgesVisible") is not True:
        errors.append(f"{cue_id}: {content_kind} must show all four content edges")
    if review.get("titleOrIdentityVisible") is not True:
        errors.append(f"{cue_id}: {content_kind} must retain its title or source identity")
    if content_kind == "chart" and review.get("axesAndLegendVisibleOrNotApplicable") is not True:
        errors.append(f"{cue_id}: chart must retain complete axes and legend when applicable")
    if content_kind == "table" and review.get("headerAndLastRowVisible") is not True:
        errors.append(f"{cue_id}: table must show both its header and final row")


def validate_capture_metadata(evidence: dict, asset_path: Path, public_dir: Path,
                              cue_id: str, width: int, height: int, errors: list[str]) -> None:
    """Bind capture geometry and native density to the actual source raster.

    Manual completeness review remains necessary: geometry cannot detect a
    chart that was already incomplete inside the publisher's image file.
    """
    EVIDENCE_CONTENT_WIDTH, EVIDENCE_CONTENT_HEIGHT = evidence_slot(evidence)
    chart = evidence.get("contentKind") in {"chart", "table"}
    if chart:
        review = evidence.get("completenessReview", {})
        if not isinstance(review, dict) or review.get("assetSha256") != hashlib.sha256(asset_path.read_bytes()).hexdigest():
            errors.append(f"{cue_id}: completenessReview must bind the current assetSha256")
    if evidence.get("captureMethod") != "browser-screenshot":
        return
    metadata_asset = evidence.get("captureMetadataAsset", "")
    if not isinstance(metadata_asset, str) or not metadata_asset:
        errors.append(f"{cue_id}: browser capture requires captureMetadataAsset (native DPR and clipping geometry)")
        return
    metadata_path = (public_dir / metadata_asset).resolve()
    if not metadata_path.is_relative_to(public_dir.resolve()) or not metadata_path.is_file():
        errors.append(f"{cue_id}: captureMetadataAsset must be an existing file under public/")
        return
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
        if not isinstance(metadata, dict):
            raise ValueError("metadata is not an object")
        dpr = metadata.get("deviceScaleFactor")
        if not _is_number(dpr) or not 2 <= dpr <= 4:
            errors.append(f"{cue_id}: native browser DPR must be at least 2 (maximum 4)")
            return
        if metadata.get("postCaptureScale") != 1:
            errors.append(f"{cue_id}: capture must preserve the native pixels; post-capture enlargement is forbidden")
        source_path = asset_path
        lineage = None
        if evidence.get("assetRole") == "crop":
            lineage = _lineage_payload(evidence.get("cropLineage"), public_dir, cue_id, errors)
            source_asset = lineage.get("sourceAsset", "") if lineage else ""
            source_path = (public_dir / source_asset).resolve()
            if not source_asset or not source_path.is_relative_to(public_dir.resolve()) or not source_path.is_file():
                errors.append(f"{cue_id}: cropped browser capture must retain cropLineage.sourceAsset")
                return
        if metadata.get("assetSha256") != hashlib.sha256(source_path.read_bytes()).hexdigest():
            errors.append(f"{cue_id}: capture metadata hash is stale or belongs to another image")
        _, source_w, source_h = image_dimensions(source_path)
        if (metadata.get("pixelWidth"), metadata.get("pixelHeight")) != (source_w, source_h):
            errors.append(f"{cue_id}: capture metadata pixel dimensions mismatch")
        clip = metadata.get("captureClipCss", {})
        if not all(_is_number(clip.get(k)) for k in ("x", "y", "width", "height")):
            errors.append(f"{cue_id}: captureClipCss requires numeric geometry")
            return
        if abs(source_w - clip["width"] * dpr) > 2 or abs(source_h - clip["height"] * dpr) > 2:
            errors.append(f"{cue_id}: source pixels do not match native DPR geometry")
        if metadata.get("url") != evidence.get("captureUrl"):
            errors.append(f"{cue_id}: capture metadata URL differs from captureUrl; record the actual resolved page URL")
        module = metadata.get("moduleMeasurement")
        if chart:
            if not metadata.get("selector") or metadata.get("contentKind") != evidence.get("contentKind") or not isinstance(module, dict):
                errors.append(f"{cue_id}: chart/table needs a complete-module selector capture")
                return
            if module.get("count") != 1 or module.get("visible") is not True or module.get("clipped") != []:
                errors.append(f"{cue_id}: source chart/table is ambiguous, hidden or already clipped")
            if not all(_is_number(module.get(k)) for k in ("x", "y", "width", "height")):
                errors.append(f"{cue_id}: missing measured module bounds")
                return
            left = (module["x"] - clip["x"]) * dpr
            top = (module["y"] - clip["y"]) * dpr
            right, bottom = left + module["width"] * dpr, top + module["height"] * dpr
            bounds = lineage.get("cropRect") if lineage else {"left": 0, "top": 0, "right": source_w, "bottom": source_h}
            if not isinstance(bounds, dict) or any(not _is_number(bounds.get(k)) for k in ("left", "top", "right", "bottom")):
                errors.append(f"{cue_id}: missing crop bounds for chart completeness")
            elif lineage:
                from chart_whitespace import validate_blank_crop
                try:
                    validate_blank_crop(source_path, asset_path, tuple(int(bounds[k]) for k in ("left", "top", "right", "bottom")))
                except (ValueError, OSError) as error:
                    errors.append(f"{cue_id}: chart/table blank-margin crop: {error}")
            elif left < bounds["left"] - 1 or top < bounds["top"] - 1 or right > bounds["right"] + 1 or bottom > bounds["bottom"] + 1:
                errors.append(f"{cue_id}: capture cuts off part of the complete chart/table module")
        scale = EVIDENCE_CONTENT_WIDTH / width * float(evidence['scroll'].get('zoom', 1)) if evidence.get("scroll") else min(EVIDENCE_CONTENT_WIDTH / width, EVIDENCE_CONTENT_HEIGHT / height)
        for raster in (module or {}).get("rasterImages", []):
            if ".svg" in str(raster.get("url", "")).split("?")[0].lower():
                continue
            native_w = raster.get("nativeWidth", 0)
            css_w = raster.get("cssWidth", 0)
            if not _is_number(native_w) or native_w <= 0 or not _is_number(css_w):
                errors.append(f"{cue_id}: source contains an unloaded or unmeasured image")
            elif css_w * dpr * scale > native_w + 1:
                errors.append(f"{cue_id}: embedded source bitmap is too small at the final displayed size; download the original or capture a sharper source")
    except (OSError, ValueError, TypeError, struct.error) as error:
        errors.append(f"{cue_id}: invalid capture metadata: {error}")


def detected_content_bounds(path: Path) -> tuple[float, float, float, float, float] | None:
    try:
        from PIL import Image

        with Image.open(path) as source:
            image = source.convert("RGB")
            if image.width > 600:
                image = image.resize((600, max(1, round(image.height * 600 / image.width))))
            width, height = image.size
            pixels = image.load()
            histogram = image.histogram()
            background = []
            for channel in range(3):
                values = histogram[channel * 256 : (channel + 1) * 256]
                background.append(max(range(256), key=values.__getitem__))
            active_columns: list[int] = []
            minimum_column = max(3, round(height * 0.025))
            for x in range(width):
                active = sum(
                    1
                    for y in range(height)
                    if max(abs(pixels[x, y][channel] - background[channel]) for channel in range(3)) >= 28
                )
                if active >= minimum_column:
                    active_columns.append(x)
            active_rows: list[int] = []
            minimum_row = max(3, round(width * 0.015))
            for y in range(height):
                active = sum(
                    1
                    for x in range(width)
                    if max(abs(pixels[x, y][channel] - background[channel]) for channel in range(3)) >= 28
                )
                if active >= minimum_row:
                    active_rows.append(y)
            if not active_columns or not active_rows:
                return None
            left = min(active_columns) / width
            right = (max(active_columns) + 1) / width
            top = min(active_rows) / height
            bottom = (max(active_rows) + 1) / height
            return left, right, right - left, top, bottom
    except Exception:
        return None


def validate_visual_framing_metadata(
    evidence: dict, asset_path: Path, cue_id: str, width: int, height: int, errors: list[str],
    *, sharp: bool = False,
) -> None:
    EVIDENCE_CONTENT_WIDTH, EVIDENCE_CONTENT_HEIGHT = evidence_slot(evidence)
    review = evidence.get("framingReview")
    if not isinstance(review, dict):
        errors.append(f"{cue_id}: current evidence requires framingReview")
        return
    if not _nonempty_string(review.get("subjectType")):
        errors.append(f"{cue_id}: framingReview.subjectType is required")
    bounds = review.get("subjectBounds")
    if not isinstance(bounds, dict):
        errors.append(f"{cue_id}: framingReview.subjectBounds is required")
    else:
        values: dict[str, float] = {}
        for name in ("x", "y", "width", "height"):
            if not _is_number(bounds.get(name)):
                errors.append(f"{cue_id}: framingReview.subjectBounds.{name} must be numeric")
            else:
                values[name] = float(bounds[name])
        if len(values) == 4:
            x, y = values["x"], values["y"]
            subject_width, subject_height = values["width"], values["height"]
            if x < 0 or y < 0 or subject_width <= 0 or subject_height <= 0 or x + subject_width > 1 or y + subject_height > 1:
                errors.append(f"{cue_id}: framingReview.subjectBounds must stay inside 0..1")
            center = x + subject_width / 2
            if not MIN_SUBJECT_CENTER <= center <= MAX_SUBJECT_CENTER:
                errors.append(
                    f"{cue_id}: narrated subject is centered at {center:.2f}; crop the article/post around 0.50"
                )
            if evidence.get("assetKind") == "x-screenshot" and subject_width < MIN_X_SUBJECT_WIDTH_RATIO:
                errors.append(f"{cue_id}: X subject is too narrow in the saved crop ({subject_width:.0%})")
    for field in (
        "centeredInRenderedFrame", "noExcessSideWhitespace", "noExcessBottomWhitespace",
        "sourceResolutionAdequate",
    ):
        if review.get(field) is not True:
            errors.append(f"{cue_id}: framingReview.{field} must be true")
    readability = evidence.get("readability")
    if isinstance(readability, dict) and readability.get("mode") in {"text", "mixed"}:
        scroll = evidence.get("scroll")
        scale = EVIDENCE_CONTENT_WIDTH / width * float(scroll.get('zoom', 1)) if isinstance(scroll, dict) else min(
            EVIDENCE_CONTENT_WIDTH / width, EVIDENCE_CONTENT_HEIGHT / height
        )
        if scale > (1.0 if sharp else MAX_TEXT_SOURCE_UPSCALE):
            errors.append(
                f"{cue_id}: text evidence would be upscaled {scale:.2f}x; recapture it at higher resolution"
            )
    if evidence.get("assetKind") == "x-screenshot":
        if review.get("cropEndsAfterLastRelevantComment") is not True:
            errors.append(f"{cue_id}: X crop must end after the last relevant comment")
        comments_included = review.get("commentsIncluded")
        count = review.get("relevantCommentCount")
        if not isinstance(comments_included, bool):
            errors.append(f"{cue_id}: framingReview.commentsIncluded must be boolean")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            errors.append(f"{cue_id}: framingReview.relevantCommentCount must be a non-negative integer")
        elif comments_included and (count < 1 or not _nonempty_string(review.get("commentsSelectionReason"))):
            errors.append(f"{cue_id}: included X comments need a count and fact-relevance reason")
        elif not comments_included and count != 0:
            errors.append(f"{cue_id}: relevantCommentCount must be 0 when comments are omitted")
        detected = detected_content_bounds(asset_path)
        if detected is None:
            errors.append(f"{cue_id}: could not measure X post/thread occupancy")
        else:
            left, right, occupied_width, _top, bottom = detected
            center = (left + right) / 2
            if occupied_width < 0.68 or not 0.35 <= center <= 0.65:
                errors.append(
                    f"{cue_id}: X content occupies {occupied_width:.0%} at center {center:.2f}; remove side canvas and recenter"
                )
            if 1 - bottom > MAX_X_BOTTOM_WHITESPACE_RATIO:
                errors.append(
                    f"{cue_id}: X crop leaves {1 - bottom:.0%} blank below the last relevant post/comment"
                )


def validate_translation_availability(
    evidence: dict, cue_id: str, errors: list[str]
) -> None:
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
    strategy = evidence.get("translationStrategy")
    if not isinstance(strategy, dict):
        return
    language = str(strategy.get("sourceLanguage", "")).strip().lower()
    if not language:
        errors.append(f"{cue_id}: translationStrategy.sourceLanguage is required")
    for field in (
        "nativeChinesePageChecked", "xNativeTranslationChecked",
        "browserTranslationChecked", "usedAvailableTranslation",
    ):
        if not isinstance(strategy.get(field), bool):
            errors.append(f"{cue_id}: translationStrategy.{field} must be boolean")
    if evidence.get("assetKind") == "x-screenshot" and strategy.get("xNativeTranslationChecked") is not True:
        errors.append(f"{cue_id}: X's own display translation must be checked first")
    if evidence.get("assetKind") == "news-screenshot" and strategy.get("nativeChinesePageChecked") is not True:
        errors.append(f"{cue_id}: the webpage's native Chinese/same-page translation must be checked")
    available = str(strategy.get("availableMethod", ""))
    if available not in ALLOWED_TRANSLATION_METHODS | {"none"}:
        errors.append(f"{cue_id}: invalid translationStrategy.availableMethod {available!r}")
        return
    if language in {"zh", "zh-cn", "zh-hans"}:
        if strategy.get("visibleChinese") is not True:
            errors.append(f"{cue_id}: Chinese source must visibly contain Chinese")
        return
    if available in {"browser-translation", "none"} and strategy.get("browserTranslationChecked") is not True:
        errors.append(f"{cue_id}: browser translation must be checked after native/page translation is unavailable")
    mode = str(evidence.get("translationMode", ""))
    if available == "none":
        if mode != "original" or strategy.get("method") != "fallback-original":
            errors.append(f"{cue_id}: unavailable translation must use the explicit original fallback")
        if not _nonempty_string(strategy.get("fallbackReason")):
            errors.append(f"{cue_id}: unavailable translation needs a concrete fallbackReason")
        if strategy.get("usedAvailableTranslation") is not False:
            errors.append(f"{cue_id}: usedAvailableTranslation must be false when none is available")
    else:
        if strategy.get("usedAvailableTranslation") is not True or strategy.get("visibleChinese") is not True:
            errors.append(f"{cue_id}: available X/page translation must be used and visible")
        if mode == "original" or strategy.get("method") != available:
            errors.append(f"{cue_id}: available translation {available!r} was not used in the evidence")


def _lineage_payload(value: object, public_dir: Path, cue_id: str, errors: list[str]) -> dict | None:
    if isinstance(value, dict):
        return value
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{cue_id}: cropLineage must be an object or sidecar JSON path")
        return None
    sidecar = (public_dir / value).resolve()
    try:
        sidecar.relative_to(public_dir.resolve())
    except ValueError:
        errors.append(f"{cue_id}: cropLineage escapes public/: {value}")
        return None
    if not sidecar.is_file():
        errors.append(f"{cue_id}: missing cropLineage sidecar: {value}")
        return None
    try:
        payload = load_json(sidecar)
    except ValueError as error:
        errors.append(f"{cue_id}: invalid cropLineage sidecar: {error}")
        return None
    if not isinstance(payload, dict):
        errors.append(f"{cue_id}: cropLineage sidecar must contain an object")
        return None
    return payload


def validate_crop_lineage(
    evidence: dict,
    asset_path: Path,
    public_dir: Path,
    cue_id: str,
    width: int,
    height: int,
    errors: list[str],
) -> None:
    value = evidence.get("cropLineage")
    if value is None:
        if evidence.get("assetRole") == "crop" or evidence.get("isCrop") is True:
            errors.append(f"{cue_id}: crop evidence must include cropLineage")
        return
    lineage = _lineage_payload(value, public_dir, cue_id, errors)
    if lineage is None:
        return
    required = ("sourceSha256", "sourceWidth", "sourceHeight", "cropSha256", "cropWidth", "cropHeight", "cropRect")
    for field in required:
        if field not in lineage:
            errors.append(f"{cue_id}: cropLineage.{field} is required")
    source_hash = lineage.get("sourceSha256")
    crop_hash = lineage.get("cropSha256")
    if not isinstance(source_hash, str) or len(source_hash) != 64:
        errors.append(f"{cue_id}: cropLineage.sourceSha256 must be a SHA-256 hex string")
    if not isinstance(crop_hash, str) or len(crop_hash) != 64:
        errors.append(f"{cue_id}: cropLineage.cropSha256 must be a SHA-256 hex string")
    if isinstance(crop_hash, str) and crop_hash.lower() != hashlib.sha256(asset_path.read_bytes()).hexdigest():
        errors.append(f"{cue_id}: cropLineage.cropSha256 does not match evidence asset")
    for field in ("sourceWidth", "sourceHeight", "cropWidth", "cropHeight"):
        if not _is_number(lineage.get(field)) or int(lineage[field]) <= 0:
            errors.append(f"{cue_id}: cropLineage.{field} must be a positive number")
    rect = lineage.get("cropRect")
    if not isinstance(rect, dict):
        errors.append(f"{cue_id}: cropLineage.cropRect must be an object")
        return
    fields = ("left", "top", "right", "bottom")
    if any(not _is_number(rect.get(field)) for field in fields):
        errors.append(f"{cue_id}: cropLineage.cropRect needs numeric left/top/right/bottom")
        return
    left, top, right, bottom = (int(rect[field]) for field in fields)
    source_width = int(lineage.get("sourceWidth", 0) or 0)
    source_height = int(lineage.get("sourceHeight", 0) or 0)
    if not (0 <= left < right <= source_width and 0 <= top < bottom <= source_height):
        errors.append(f"{cue_id}: cropLineage.cropRect is outside the recorded source bounds")
    if right - left != int(lineage.get("cropWidth", 0) or 0) or bottom - top != int(lineage.get("cropHeight", 0) or 0):
        errors.append(f"{cue_id}: cropLineage cropRect dimensions do not match cropWidth/cropHeight")
    if int(lineage.get("cropWidth", 0) or 0) != width or int(lineage.get("cropHeight", 0) or 0) != height:
        errors.append(f"{cue_id}: cropLineage crop dimensions do not match evidence asset dimensions")

    source_asset = lineage.get("sourceAsset")
    if isinstance(source_asset, str) and source_asset.strip():
        source_path = (public_dir / source_asset).resolve()
        try:
            source_path.relative_to(public_dir.resolve())
        except ValueError:
            errors.append(f"{cue_id}: cropLineage.sourceAsset escapes public/: {source_asset}")
            return
        if not source_path.is_file():
            errors.append(f"{cue_id}: cropLineage sourceAsset is missing: {source_asset}")
            return
        actual_source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
        if isinstance(source_hash, str) and actual_source_hash != source_hash.lower():
            errors.append(f"{cue_id}: cropLineage.sourceSha256 does not match sourceAsset")
        try:
            _, actual_width, actual_height = image_dimensions(source_path)
            if actual_width != source_width or actual_height != source_height:
                errors.append(f"{cue_id}: cropLineage source dimensions do not match sourceAsset")
        except (OSError, ValueError, struct.error) as error:
            errors.append(f"{cue_id}: invalid cropLineage sourceAsset: {error}")


def source_urls(source: dict) -> set[str]:
    urls: set[str] = set()
    for key in (
        "url",
        "source_url",
        "sourceUrl",
        "captureUrl",
        "capture_url",
        "assetUrl",
        "asset_url",
        "fallbackUrl",
        "fallback_url",
    ):
        value = source.get(key)
        if isinstance(value, str) and value.startswith(("https://", "http://")):
            urls.add(value)
    return urls


def same_source(capture_url: str, source: dict) -> bool:
    if is_selected_x_source(source):
        return canonical_post(capture_url) is not None and canonical_post(capture_url)==canonical_post(source.get('url'))
    if is_research_x_source(source):
        captured = canonical_post(capture_url)
        return captured is not None and captured == canonical_post(source.get("url"))
    if is_user_x_source(source):
        return capture_url == source.get("url") and (
            attachment_url_matches(capture_url, source)
            or (urlparse(capture_url).hostname or "").lower() in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
        )
    urls = source_urls(source)
    if capture_url in urls:
        return True
    capture_host = (urlparse(capture_url).hostname or "").lower()
    return bool(capture_host) and any(
        (urlparse(url).hostname or "").lower() == capture_host for url in urls
    )


def validate_evidence_scroll(cue: dict, evidence: dict, cue_id: str, errors: list[str]) -> None:
    """Scroll is a presentation of one real tall capture, never an excuse for
    a cropped or partially verifiable screenshot: the record must carry the
    full source dimensions, the range must move downward inside 0-1, and the
    image must actually overflow the fixed evidence viewport."""
    EVIDENCE_CONTENT_WIDTH, EVIDENCE_CONTENT_HEIGHT = evidence_slot(evidence)

    scroll = evidence.get("scroll")
    if scroll is None:
        return
    prefix = f"{cue_id}.evidence.scroll"
    if not isinstance(scroll, dict):
        errors.append(f"{prefix} must be an object with from/to")
        return
    start = scroll.get("from")
    end = scroll.get("to")
    if not _is_number(start) or not _is_number(end):
        errors.append(f"{prefix}.from and .to must be numbers")
        return
    if not 0 <= start < end <= 1:
        errors.append(f"{prefix} must satisfy 0 <= from < to <= 1 (the page pans downward)")
        return
    zoom = scroll.get('zoom', 1)
    if not _is_number(zoom) or not 1 <= zoom <= 3:
        errors.append(f'{prefix}.zoom must be between 1 and 3')
        return
    path = scroll.get('path')
    if path is not None:
        valid = isinstance(path, list) and len(path) >= 2 and all(
            isinstance(p, dict) and all(_is_number(p.get(k)) and 0 <= p[k] <= 1 for k in ('t','x','y')) for p in path)
        if not valid or path[0]['t'] != 0 or path[-1]['t'] != 1 or any(a['t'] >= b['t'] or a['y'] > b['y'] for a,b in zip(path,path[1:])):
            errors.append(f'{prefix}.path needs ordered 0–1 time and bounded x/y, with nondecreasing y')
            return
        if path[0]['y'] != start or path[-1]['y'] != end:
            errors.append(f'{prefix}.path endpoints must bind from/to')
    image_width = evidence.get("imageWidth")
    image_height = evidence.get("imageHeight")
    if not _is_number(image_width) or not _is_number(image_height) or image_width <= 0 or image_height <= 0:
        errors.append(f"{prefix} requires numeric evidence.imageWidth and imageHeight")
        return
    display_height = EVIDENCE_CONTENT_WIDTH * (image_height / image_width) * zoom
    if display_height <= EVIDENCE_CONTENT_HEIGHT + 24:
        errors.append(
            f"{prefix} requires a tall capture that overflows the evidence viewport "
            f"(display height {display_height:.0f}px <= viewport {EVIDENCE_CONTENT_HEIGHT}px)"
        )


def validate_scroll_mark_visibility(cue: dict, evidence: dict, cue_id: str, errors: list[str]) -> None:
    """Ensure a marked row enters the scrolling window.

    Closed shapes need one stronger guarantee: the scroll range must contain
    at least one position where the whole shape fits. The renderer hides a
    closed shape while it crosses the viewport edge, so a cue that never gives
    it a fully visible position is an authoring error rather than something to
    leave to CSS clipping.
    """
    EVIDENCE_CONTENT_WIDTH, EVIDENCE_CONTENT_HEIGHT = evidence_slot(evidence)

    scroll = evidence.get("scroll")
    marks = cue.get("focusMarks")
    if not isinstance(scroll, dict) or not isinstance(marks, list) or not marks:
        return
    image_width = evidence.get("imageWidth")
    image_height = evidence.get("imageHeight")
    start = scroll.get("from")
    end = scroll.get("to")
    if (
        not _is_number(image_width)
        or not _is_number(image_height)
        or image_width <= 0
        or image_height <= 0
        or not _is_number(start)
        or not _is_number(end)
    ):
        # Dimension/range problems are already reported by validate_evidence_scroll.
        return
    display_height = EVIDENCE_CONTENT_WIDTH * (image_height / image_width)
    viewport_fraction = EVIDENCE_CONTENT_HEIGHT / display_height
    scroll_range_scale = max(0.0, 1.0 - viewport_fraction)
    tolerance = 0.01
    window_top = float(start) * scroll_range_scale - tolerance
    window_bottom = float(end) * scroll_range_scale + viewport_fraction + tolerance
    for index, mark in enumerate(marks):
        if not isinstance(mark, dict):
            continue
        ys = [float(v) for v in (mark.get("y"), mark.get("y2")) if _is_number(v)]
        if not ys:
            continue
        mark_top = min(ys)
        mark_bottom = max(ys)
        height = mark.get("height")
        if _is_number(height) and height > 0:
            mark_bottom = max(mark_bottom, mark_top + float(height))
        if mark_bottom < window_top or mark_top > window_bottom:
            errors.append(
                f"{cue_id}.focusMarks[{index}]: marked row never enters the scrolled window; "
                f"widen scroll.from/to so the marked row is visible during this cue"
            )
        if mark.get("type") in {"rect", "circle"}:
            # A source-normalized viewport top t fully contains the shape when
            # mark_bottom - viewport_fraction <= t <= mark_top. The cue's
            # scroll.from/to are fractions of the available pixel travel, not
            # source-image fractions, hence scroll_range_scale above.
            fully_visible_top_min = mark_bottom - viewport_fraction
            fully_visible_top_max = mark_top
            scroll_top_min = float(start) * scroll_range_scale
            scroll_top_max = float(end) * scroll_range_scale
            if (
                fully_visible_top_max < scroll_top_min - tolerance
                or fully_visible_top_min > scroll_top_max + tolerance
            ):
                errors.append(
                    f"{cue_id}.focusMarks[{index}]: closed shape is never fully visible "
                    f"within the scrolling window; adjust its coordinates or scroll.from/to"
                )


def validate_episode(episode_dir: Path) -> dict:
    public_dir = episode_dir / "public"
    errors: list[str] = []
    records: list[dict] = []
    # Date remains the compatibility boundary for the existing translation and
    # focus-mark rules. The new evidence metadata is enabled only when the
    # generated timeline explicitly opts into policy v2.
    try:
        cue_path, timeline = load_cue_file(episode_dir)
        source_path, sources = load_sources(episode_dir)
    except ValueError as error:
        return {
            "episodeDate": episode_dir.name,
            "status": "failed",
            "errors": [str(error)],
            "checkedEvidenceCues": 0,
        }

    policy_version = timeline.get("evidencePolicyVersion", 1)
    if not isinstance(policy_version, int) or isinstance(policy_version, bool):
        errors.append("cue.json evidencePolicyVersion must be an integer")
        policy_version = 1
    strict_evidence = episode_dir.name >= EVIDENCE_POLICY_START_DATE
    strict_v2 = policy_version >= EVIDENCE_POLICY_VERSION
    strict_visual_framing = episode_dir.name >= STRICT_VISUAL_FRAMING_START_DATE
    sharp_evidence = episode_dir.name >= SHARP_EVIDENCE_START_DATE
    try:
        layout_profile = profile_name(timeline)
    except ValueError as error:
        return {"episodeDate": episode_dir.name, "status": "failed", "errors": [str(error)]}
    cues = timeline.get("cues", [])
    if not isinstance(cues, list) or not cues:
        errors.append("cue.json has no cues")
        cues = []
    from visual_story_policy import check_story
    story_errors, _ = check_story(episode_dir, cues, timeline.get("visualStoryPolicyVersion"),
                                 timeline.get("visualStoryPlanFile", "data/visual_story_plan.json"), timeline=timeline)
    errors.extend(story_errors)

    factual_chapters: set[str] = set()
    covered_chapters: set[str] = set()
    video_errors, video_coverage = validate_video_media(episode_dir, timeline, sources)
    errors.extend(video_errors)
    covered_chapters.update(video_coverage)
    checked = 0

    for cue in cues:
        if not isinstance(cue, dict):
            errors.append("cue.json contains a non-object cue")
            continue
        cue_id = str(cue.get("id", "unknown-cue"))
        kind = str(cue.get("kind", "")).lower()
        visual_type = str(cue.get("visualType", "")).lower()
        chapter = str(cue.get("chapter", ""))
        intro_or_outro = kind == "fixedintro" or kind.startswith("outro") or visual_type == "intro"
        if not intro_or_outro and chapter:
            factual_chapters.add(chapter)

        evidence = cue.get("evidence")
        video = cue.get("videoMedia")
        video_proof = isinstance(video, dict) and video.get("purpose") == "evidence"
        if cue.get("evidenceRequired") is True and not evidence and not video_proof:
            errors.append(f"{cue_id}: evidenceRequired is true but evidence is missing")
        validate_focus_marks(
            cue,
            evidence,
            cue_id,
            errors,
            strict=strict_evidence,
            strict_frame_review=strict_visual_framing,
        )
        if not evidence:
            continue
        if not isinstance(evidence, dict):
            errors.append(f"{cue_id}: evidence must be an object")
            continue
        try:
            evidence_profile = profile_name(evidence)
            evidence_slot(evidence)
        except ValueError as error:
            errors.append(f"{cue_id}: {error}")
            continue
        if evidence_profile != layout_profile or (layout_profile == LANDSCAPE and evidence.get("visualLayout", "split") != cue.get("visualLayout", "split")):
            errors.append(f"{cue_id}: evidence proof layout differs from the rendered landscape slot")
            continue

        checked += 1
        validate_evidence_scroll(cue, evidence, cue_id, errors)
        validate_scroll_mark_visibility(cue, evidence, cue_id, errors)
        if chapter:
            covered_chapters.add(chapter)
        asset = evidence.get("asset")
        asset_kind = evidence.get("assetKind")
        capture_url = evidence.get("captureUrl")
        capture_method = evidence.get("captureMethod")
        source_id = evidence.get("sourceId")
        translation_mode = evidence.get("translationMode")
        translation_strategy = evidence.get("translationStrategy")
        capture_provenance = evidence.get("captureProvenance")
        user_x = is_user_x_evidence(evidence)
        research_x = is_research_x_evidence(evidence)

        if not isinstance(asset, str) or not asset:
            errors.append(f"{cue_id}: evidence.asset is missing")
            continue
        if any(term in asset.lower() for term in ("source-card", "evidence-card", "synthetic", "placeholder")):
            errors.append(f"{cue_id}: evidence filename indicates a generated/placeholder card: {asset}")
        asset_path = (public_dir / asset).resolve()
        try:
            asset_path.relative_to(public_dir.resolve())
        except ValueError:
            errors.append(f"{cue_id}: evidence.asset escapes public/: {asset}")
            continue

        if asset_path.suffix.lower() not in ALLOWED_SUFFIXES:
            errors.append(f"{cue_id}: only PNG/JPG/WEBP evidence is allowed: {asset}")
        if asset_kind not in ALLOWED_KINDS:
            errors.append(f"{cue_id}: invalid assetKind {asset_kind!r}")
        if capture_method not in ALLOWED_METHODS:
            errors.append(f"{cue_id}: invalid captureMethod {capture_method!r}")
        if capture_method == "user-provided-reference" and not isinstance(capture_provenance, str):
            errors.append(
                f"{cue_id}: user-provided-reference evidence must include captureProvenance"
            )
        if translation_mode not in ALLOWED_TRANSLATION_MODES:
            errors.append(f"{cue_id}: invalid or missing translationMode {translation_mode!r}")
        if user_x:
            validate_user_x_translation(evidence, cue_id, errors)
        if research_x:
            validate_research_x_translation(evidence, cue_id, errors)
        selected_x=capture_method==SELECTED_X_METHOD
        if selected_x:
            validate_selected_x_translation(evidence,cue_id,errors)
        if strict_evidence and not (user_x or research_x or selected_x):
            if not isinstance(translation_strategy, dict):
                errors.append(
                    f"{cue_id}: new evidence must record translationStrategy; "
                    "do not silently leave an English page untranslated"
                )
            else:
                strategy_mode = translation_strategy.get("mode")
                if strategy_mode != translation_mode:
                    errors.append(
                        f"{cue_id}: translationStrategy.mode {strategy_mode!r} does not match "
                        f"translationMode {translation_mode!r}"
                    )
                if translation_strategy.get("targetLanguage") != "zh-CN":
                    errors.append(f"{cue_id}: translationStrategy.targetLanguage must be zh-CN")
                if translation_strategy.get("attempted") is not True:
                    errors.append(f"{cue_id}: translationStrategy.attempted must be true")
                method = translation_strategy.get("method")
                if method not in ALLOWED_TRANSLATION_METHODS:
                    errors.append(f"{cue_id}: invalid translationStrategy.method {method!r}")
                visible_chinese = translation_strategy.get("visibleChinese")
                if not isinstance(visible_chinese, bool):
                    errors.append(f"{cue_id}: translationStrategy.visibleChinese must be boolean")
                if strategy_mode in {"native", "browser-translated"} and visible_chinese is not True:
                    errors.append(
                        f"{cue_id}: {strategy_mode} evidence must visibly contain the Chinese page translation"
                    )
                if strategy_mode == "original" and visible_chinese is not True and not str(
                    translation_strategy.get("fallbackReason"),
                ).strip():
                    errors.append(
                        f"{cue_id}: original-language evidence needs a concrete fallbackReason"
                    )
                if strategy_mode == "browser-translated" and method != "browser-translation":
                    errors.append(f"{cue_id}: browser-translated evidence must use browser-translation")
                if strategy_mode == "native" and method not in {"native-page", "x-display-translation"}:
                    errors.append(f"{cue_id}: native evidence must identify its native translation method")
                if strict_visual_framing:
                    validate_translation_availability(evidence, cue_id, errors)
        if strict_v2 and evidence.get("evidencePolicyVersion") != EVIDENCE_POLICY_VERSION:
            errors.append(
                f"{cue_id}: evidence.evidencePolicyVersion must be {EVIDENCE_POLICY_VERSION}"
            )
        if strict_v2 and isinstance(evidence.get("evidenceUse"), dict):
            source_role = str(evidence["evidenceUse"].get("sourceRole", ""))
            hostname = (
                urlparse(capture_url).hostname or ""
            ).lower() if isinstance(capture_url, str) else ""
            if source_role == "x-original-post" and not (user_x and attachment_url_matches(capture_url, evidence)) and hostname not in {
                "x.com", "www.x.com", "twitter.com", "www.twitter.com",
            }:
                errors.append(f"{cue_id}: x-original-post must point to the original X/Twitter page")
            if source_role == "official-hf" and hostname not in {
                "huggingface.co", "www.huggingface.co", "hf-mirror.com", "www.hf-mirror.com",
            }:
                errors.append(f"{cue_id}: official-hf must point to Hugging Face or the registered HF mirror")
            if source_role == "official-modelscope" and hostname not in {
                "modelscope.cn", "www.modelscope.cn", "modelscope.com", "www.modelscope.com",
            }:
                errors.append(f"{cue_id}: official-modelscope must point to ModelScope")
        if not (user_x and attachment_url_matches(capture_url, evidence)) and (not isinstance(capture_url, str) or not capture_url.startswith(("https://", "http://"))):
            errors.append(f"{cue_id}: captureUrl must be a real http(s) source URL")
        if not isinstance(source_id, str) or source_id not in sources:
            errors.append(f"{cue_id}: sourceId {source_id!r} is missing from sources.json")
        else:
            cue_source_ids = cue.get("sourceIds", [])
            if not isinstance(cue_source_ids, list) or source_id not in cue_source_ids:
                errors.append(f"{cue_id}: evidence sourceId {source_id!r} is not listed in cue.sourceIds")
            if isinstance(capture_url, str) and not same_source(capture_url, sources[source_id]):
                errors.append(
                    f"{cue_id}: captureUrl is not the same source/domain as sources.json entry {source_id}"
                )

        if not asset_path.is_file():
            errors.append(f"{cue_id}: missing evidence file: {asset}")
            continue
        if user_x:
            validate_user_x_receipt(evidence, sources.get(source_id, {}), asset_path, public_dir, cue_id, errors)
        if research_x:
            validate_research_x_receipt(evidence, sources.get(source_id, {}), asset_path, public_dir, cue_id, errors)
        if capture_method == SELECTED_X_METHOD:
            validate_selected_x_receipt(evidence,sources.get(source_id,{}),asset_path,public_dir,cue_id,errors)
        size = asset_path.stat().st_size
        if size < MIN_BYTES:
            errors.append(f"{cue_id}: evidence file is only {size} bytes; likely unreadable or synthetic")
        try:
            media_type, width, height = image_dimensions(asset_path)
            if width < MIN_WIDTH or height < MIN_HEIGHT:
                errors.append(
                    f"{cue_id}: evidence is {width}x{height}; minimum is {MIN_WIDTH}x{MIN_HEIGHT}"
                )
            declared_width = evidence.get("imageWidth") if isinstance(evidence, dict) else None
            declared_height = evidence.get("imageHeight") if isinstance(evidence, dict) else None
            if (declared_width is None) != (declared_height is None):
                errors.append(f"{cue_id}: imageWidth and imageHeight must be provided together")
            elif declared_width is not None and declared_height is not None:
                if (
                    not _is_number(declared_width)
                    or not _is_number(declared_height)
                    or float(declared_width) <= 0
                    or float(declared_height) <= 0
                ):
                    errors.append(f"{cue_id}: imageWidth/imageHeight must be positive numbers")
                elif int(declared_width) != width or int(declared_height) != height:
                    errors.append(
                        f"{cue_id}: declared image dimensions {declared_width}x{declared_height} "
                        f"do not match evidence {width}x{height}"
                    )
            if strict_v2:
                if declared_width is None or declared_height is None:
                    errors.append(f"{cue_id}: v2 evidence requires imageWidth and imageHeight")
                validate_v2_evidence_metadata(evidence, cue_id, width, height, errors)
                validate_crop_lineage(
                    evidence,
                    asset_path,
                    public_dir,
                    cue_id,
                    width,
                    height,
                    errors,
                )
            if strict_visual_framing:
                validate_visual_framing_metadata(
                    evidence, asset_path, cue_id, width, height, errors,
                    sharp=sharp_evidence,
                )
                marks = cue.get("focusMarks")
                if isinstance(marks, list) and marks:
                    review = cue.get("focusMarkReview")
                    expected_hash = hashlib.sha256(asset_path.read_bytes()).hexdigest()
                    if not isinstance(review, dict) or str(review.get("assetSha256", "")).lower() != expected_hash:
                        errors.append(f"{cue_id}: focusMarkReview.assetSha256 is stale or mismatched")
            if sharp_evidence:
                validate_chart_completeness(evidence, cue_id, errors)
                validate_capture_metadata(evidence, asset_path, public_dir, cue_id, width, height, errors)
            if episode_dir.name >= "2026-09-06":
                validate_quality_review(evidence, asset_path, episode_dir, cue_id, errors)
                validate_translation_attempts(evidence, cue_id, errors)
                validate_phone_text(evidence, width, height, cue_id, errors)
            records.append(
                {
                    "cueId": cue_id,
                    "chapter": chapter,
                    "asset": asset,
                    "mediaType": media_type,
                    "width": width,
                    "height": height,
                    "bytes": size,
                    "sha256": hashlib.sha256(asset_path.read_bytes()).hexdigest(),
                    "sourceId": source_id,
                    "focusMarkCount": len(cue.get("focusMarks", []))
                    if isinstance(cue.get("focusMarks"), list)
                    else 0,
                }
            )
        except (OSError, ValueError, struct.error) as error:
            errors.append(f"{cue_id}: invalid evidence image {asset}: {error}")

    if checked == 0:
        errors.append("No evidence images are bound to any cue; release cannot proceed")
    for chapter in sorted(factual_chapters - covered_chapters):
        errors.append(f"Chapter {chapter} has factual cues but no real evidence image")

    # Adjacent cues that scroll the same tall capture must chain smoothly;
    # a jump-cut between scroll positions reads as a glitch, not as reading.
    for previous, current in zip(cues, cues[1:]):
        if not isinstance(previous, dict) or not isinstance(current, dict):
            continue
        previous_evidence = previous.get("evidence")
        current_evidence = current.get("evidence")
        if not isinstance(previous_evidence, dict) or not isinstance(current_evidence, dict):
            continue
        previous_scroll = previous_evidence.get("scroll")
        current_scroll = current_evidence.get("scroll")
        if not isinstance(previous_scroll, dict) or not isinstance(current_scroll, dict):
            continue
        if previous_evidence.get("asset") != current_evidence.get("asset"):
            continue
        previous_to = previous_scroll.get("to")
        current_from = current_scroll.get("from")
        if previous_scroll.get('path') and current_scroll.get('path'):
            if previous_scroll.get('zoom',1) != current_scroll.get('zoom',1) or previous_scroll['path'][-1]['x'] != current_scroll['path'][0]['x']:
                errors.append(f"{current.get('id')}: pan must continue previous zoom/x position")
        if not _is_number(previous_to) or not _is_number(current_from):
            continue
        if abs(float(previous_to) - float(current_from)) > SCROLL_CHAIN_TOLERANCE:
            errors.append(
                f"{current.get('id', 'unknown-cue')}: scroll.from must continue the previous "
                f"cue's scroll.to (within {SCROLL_CHAIN_TOLERANCE}) when both cues scroll the same asset"
            )

    return {
        "episodeDate": episode_dir.name,
        "evidencePolicyVersion": policy_version,
        "cueFile": str(cue_path),
        "sourceFile": str(source_path),
        "checkedEvidenceCues": checked,
        "factualChapters": sorted(factual_chapters),
        "coveredChapters": sorted(covered_chapters),
        "assets": records,
        "status": "failed" if errors else "passed",
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate real evidence assets, chapter coverage and source lineage."
    )
    parser.add_argument("--date", required=True, help="Episode date in YYYY-MM-DD format")
    args = parser.parse_args()
    episode_dir = PROJECT_DIR / validate_date(args.date)
    result = validate_episode(episode_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
