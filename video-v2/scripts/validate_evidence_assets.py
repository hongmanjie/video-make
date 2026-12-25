from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Any
from urllib.parse import urlparse

from episode_paths import resolve_episode_dir
from visual_v5 import validate_v5_media, validate_points
from probe_media_quality import validate_media_quality
from evidence_presentation import scoped
from selected_x_materials import validate_receipt as validate_selected_x_receipt, METHOD as SELECTED_X_METHOD
from text_selection import has_overview_push


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".avif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".m4v"}
ALLOWED_CAPTURE_METHODS = {
    SELECTED_X_METHOD,
    "browser-screenshot", "browser-fullpage-screenshot", "browser-element-screenshot", "source-download",
    "video-frame", "user-provided-reference", "screen-recording", "user-supplied-screenshot",
}
ALLOWED_TRANSLATIONS = {"native", "browser-translated", "original"}
FORBIDDEN_KINDS = {"generated", "ai-generated", "remotion-card", "html-card", "svg-card", "recreated"}
MEDIA_ROLES = {
    "hook-proof", "entry", "step", "output", "comparison", "boundary",
    "impact", "statement", "context",
}
PROCESS_ROLES = {"entry", "step", "output", "comparison", "boundary"}
EVIDENCE_POLICY_VERSION = 4
LEAN_EVIDENCE_POLICY_VERSION = 3
LEGACY_EVIDENCE_POLICY_VERSION = 2
STRICT_EVIDENCE_POLICY_START_DATE = "2026-08-31"
STRICT_VISUAL_FRAMING_START_DATE = "2026-09-01"
LEAN_EVIDENCE_POLICY_START_DATE = "2026-09-04"
RICH_MEDIA_POLICY_START_DATE = "2026-09-05"
from media_stage import WIDTH as EVIDENCE_STAGE_WIDTH, HEIGHT as EVIDENCE_STAGE_HEIGHT, dimensions as stage_dimensions
MIN_RENDERED_TEXT_HEIGHT_PX = 28.0
MIN_X_SUBJECT_WIDTH_RATIO = 0.68
MIN_X_SUBJECT_CENTER = 0.35
MAX_X_SUBJECT_CENTER = 0.65
MIN_X_RENDERED_STAGE_WIDTH_RATIO = 0.72


def minimum_reading_width(stage_width: int, presentation: int) -> float:
    # Preserve the rendered pixel floor when the centered viewport gets wider.
    reference = stage_dimensions(6)[0] if presentation >= 7 else stage_width
    return reference * MIN_X_RENDERED_STAGE_WIDTH_RATIO
MAX_VISUAL_IMAGE_SCALE = 1.04
MAX_VISUAL_IMAGE_TRANSLATION_PX = 12.0
MAX_X_BOTTOM_WHITESPACE_RATIO = 0.14
MIN_X_SUBJECT_METADATA_WIDTH = 0.45
MIN_SUBJECT_CENTER = 0.42
MAX_SUBJECT_CENTER = 0.58
ALLOWED_TRANSLATION_STRATEGIES = {
    "native-chinese",
    "same-page-translation",
    "x-native-translation",
    "browser-translation",
    "keep-original-explain-in-narration",
}
TRANSLATION_MODE_STRATEGIES = {
    "native": {"native-chinese"},
    "browser-translated": {
        "same-page-translation", "x-native-translation", "browser-translation",
    },
    "original": {"keep-original-explain-in-narration"},
}
FACT_SOURCE_ROUTES = {
    "official-release": {"official-announcement", "official-x", "official-repository"},
    "model-release": {"official-model-card", "official-repository", "official-announcement"},
    "model-performance": {"official-benchmark", "trusted-benchmark"},
    "product-feature": {"official-doc", "product-ui", "official-demo"},
    "price-or-quota": {"official-pricing", "official-doc", "product-ui"},
    "public-statement": {"original-x", "official-x", "official-announcement"},
    "reported-deal": {"company-announcement", "reliable-media"},
    "policy-or-regulation": {"regulator-document", "official-announcement"},
    "security-or-research": {"primary-report", "party-statement"},
    "process-or-result": {"product-ui", "screen-recording", "official-demo"},
    "context": {
        "official-announcement", "official-doc", "official-x", "original-x",
        "official-model-card", "official-repository", "product-ui", "official-demo",
        "official-benchmark", "trusted-benchmark", "official-pricing",
        "company-announcement", "reliable-media", "regulator-document",
        "primary-report", "party-statement", "screen-recording",
    },
}
FALLBACK_SOURCE_ROLES = {"reliable-media", "trusted-benchmark"}
LEAN_VISUAL_SOURCE_TYPES = {
    "x-post", "x-post-image", "official-article", "hf-page", "hf-image",
}
LEAN_TEXT_SOURCE_TYPES = {"x-post", "official-article", "hf-page"}
RICH_MEDIA_VISUAL_SOURCE_TYPES = LEAN_VISUAL_SOURCE_TYPES | {
    "x-post-video", "official-video", "hf-video",
}
VIDEO_VISUAL_SOURCE_TYPES = {"x-post-video", "official-video", "hf-video"}
CONTENT_KINDS = {"text", "chart", "table", "visual", "video"}
CHART_TABLE_TEXT_KEYWORDS = (
    "chart", "table", "leaderboard", "matrix",
    "柱状", "折线", "曲线", "坐标", "图例", "表格", "榜单", "对比表",
    "数据表", "基准表", "折线图", "柱状图",
)
CHART_TABLE_ASSET_HINTS = (
    "chart", "table", "bar", "line", "leaderboard", "matrix", "compar",
)
CHART_CONTEXT_KEYWORDS = ("模块", "曲线", "坐标", "图例", "榜单", "结果页", "图表")
VIDEO_USAGE_PERIODS = {"opening", "middle", "ending"}
MAX_VIDEO_BLOCKS = 2
MIN_BROWSER_CAPTURE_DPR = 2.0
MAX_TEXT_EVIDENCE_RENDER_SCALE = 0.85


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def raster_dimensions(path: Path) -> tuple[int, int]:
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
    except Exception as error:
        raise ValueError(f"not a readable raster image: {error}") from error
    if width <= 0 or height <= 0:
        raise ValueError("image dimensions must be positive")
    return int(width), int(height)


def validate_capture_sidecar(
    media: dict[str, Any],
    episode_dir: Path | None,
    asset_path: Path,
    dimensions: tuple[int, int],
    prefix: str,
    errors: list[str],
) -> None:
    metadata_asset = str(media.get("captureMetadataAsset", "")).replace("\\", "/")
    if not metadata_asset:
        errors.append(f"{prefix} browser element screenshot needs captureMetadataAsset.")
        return
    relative = Path(metadata_asset)
    if relative.is_absolute() or ".." in relative.parts or relative.parts[0] != "assets":
        errors.append(f"{prefix} captureMetadataAsset must stay under public/assets.")
        return
    metadata_path = (
        episode_dir / "public" / relative
        if episode_dir is not None
        else asset_path.with_name(relative.name)
    )
    if not metadata_path.is_file():
        errors.append(f"{prefix} is missing capture metadata: {metadata_asset}")
        return
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"{prefix} capture metadata is unreadable: {error}")
        return
    if str(metadata.get("captureMethod", "")) != "browser-element-screenshot":
        errors.append(f"{prefix} capture metadata must prove an element screenshot.")
    if str(metadata.get("url", "")) != str(media.get("captureUrl", "")):
        errors.append(f"{prefix} capture metadata URL does not match captureUrl.")
    try:
        dpr = float(metadata.get("deviceScaleFactor", 0))
    except (TypeError, ValueError):
        dpr = 0
    if dpr < MIN_BROWSER_CAPTURE_DPR:
        errors.append(
            f"{prefix} browser screenshot DPR is {dpr:g}; capture directly at DPR >= {MIN_BROWSER_CAPTURE_DPR:g}."
        )
    if metadata.get("captureMode") != "element":
        errors.append(f"{prefix} capture metadata must use captureMode='element'.")
    output_pixels = metadata.get("outputPixels")
    try:
        metadata_dimensions = (
            int(output_pixels.get("width", 0) or 0),
            int(output_pixels.get("height", 0) or 0),
        ) if isinstance(output_pixels, dict) else (0, 0)
    except (TypeError, ValueError):
        metadata_dimensions = (0, 0)
    lineage = media.get("cropLineage")
    expected_dimensions = (lineage.get("sourceWidth"), lineage.get("sourceHeight")) if isinstance(lineage, dict) else dimensions
    if metadata_dimensions != expected_dimensions:
        errors.append(f"{prefix} capture metadata dimensions do not match the PNG.")
    try:
        post_scale = float(metadata.get("postCaptureScale", 0))
    except (TypeError, ValueError):
        post_scale = 0
    if not 0 < post_scale <= 1:
        errors.append(f"{prefix} capture metadata shows invalid post-capture scaling.")
    try:
        declared_scale = float(media.get("postCaptureScale", 0))
    except (TypeError, ValueError):
        declared_scale = 0
    if not 0 < declared_scale <= 1:
        errors.append(f"{prefix} postCaptureScale must be in (0, 1]; enlarging evidence is forbidden.")
    elif abs(declared_scale - post_scale) > 1e-9:
        errors.append(
            f"{prefix} postCaptureScale {declared_scale:g} disagrees with capture "
            f"metadata {post_scale:g}; record the real scaling instead of editing it."
        )


def validate_content_completeness(
    media: dict[str, Any], prefix: str, errors: list[str]
) -> None:
    content_kind = str(media.get("contentKind", ""))
    if content_kind not in CONTENT_KINDS:
        errors.append(
            f"{prefix} contentKind must be one of: {', '.join(sorted(CONTENT_KINDS))}."
        )
        return
    if content_kind not in {"chart", "table"}:
        return
    if media.get("scroll") or media.get("focusPush") or media.get("camera"):
        errors.append(f"{prefix} chart/table must stay stable; emphasize with callouts instead of pan/zoom.")
    review = media.get("completenessReview")
    if not isinstance(review, dict) or review.get("status") != "passed":
        errors.append(f"{prefix} {content_kind} needs a passed completenessReview.")
        return
    if scoped(media) and (media.get('evidenceView') or {}).get('mode') == 'detail':
        if review.get('claimContextComplete') is not True:
            errors.append(f'{prefix} detail must preserve the complete claim context, including applicable labels, units and qualifiers.')
        return
    if review.get("allContentEdgesVisible") is not True:
        errors.append(f"{prefix} {content_kind} must show all four content edges.")
    if review.get("titleOrIdentityVisible") is not True:
        errors.append(f"{prefix} {content_kind} must retain its title or source identity.")
    if content_kind == "chart" and review.get("axesAndLegendVisibleOrNotApplicable") is not True:
        errors.append(f"{prefix} chart must retain complete axes and legend when applicable.")
    if content_kind == "table" and review.get("headerAndLastRowVisible") is not True:
        errors.append(f"{prefix} table must show both its header and final row.")
    # Blank-margin crops are verified against parent pixels in validate_crop_lineage.


def validate_content_kind_consistency(
    media: dict[str, Any], prefix: str, errors: list[str]
) -> None:
    """A chart/table mislabeled as text/visual would bypass completenessReview.

    Comparison visuals and frames described with chart/table language must declare
    contentKind chart/table so the four-edge/axes/legend/header gate applies.
    """
    if str(media.get("kind", "")) != "image":
        return
    visual_type = str(media.get("visualSourceType", ""))
    if visual_type not in {"official-article", "hf-image"}:
        return
    content_kind = str(media.get("contentKind", ""))
    if content_kind in {"chart", "table", "video"}:
        return
    if content_kind not in {"text", "visual"}:
        return
    if str(media.get("role", "")) == "comparison":
        errors.append(
            f"{prefix} role=comparison on {visual_type} must declare contentKind "
            "chart/table with a passed completenessReview, not text/visual."
        )
        return
    haystack = (
        str(media.get("whyThisFrame", "")) + " " + str(media.get("asset", ""))
    ).lower()
    if any(keyword in haystack for keyword in CHART_TABLE_TEXT_KEYWORDS):
        errors.append(
            f"{prefix} describes a chart/table but declares contentKind={content_kind!r}; "
            "declare chart/table with a passed completenessReview."
        )
        return
    if any(hint in str(media.get("asset", "")).lower() for hint in CHART_TABLE_ASSET_HINTS):
        errors.append(
            f"{prefix} asset name suggests a chart/table but declares "
            f"contentKind={content_kind!r}; declare chart/table with a passed completenessReview."
        )
        return
    if "%" in str(media.get("whyThisFrame", "")) and any(
        keyword in str(media.get("whyThisFrame", "")) for keyword in CHART_CONTEXT_KEYWORDS
    ):
        errors.append(
            f"{prefix} cites measured percentages from a results module but declares "
            f"contentKind={content_kind!r}; declare chart/table with a passed completenessReview."
        )


def validate_video_usage_sequence(    media_sequence: list[dict[str, Any]], errors: list[str], policy_version: int = 4
) -> dict[str, Any]:
    video_entries = [item for item in media_sequence if item.get("kind") == "video"]
    video_blocks = 0
    previous_kind = ""
    for item in media_sequence:
        kind = str(item.get("kind", ""))
        if kind == "video" and previous_kind != "video":
            video_blocks += 1
        previous_kind = kind
    if policy_version < 5 and video_blocks > MAX_VIDEO_BLOCKS:
        errors.append(
            f"Visual sequence has {video_blocks} separate video blocks; use at most {MAX_VIDEO_BLOCKS} so images and videos do not alternate repeatedly."
        )
    uses: dict[str, list[str]] = {}
    for item in video_entries:
        asset = str(item.get("asset", ""))
        period = str(item.get("usagePeriod", ""))
        if period not in VIDEO_USAGE_PERIODS:
            errors.append(
                f"Video {asset or '<missing>'} needs usagePeriod opening/middle/ending."
            )
        uses.setdefault(asset, []).append(period)
    for asset, periods in uses.items():
        if policy_version < 5 and len(periods) > 2:
            errors.append(f"Video {asset} is used {len(periods)} times; one video may appear at most twice.")
        if policy_version < 5 and len(periods) == 2 and len(set(periods)) != 2:
            errors.append(
                f"Video {asset} is reused in the same time period; its two uses must belong to different periods."
            )
    return {
        "videoUses": len(video_entries),
        "videoBlocks": video_blocks,
        "reusedVideos": sorted(asset for asset, periods in uses.items() if len(periods) == 2),
    }


def camera_is_dynamic(camera: object) -> bool:
    if not isinstance(camera, dict) or not camera:
        return False
    pairs = (
        (camera.get("fromScale", 1), camera.get("toScale", camera.get("fromScale", 1))),
        (camera.get("fromX", 0), camera.get("toX", camera.get("fromX", 0))),
        (camera.get("fromY", 0), camera.get("toY", camera.get("fromY", 0))),
    )
    try:
        return any(abs(float(start) - float(end)) > 1e-6 for start, end in pairs)
    except (TypeError, ValueError):
        return True


def validate_motion_policy(
    media: dict[str, Any], kind: str, prefix: str, errors: list[str]
) -> None:
    camera = media.get("camera")
    if not camera_is_dynamic(camera):
        return
    readability = media.get("readability")
    readability_mode = (
        str(readability.get("mode", "")) if isinstance(readability, dict) else ""
    )
    if kind == "image" and readability_mode == "text":
        errors.append(
            f"{prefix} text evidence must stay static; crop/center it or use a factual scroll "
            "instead of camera zoom/pan."
        )
        return
    if not isinstance(camera, dict):
        errors.append(f"{prefix} camera must be an object.")
        return
    try:
        from_scale = float(camera.get("fromScale", 1))
        to_scale = float(camera.get("toScale", from_scale))
        coordinates = [
            float(camera.get("fromX", 0)),
            float(camera.get("toX", camera.get("fromX", 0))),
            float(camera.get("fromY", 0)),
            float(camera.get("toY", camera.get("fromY", 0))),
        ]
    except (TypeError, ValueError):
        errors.append(f"{prefix} camera contains non-numeric values.")
        return
    if min(from_scale, to_scale) < 1.0 or max(from_scale, to_scale) > MAX_VISUAL_IMAGE_SCALE:
        errors.append(
            f"{prefix} camera scale must stay within 1.00..{MAX_VISUAL_IMAGE_SCALE:.2f}; "
            "do not zoom until evidence edges disappear."
        )
    if max(abs(value) for value in coordinates) > MAX_VISUAL_IMAGE_TRANSLATION_PX:
        errors.append(
            f"{prefix} camera translation must stay within "
            f"±{MAX_VISUAL_IMAGE_TRANSLATION_PX:.0f}px."
        )


def detected_content_bounds(path: Path) -> tuple[float, float, float, float, float] | None:
    """Return normalized left/right/width/top/bottom active-pixel bounds.

    This intentionally measures pixel occupancy rather than reading text. It catches a
    browser viewport where a narrow X post sits on the left and the rest is blank.
    """

    try:
        from PIL import Image

        with Image.open(path) as source:
            image = source.convert("RGB")
            if image.width > 600:
                target_height = max(1, round(image.height * 600 / image.width))
                image = image.resize((600, target_height))
            width, height = image.size
            pixels = image.load()
            histogram = image.histogram()
            background = []
            for channel in range(3):
                channel_histogram = histogram[channel * 256 : (channel + 1) * 256]
                background.append(max(range(256), key=channel_histogram.__getitem__))
            edge_guard = max(2, round(width * 0.02))
            minimum_active = max(3, round(height * 0.025))
            active_columns: list[int] = []
            for x in range(edge_guard, width - edge_guard):
                active = 0
                for y in range(height):
                    pixel = pixels[x, y]
                    if max(abs(pixel[channel] - background[channel]) for channel in range(3)) >= 28:
                        active += 1
                if active >= minimum_active:
                    active_columns.append(x)
            if not active_columns:
                return None
            minimum_active_row = max(3, round(width * 0.015))
            active_rows: list[int] = []
            for y in range(height):
                active = 0
                for x in range(width):
                    pixel = pixels[x, y]
                    if max(abs(pixel[channel] - background[channel]) for channel in range(3)) >= 28:
                        active += 1
                if active >= minimum_active_row:
                    active_rows.append(y)
            if not active_rows:
                return None
            left = min(active_columns) / width
            right = (max(active_columns) + 1) / width
            top = min(active_rows) / height
            bottom = (max(active_rows) + 1) / height
            return left, right, right - left, top, bottom
    except Exception:
        return None


def validate_x_subject_occupancy(
    media: dict[str, Any], asset_path: Path, prefix: str, errors: list[str], presentation: int = 1
) -> None:
    from scroll_reading import has_reading_column
    if str(media.get("assetKind", "")) != "x-screenshot" or not asset_path.is_file() or has_overview_push(media) or has_reading_column(media) or (presentation >= 11 and media.get('readFocus')):
        return
    bounds = detected_content_bounds(asset_path)
    if bounds is None:
        errors.append(f"{prefix} X screenshot subject occupancy could not be measured.")
        return
    left, right, width_ratio, _top, bottom = bounds
    center = (left + right) / 2
    if width_ratio < MIN_X_SUBJECT_WIDTH_RATIO or not MIN_X_SUBJECT_CENTER <= center <= MAX_X_SUBJECT_CENTER:
        errors.append(
            f"{prefix} X post occupies only {width_ratio:.0%} of image width at center {center:.2f}; "
            "save the full capture, crop out unused browser canvas, and center the post before rendering."
        )
    if 1 - bottom > MAX_X_BOTTOM_WHITESPACE_RATIO:
        errors.append(
            f"{prefix} X screenshot leaves {1 - bottom:.0%} unused space below the last visible "
            "post/comment; crop immediately after the last relevant comment."
        )
    try:
        image_width, image_height = raster_dimensions(asset_path)
        stage_width, stage_height = stage_dimensions(presentation)
        contain_scale = min(
            stage_width / image_width,
            stage_height / image_height,
        )
        # A factual scroll fills the stage width; only a contained still shrinks.
        if isinstance(media.get("scroll"), dict) and media["scroll"]:
            contain_scale = stage_width / image_width
        rendered_width = image_width * contain_scale
        minimum_width = minimum_reading_width(stage_width, presentation)
        if rendered_width < minimum_width:
            errors.append(
                f"{prefix} X post would display at only {rendered_width:.0f}px wide (minimum {minimum_width:.0f}px). "
                "split the long post into context and fact crops instead of showing tiny text."
            )
    except ValueError as error:
        errors.append(f"{prefix} X screenshot dimensions could not be measured: {error}")


def validate_annotation_review(
    media: dict[str, Any], asset_path: Path, prefix: str, errors: list[str], *, strict: bool = False
) -> None:
    callouts = media.get("callouts")
    if not isinstance(callouts, list) or not callouts:
        return
    review = media.get("annotationReview")
    if not isinstance(review, dict):
        errors.append(
            f"{prefix} has callouts without annotationReview; omit the callouts when coordinates "
            "have not been verified in a rendered frame."
        )
        return
    if review.get("status") != "passed":
        errors.append(f"{prefix} annotationReview.status must be passed.")
    if review.get("coordinatesCheckedInRenderedFrame") is not True:
        errors.append(f"{prefix} annotation coordinates were not checked in a rendered frame.")
    if review.get("targetTextVisible") is not True:
        errors.append(f"{prefix} annotation target text is not confirmed visible.")
    if strict:
        if review.get("doesNotCoverText") is not True:
            errors.append(f"{prefix} annotation is not confirmed clear of readable text.")
        if review.get("doesNotPointToWhitespace") is not True:
            errors.append(f"{prefix} annotation is not confirmed to avoid blank/irrelevant space.")
        if review.get("fullShapeVisible") is not True:
            errors.append(f"{prefix} annotation is not confirmed complete in the rendered frame.")
    if not str(review.get("verifiedAt", "")).strip():
        errors.append(f"{prefix} annotationReview.verifiedAt is required.")
    if asset_path.is_file() and str(review.get("assetSha256", "")).upper() != sha256(asset_path):
        errors.append(f"{prefix} annotationReview.assetSha256 is stale or mismatched.")


def validate_evidence_use(media: dict[str, Any], prefix: str, errors: list[str]) -> None:
    use = media.get("evidenceUse")
    if not isinstance(use, dict):
        errors.append(f"{prefix} must include evidenceUse selection metadata.")
        return
    fact_type = str(use.get("factType", ""))
    source_role = str(use.get("sourceRole", ""))
    if fact_type not in FACT_SOURCE_ROUTES:
        errors.append(f"{prefix} evidenceUse.factType is invalid: {fact_type}")
    elif source_role not in FACT_SOURCE_ROUTES[fact_type]:
        allowed = ", ".join(sorted(FACT_SOURCE_ROUTES[fact_type]))
        errors.append(
            f"{prefix} sourceRole {source_role!r} is not preferred for {fact_type}; use one of: {allowed}"
        )
    if use.get("preferredSourceChecked") is not True:
        errors.append(f"{prefix} must explicitly confirm preferredSourceChecked.")
    if not str(use.get("selectionReason", "")).strip():
        errors.append(f"{prefix} evidenceUse.selectionReason is required.")
    if source_role in FALLBACK_SOURCE_ROLES and not str(use.get("fallbackReason", "")).strip():
        errors.append(f"{prefix} fallback sourceRole {source_role!r} needs fallbackReason.")
    asset_kind = str(media.get("assetKind", ""))
    if source_role in {"official-x", "original-x"} and asset_kind != "x-screenshot":
        errors.append(f"{prefix} X evidence must use assetKind='x-screenshot'.")
    if source_role in {"official-x", "original-x"}:
        hostname = (urlparse(str(media.get("captureUrl", ""))).hostname or "").lower()
        if hostname not in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}:
            errors.append(f"{prefix} X sourceRole must point to the original X/Twitter page.")
    if source_role in {"official-benchmark", "trusted-benchmark"} and asset_kind not in {
        "official-chart", "model-card", "official-screenshot",
    }:
        errors.append(f"{prefix} benchmark evidence must be a real chart/model-card screenshot.")


def validate_translation_strategy(media: dict[str, Any], prefix: str, errors: list[str]) -> None:
    mode = str(media.get("translationMode", ""))
    strategy = str(media.get("translationStrategy", ""))
    if strategy not in ALLOWED_TRANSLATION_STRATEGIES:
        errors.append(f"{prefix} has invalid translationStrategy: {strategy}")
        return
    if strategy not in TRANSLATION_MODE_STRATEGIES.get(mode, set()):
        errors.append(f"{prefix} translationMode and translationStrategy disagree.")


def validate_translation_review(media: dict[str, Any], prefix: str, errors: list[str]) -> None:
    if str(media.get("kind", "")) != "image" or str(media.get("assetKind", "")) not in {
        "x-screenshot", "news-screenshot", "official-screenshot", "product-ui",
        "model-card", "official-chart",
    }:
        return
    review = media.get("translationReview")
    if not isinstance(review, dict):
        errors.append(f"{prefix} text evidence requires translationReview.")
        return
    language = str(review.get("sourceLanguage", "")).strip().lower()
    if not language:
        errors.append(f"{prefix} translationReview.sourceLanguage is required.")
    for field in (
        "nativeChinesePageChecked", "xNativeTranslationChecked",
        "browserTranslationChecked", "usedAvailableTranslation", "visibleChinese",
    ):
        if not isinstance(review.get(field), bool):
            errors.append(f"{prefix} translationReview.{field} must be boolean.")
    asset_kind = str(media.get("assetKind", ""))
    if asset_kind == "x-screenshot" and review.get("xNativeTranslationChecked") is not True:
        errors.append(f"{prefix} X evidence must check X's own display translation first.")
    if asset_kind != "x-screenshot" and review.get("nativeChinesePageChecked") is not True:
        errors.append(f"{prefix} webpage evidence must check the site's native Chinese/same-page translation.")
    available = str(review.get("availableMethod", ""))
    allowed_available = {
        "native-chinese", "same-page-translation", "x-native-translation",
        "browser-translation", "none",
    }
    if available not in allowed_available:
        errors.append(f"{prefix} translationReview.availableMethod is invalid: {available!r}.")
        return
    mode = str(media.get("translationMode", ""))
    strategy = str(media.get("translationStrategy", ""))
    if language in {"zh", "zh-cn", "zh-hans"}:
        if review.get("visibleChinese") is not True:
            errors.append(f"{prefix} Chinese source must visibly show Chinese text.")
        return
    if available in {"browser-translation", "none"} and review.get("browserTranslationChecked") is not True:
        errors.append(f"{prefix} must check browser translation after native/page translation is unavailable.")
    if available == "none":
        if mode != "original" or strategy != "keep-original-explain-in-narration":
            errors.append(f"{prefix} no-translation fallback must be recorded as original evidence.")
        if not str(review.get("fallbackReason", "")).strip():
            errors.append(f"{prefix} unavailable translation needs a concrete fallbackReason.")
        if review.get("usedAvailableTranslation") is not False:
            errors.append(f"{prefix} usedAvailableTranslation must be false when none is available.")
    else:
        if review.get("usedAvailableTranslation") is not True or review.get("visibleChinese") is not True:
            errors.append(f"{prefix} an available page/X translation must be used and visible in the screenshot.")
        if mode == "original" or strategy != available:
            errors.append(f"{prefix} translation metadata says {available!r} is available but the asset did not use it.")


def validate_framing_review(media: dict[str, Any], prefix: str, errors: list[str]) -> None:
    if str(media.get("kind", "")) != "image":
        return
    review = media.get("framingReview")
    if not isinstance(review, dict):
        errors.append(f"{prefix} image evidence requires framingReview.")
        return
    if not str(review.get("subjectType", "")).strip():
        errors.append(f"{prefix} framingReview.subjectType is required.")
    bounds = review.get("subjectBounds")
    if not isinstance(bounds, dict):
        errors.append(f"{prefix} framingReview.subjectBounds is required.")
    else:
        values: dict[str, float] = {}
        for name in ("x", "y", "width", "height"):
            if not is_number(bounds.get(name)):
                errors.append(f"{prefix} framingReview.subjectBounds.{name} must be numeric.")
            else:
                values[name] = float(bounds[name])
        if len(values) == 4:
            x, y, width, height = values["x"], values["y"], values["width"], values["height"]
            if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > 1 or y + height > 1:
                errors.append(f"{prefix} framingReview.subjectBounds must stay inside normalized source coordinates.")
            center = x + width / 2
            if not MIN_SUBJECT_CENTER <= center <= MAX_SUBJECT_CENTER:
                errors.append(
                    f"{prefix} evidence subject is centered at {center:.2f}; crop it so the narrated subject sits near 0.50."
                )
            if str(media.get("assetKind", "")) == "x-screenshot" and width < MIN_X_SUBJECT_METADATA_WIDTH:
                errors.append(f"{prefix} X post/thread subject is too narrow within its crop ({width:.0%}).")
    for field in (
        "centeredInRenderedFrame", "noExcessSideWhitespace", "noExcessBottomWhitespace",
        "sourceResolutionAdequate",
    ):
        if review.get(field) is not True:
            errors.append(f"{prefix} framingReview.{field} must be true.")
    if str(media.get("assetKind", "")) == "x-screenshot":
        if review.get("cropEndsAfterLastRelevantComment") is not True:
            errors.append(f"{prefix} X crop must end immediately after the last relevant comment.")
        comments_included = review.get("commentsIncluded")
        comment_count = review.get("relevantCommentCount")
        if not isinstance(comments_included, bool):
            errors.append(f"{prefix} framingReview.commentsIncluded must be boolean.")
        if not isinstance(comment_count, int) or isinstance(comment_count, bool) or comment_count < 0:
            errors.append(f"{prefix} framingReview.relevantCommentCount must be a non-negative integer.")
        elif comments_included:
            if comment_count < 1 or not str(review.get("commentsSelectionReason", "")).strip():
                errors.append(f"{prefix} included comments need a count and fact-relevance reason.")
        elif comment_count != 0:
            errors.append(f"{prefix} relevantCommentCount must be 0 when commentsIncluded is false.")


def validate_crop_lineage(
    media: dict[str, Any], episode_dir: Path, asset_path: Path,
    actual_size: tuple[int, int], prefix: str, errors: list[str],
) -> None:
    lineage = media.get("cropLineage")
    if not isinstance(lineage, dict):
        errors.append(f"{prefix} crop presentation requires cropLineage.")
        return
    parent_asset = str(lineage.get("derivedFromAsset", "")).replace("\\", "/")
    parent_relative = Path(parent_asset)
    if (
        not parent_asset or parent_asset.startswith("/") or ".." in parent_relative.parts
        or parent_asset == str(media.get("asset", "")).replace("\\", "/")
    ):
        errors.append(f"{prefix} cropLineage.derivedFromAsset is unsafe or not a parent asset.")
        return
    parent_path = episode_dir / "public" / parent_relative
    if not parent_path.is_file():
        errors.append(f"{prefix} crop parent is missing: {parent_asset}")
        return
    try:
        parent_width, parent_height = raster_dimensions(parent_path)
    except ValueError as error:
        errors.append(f"{prefix} crop parent {parent_asset}: {error}")
        return
    if lineage.get("sourceWidth") != parent_width or lineage.get("sourceHeight") != parent_height:
        errors.append(f"{prefix} cropLineage parent dimensions do not match the parent image.")
    if str(lineage.get("sourceSha256", "")).upper() != sha256(parent_path):
        errors.append(f"{prefix} cropLineage sourceSha256 does not match its parent.")
    crop = lineage.get("crop")
    if not isinstance(crop, dict):
        errors.append(f"{prefix} cropLineage.crop is required.")
        return
    values: dict[str, int] = {}
    for key in ("x", "y", "width", "height"):
        value = crop.get(key)
        if not isinstance(value, int) or isinstance(value, bool):
            errors.append(f"{prefix} cropLineage.crop.{key} must be an integer pixel value.")
        else:
            values[key] = value
    if len(values) != 4:
        return
    x, y, width, height = values["x"], values["y"], values["width"], values["height"]
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        errors.append(f"{prefix} crop rectangle must be positive and inside the parent.")
    elif x + width > parent_width or y + height > parent_height:
        errors.append(f"{prefix} crop rectangle extends beyond the parent image.")
    if actual_size != (width, height):
        errors.append(
            f"{prefix} crop asset is {actual_size[0]}x{actual_size[1]}, expected {width}x{height}."
        )
    if str(lineage.get("cropSha256", "")).upper() != sha256(asset_path):
        errors.append(f"{prefix} cropLineage cropSha256 does not match the crop asset.")
    if media.get("contentKind") in {"chart", "table"} and (not scoped(media) or lineage.get('cropPolicy') == 'blank-margins-only'):
        from chart_whitespace import validate_blank_crop
        try:
            validate_blank_crop(parent_path, asset_path, (x, y, x + width, y + height))
        except (ValueError, OSError) as error:
            errors.append(f"{prefix} chart/table blank-margin crop: {error}")


def validate_readability(
    media: dict[str, Any], episode_dir: Path, asset_path: Path,
    kind: str, prefix: str, errors: list[str],
) -> tuple[int, int] | None:
    review = media.get("readability")
    if not isinstance(review, dict):
        errors.append(f"{prefix} must include readability metadata.")
        return None
    mode = str(review.get("mode", ""))
    presentation = str(review.get("presentation", ""))
    allowed_presentations = {"static", "crop", "scroll", "video"}
    if mode not in {"text", "visual"}:
        errors.append(f"{prefix} readability.mode must be text or visual.")
    if presentation not in allowed_presentations:
        errors.append(f"{prefix} readability.presentation is invalid: {presentation}")
    if review.get("contextVisible") is not True or review.get("identityVisible") is not True:
        errors.append(f"{prefix} must keep both source identity and fact context visible.")
    if kind == "image" and presentation == "video":
        errors.append(f"{prefix} image evidence cannot use video presentation.")
    if kind == "video" and presentation != "video":
        errors.append(f"{prefix} video evidence must use video presentation.")
    actual_size: tuple[int, int] | None = None
    if kind == "image" and asset_path.is_file():
        try:
            actual_size = raster_dimensions(asset_path)
        except ValueError as error:
            errors.append(f"{prefix}: {error}")
            return None
        declared_width = media.get("imageWidth")
        declared_height = media.get("imageHeight")
        if declared_width is not None:
            try:
                width_matches = int(declared_width) == actual_size[0]
            except (TypeError, ValueError):
                width_matches = False
            if not width_matches:
                errors.append(f"{prefix} imageWidth does not match the raster.")
        if declared_height is not None:
            try:
                height_matches = int(declared_height) == actual_size[1]
            except (TypeError, ValueError):
                height_matches = False
            if not height_matches:
                errors.append(f"{prefix} imageHeight does not match the raster.")
        if presentation == "crop" or media.get("cropLineage"):
            validate_crop_lineage(media, episode_dir, asset_path, actual_size, prefix, errors)
        if presentation == "scroll":
            scroll = media.get("scroll")
            if not isinstance(scroll, dict):
                errors.append(f"{prefix} scroll presentation requires a scroll object.")
            else:
                start = scroll.get("from")
                end = scroll.get("to")
                if not is_number(start) or not is_number(end) or not 0 <= float(start) <= float(end) <= 1:
                    errors.append(f"{prefix} scroll must satisfy 0 <= from <= to <= 1; equal endpoints hold the same reading viewport.")
                display_height = EVIDENCE_STAGE_WIDTH * actual_size[1] / actual_size[0]
                if display_height <= EVIDENCE_STAGE_HEIGHT + 24:
                    errors.append(f"{prefix} scroll image is not tall enough for a meaningful pan.")
        elif media.get("scroll") is not None:
            errors.append(f"{prefix} has scroll data but readability.presentation is not scroll.")
    if mode == "text":
        if not str(review.get("targetText", "")).strip():
            errors.append(f"{prefix} text readability requires targetText.")
        if kind == "image" and actual_size:
            source_text_height = review.get("sourceTextHeightPx")
            if not is_number(source_text_height) or float(source_text_height) <= 0:
                errors.append(f"{prefix} text readability requires positive sourceTextHeightPx.")
            else:
                if presentation == "scroll":
                    scale = EVIDENCE_STAGE_WIDTH / actual_size[0]
                else:
                    scale = min(
                        EVIDENCE_STAGE_WIDTH / actual_size[0],
                        EVIDENCE_STAGE_HEIGHT / actual_size[1],
                    )
                rendered_height = float(source_text_height) * scale
                if rendered_height < MIN_RENDERED_TEXT_HEIGHT_PX and not scoped(media):
                    errors.append(
                        f"{prefix} target text renders at about {rendered_height:.1f}px; "
                        f"minimum is {MIN_RENDERED_TEXT_HEIGHT_PX:.0f}px. Crop, split, or scroll it."
                    )
        elif kind == "video":
            rendered_height = review.get("renderedTextHeightPx")
            if not is_number(rendered_height) or float(rendered_height) < MIN_RENDERED_TEXT_HEIGHT_PX:
                errors.append(
                    f"{prefix} text video needs measured renderedTextHeightPx >= "
                    f"{MIN_RENDERED_TEXT_HEIGHT_PX:.0f}."
                )
    return actual_size


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("evidence_topic_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_lean_visual_source(
    media: dict[str, Any],
    source: dict[str, Any] | None,
    asset_path: Path,
    prefix: str,
    errors: list[str],
    policy_version: int = LEAN_EVIDENCE_POLICY_VERSION,
    episode_dir: Path | None = None,
    presentation: int = 1,
) -> None:
    """Validate the compact evidence contract used by policy v3/v4 episodes."""

    if media.get('captureMethod') == SELECTED_X_METHOD:
        if episode_dir is None:
            errors.append(f'{prefix}: selected original-post capture requires its episode directory')
        else:
            validate_selected_x_receipt(media,source or {},asset_path,episode_dir/'public',prefix,errors)

    rich_media_policy = policy_version >= EVIDENCE_POLICY_VERSION
    visual_type = str(media.get("visualSourceType", ""))
    allowed_types = (
        RICH_MEDIA_VISUAL_SOURCE_TYPES if rich_media_policy else LEAN_VISUAL_SOURCE_TYPES
    )
    if policy_version >= 5:
        allowed_types = allowed_types | {"official-image", "product-ui", "source-article", "source-image", "source-video", "official-page-recording"}
    if visual_type not in allowed_types:
        errors.append(
            f"{prefix} visualSourceType must be one of: {', '.join(sorted(allowed_types))}."
        )
        return
    expected_asset_kind = {
        "x-post": "x-screenshot",
        "x-post-image": "official-image",
        "official-article": "official-screenshot",
        "hf-page": "model-card",
        "hf-image": "official-image",
        "x-post-video": "official-video-clip",
        "official-video": "official-video-clip",
        "hf-video": "official-video-clip",
        "official-image": "official-image",
        "product-ui": "product-ui",
        "source-article": "news-screenshot",
        "source-image": "source-image",
        "source-video": "source-video-clip",
        "official-page-recording": "official-webpage-recording",
    }[visual_type]
    if policy_version >= 5 and visual_type == 'x-post-video':
        expected_asset_kind = 'source-video-clip'
    if str(media.get("assetKind", "")) != expected_asset_kind:
        errors.append(f"{prefix} assetKind must be {expected_asset_kind!r} for {visual_type}.")
    kind = str(media.get("kind", ""))
    if not rich_media_policy and kind != "image":
        errors.append(f"{prefix} must use a still image; video and screen recording are no longer in the visual workflow.")
    if rich_media_policy:
        expected_kind = "video" if visual_type in VIDEO_VISUAL_SOURCE_TYPES or visual_type in {"source-video", "official-page-recording"} else "image"
        if kind != expected_kind:
            errors.append(f"{prefix} {visual_type} must use kind={expected_kind!r}.")
    if policy_version < 5 and (media.get("camera") or media.get("scroll") or media.get("callouts")):
        errors.append(f"{prefix} must not use camera, scroll, or drawn annotations.")
    fit = media.get("fit", "contain")
    if fit != "contain" and not (presentation >= 5 and fit == "cover"):
        errors.append(f"{prefix} must use fit='contain' so the evidence is not cropped by Remotion.")

    capture_url = str(media.get("captureUrl", ""))
    hostname = (urlparse(capture_url).hostname or "").lower()
    capture_method = str(media.get("captureMethod", ""))
    user_screenshot = policy_version >= 5 and capture_method == "user-supplied-screenshot"
    selected_capture = capture_method==SELECTED_X_METHOD
    if policy_version >= 5 and kind == 'video' and (visual_type == 'x-post-video' or hostname in {'x.com','www.x.com','twitter.com','www.twitter.com','mobile.twitter.com'}):
        from targeted_x import validate_targeted_x
        validate_targeted_x(media, episode_dir, errors, prefix)
    elif policy_version >= 5 and visual_type.startswith("x-post") and not (user_screenshot or selected_capture):
        errors.append(f"{prefix} v5 X evidence must use the user's supplied screenshot; live X capture/download is disabled.")
    if user_screenshot:
        if visual_type not in {"x-post", "source-image"}:
            errors.append(f"{prefix} user screenshot must use visualSourceType=x-post or source-image.")
    elif selected_capture:
        if visual_type!='x-post' or kind!='image':
            errors.append(f'{prefix}: selected original capture must be a real x-post still; attachments use their own media route')
    elif visual_type in {"x-post", "x-post-image"}:
        if hostname not in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}:
            errors.append(f"{prefix} X material must bind to the original X/Twitter post URL.")
        expected_method = (
            "source-download"
            if visual_type == "x-post-image"
            else ("browser-element-screenshot" if rich_media_policy else "browser-screenshot")
        )
        if capture_method != expected_method:
            errors.append(f"{prefix} {visual_type} must use captureMethod={expected_method!r}.")
    elif visual_type in {"hf-page", "hf-image"}:
        if hostname not in {"huggingface.co", "www.huggingface.co"}:
            errors.append(f"{prefix} Hugging Face material must bind to a huggingface.co page URL.")
        expected_method = (
            "source-download"
            if visual_type == "hf-image"
            else ("browser-element-screenshot" if rich_media_policy else "browser-screenshot")
        )
        if capture_method != expected_method:
            errors.append(f"{prefix} {visual_type} must use captureMethod={expected_method!r}.")
    elif visual_type == "official-article":
        expected_method = (
            "browser-element-screenshot" if rich_media_policy else "browser-screenshot"
        )
        if capture_method != expected_method:
            errors.append(
                f"{prefix} official article evidence must use captureMethod={expected_method!r}."
            )
        if not isinstance(source, dict) or source.get("firstParty") is not True:
            errors.append(f"{prefix} official-article must reference a first-party source record.")
    elif visual_type == "x-post-video":
        if hostname not in {"x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"}:
            errors.append(f"{prefix} X video must bind to the original X/Twitter post URL.")
        if capture_method != "source-download":
            errors.append(f"{prefix} X video must be downloaded from the original post.")
    elif visual_type == "hf-video":
        if hostname not in {"huggingface.co", "www.huggingface.co"}:
            errors.append(f"{prefix} Hugging Face video must bind to a huggingface.co page URL.")
        if capture_method != "source-download":
            errors.append(f"{prefix} Hugging Face video must use source-download.")
    elif visual_type == "official-page-recording":
        if capture_method != "screen-recording":
            errors.append(f'{prefix} webpage recording must retain its actual screen-recording method.')
        if not isinstance(source, dict) or source.get('firstParty') is not True:
            errors.append(f'{prefix} official-page-recording requires a first-party source.')
    elif visual_type == "official-video":
        if capture_method != "source-download":
            errors.append(f"{prefix} official video must use source-download.")
        if not isinstance(source, dict) or source.get("firstParty") is not True:
            errors.append(f"{prefix} official-video must reference a first-party source record.")
    elif visual_type in {"official-image", "source-image", "source-video"}:
        supplied_video = (policy_version >= 5 and visual_type == "source-video"
                          and capture_method == "user-provided-reference")
        captured_official_image = (rich_media_policy and visual_type == "official-image"
                                   and capture_method == "browser-element-screenshot")
        if capture_method != "source-download" and not (supplied_video or captured_official_image):
            errors.append(f"{prefix} image/video must retain its original source download.")
        if visual_type == "official-image" and (not isinstance(source, dict) or source.get("firstParty") is not True):
            errors.append(f"{prefix} official-image requires a first-party source.")
    elif visual_type in {"product-ui", "source-article"}:
        if capture_method != "browser-element-screenshot":
            errors.append(f"{prefix} real UI/article requires an actual browser capture.")

    if visual_type == "x-post-image" and media.get("cropLineage") and media.get("contentKind") not in {"chart", "table"}:
        errors.append(f"{prefix} X post attachment must remain the original downloaded image and cannot be cropped again.")

    if rich_media_policy:
        validate_content_completeness(media, prefix, errors)
        validate_content_kind_consistency(media, prefix, errors)
        try:
            post_capture_scale = float(media.get("postCaptureScale", 0))
        except (TypeError, ValueError):
            post_capture_scale = 0
        if not 0 < post_capture_scale <= 1:
            errors.append(f"{prefix} postCaptureScale must be in (0, 1]; enlarging evidence is forbidden.")

    language = str(media.get("sourceLanguage", ""))
    translation = str(media.get("translation", ""))
    if language not in {"zh", "en", "mixed", "visual"}:
        errors.append(f"{prefix} sourceLanguage must be zh/en/mixed/visual.")
    if translation not in {"not-needed", "x-native", "page-native", "browser", "unavailable"}:
        errors.append(f"{prefix} has an invalid translation choice.")
    if not (user_screenshot or selected_capture) and visual_type in LEAN_TEXT_SOURCE_TYPES and language in {"en", "mixed"}:
        if translation == "not-needed":
            errors.append(f"{prefix} English text must use an available X/page/browser translation.")
        if translation == "unavailable" and not str(media.get("translationUnavailableReason", "")).strip():
            errors.append(f"{prefix} unavailable translation needs one concrete reason.")
    if translation == "x-native" and visual_type != "x-post":
        errors.append(f"{prefix} x-native translation is only valid for an X post screenshot.")

    if kind == "image" and asset_path.is_file():
        try:
            width, height = raster_dimensions(asset_path)
            if not rich_media_policy and (width < 900 or height < 500):
                errors.append(
                    f"{prefix} source image is only {width}x{height}; use a clearer capture at least 900px wide and 500px high."
                )
            if rich_media_policy:
                stage_width, stage_height = stage_dimensions(presentation)
                rendered_scale = min(
                    stage_width / width,
                    stage_height / height,
                )
                content_kind = str(media.get("contentKind", ""))
                maximum_scale = 1.0 if user_screenshot else MAX_TEXT_EVIDENCE_RENDER_SCALE
                if (
                    content_kind in {"text", "chart", "table"}
                    and not (scoped(media) or has_overview_push(media))
                    and rendered_scale > maximum_scale
                ):
                    remedy = (
                        "use a clearer supplied original or another relevant real source; do not upscale or request a new X visit"
                        if user_screenshot else "recapture at higher native resolution"
                    )
                    errors.append(f"{prefix} would render at {rendered_scale:.2f}x from a {width}x{height} source; {remedy} (maximum {maximum_scale:.2f}x).")
                if content_kind in {"text", "chart", "table"}:
                    rendered_width = width * rendered_scale
                    minimum_width = minimum_reading_width(stage_width, presentation)
                    if rendered_width < minimum_width and not (scoped(media) or has_overview_push(media)):
                        errors.append(
                            f"{prefix} would display at only {rendered_width:.0f}px wide (minimum {minimum_width:.0f}px). "
                            "Capture a complete content module with readable text and all relevant chart or table edges."
                        )
                if capture_method == "browser-element-screenshot":
                    if asset_path.suffix.lower() != ".png":
                        errors.append(f"{prefix} browser text evidence must be a lossless PNG.")
                    validate_capture_sidecar(
                        media,
                        episode_dir,
                        asset_path,
                        (width, height),
                        prefix,
                        errors,
                    )
            for key, actual in (("imageWidth", width), ("imageHeight", height)):
                declared = media.get(key)
                if declared is not None and int(declared) != actual:
                    errors.append(f"{prefix} {key} does not match the raster.")
        except (TypeError, ValueError) as error:
            errors.append(f"{prefix} image dimensions could not be verified: {error}")
    if visual_type == "x-post":
        validate_x_subject_occupancy(media, asset_path, prefix, errors, presentation)


def validate_episode(episode_dir: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    content = load_content(episode_dir / "script" / "content.py")
    cues = list(getattr(content, "CUE_DEFS", []))
    sources = list(getattr(content, "SOURCES", []))
    declared_policy = getattr(content, "EVIDENCE_POLICY_VERSION", None)
    try:
        policy_version = int(declared_policy) if declared_policy is not None else 0
    except (TypeError, ValueError):
        policy_version = 0
        errors.append("EVIDENCE_POLICY_VERSION must be an integer.")
    if declared_policy is None and episode_dir.name >= STRICT_EVIDENCE_POLICY_START_DATE:
        errors.append(
            "EVIDENCE_POLICY_VERSION is missing; current episodes may not silently fall back "
            "to the legacy camera/callout quota rules."
        )
    supported_policy_versions = {
        1,
        LEGACY_EVIDENCE_POLICY_VERSION,
        LEAN_EVIDENCE_POLICY_VERSION,
        EVIDENCE_POLICY_VERSION,
        5,
    }
    if policy_version not in supported_policy_versions:
        errors.append(
            f"Unsupported EVIDENCE_POLICY_VERSION {policy_version}; expected one of "
            f"{', '.join(str(value) for value in sorted(supported_policy_versions))}."
        )
    if episode_dir.name >= "2026-09-20":
        if policy_version != 5: errors.append("Episodes on or after 2026-09-20 require EVIDENCE_POLICY_VERSION=5.")
    elif episode_dir.name >= RICH_MEDIA_POLICY_START_DATE:
        if policy_version != EVIDENCE_POLICY_VERSION:
            errors.append(
                f"Episodes on or after {RICH_MEDIA_POLICY_START_DATE} must use "
                f"EVIDENCE_POLICY_VERSION={EVIDENCE_POLICY_VERSION}."
            )
    elif episode_dir.name >= LEAN_EVIDENCE_POLICY_START_DATE:
        if policy_version != LEAN_EVIDENCE_POLICY_VERSION:
            errors.append(
                f"Episodes on or after {LEAN_EVIDENCE_POLICY_START_DATE} must use "
                f"EVIDENCE_POLICY_VERSION={LEAN_EVIDENCE_POLICY_VERSION}."
            )
    elif episode_dir.name >= STRICT_EVIDENCE_POLICY_START_DATE:
        if policy_version != LEGACY_EVIDENCE_POLICY_VERSION:
            errors.append(
                f"Episodes on or after {STRICT_EVIDENCE_POLICY_START_DATE} must use "
                f"EVIDENCE_POLICY_VERSION={LEGACY_EVIDENCE_POLICY_VERSION}."
            )
    lean_policy = policy_version >= LEAN_EVIDENCE_POLICY_VERSION
    rich_media_policy = policy_version >= EVIDENCE_POLICY_VERSION
    strict_visual_framing = (
        not lean_policy and episode_dir.name >= STRICT_VISUAL_FRAMING_START_DATE
    )
    topic = getattr(content, "TOPIC", {})
    presentation = topic.get('visualPlan', {}).get('presentationVersion', 1)
    current_presentation = presentation >= 3
    from visual_story_policy import check_story
    companion = [str(p.get("text", "")) if isinstance(p, dict) else str(p)
                 for p in topic.get("keyPoints", [])]
    story_errors, _ = check_story(episode_dir, cues, getattr(content, "VISUAL_STORY_POLICY_VERSION", None),
                                 getattr(content, "VISUAL_STORY_PLAN_FILE", "data/visual_story_plan.json"), companion,
                                 json.loads((episode_dir / 'data/cue.json').read_text(encoding='utf-8'))
                                 if (episode_dir / 'data/cue.json').is_file() else None)
    errors.extend(story_errors)
    if policy_version >= 5:
        validate_points(topic, cues, errors)
        from visual_direction_policy import check_direction
        errors.extend(check_direction(episode_dir, topic, cues))
    media_plan = topic.get("mediaPlan", {}) if isinstance(topic, dict) else {}
    mode = str(media_plan.get("mode", "process-first"))
    middle_review_path = episode_dir / "data" / "middle_media_review.json"
    middle_review = json.loads(middle_review_path.read_text(encoding="utf-8")) if middle_review_path.is_file() else {}
    source_ids = {str(item.get("id", "")) for item in sources if isinstance(item, dict)}
    sources_by_id = {
        str(item.get("id", "")): item for item in sources if isinstance(item, dict)
    }
    if len(source_ids) != len(sources) or "" in source_ids:
        errors.append("Every source must have a unique non-empty id.")
    minimum_source_count = 1 if lean_policy else 2
    if len(sources) < minimum_source_count:
        errors.append(f"The selected topic needs at least {minimum_source_count} verified source(s).")
    if policy_version < 5 and not any(isinstance(item, dict) and item.get("firstParty") is True for item in sources):
        errors.append("At least one registered source must be first-party.")
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"Source {index} must be an object.")
            continue
        if not (valid_url(str(source.get("url", ""))) or policy_version >= 5 and str(source.get("url", "")).startswith("user-attachment://") and source.get("provenance") in {"user-supplied-screenshot", "user-supplied-photo"}):
            errors.append(f"Source {index} has no valid URL.")
        if policy_version >= 5 and source.get("purpose") == "illustration":
            if not source.get("relatedFactIds"):
                errors.append(f"Illustration source {index} has no relatedFactIds association.")
        elif not source.get("supportsFactIds"):
            errors.append(f"Source {index} has no supportsFactIds binding.")
    if policy_version >= 5 and not any(s.get("purpose") != "illustration" and s.get("supportsFactIds") for s in sources if isinstance(s, dict)):
        errors.append("The topic needs a factual source; background footage does not verify the news.")
    manifest_path = episode_dir / "data" / "evidence_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    records = manifest.get("assets", []) if isinstance(manifest, dict) else []
    by_asset = {str(item.get("asset", "")): item for item in records if isinstance(item, dict)}
    used_assets: set[str] = set()
    fact_ids: set[str] = set()
    used_roles: set[str] = set()
    media_kinds: set[str] = set()
    cue_roles: list[str] = []
    camera_cues = 0
    callout_cues = 0
    scroll_cues = 0
    media_sequence: list[dict[str, Any]] = []
    media_entries: list[tuple[int, int | None, dict[str, Any], dict[str, Any]]] = []

    for cue_index, cue in enumerate(cues):
        if not isinstance(cue, dict):
            errors.append(f"Cue {cue_index} must be an object.")
            continue
        required = bool(cue.get("evidenceRequired", True))
        visuals = cue.get("visuals")
        if rich_media_policy:
            if not isinstance(visuals, list) or not visuals:
                if required:
                    errors.append(
                        f"Cue {cue_index} requires at least one visuals entry under evidence policy v4."
                    )
                legacy_media = cue.get("media")
                if isinstance(legacy_media, dict):
                    media_entries.append((cue_index, None, cue, legacy_media))
                continue
            previous_progress = -1.0
            for visual_index, visual in enumerate(visuals):
                if not isinstance(visual, dict):
                    errors.append(f"Cue {cue_index} visual {visual_index} must be an object.")
                    continue
                try:
                    start_progress = float(visual.get("startProgress", -1))
                except (TypeError, ValueError):
                    start_progress = -1
                if policy_version >= 5:
                    if visual_index == 0:
                        start_progress = float(visual.get("startProgress", 0))
                    else:
                        if 'afterPreviousMs' in visual:
                            hold = visual.get('afterPreviousMs')
                            if isinstance(hold, bool) or not isinstance(hold, (int,float)) or not math.isfinite(hold) or hold <= 0 or not str(visual.get('editorialReason') or visual.get('userInstruction') or '').strip():
                                errors.append(f"Cue {cue_index} visual {visual_index}: explicit cut needs a positive duration and actual user instruction.")
                        elif not str(visual.get("anchorText", "")).strip():
                            errors.append(f"Cue {cue_index} visual {visual_index} needs anchorText from final-audio alignment.")
                        # Ordering is verified against actual character timing by build_timeline.
                        start_progress = visual_index / len(visuals)
                if visual_index == 0 and abs(start_progress) > 1e-9:
                    errors.append(f"Cue {cue_index} first visual must start at progress 0.")
                if not 0 <= start_progress < 1:
                    errors.append(
                        f"Cue {cue_index} visual {visual_index} startProgress must be in [0, 1)."
                    )
                if start_progress <= previous_progress:
                    errors.append(
                        f"Cue {cue_index} visual startProgress values must be strictly increasing."
                    )
                previous_progress = start_progress
                media = visual.get("media")
                if not isinstance(media, dict):
                    errors.append(f"Cue {cue_index} visual {visual_index} has no media object.")
                    continue
                media_entries.append((cue_index, visual_index, cue, media))
        else:
            media = cue.get("media")
            if required and not isinstance(media, dict):
                errors.append(f"Cue {cue_index} requires evidence but has no media object.")
                continue
            if isinstance(media, dict):
                media_entries.append((cue_index, None, cue, media))
            else:
                cue_roles.append("")

    for index, (cue_index, visual_index, cue, media) in enumerate(media_entries):
        prefix = (
            f"Cue {cue_index} visual {visual_index}"
            if visual_index is not None
            else f"Cue {cue_index}"
        )
        media_sequence.append(media)
        asset = str(media.get("asset", "")).replace("\\", "/")
        if not asset or asset.startswith("/") or ".." in Path(asset).parts:
            errors.append(f"{prefix} has an unsafe/empty media asset path.")
            continue
        used_assets.add(asset)
        asset_path = episode_dir / "public" / asset
        extension = asset_path.suffix.lower()
        kind = str(media.get("kind", ""))
        role = str(media.get("role", ""))
        why_this_frame = str(media.get("whyThisFrame", "")).strip()
        cue_roles.append(role)
        if role not in MEDIA_ROLES:
            errors.append(f"{prefix} has invalid or missing media role: {role}")
        if not why_this_frame:
            errors.append(f"{prefix} must explain why this frame is on screen.")
        used_roles.add(role)
        media_kinds.add(kind)
        cue_facts = {str(value) for value in media.get("factIds", [])}
        camera = media.get("camera")
        if isinstance(camera, dict) and camera:
            camera_cues += 1
        scroll = media.get("scroll")
        if isinstance(scroll, dict) and scroll:
            scroll_cues += 1
        callouts = media.get("callouts", [])
        if isinstance(callouts, list) and callouts:
            callout_cues += 1
            for callout_index, callout in enumerate(callouts):
                if not isinstance(callout, dict):
                    errors.append(f"{prefix} callout {callout_index} must be an object.")
                    continue
                allowed_callouts = {"circle", "box", "underline", "highlight"} if policy_version >= 5 else {"circle", "box", "underline", "arrow", "cursor"}
                if str(callout.get("type", "")) not in allowed_callouts:
                    errors.append(f"{prefix} callout {callout_index} has an invalid type.")
                callout_type = str(callout.get("type", ""))
                fact_id = str(callout.get("factId", ""))
                if (policy_version >= LEGACY_EVIDENCE_POLICY_VERSION or callout_type == "cursor") and fact_id not in cue_facts:
                    errors.append(
                        f"{prefix} callout {callout_index} must bind factId to this cue's facts."
                    )
                if policy_version >= LEGACY_EVIDENCE_POLICY_VERSION:
                    for key in ("id", "targetText", "reason"):
                        if not str(callout.get(key, "")).strip():
                            errors.append(f"{prefix} callout {callout_index} requires {key}.")
                coordinates: dict[str, float] = {}
                for coordinate in ("x", "y", "width", "height"):
                    try:
                        value = float(callout.get(coordinate, -1))
                    except (TypeError, ValueError):
                        value = -1
                    if not 0 <= value <= 1:
                        errors.append(
                            f"{prefix} callout {callout_index} {coordinate} must be normalized to 0..1."
                        )
                    coordinates[coordinate] = value
                if coordinates.get("width", 0) <= 0 or coordinates.get("height", 0) <= 0:
                    errors.append(f"{prefix} callout {callout_index} needs positive width and height.")
                if coordinates.get("x", 0) + coordinates.get("width", 0) > 1:
                    errors.append(f"{prefix} callout {callout_index} extends past the source image right edge.")
                if coordinates.get("y", 0) + coordinates.get("height", 0) > 1:
                    errors.append(f"{prefix} callout {callout_index} extends past the source image bottom edge.")
        if kind == "image" and extension not in IMAGE_EXTENSIONS:
            errors.append(f"{prefix} image has unsupported extension: {asset}")
        if kind == "video" and extension not in VIDEO_EXTENSIONS:
            errors.append(f"{prefix} video has unsupported extension: {asset}")
        if kind not in {"image", "video"}:
            errors.append(f"{prefix} media kind must be image or video.")
        if not asset_path.is_file() or asset_path.stat().st_size == 0:
            errors.append(f"Missing or empty evidence asset: {asset}")
        if policy_version >= 5 and asset_path.is_file():
            validate_v5_media(media, asset_path, episode_dir, prefix, errors, presentation)
            validate_media_quality(media, asset_path, episode_dir, prefix, errors, presentation)
            validate_annotation_review(media, asset_path, prefix, errors, strict=True)
        if lean_policy:
            source_id = str(media.get("sourceId", ""))
            validate_lean_visual_source(
                media,
                sources_by_id.get(source_id),
                asset_path,
                prefix,
                errors,
                policy_version=policy_version,
                episode_dir=episode_dir,
                presentation=presentation,
            )
        elif policy_version >= LEGACY_EVIDENCE_POLICY_VERSION:
            validate_evidence_use(media, prefix, errors)
            validate_readability(media, episode_dir, asset_path, kind, prefix, errors)
            validate_x_subject_occupancy(media, asset_path, prefix, errors)
            validate_motion_policy(media, kind, prefix, errors)
            validate_annotation_review(
                media, asset_path, prefix, errors, strict=strict_visual_framing
            )
            if strict_visual_framing:
                validate_translation_review(media, prefix, errors)
                validate_framing_review(media, prefix, errors)
            if kind == "image" and str(media.get("fit", "contain")) != "contain":
                errors.append(f"{prefix} real screenshot/chart must use fit='contain'.")
            dynamic_methods = sum(
                (
                    bool(isinstance(camera, dict) and camera),
                    bool(isinstance(scroll, dict) and scroll),
                    bool(isinstance(callouts, list) and callouts),
                )
            )
            same_source_reading = bool(isinstance(scroll,dict) and scroll and isinstance(callouts,list) and callouts and not camera)
            if same_source_reading:
                from scroll_reading import annotation_errors
                errors.extend(annotation_errors(media,prefix))
            if dynamic_methods > 1 and not same_source_reading:
                errors.append(
                    f"{prefix} combines camera, scroll, and callout motion; choose one primary method."
                )
        capture_method = str(media.get("captureMethod", ""))
        if capture_method not in ALLOWED_CAPTURE_METHODS:
            errors.append(f"{prefix} has invalid captureMethod: {capture_method}")
        if str(media.get("assetKind", "")).lower() in FORBIDDEN_KINDS:
            errors.append(f"{prefix} uses a forbidden recreated/generated evidence kind.")
        if str(media.get("translationMode", "")) not in ALLOWED_TRANSLATIONS:
            errors.append(f"{prefix} has invalid translationMode.")
        if policy_version >= LEGACY_EVIDENCE_POLICY_VERSION:
            validate_translation_strategy(media, prefix, errors)
        user_supplied_capture = capture_method in {"user-supplied-screenshot", "user-provided-reference"}
        if not (valid_url(str(media.get("captureUrl", ""))) or policy_version >= 5 and user_supplied_capture and str(media.get("captureUrl", "")).startswith("user-attachment://")):
            errors.append(f"{prefix} has no valid capture URL.")
        source_id = str(media.get("sourceId", ""))
        if source_id not in source_ids:
            errors.append(f"{prefix} references unknown sourceId: {source_id}")
        if policy_version >= 5 and media.get("purpose") == "evidence" and sources_by_id.get(source_id, {}).get("purpose") == "illustration":
            errors.append(f"{prefix} cannot use an illustration source as factual evidence.")
        if policy_version >= 5 and capture_method == "user-supplied-screenshot":
            is_post = media.get('visualSourceType') == 'x-post' or media.get('assetKind') == 'x-screenshot'
            if (current_presentation and is_post and
                    media.get('xCaptureLayout') not in ('full-interface', 'post-only')):
                errors.append(f'{prefix}: classify the supplied X screenshot as full-interface or post-only with evidence:import-screenshot.')
            allowed_provenance = {"user-supplied-screenshot"}
            if media.get("visualSourceType") == "source-image":
                allowed_provenance.add("user-supplied-photo")
            if sources_by_id.get(source_id, {}).get("provenance") not in allowed_provenance:
                errors.append(f"{prefix} source provenance must identify the user-supplied material.")
        if not cue_facts:
            errors.append(f"{prefix} media has no factIds binding.")
        fact_ids.update(cue_facts)
        record = by_asset.get(asset)
        if isinstance(record, dict):
            for key in ("sourceId", "captureUrl", "captureMethod", "translationMode"):
                if str(record.get(key, "")) != str(media.get(key, "")):
                    errors.append(f"{prefix} and evidence manifest disagree on {key}: {asset}")
            if policy_version >= LEGACY_EVIDENCE_POLICY_VERSION:
                registered_review_keys = ["translationStrategy"]
                if policy_version >= 5: registered_review_keys.append("userScreenshot")
                if lean_policy:
                    registered_review_keys.extend(
                        (
                            "visualSourceType", "sourceLanguage", "translation",
                            "translationUnavailableReason",
                        )
                    )
                    if rich_media_policy:
                        registered_review_keys.extend(
                            (
                                "contentKind", "captureMetadataAsset",
                                "postCaptureScale", "completenessReview",
                            )
                        )
                else:
                    registered_review_keys.append("cropLineage")
                if strict_visual_framing:
                    registered_review_keys.extend(("translationReview", "framingReview"))
                for key in registered_review_keys:
                    if record.get(key) != media.get(key):
                        errors.append(f"{prefix} and evidence manifest disagree on {key}: {asset}")
                if not lean_policy:
                    registered_uses = record.get("evidenceUses", [])
                    registered_readability = record.get("readabilityReviews", [])
                    if not isinstance(registered_uses, list) or media.get("evidenceUse") not in registered_uses:
                        errors.append(f"{prefix} evidenceUse is not registered in the manifest: {asset}")
                    if not isinstance(registered_readability, list) or media.get("readability") not in registered_readability:
                        errors.append(f"{prefix} readability review is not registered in the manifest: {asset}")
            registered_roles = {str(value) for value in record.get("roles", [])}
            if role not in registered_roles:
                errors.append(f"{prefix} role is not registered in the evidence manifest: {asset}")
            if not str(record.get("visualPurpose", "")).strip():
                errors.append(f"Evidence manifest lacks visualPurpose: {asset}")
            if not cue_facts.issubset({str(value) for value in record.get("factIds", [])}):
                errors.append(f"{prefix} factIds are not fully registered in the manifest: {asset}")
            if rich_media_policy and kind == "video":
                usage_period = str(media.get("usagePeriod", ""))
                registered_periods = {
                    str(value) for value in record.get("usagePeriods", [])
                }
                if usage_period not in registered_periods:
                    errors.append(
                        f"{prefix} usagePeriod is not registered in the evidence manifest: {asset}"
                    )

    video_usage_facts = (
        validate_video_usage_sequence(media_sequence, errors, policy_version)
        if rich_media_policy
        else {"videoUses": 0, "videoBlocks": 0, "reusedVideos": []}
    )

    if lean_policy and not used_assets:
        errors.append("The episode needs at least one permitted evidence media asset.")
    elif not lean_policy and len(used_assets) < 3:
        errors.append("The selected topic needs at least 3 distinct real evidence assets.")

    if not lean_policy and middle_review.get("status") != "passed":
        errors.append("middle_media_review.json must be passed for every topic mode.")
    if not lean_policy and middle_review:
        if int(middle_review.get("distinctAssets", 0) or 0) != len(used_assets):
            errors.append("middle_media_review distinctAssets does not match cue media.")
        order = {str(value) for value in middle_review.get("assetOrder", [])}
        if order != used_assets:
            errors.append("middle_media_review assetOrder must cover every used middle-media asset.")
        checks = middle_review.get("checks", {})
        required_common_checks = [
            "resultShown", "comparisonOrBoundaryShown",
            "atLeastOneRealVideoOrScreenRecording", "noFillerCuts", "flowReadable",
            "singleVisualFocusPerCue", "webpageContextThenDetail", "calloutsBoundToFacts",
            "motionBoundToFacts", "noFabricatedInteractions", "scrollLandsOnFact",
        ]
        if policy_version >= LEGACY_EVIDENCE_POLICY_VERSION:
            required_common_checks.extend(
                (
                    "preferredEvidenceSelected", "translationsPreserveMeaning",
                    "criticalTextAtLeast28Px", "closedCalloutsComplete",
                    "cropLineageVerified", "annotationsNecessary",
                    "evidenceSubjectCenteredAndDominant", "textEvidenceMotionStable",
                    "annotationsVerifiedOrOmitted",
                )
            )
        if strict_visual_framing:
            required_common_checks.extend(
                (
                    "translationsUsedWhenAvailable", "xWhitespaceRemoved",
                    "sourceResolutionVerified", "articleSubjectCentered",
                    "commentsRelevantAndReadable", "annotationsDoNotCoverText",
                )
            )
        if not isinstance(checks, dict) or any(
            checks.get(key) is not True for key in required_common_checks
        ):
            errors.append("Every common middle-media review check must be true.")
    if not lean_policy and policy_version < LEGACY_EVIDENCE_POLICY_VERSION:
        if camera_cues < 3:
            errors.append("Middle media needs camera movement on at least 3 evidence cues.")
        if callout_cues < 3:
            errors.append("Middle media needs fact-bound callouts on at least 3 evidence cues.")

    if lean_policy:
        pass
    elif mode == "process-first":
        planned_cuts = int(media_plan.get("plannedCuts", 0) or 0)
        if planned_cuts < 6:
            errors.append("Process-first topics must plan at least 6 meaningful middle-media cuts.")
        if len(used_assets) < 6:
            errors.append("Process-first topics need at least 6 distinct real middle-media assets.")
        required_roles = {str(value) for value in media_plan.get("requiredRoles", [])}
        missing_roles = sorted(required_roles - used_roles)
        if missing_roles:
            errors.append("Middle-media plan is missing required stages: " + ", ".join(missing_roles))
        if not (media_kinds & {"video"}):
            errors.append("Process-first topics need at least one real video or screen-recording asset.")
        if middle_review:
            checks = middle_review.get("checks", {})
            required_checks = (
                "entryShown", "operationShown",
            )
            if not isinstance(checks, dict) or any(checks.get(key) is not True for key in required_checks):
                errors.append("Every process-first middle-media review check must be true.")
        stage_run = 0
        for role in cue_roles:
            if role in {"step", "output", "comparison", "boundary"}:
                stage_run = 0
            else:
                stage_run += 1
                if stage_run > 2:
                    errors.append("Middle media has more than two consecutive cues without an operation/result stage.")
                    break
    elif mode == "evidence-sequence":
        if len(used_assets) < 5:
            errors.append("Evidence-sequence topics need at least 5 distinct real middle-media assets.")
        if not (used_roles & {"hook-proof", "statement", "context"}):
            errors.append("Evidence-sequence topics need a proof, statement, or context stage.")
        if not (used_roles & {"impact", "boundary"}):
            errors.append("Evidence-sequence topics need an impact or boundary stage.")
    else:
        errors.append(f"Unknown topic mediaPlan mode: {mode}")
    for asset in sorted(used_assets):
        record = by_asset.get(asset)
        if not isinstance(record, dict):
            errors.append(f"Evidence manifest has no record for {asset}.")
            continue
        path = episode_dir / "public" / asset
        if path.is_file():
            actual = sha256(path)
            if str(record.get("sha256", "")).upper() != actual:
                errors.append(f"Evidence SHA256 mismatch: {asset}")
        if policy_version >= 5 and record.get("captureMethod") == "user-supplied-screenshot":
            if not str(record.get("registeredAt", "")).strip():
                errors.append(f"User screenshot needs its actual registration time: {asset}")
        elif not str(record.get("capturedAt", "")).strip():
            errors.append(f"Evidence record lacks capturedAt: {asset}")
        if not record.get("factIds"):
            errors.append(f"Evidence record lacks factIds: {asset}")
        if str(record.get("captureMethod", "")) not in ALLOWED_CAPTURE_METHODS:
            errors.append(f"Evidence record has invalid capture method: {asset}")

    unused = sorted(set(by_asset) - used_assets)
    facts = {
        "cues": len(cues),
        "visualUses": len(media_sequence),
        "sources": len(sources),
        "firstPartySources": sum(1 for item in sources if isinstance(item, dict) and item.get("firstParty") is True),
        "usedAssets": len(used_assets),
        "usedRoles": sorted(used_roles),
        "mediaKinds": sorted(media_kinds),
        "mediaPlanMode": mode,
        "evidencePolicyVersion": policy_version,
        "factBindings": len(fact_ids),
        "cameraCues": camera_cues,
        "calloutCues": callout_cues,
        "scrollCues": scroll_cues,
        "unusedManifestAssets": unused,
        **video_usage_facts,
    }
    return errors, facts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    errors, facts = validate_episode(episode_dir)
    report = {"status": "failed" if errors else "passed", "errors": errors, "facts": facts}
    output = episode_dir / "qa" / "evidence-gate.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
