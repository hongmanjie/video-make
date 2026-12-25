"""Real, muted source clips for landscape dailies; context is not fact proof."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import subprocess
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
from daily_layout import LANDSCAPE, evidence_slot, phone_size, profile_name
from episode_paths import PROJECT_DIR, validate_date
from process_voiceover import find_binary


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=16)
def probe(path: str, digest: str) -> dict:
    result = subprocess.run([str(find_binary("ffprobe")), "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                            check=True, capture_output=True, encoding="utf-8", timeout=30)
    return json.loads(result.stdout)


def presentation(media: dict, cue: dict, layout: str) -> str:
    payload = {"assetSha256": media.get("assetSha256"), "trimStartMs": media.get("trimStartMs"),
               "trimEndMs": media.get("trimEndMs"), "layoutProfile": layout,
               "visualLayout": cue.get("visualLayout", "split"), "muted": True}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def frame_proofs(asset: Path, media: dict, cue: dict, layout: str) -> list[Image.Image]:
    start, end = media["trimStartMs"], media["trimEndMs"]
    slot = evidence_slot({"layoutProfile": layout, "visualLayout": cue.get("visualLayout", "split")})
    result = []
    for ms in (start, (start + end) / 2, max(start, end - 100)):
        completed = subprocess.run([str(find_binary("ffmpeg")), "-v", "error", "-ss", str(ms / 1000), "-i", str(asset),
                                    "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-threads", "1", "pipe:1"],
                                   check=True, capture_output=True, timeout=30)
        with Image.open(io.BytesIO(completed.stdout)) as original:
            original = original.convert("RGB")
            scale = min(slot[0] / original.width, slot[1] / original.height)
            fitted = original.resize((round(original.width * scale), round(original.height * scale)), Image.Resampling.LANCZOS)
            proof = Image.new("RGB", slot, "#fafbfd")
            proof.paste(fitted, ((slot[0] - fitted.width) // 2, (slot[1] - fitted.height) // 2))
            result.append(proof)
    return result


def video_cues(timeline: dict) -> list[dict]:
    """Keep narration cues intact while validating every real clip in a sentence."""
    result = []
    for cue in timeline.get("cues", []):
        visuals = cue.get("visuals") or []
        if not visuals:
            result.append(cue)
            continue
        cursor = cue["startMs"]
        for index, visual in enumerate(visuals):
            start, end = visual.get("startMs"), visual.get("endMs")
            if start != cursor or not isinstance(end, (int, float)) or not start < end <= cue["endMs"]:
                raise ValueError(f"{cue['id']}: visual clips must cover the aligned cue without gaps or overlaps")
            media = visual.get("media") or {}
            if Path(str(media.get("asset", ""))).suffix.lower() not in {".mp4", ".webm", ".mov", ".m4v"}:
                cursor = end
                continue
            if media.get("playbackStartMs") != start:
                raise ValueError(f"{cue['id']}: clip playback must start at its actual visual boundary")
            result.append({**cue, "id": f"{cue['id']}/visual-{index+1}", "startMs": start,
                           "endMs": end, "videoMedia": media, "visuals": []})
            cursor = end
        if cursor != cue["endMs"]:
            raise ValueError(f"{cue['id']}: visual clips must reach the aligned cue end")
    return result


def validate_video_media(episode: Path, timeline: dict, sources: dict[str, dict]) -> tuple[list[str], set[str]]:
    errors, covered, seen = [], set(), set()
    layout = profile_name(timeline)
    try:
        cues = video_cues(timeline)
    except (ValueError, TypeError, KeyError) as error:
        return [str(error)], set()
    for i, cue in enumerate(cues):
        if not isinstance(cue, dict) or not cue.get("videoMedia"):
            continue
        media = cue["videoMedia"]
        label = str(cue.get("id", i))
        if layout != LANDSCAPE or not isinstance(media, dict):
            errors.append(f"{label}: videoMedia requires the landscape daily profile and an object")
            continue
        if cue.get("evidence") or cue.get("focusMarks"):
            errors.append(f"{label}: use one image or one video per cue; still-image marks cannot track a moving clip")
        shot = media.get("shotId")
        if not isinstance(shot, str) or not shot.strip():
            errors.append(f"{label}: videoMedia needs a stable shotId")
            continue
        if i > 0 and isinstance(cues[i - 1], dict) and isinstance(cues[i - 1].get("videoMedia"), dict) and cues[i - 1]["videoMedia"].get("shotId") == shot:
            previous = cues[i - 1]["videoMedia"]
            if any(media.get(k) != previous.get(k) for k in ("asset", "assetSha256", "trimStartMs", "trimEndMs", "purpose", "sourceId")) or cue.get("visualLayout", "split") != cues[i - 1].get("visualLayout", "split"):
                errors.append(f"{label}: a continuous shot must keep its source, trim and geometry unchanged")
            if media.get("sourceId") not in cue.get("sourceIds", []):
                errors.append(f"{label}: each continuous cue must bind its video sourceId")
            if cue.get("evidenceRequired") is True and media.get("purpose") != "evidence":
                errors.append(f"{label}: context cannot replace required fact proof")
            if media.get("purpose") == "evidence":
                covered.add(str(cue.get("chapter", "")))
            continue
        if shot in seen:
            errors.append(f"{label}: shotId cannot restart after a different shot; use a new id and trim")
        seen.add(shot)
        try:
            asset = (episode / "public" / media["asset"]).resolve()
            asset.relative_to((episode / "public").resolve())
            if asset.suffix.lower() not in {".mp4", ".webm", ".mov"} or not asset.is_file():
                raise ValueError("use an existing MP4/WebM/MOV under public/")
            digest = sha(asset)
            if media.get("assetSha256") != digest:
                raise ValueError("assetSha256 differs from the actual source clip")
            metadata = probe(str(asset), digest)
            stream = next(s for s in metadata["streams"] if s.get("codec_type") == "video")
            width, height = int(stream["width"]), int(stream["height"])
            duration = float(metadata["format"]["duration"]) * 1000
            if min(width, height) < 360 or max(width, height) < 640:
                raise ValueError("source clip is too small for clear landscape presentation")
            if media.get("width") != width or media.get("height") != height:
                raise ValueError("record the probed source dimensions")
            if (stream.get("side_data_list") or stream.get("tags", {}).get("rotate")) and any(d.get("rotation", 0) for d in stream.get("side_data_list", [])):
                raise ValueError("normalize display rotation losslessly before registering the source")
            start, end = media.get("trimStartMs"), media.get("trimEndMs")
            if any(isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) for t in (start, end)) or not 0 <= start < end <= duration + 40:
                raise ValueError("trim is outside the real source duration")
            last = i
            while last + 1 < len(cues) and isinstance(cues[last + 1], dict) and isinstance(cues[last + 1].get("videoMedia"), dict) and cues[last + 1]["videoMedia"].get("shotId") == shot:
                last += 1
            shot_duration = cues[last]["endMs"] - cue["startMs"]
            if abs(end - start - shot_duration) > 34:
                raise ValueError("trim duration must match the aligned continuous shot within one frame; do not loop or freeze to fill it")
            slot = evidence_slot({"layoutProfile": layout, "visualLayout": cue.get("visualLayout", "split")})
            if min(slot[0] / width, slot[1] / height) > 1.5:
                raise ValueError("source needs excessive enlargement; acquire a clearer original")
            source = sources.get(media.get("sourceId"))
            if not isinstance(source, dict) or media.get("sourceId") not in cue.get("sourceIds", []):
                raise ValueError("bind video sourceId to both sources.json and this cue")
            urls = {source.get(k) for k in ("url", "sourceUrl", "source_url") if isinstance(source.get(k), str)}
            url = media.get("sourceUrl", "")
            if url not in urls or urlparse(url).scheme not in {"http", "https"}:
                raise ValueError("sourceUrl must match the registered original source")
            purpose = media.get("purpose")
            if purpose not in {"evidence", "context"} or not str(media.get("relevanceReason", "")).strip():
                raise ValueError("declare evidence/context and the concrete relationship to the narration")
            if purpose == "evidence":
                if media.get("factType") not in {"official-release", "product-update", "product-workflow", "media-report"} or media.get("sourceRole") not in {"official-video", "original-demonstration", "reliable-media"}:
                    raise ValueError("video fact proof requires an original release/demonstration; prices, quotes and benchmarks need readable still evidence")
                covered.add(str(cue.get("chapter", "")))
            if purpose == "context" and cue.get("evidenceRequired") is True:
                raise ValueError("a related context clip cannot replace required fact proof")
            review = media.get("qualityReview", {})
            if not isinstance(review, dict):
                raise ValueError("video needs an actual qualityReview object")
            if review.get("status") != "passed" or review.get("assetSha256") != digest or review.get("presentationSha256") != presentation(media, cue, layout):
                raise ValueError("inspect source frames and phone proofs; video review is absent or stale")
            if any(review.get(k) is not True for k in ("sourceMatchesClaim", "noImportantContentClipped", "phoneReadable")) or not str(review.get("inspectionNotes", "")).strip():
                raise ValueError("record the actual source match, framing and phone inspection")
            datetime.fromisoformat(str(review.get("viewedAt", "")).replace("Z", "+00:00"))
            expected = frame_proofs(asset, media, cue, layout)
            proofs = review.get("proofs", [])
            if not isinstance(proofs, list) or len(proofs) != 3:
                raise ValueError("video requires source-derived start/mid/end frame proofs")
            for proof, frame in zip(proofs, expected):
                for key, hash_key, expected_image in (("path", "sha256", frame), ("phonePreview", "phoneSha256", frame.resize(phone_size({"layoutProfile": layout}, frame.size), Image.Resampling.LANCZOS))):
                    path = (episode / proof[key]).resolve()
                    path.relative_to(episode.resolve())
                    if proof[hash_key] != sha(path):
                        raise ValueError("video proof hash changed")
                    with Image.open(path) as actual:
                        if actual.size != expected_image.size or actual.convert("RGB").tobytes() != expected_image.tobytes():
                            raise ValueError("video proof does not reproduce the actual source at its rendered size")
        except (OSError, ValueError, TypeError, KeyError, StopIteration, subprocess.SubprocessError) as error:
            errors.append(f"{label}: {error}")
    return errors, covered


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate source-clip frame proofs for real inspection; never marks passed.")
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode = PROJECT_DIR / validate_date(args.date)
    timeline = json.loads((episode / "public/cue.json").read_text(encoding="utf-8-sig"))
    layout = profile_name(timeline)
    if layout != LANDSCAPE:
        raise SystemExit("Source clip presentation is enabled for landscape dailies.")
    output = episode / "qa/video-proofs"
    output.mkdir(parents=True, exist_ok=True)
    records, seen = [], set()
    for cue in video_cues(timeline):
        media = cue.get("videoMedia")
        if not isinstance(media, dict) or media["shotId"] in seen:
            continue
        seen.add(media["shotId"])
        asset = (episode / "public" / media["asset"]).resolve()
        asset.relative_to((episode / "public").resolve())
        if media.get("assetSha256") != sha(asset):
            raise SystemExit("Register the real assetSha256 before generating proofs.")
        digest = presentation(media, cue, layout)
        proofs = []
        for i, frame in enumerate(frame_proofs(asset, media, cue, layout)):
            path, phone = output / f"{digest[:16]}-{i}.png", output / f"{digest[:16]}-{i}-phone.png"
            frame.save(path)
            frame.resize(phone_size({"layoutProfile": layout}, frame.size), Image.Resampling.LANCZOS).save(phone)
            proofs.append({"path": path.relative_to(episode).as_posix(), "sha256": sha(path), "phonePreview": phone.relative_to(episode).as_posix(), "phoneSha256": sha(phone)})
        records.append({"shotId": media["shotId"], "status": "needs_review", "assetSha256": sha(asset), "presentationSha256": digest,
                        "proofs": proofs, "sourceMatchesClaim": None, "noImportantContentClipped": None,
                        "phoneReadable": None, "viewedAt": None, "inspectionNotes": None})
    report = output / "review-template.json"
    report.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
