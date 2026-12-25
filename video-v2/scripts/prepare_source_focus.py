"""Prepare exact source pixels plus an unapproved overview/detail media pair.

No narration, episode code, timeline or review is modified. Inspect the selected
semantic region, import mediaByShotId into the existing cue/shot plan, complete
the existing visual reviews, then build_timeline connects the pair automatically.
See references/examples/example-source-focus.json. Explicit geometry: daily uses
layoutProfile=landscape-daily-v1 and visualLayout=split/evidence-wide; topic uses
layoutProfile=hotspot-fixed-stage and visualLayout=media-stage. Optional cueId
means both existing IDs belong to that daily cue's visuals. Requires Pillow.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath, PureWindowsPath

from PIL import Image

from episode_paths import PROJECT_DIR, resolve_episode_dir
from source_focus import focus_viewport, planned, retained_view
import source_focus as focus_connector

POLICY = "prepare-source-focus-v1"
GEOMETRY_FIELDS = {"callouts", "camera", "scroll", "focusPush", "effectPreset",
                   "imageEffect", "cropLineage", "displayEnlargementReason"}
REVIEW_FIELDS = {"qualityReview", "completenessReview", "framingReview", "annotationReview"}


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def connector_dependency_paths(profile: str) -> dict[str, Path]:
    paths = {"connector": Path(focus_connector.__file__).resolve(),
             "translationCode": Path(__file__).with_name('chinese_evidence.py')}
    if profile == "hotspot-fixed-stage":
        paths.update(geometryCode=PROJECT_DIR / "scripts" / "media_stage.py",
                     geometryConfig=PROJECT_DIR / "references" / "media-stage.json")
    else:
        paths.update(geometryCode=PROJECT_DIR / "scripts" / "daily_layout.py",
                     geometryConfig=PROJECT_DIR / "src" / "daily-layouts.json")
    return paths


def connector_dependencies(profile: str) -> dict[str, str]:
    """Bind cache to the actual connector and slot algorithm/configuration."""
    return {name: sha(path) for name, path in connector_dependency_paths(profile).items()}


def safe_path(episode: Path, value: str, prefix: tuple[str, ...]) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("A non-empty episode-relative path is required")
    normalized = value.replace("\\", "/")
    relative = PurePosixPath(normalized)
    if (relative.is_absolute() or PureWindowsPath(normalized).drive
            or any(part in {"..", "."} or ":" in part for part in normalized.split("/"))
            or relative.parts[:len(prefix)] != prefix):
        raise ValueError(f"Path must stay under {'/'.join(prefix)}: {value}")
    target = (episode / Path(*relative.parts)).resolve()
    root = (episode / Path(*prefix)).resolve()
    root.relative_to(episode.resolve())
    target.relative_to(root)
    return target


def required_text(plan: dict, key: str) -> str:
    value = plan.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"plan.{key} needs an explicit non-empty description")
    return value.strip()


def shot_id(plan: dict, key: str) -> str:
    value = required_text(plan, key)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", value):
        raise ValueError(f"plan.{key} must be a simple existing cue/shot ID")
    return value


def pending_media(source: dict, asset: str, dimensions: tuple[int, int], digest: str,
                  evidence_view: dict, *, detail: bool) -> dict:
    """Keep attribution and translation text; invalidate presentation-bound proof."""
    result = copy.deepcopy(source)
    for key in list(result):
        if key in GEOMETRY_FIELDS or key.endswith("Review"):
            result.pop(key)
    result.update(asset=asset, kind="image", imageWidth=dimensions[0], imageHeight=dimensions[1],
                  fit="contain", presentationPolicyVersion=2, evidenceView=evidence_view)
    if "assetRole" in result:
        result["assetRole"] = "crop" if detail else source["assetRole"]
    for key in ("assetSha256", "sha256"):
        if key in result:
            result[key] = digest
    # These are reading intentions, not measurements or successful inspection.
    old_reading = source.get("readability") or {}
    result["readability"] = {key: copy.deepcopy(old_reading[key]) for key in
        ("policy", "mode", "targetText", "readingStrategy") if key in old_reading}
    result["readability"]["presentation"] = "crop" if detail else "static"
    for key in REVIEW_FIELDS | {k for k in source if k.endswith("Review")}:
        if key in source or key in {"qualityReview", "completenessReview"}:
            result[key] = {"status": "needs_review", "reason":
                "New overview/detail presentation: inspect context, rendered frame and phone preview."}
    if isinstance(result.get("userScreenshot"), dict) and detail:
        # Original capture provenance survives; its old display crop is stale.
        for key in ("cropBox", "contextPreserved"):
            result["userScreenshot"].pop(key, None)
    return result


@contextmanager
def output_lock(path: Path):
    """A persistent lock file does not mean a crashed process is still running."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another source-focus preparation is writing this output") from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def atomic_write(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".source-focus-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(value)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def connector_preview(episode: Path, plan: dict, pair: dict, overview_id: str, detail_id: str) -> dict:
    actual = "overviewTiming" in plan or "detailTiming" in plan
    if actual and not all(key in plan for key in ("overviewTiming", "detailTiming")):
        raise ValueError("Provide both overviewTiming and detailTiming, or neither")
    timing = [plan.get("overviewTiming", {"startMs": 0, "endMs": 5000}),
              plan.get("detailTiming", {"startMs": 5000, "endMs": 10000})]
    for window in timing:
        if (not isinstance(window, dict) or set(window) != {"startMs", "endMs"}
                or not all(type(window[k]) is int for k in ("startMs", "endMs"))
                or not 0 <= window["startMs"] < window["endMs"]):
            raise ValueError("Timing must contain non-negative integer startMs < endMs")
    if abs(timing[0]["endMs"] - timing[1]["startMs"]) > 100:
        raise ValueError("Existing overview/detail windows must be adjacent (within 100ms)")
    profile, layout = plan["layoutProfile"], plan["visualLayout"]
    visuals = [{"id": item, **window, "media": pair[item]}
               for item, window in zip((overview_id, detail_id), timing)]
    if profile == "hotspot-fixed-stage":
        from media_stage import episode_presentation
        timeline = {"visualShots": visuals, "presentationVersion": episode_presentation(episode)}
    elif plan.get("cueId"):
        timeline = {"layoutProfile": profile, "cues": [{"id": plan["cueId"],
            "startMs": timing[0]["startMs"], "endMs": timing[-1]["endMs"],
            "visualLayout": layout, "visuals": visuals}]}
    else:
        timeline = {"layoutProfile": profile, "cues": [{"id": visual["id"],
            "startMs": visual["startMs"], "endMs": visual["endMs"],
            "visualLayout": layout, "evidence": visual["media"]} for visual in visuals]}
    viewport = focus_viewport(timeline, detail_id, pair[detail_id])
    before = retained_view(pair[overview_id], episode / "public")["bounds"]
    after = retained_view(pair[detail_id], episode / "public")["bounds"]
    contain = lambda bounds: min(viewport[0] / bounds["width"], viewport[1] / bounds["height"])
    rendered_gain = contain(after) / contain(before)
    transitions = planned(timeline, episode)
    if len(transitions) != 1 or transitions[0]["preset"] != "pointer-select-focus-v2":
        raise ValueError(f"Selected pair cannot connect as pointer-select-focus-v2 in the actual {viewport[0]}x{viewport[1]} slot "
            f"(rendered scale gain {rendered_gain:.3f}x). Use the real layout, preserve complete context and enough existing reading time; "
            "when this slot gives no meaningful enlargement, keep the overview or choose another complete source rather than trimming away comparison columns.")
    transition = transitions[0]
    duration = transition["durationMs"]
    return {"timingBasis": "provided-existing-shot-windows" if actual else "synthetic-connector-check-only",
        "notAnInstalledTimeline": True, "layoutProfile": profile, "visualLayout": layout,
        "cueId": plan.get("cueId"), "viewport": {"width": viewport[0], "height": viewport[1]},
        "renderedScaleGain": rendered_gain,
        "transition": transition,
        "fiveStages": [
            {"stage": "approach", "relativeToDetailMs": [0, round(duration * .12)]},
            {"stage": "press-and-select", "relativeToDetailMs": [round(duration * .12), round(duration * .42)]},
            {"stage": "release", "relativeToDetailMs": [round(duration * .42), round(duration * .42)]},
            {"stage": "smooth-zoom", "relativeToDetailMs": [round(duration * .42), duration]},
            {"stage": "settled-reading", "relativeToDetailMs": [duration, timing[1]["endMs"] - timing[1]["startMs"]]}],
        "nextStep": "Use the two media dictionaries at these existing IDs; keep real narration/alignment unchanged and run build_timeline. Synthetic windows must never be copied as narration timing."}


def prepare(episode: Path, plan: dict, *, force: bool = False) -> dict:
    episode = episode.resolve()
    if not episode.is_dir() or not (episode / "public" / "assets").is_dir():
        raise ValueError("Use an existing episode with public/assets; this helper does not create episodes")
    if not isinstance(plan, dict) or not isinstance(plan.get("sourceMedia"), dict):
        raise ValueError("plan.sourceMedia must be the actual complete source media dictionary")
    allowed = {"sourceMedia", "crop", "outputAsset", "outputBundle", "reason", "claim",
               "preservedContext", "omittedContext", "overviewId", "detailId",
               "overviewReadingStrategy", "overviewTiming", "detailTiming", "layoutProfile", "visualLayout", "cueId",
               "protectedTextRows"}
    if set(plan) - allowed:
        raise ValueError(f"Unknown plan field(s): {', '.join(sorted(set(plan) - allowed))}")
    source = plan["sourceMedia"]
    profile, layout = required_text(plan, "layoutProfile"), required_text(plan, "visualLayout")
    if profile not in {"landscape-daily-v1", "portrait-legacy", "hotspot-fixed-stage"}:
        raise ValueError("layoutProfile must explicitly be landscape-daily-v1, portrait-legacy, or hotspot-fixed-stage")
    if (profile == "hotspot-fixed-stage" and layout != "media-stage"
            or profile != "hotspot-fixed-stage" and layout not in {"split", "evidence-wide"}
            or profile == "portrait-legacy" and layout != "split"):
        raise ValueError("Use daily split/evidence-wide with its actual profile, or hotspot-fixed-stage + media-stage")
    topic_project = (PROJECT_DIR / "references" / "media-stage.json").is_file()
    if topic_project != (profile == "hotspot-fixed-stage"):
        raise ValueError("Use this project's actual layout: topic=hotspot-fixed-stage/media-stage; daily=its declared daily profile and slot")
    if "cueId" in plan:
        shot_id(plan, "cueId")
    if source.get("kind", "image") != "image":
        raise ValueError("Use a retained still image; real interaction needs an original video or recording")
    original_asset = required_text(source, "asset").replace("\\", "/")
    source_path = safe_path(episode, "public/" + original_asset, ("public", "assets"))
    if not source_path.is_file():
        raise ValueError("Missing actual source image")
    overview_id, detail_id = shot_id(plan, "overviewId"), shot_id(plan, "detailId")
    if overview_id == detail_id:
        raise ValueError("Overview and detail need different existing shot IDs")
    reason, claim = required_text(plan, "reason"), required_text(plan, "claim")
    preserved, omitted = required_text(plan, "preservedContext"), required_text(plan, "omittedContext")
    asset = required_text(plan, "outputAsset").replace("\\", "/")
    output = safe_path(episode, "public/" + asset, ("public", "assets"))
    if output.suffix.lower() != ".png":
        raise ValueError("Lossless detail output must be PNG")
    receipt = safe_path(episode, plan.get("outputBundle", f"data/source-focus/{detail_id}.json"), ("data",))
    sidecar = safe_path(episode, "public/" + asset + ".crop.json", ("public", "assets"))
    if (output == source_path or output.exists() and output.samefile(source_path)):
        raise ValueError("Never overwrite the retained source image")
    for key in ("assetSha256", "sha256"):
        if source.get(key) and str(source[key]).lower() != sha(source_path):
            raise ValueError(f"sourceMedia.{key} does not match the actual source image")
    # A verified existing crop can be the overview; all bounds flatten to its
    # retained original so source_focus sees exact common pixels, not similarity.
    if isinstance(source.get("cropLineage"), str):
        safe_path(episode, "public/" + source["cropLineage"], ("public", "assets"))
    parent = retained_view(source, episode / "public")
    if not parent:
        raise ValueError("Source lineage is not a normalized retained pixel rectangle")
    retained_path = safe_path(episode, "public/" + parent["sourceAsset"], ("public", "assets"))
    if output == retained_path or output.exists() and output.samefile(retained_path):
        raise ValueError("Never overwrite the retained original")
    rect = plan.get("crop")
    if (not isinstance(rect, dict) or set(rect) != {"x", "y", "width", "height"}
            or not all(type(rect[k]) is int for k in rect)):
        raise ValueError("crop requires exact integer x/y/width/height in sourceMedia asset pixels")
    x, y, width, height = (rect[k] for k in ("x", "y", "width", "height"))
    from account_motion import editorial_motion
    text_detail = source.get('contentKind') in ('text','mixed') or (source.get('readability') or {}).get('mode') in ('text','mixed')
    protected = plan.get('protectedTextRows')
    if protected is not None or (text_detail and editorial_motion(episode)):
        from text_selection import readable_rows_errors
        errors = readable_rows_errors(protected,rect)
        from glyph_measurement import required, verify_rows
        if not errors and required(episode):
            errors = verify_rows(source_path, protected)
        if errors:raise ValueError('; '.join(errors))
    with Image.open(source_path) as image:
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("Animated assets require a real selected still or original media workflow")
        source_size = image.size
        if x < 0 or y < 0 or min(width, height) <= 0 or x + width > image.width or y + height > image.height:
            raise ValueError("Crop is outside the actual source image")
        pixels = image.crop((x, y, x + width, y + height))
        buffer = io.BytesIO()
        pixels.save(buffer, format="PNG")
        png = buffer.getvalue()
    digest = sha_bytes(png)
    crop = {"x": parent["bounds"]["x"] + x, "y": parent["bounds"]["y"] + y,
            "width": width, "height": height}
    lineage = {"cropPolicy": "semantic-detail", "derivedFromAsset": parent["sourceAsset"],
        "sourceSha256": parent["sourceSha256"], "sourceWidth": parent["sourceWidth"],
        "sourceHeight": parent["sourceHeight"], "crop": crop, "cropSha256": digest}
    if protected:
        rows = []
        dx, dy = parent['bounds']['x'], parent['bounds']['y']
        for row in protected:
            bounds = row['bounds']
            saved = {'text':row['text'], 'bounds':{**bounds, 'x':bounds['x']+dx, 'y':bounds['y']+dy}}
            if (measurement := row.get('glyphMeasurement')) and 'search' in measurement:
                search = measurement['search']
                saved['glyphMeasurement'] = {**measurement, 'sourceSha256':parent['sourceSha256'],
                                             'search':{**search, 'x':search['x']+dx, 'y':search['y']+dy}}
            rows.append(saved)
        lineage['protectedTextRows'] = rows
    context = {"claim": claim, "contextAsset": parent["sourceAsset"],
        "contextSha256": parent["sourceSha256"], "preservedContext": preserved,
        "omittedContext": omitted, "scopeReason": reason, "contextReviewed": False}
    overview = pending_media(source, original_asset, source_size, sha(source_path),
        {**context, "mode": "overview", "readingStrategy": plan.get("overviewReadingStrategy") or
         "Show the preserved context first, then the declared exact-pixel detail; inspect actual phone readability."}, detail=False)
    if source.get("cropLineage"):
        overview["cropLineage"] = copy.deepcopy(source["cropLineage"])
    detail = pending_media(source, asset, (width, height), digest, {**context, "mode": "detail"}, detail=True)
    detail["cropLineage"] = lineage
    if (source.get('viewerTextTreatment') or {}).get('mode')=='source-overlay-translation':
        from chinese_evidence import check_media, crop_overlay_treatment
        translation_errors=check_media(source,episode/'public','source focus input')
        if translation_errors:raise ValueError('; '.join(translation_errors))
        cropped_overlay=crop_overlay_treatment(source,rect,digest)
        if cropped_overlay:detail['viewerTextTreatment']=cropped_overlay
        else:detail.pop('viewerTextTreatment',None)
        for region in (overview.get('viewerTextTreatment') or {}).get('regions',[]):
            region['review']={'status':'needs-review','reason':'Inspect this overview and final phone-size source layer.'}
    pair = {overview_id: overview, detail_id: detail}
    if profile != "hotspot-fixed-stage":
        for media in pair.values():
            media.update(layoutProfile=profile, visualLayout=layout)
    dependencies = connector_dependencies(profile)
    request_digest = sha_bytes(json_bytes({"policy": POLICY, "helperSha256": sha(Path(__file__)),
        "connectorDependencies": dependencies,
        "plan": plan, "sourceSha256": sha(source_path), "retainedSha256": sha(retained_path)}))
    lineage_bytes = json_bytes(lineage)
    lock = safe_path(episode, f"data/source-focus/.locks/{sha_bytes(asset.encode('utf-8'))}.lock", ("data",))
    with output_lock(lock):
        paths = (output, sidecar, receipt)
        if any(path.exists() and not path.is_file() for path in paths):
            raise ValueError("Output paths must be regular files, not existing directories")
        before = {path: path.read_bytes() if path.is_file() else None for path in paths}
        cache_candidate = False
        if any(path.exists() for path in paths):
            try:
                old = json.loads(receipt.read_text(encoding="utf-8"))
                cache_candidate = (old.get("requestSha256") == request_digest
                    and before[output] == png and before[sidecar] == lineage_bytes)
            except (OSError, ValueError):
                pass
            if not cache_candidate and not force:
                raise ValueError("Output exists with different inputs or modified pixels/receipt; use new outputAsset/outputBundle paths or explicit --force")
        written = []
        try:
            if not cache_candidate:
                written.append(output)
                atomic_write(output, png)
                written.append(sidecar)
                atomic_write(sidecar, lineage_bytes)
            dry_run = connector_preview(episode, plan, pair, overview_id, detail_id)
            bundle = {"policy": POLICY, "requestSha256": request_digest, "connectorDependencies": dependencies,
                "status": "prepared-needs-visual-review",
                "mediaByShotId": pair, "cropLineage": lineage,
                "artifacts": {"cropAsset": asset, "cropSha256": digest,
                    "lineageAsset": sidecar.relative_to(episode / "public").as_posix(), "lineageSha256": sha_bytes(lineage_bytes)},
                "dryRun": dry_run,
                "diagnostics": ["The tool verified original pixels and connector geometry, not semantic completeness or visual quality.",
                    "preservedContext/omittedContext are the editor's declarations; contextReviewed remains false until actual inspection.",
                    "Old source/display reviews, callout coordinates, camera/scroll effects and measured readability were not inherited.",
                    "Source URLs, identities, facts and translation text remain; inspect whether the retained detail still supports all translation excerpts/protected tokens before rebinding any translation source hash.",
                    "Import these media dictionaries into existing cue/shot IDs, then use the existing context/source/phone/motion inspection and build_timeline; this helper does not write approvals or extend narration."]}
            encoded = json_bytes(bundle)
            if cache_candidate and before[receipt] != encoded and not force:
                raise ValueError("Cached bundle metadata was modified; inspect it and use explicit --force or a new output")
            if not cache_candidate or before[receipt] != encoded:
                written.append(receipt)
                atomic_write(receipt, encoded)
        except Exception:
            for path in reversed(written):
                value = before[path]
                if value is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic_write(path, value)
            raise
    return {"status": "reused" if cache_candidate else "prepared", "bundle": str(receipt),
            "crop": str(output), "cropSha256": digest, "reviewStatus": "needs_review",
            "preset": dry_run["transition"]["preset"], "timingBasis": dry_run["timingBasis"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--episode-dir")
    target.add_argument("--date")
    parser.add_argument("--plan", required=True, help="JSON plan; see references/examples/example-source-focus.json")
    parser.add_argument("--force", action="store_true", help="Explicitly replace this helper's derived PNG/lineage/bundle, never the source")
    args = parser.parse_args()
    try:
        episode = resolve_episode_dir(args.episode_dir, args.date)
        value = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
        print(json.dumps(prepare(episode, value, force=args.force), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"prepare_source_focus: {error}\n")


if __name__ == "__main__":
    main()
