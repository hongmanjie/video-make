from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

from episode_paths import resolve_episode_dir


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def content_uses(episode_dir: Path, asset: str) -> list[dict]:
    content_path = episode_dir / "script" / "content.py"
    if not content_path.is_file():
        return []
    spec = importlib.util.spec_from_file_location("register_evidence_content", content_path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {content_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result: list[dict] = []
    for cue in getattr(module, "CUE_DEFS", []):
        if not isinstance(cue, dict):
            continue
        visuals = cue.get("visuals")
        if isinstance(visuals, list) and visuals:
            candidates = [
                visual.get("media") for visual in visuals if isinstance(visual, dict)
            ]
        else:
            candidates = [cue.get("media")]
        for media in candidates:
            if (
                isinstance(media, dict)
                and str(media.get("asset", "")).replace("\\", "/") == asset
            ):
                result.append(media)
    from source_inserts import PLAN, read
    episode=content_path.parents[1]
    if (episode/PLAN).is_file():
        for item in read(episode/PLAN).get('inserts',[]):
            media=item.get('media') or {}
            if str(media.get('asset','')).replace('\\','/')==asset:
                result.append(media)
    return result


def unique_dicts(values: list[object]) -> list[dict]:
    result: list[dict] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, dict):
            continue
        key = json.dumps(value, ensure_ascii=False, sort_keys=True)
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Register provenance for one real episode asset.")
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--asset", required=True, help="Path relative to public, e.g. assets/demo.mp4")
    parser.add_argument("--kind")
    parser.add_argument("--source-id")
    parser.add_argument("--capture-url")
    parser.add_argument(
        "--capture-method",
        choices=(
            "browser-screenshot",
            "browser-fullpage-screenshot",
            "browser-element-screenshot",
            "source-download",
            "video-frame",
            "user-provided-reference",
            "user-supplied-screenshot",
            "screen-recording",
        ),
    )
    parser.add_argument("--translation-mode", choices=("native", "browser-translated", "original"))
    parser.add_argument("--fact-id", action="append")
    parser.add_argument("--role", choices=("hook-proof", "entry", "step", "output", "comparison", "boundary", "impact", "statement", "context"))
    parser.add_argument("--visual-why", help="这张图正在证明哪一句事实")
    parser.add_argument("--license-note", default="")
    parser.add_argument("--trim-start-ms", type=int, default=None)
    parser.add_argument("--trim-end-ms", type=int, default=None)
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    relative = Path(args.asset)
    if relative.is_absolute() or ".." in relative.parts or relative.parts[0] != "assets":
        raise SystemExit("--asset must stay under public/assets.")
    asset_path = episode_dir / "public" / relative
    if not asset_path.is_file() or asset_path.stat().st_size == 0:
        raise SystemExit(f"Missing or empty asset: {asset_path}")
    manifest_path = episode_dir / "data" / "evidence_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {"version": 1, "assets": []}
    previous = next((item for item in manifest.get("assets", []) if item.get("asset") == relative.as_posix()), {})
    uses = content_uses(episode_dir, relative.as_posix())
    policy_version = int(getattr(
        sys.modules.get("register_evidence_content"), "EVIDENCE_POLICY_VERSION", 1
    )) if "register_evidence_content" in sys.modules else 1
    if policy_version >= 2 and not uses:
        raise SystemExit(
            "Evidence policy v2 requires the asset to be referenced from CUE_DEFS before registration."
        )
    primary = uses[0] if uses else {}
    kind = str(args.kind or primary.get("assetKind", ""))
    source_id = str(args.source_id or primary.get("sourceId", ""))
    capture_url = str(args.capture_url or primary.get("captureUrl", ""))
    capture_method = str(args.capture_method or primary.get("captureMethod", ""))
    translation_mode = str(args.translation_mode or primary.get("translationMode", "original"))
    role_value = str(args.role or primary.get("role", "statement"))
    visual_why = str(args.visual_why or primary.get("whyThisFrame", ""))
    inferred_fact_values = [
        str(fact_id)
        for media in uses
        for fact_id in media.get("factIds", [])
    ]
    fact_values = list(args.fact_id or inferred_fact_values or primary.get("factIds", []))
    if not all((kind, source_id, capture_url, capture_method, visual_why)) or not fact_values:
        raise SystemExit(
            "Registration could not infer kind/source/url/capture/facts/why from CUE_DEFS; provide the missing CLI values."
        )
    translation_strategies = {
        str(media.get("translationStrategy", "")) for media in uses
        if str(media.get("translationStrategy", ""))
    }
    if len(translation_strategies) > 1:
        raise SystemExit("One asset cannot have conflicting translationStrategy values.")
    translation_strategy = next(iter(translation_strategies), str(previous.get("translationStrategy", "")))
    crop_lineages = unique_dicts([media.get("cropLineage") for media in uses])
    if len(crop_lineages) > 1:
        raise SystemExit("One asset cannot have conflicting cropLineage values.")
    previous_uses = previous.get("evidenceUses", [])
    previous_readability = previous.get("readabilityReviews", [])
    evidence_uses = unique_dicts(
        (previous_uses if isinstance(previous_uses, list) else [])
        + [media.get("evidenceUse") for media in uses]
    )
    readability_reviews = unique_dicts(
        (previous_readability if isinstance(previous_readability, list) else [])
        + [media.get("readability") for media in uses]
    )
    translation_reviews = unique_dicts([media.get("translationReview") for media in uses])
    framing_reviews = unique_dicts([media.get("framingReview") for media in uses])
    if len(translation_reviews) > 1 or len(framing_reviews) > 1:
        raise SystemExit("One asset cannot have conflicting translation/framing review metadata.")
    roles = sorted(
        {str(value) for value in previous.get("roles", [])}
        | {role_value}
        | {str(media.get("role", "")) for media in uses if str(media.get("role", ""))}
    )
    fact_ids = sorted({str(value) for value in previous.get("factIds", [])} | {str(value) for value in fact_values})
    record = {
        "asset": relative.as_posix(),
        "kind": kind,
        "sourceId": source_id,
        "captureUrl": capture_url,
        "captureMethod": capture_method,
        "translationMode": translation_mode,
        "translationStrategy": translation_strategy,
        "capturedAt": datetime.now().astimezone().isoformat(),
        "sha256": sha256(asset_path),
        "factIds": fact_ids,
        "roles": roles,
        "visualPurpose": visual_why,
        "licenseNote": args.license_note,
        "trimStartMs": args.trim_start_ms,
        "trimEndMs": args.trim_end_ms,
    }
    if policy_version >= 5:
        record["userScreenshot"] = primary.get("userScreenshot")
        record["mediaUses"] = unique_dicts([
            {key:media.get(key) for key in ("purpose", "relevance", "contextLabel", "whyThisFrame", "trimStartMs", "trimEndMs", "qualityReview", "presentationPolicyVersion", "evidenceView", "displayEnlargementReason", "cropLineage", "targetedX", "textSelection", "videoSync", "playbackRate")}
            for media in uses
        ])
        if capture_method == "user-supplied-screenshot":
            record["registeredAt"] = record["capturedAt"]
            record["capturedAt"] = ""
            record["captureTimeBasis"] = "unknown-user-original-capture-time"
    if policy_version >= 3:
        for key in (
            "visualSourceType", "sourceLanguage", "translation",
            "translationUnavailableReason",
        ):
            # Preserve absence/null rather than inventing an empty explanation.
            # The timeline and registry must retain the same native-media metadata.
            values = {json.dumps(media.get(key), ensure_ascii=False, sort_keys=True) for media in uses}
            if len(values) > 1:
                raise SystemExit(f"One asset cannot have conflicting {key} values.")
            record[key] = json.loads(next(iter(values))) if values else previous.get(key)
        if policy_version >= 4:
            for key in ("contentKind", "captureMetadataAsset", "postCaptureScale"):
                values = {
                    json.dumps(media.get(key), ensure_ascii=False, sort_keys=True)
                    for media in uses
                }
                if len(values) > 1:
                    raise SystemExit(f"One asset cannot have conflicting {key} values.")
                if values:
                    record[key] = json.loads(next(iter(values)))
                else:
                    record[key] = previous.get(key)
            completeness_reviews = unique_dicts(
                [media.get("completenessReview") for media in uses]
            )
            if len(completeness_reviews) > 1:
                raise SystemExit(
                    "One asset cannot have conflicting completenessReview values."
                )
            record["completenessReview"] = (
                completeness_reviews[0]
                if completeness_reviews
                else previous.get("completenessReview")
            )
            usage_periods = sorted(
                {
                    str(media.get("usagePeriod", ""))
                    for media in uses
                    if str(media.get("usagePeriod", ""))
                }
            )
            record["usagePeriods"] = usage_periods
    else:
        record.update({
            "evidenceUses": evidence_uses,
            "readabilityReviews": readability_reviews,
            "translationReview": (
                translation_reviews[0] if translation_reviews else previous.get("translationReview")
            ),
            "framingReview": framing_reviews[0] if framing_reviews else previous.get("framingReview"),
            "cropLineage": crop_lineages[0] if crop_lineages else previous.get("cropLineage"),
        })
    if asset_path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".avif"}:
        try:
            from PIL import Image

            with Image.open(asset_path) as image:
                record["imageWidth"], record["imageHeight"] = image.size
        except Exception as error:
            raise SystemExit(f"Cannot measure registered image {asset_path}: {error}") from error
    assets = [item for item in manifest.get("assets", []) if item.get("asset") != relative.as_posix()]
    assets.append(record)
    manifest.update({"version": policy_version, "status": "collected", "assets": sorted(assets, key=lambda item: item["asset"])})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
