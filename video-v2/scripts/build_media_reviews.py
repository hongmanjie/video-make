"""Build data/media_reviews.json from actually inspected rendered shot frames.

The production AI renders one still per visual shot (internal inspection props),
looks at every frame, and records what was observed here. content.py merges the
result into CUE_DEFS, so signatures are computed over the final media dicts.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

from episode_paths import resolve_episode_dir
from probe_media_quality import quality_signature
from visual_v5 import annotation_signature


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load_content(episode_dir: Path):
    path = episode_dir / "script" / "content.py"
    spec = importlib.util.spec_from_file_location("reviews_content", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


QUALITY_CHECKS = ('nativeSharpnessPassed', 'outputSharpnessPassed',
                  'phonePreviewPassed', 'noCompressionArtifacts')
ANNOTATION_CHECKS = ('coordinatesCheckedInRenderedFrame', 'targetTextVisible',
                     'doesNotCoverText', 'doesNotPointToWhitespace', 'fullShapeVisible')


def checked_observations(media, record):
    """Require explicit findings; pixels or a filename never imply approval."""
    prefix = f"{record.get('cue')}/{record.get('shot')}"
    quality = record.get('qualityReview') or {}
    if quality.get('perceptualViewing') != 'performed' or not str(quality.get('observations', '')).strip():
        raise ValueError(f'{prefix}: inspect source, output and phone frames; record qualityReview.perceptualViewing and concrete observations.')
    if quality.get('verificationMethod') != 'visual-inspection':
        raise ValueError(f'{prefix}: record verificationMethod=visual-inspection for actual viewing, separately from pixel metrics.')
    for key in QUALITY_CHECKS:
        if quality.get(key) is not True:
            raise ValueError(f'{prefix}: explicit quality observation {key}=true is required; fix failed pixels before approving.')
    if media['kind'] == 'video':
        bounds = quality.get('reviewedRangeMs')
        start, end = media.get('trimStartMs', 0), media.get('trimEndMs')
        valid = (isinstance(bounds, list) and len(bounds) == 2 and
                 all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in bounds))
        if not valid or end is None or not bounds[0] <= start < end <= bounds[1]:
            raise ValueError(f'{prefix}: inspected video range must cover the selected real source range.')
        if quality.get('motionClarityPassed') is not True:
            raise ValueError(f'{prefix}: inspect motion across actual source/rendered frames, then record motionClarityPassed.')
    annotation = record.get('annotationReview') or {}
    if media.get('callouts'):
        from emphasis_targets import geometry_errors, review_checks
        target_errors = geometry_errors(media, prefix)
        if target_errors:
            raise ValueError('; '.join(target_errors))
        for key in ANNOTATION_CHECKS + review_checks(media):
            if annotation.get(key) is not True:
                raise ValueError(f'{prefix}: explicit annotation observation {key}=true is required.')
        if not str(annotation.get('observations', '')).strip() or not annotation.get('phaseFrames'):
            raise ValueError(f'{prefix}: annotation needs concrete notes and inspected in-progress/settled phaseFrames.')
    return quality, annotation


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    parser.add_argument("--frames", required=True, help="Actually inspected JSON rows: cue/shot/frame/png/phonePng plus explicit qualityReview and optional annotationReview findings.")
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    content = load_content(episode)
    shots = json.loads(Path(args.frames).read_text(encoding="utf-8"))
    frame_by_key = {(s["cue"], s["shot"]): s for s in shots}

    # Validate the whole input before copying pixels or replacing a valid review.
    for cue in content.CUE_DEFS:
        for index, visual in enumerate(cue.get('visuals', [])):
            key = (cue['id'], index)
            record = frame_by_key.get(key) or frame_by_key.get((cue['id'], str(index)))
            if record is None:
                raise ValueError(f'{key}: missing inspected shot row; record actual observations before building reviews.')
            checked_observations(visual['media'], record)
            asset = (episode / 'public' / visual['media']['asset']).resolve()
            if not asset.is_file() or not asset.is_relative_to((episode / 'public').resolve()):
                raise ValueError(f'{key}: actual source asset is missing or outside this episode/public.')
            for field in ('png', 'phonePng'):
                if not record.get(field) or not Path(record[field]).is_file():
                    raise ValueError(f'{key}: {field} must reference an actual inspected image.')
            for phase in (record.get('annotationReview') or {}).get('phaseFrames', []):
                path = episode / phase.get('file', '')
                if not path.is_file() or not path.resolve().is_relative_to(episode.resolve()) or phase.get('sha256') != sha(path):
                    raise ValueError(f'{key}: an inspected annotation phase image is missing or changed.')

    out_dir = episode / "qa" / "frames"
    out_dir.mkdir(parents=True, exist_ok=True)
    verified_at = dt.datetime.now().astimezone().isoformat()
    presentation = getattr(content, 'TOPIC', {}).get('visualPlan', {}).get('presentationVersion', 1)
    cues: list[list[dict]] = []

    for cue in content.CUE_DEFS:
        entries: list[dict] = []
        for index, visual in enumerate(cue.get("visuals", [])):
            media = visual["media"]
            review: dict = {}
            merged = media
            key = (cue["id"], index)
            record = frame_by_key.get(key) or frame_by_key.get((cue["id"], str(index)))
            if record is None:
                raise SystemExit(f"No inspected rendered frame recorded for {key}.")
            source_png = Path(record["png"])
            frame_rel = f"qa/frames/{cue['id']}-{index}.png"
            frame_abs = out_dir / f"{cue['id']}-{index}.png"
            frame_abs.write_bytes(source_png.read_bytes())
            phone_rel = f"qa/frames/{cue['id']}-{index}-phone.png"
            phone_abs = episode / phone_rel
            phone_abs.write_bytes(Path(record['phonePng']).read_bytes())
            asset_abs = episode / "public" / str(media["asset"])
            observed_quality, observed_annotation = checked_observations(media, record)
            quality = {
                **observed_quality,
                "status": "passed",
                "assetSha256": sha(asset_abs),
                "signature": quality_signature(merged, presentation),
                "renderedFrame": frame_rel,
                "renderedFrameSha256": sha(frame_abs),
                "phonePreview": phone_rel,
                "phonePreviewSha256": sha(phone_abs),
                "verifiedAt": verified_at,
                "observedBy": "production-ai",
            }
            review["qualityReview"] = quality
            if media.get("callouts"):
                review["annotationReview"] = {
                    **observed_annotation,
                    "status": "passed",
                    "assetSha256": sha(asset_abs),
                    "signature": annotation_signature(merged),
                    "renderedFrame": frame_rel,
                    "renderedFrameSha256": sha(frame_abs),
                    "verifiedAt": verified_at,
                }
            entries.append(review)
        cues.append(entries)

    target = episode / "data" / "media_reviews.json"
    target.write_text(
        json.dumps(
            {
                "version": 1,
                "episodeDate": args.date,
                "generatedAt": verified_at,
                "note": (
                    "Written from the production AI's own inspection of one rendered still per "
                    "visual shot; frames are kept under qa/frames and hash-bound here."
                ),
                "cues": cues,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"written": str(target), "cues": len(cues),
                      "visuals": sum(len(c) for c in cues)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
