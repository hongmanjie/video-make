"""Validate retained X captures supplied by an upstream research run.

This route does not search X, certify a prediction, or impersonate a user upload.
The producer consumes the capture and its receipt from the material pack.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

PACK_POLICY = "material-pack-only"
PACK_POLICY_START_DATE = "2026-10-04"
RESEARCH_POLICY = "public-best-effort"
BASIS = "research-supplied-screenshot"
X_HOSTS = {"x.com", "www.x.com", "mobile.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"}


def canonical_post(url: object) -> tuple[str, str] | None:
    if not isinstance(url, str):
        return None
    try:
        parsed = urlparse(url)
    except ValueError:
        return None
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in X_HOSTS:
        return None
    match = re.fullmatch(r"/([A-Za-z0-9_]+)/status/(\d+)(?:/(?:photo|video)/\d+)?/?", parsed.path)
    return (match[1].lower(), match[2]) if match else None


def is_research_x_source(source: dict) -> bool:
    return source.get("sourceOrigin") == "research-x-capture" and source.get("verificationBasis") == BASIS


def is_research_x_evidence(evidence: dict) -> bool:
    return (evidence.get("assetKind") == "x-screenshot"
            and evidence.get("captureMethod") == "research-provided-reference"
            and evidence.get("verificationBasis") == BASIS)


def validate_research_x_translation(evidence: dict, cue_id: str, errors: list[str]) -> None:
    # A retained image is inspected, not translated again by the producer.
    # Reuse the existing language-observation checks without inventing UI work.
    from user_x_materials import validate_user_x_translation
    strategy = evidence.get("translationStrategy")
    if not isinstance(strategy, dict):
        errors.append(f"{cue_id}: research capture needs an observed translationStrategy")
        return
    if strategy.get("method") != BASIS or strategy.get("uiCheckStatus") != "not-required-material-pack":
        errors.append(f"{cue_id}: preserve research-capture provenance; do not label it a user upload")
    adapted = {**evidence, "translationStrategy": {**strategy,
               "method": "user-supplied-screenshot", "uiCheckStatus": "not-checked-by-user-policy"}}
    validate_user_x_translation(adapted, cue_id, errors)


def validate_research_x_receipt(evidence: dict, source: dict, asset: Path,
                                public_dir: Path, cue_id: str, errors: list[str]) -> None:
    sid = evidence.get("screenshotId")
    if not isinstance(sid, str) or re.fullmatch(r"[A-Za-z0-9_-]+", sid) is None:
        errors.append(f"{cue_id}: research capture needs a stable screenshotId")
    if not is_research_x_source(source) or source.get("screenshotId") != sid:
        errors.append(f"{cue_id}: research capture must match its source receipt")
    post = canonical_post(evidence.get("captureUrl"))
    if post is None or post != canonical_post(source.get("url")):
        errors.append(f"{cue_id}: research capture must bind the exact original post, not just the domain")
    receipt = evidence.get("researchCapture")
    if not isinstance(receipt, dict):
        errors.append(f"{cue_id}: researchCapture receipt is required")
        return
    for field in ("runId", "capturedAt", "originalFilename", "originalAsset", "originalSha256", "visibleText"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            errors.append(f"{cue_id}: researchCapture.{field} is required")
    try:
        stamp = datetime.fromisoformat(str(receipt.get("capturedAt", "")).replace("Z", "+00:00"))
        if stamp.utcoffset() is None:
            raise ValueError("timezone missing")
    except ValueError:
        errors.append(f"{cue_id}: capturedAt needs the actual timestamp and timezone")
    if receipt.get("method") != "original-post-browser-capture" or receipt.get("originalPostRead") is not True:
        errors.append(f"{cue_id}: a repost, search snippet, or reference-video frame is not an original X capture")
    if post is None or canonical_post(receipt.get("postUrl")) != post:
        errors.append(f"{cue_id}: researchCapture.postUrl must match the exact captured post")
    if not isinstance(evidence.get("captureProvenance"), str) or not evidence["captureProvenance"].strip():
        errors.append(f"{cue_id}: record the actual research-run capture provenance")
    try:
        original = (public_dir / receipt.get("originalAsset", "")).resolve()
        original.relative_to(public_dir.resolve())
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        if digest != receipt.get("originalSha256"):
            raise ValueError("original capture hash mismatch")
        if evidence.get("assetRole") == "crop":
            lineage = evidence.get("cropLineage")
            if isinstance(lineage, str):
                lineage_path = (public_dir / lineage).resolve()
                lineage_path.relative_to(public_dir.resolve())
                lineage = json.loads(lineage_path.read_text(encoding="utf-8"))
            if not isinstance(lineage, dict) or lineage.get("sourceAsset") != receipt.get("originalAsset"):
                raise ValueError("crop lineage must reference the retained research original")
        elif hashlib.sha256(asset.read_bytes()).hexdigest() != digest:
            raise ValueError("full evidence differs from the retained original capture")
    except (OSError, ValueError, TypeError) as error:
        errors.append(f"{cue_id}: invalid research capture receipt: {error}")
