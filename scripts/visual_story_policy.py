"""Check demo acquisition and Chinese-viewer suitability, never certify visual QA.

Explicit opt-in preserves historical episodes. A small paragraph-level plan is
created by the production AI, not another question/approval for the user.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import urlparse

POLICY_VERSION = 2
PLAN_FILE = "data/visual_story_plan.json"
VIDEO_SUFFIXES = {".mp4", ".webm", ".mov", ".m4v"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().lower()


def local(root: Path, relative: str) -> Path:
    p = (root / relative).resolve()
    if not relative or Path(relative).is_absolute() or not p.is_relative_to(root.resolve()):
        raise ValueError("file must stay inside the episode")
    if not p.is_file():
        raise ValueError(f"missing actual file: {relative}")
    return p


def han(text: object) -> int:
    return sum("\u4e00" <= c <= "\u9fff" for c in str(text or ""))


def shots(cues: list[dict]) -> list[dict]:
    rows = []
    for c in cues:
        if not isinstance(c, dict):
            continue
        for item in c.get("visuals") or [c]:
            if not isinstance(item, dict):
                continue
            m = item.get("media") or c.get("videoMedia") or c.get("evidence") or {}
            if not isinstance(m, dict) or not m.get("asset"):
                continue
            rows.append({"cueId": c.get("id"), "chapter": str(c.get("chapter") or "topic"),
                         "cue": c, "media": m})
    return rows


def visible_editorial_text(cue: dict, extra: list[str]) -> list[str]:
    result = list(extra)
    # These fields are actually rendered by the daily composition, outside the
    # source image. Narration/subtitles alone do not make English walls readable.
    for block in cue.get("sceneBlocks") or []:
        if isinstance(block, dict):
            result.extend(str(block.get(k, "")) for k in ("title", "body"))
    return result


def check_language(media: dict, prefix: str, errors: list[str], companion: list[str] = ()) -> None:
    if media.get("kind") == "video" or Path(str(media.get("asset", ""))).suffix.lower() in VIDEO_SUFFIXES:
        return  # A few UI labels are allowed; the motion/action conveys meaning.
    readability = media.get("readability") or {}
    text_required = media.get("contentKind") in {"text", "mixed"} or (
        media.get("contentKind") not in {"chart", "table"} and isinstance(readability, dict) and readability.get("mode") in {"text", "mixed"})
    if not text_required:
        return  # Diagrams/charts retain authentic labels; their normal QA remains.
    strategy = media.get("translationStrategy") or {}
    treatment = media.get('viewerTextTreatment') or {}
    if treatment.get('mode') == 'source-overlay-translation':
        from chinese_evidence import overlay_metadata_errors
        # Full source hash/dimensions are checked with the real public directory
        # by check_content; a label or left summary alone never counts as translation.
        errors.extend(overlay_metadata_errors(media, prefix))
        return
    if (media.get('viewerTextTreatment') or {}).get('mode')=='parallel-translation':
        errors.append(f'{prefix}: Chinese must remain inside the source image; no separate translation panel.');return
    lang = str(media.get("sourceLanguage") or (strategy.get("sourceLanguage") if isinstance(strategy, dict) else "") or "").lower()
    if lang in {"zh", "zh-cn", "zh-hans", "visual"}:
        return
    translated = media.get("translationMode") in {"native", "browser-translated"} or media.get("translation") in {"page-native", "browser", "x-native"}
    if translated:
        excerpt = media.get("visibleChineseExcerpt") or (strategy.get("visibleChineseExcerpt") if isinstance(strategy, dict) else "")
        if han(excerpt) < 4:
            errors.append(f"{prefix}: translated text needs an actually visible Chinese excerpt, not just a translated label.")
        return
    errors.append(f'{prefix}: meaningful English text needs Chinese inside the source image: use a native/translated capture or measured source-overlay-translation regions. A separate Chinese scene block/key point does not translate the image.')


def check_story(episode: Path, cues: list[dict], version: int | None, plan_file: str = PLAN_FILE,
                companion: list[str] = (), timeline: dict | None = None) -> tuple[list[str], list[str]]:
    if version is None:
        return [], []
    if version not in {1, 2} or isinstance(version, bool):
        return ["Unsupported VISUAL_STORY_POLICY_VERSION; use 2 for current production."], []
    errors, warnings = [], []
    rows = shots(cues)
    from chinese_evidence import POLICY as ARTICLE_POLICY
    content = content_data(episode) if (episode / 'script/content.py').is_file() else {}
    article_policy = content.get('CHINESE_EVIDENCE_POLICY') == ARTICLE_POLICY
    if not article_policy:
        for row in rows:
            check_language(row["media"], str(row["cueId"]), errors,
                           visible_editorial_text(row["cue"], list(companion)))
    try:
        plan = json.loads(local(episode, plan_file).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, json.JSONDecodeError) as e:
        return errors + [f"Visual story plan: {e}. Production AI prepares this internally before audio; no user checkpoint."], warnings
    if not isinstance(plan, dict) or plan.get("version") != version or not isinstance(plan.get("segments"), list):
        return errors + [f"Visual story plan needs version={version} and segments[]."], warnings
    if content:
        from source_media_review import check_early
        errors.extend(check_early(episode, {**content, 'CUE_DEFS': cues} if article_policy else content))
        from topic_motion_search import check_choices
        errors.extend(check_choices(episode, content, plan, cues=cues))
    all_cues = {str(c.get("id")): c for c in cues if isinstance(c, dict)}
    factual = {cid for cid,c in all_cues.items() if not (
        str(c.get("kind", "")).lower().startswith(("fixedintro", "outro")) or
        c.get("visualType") in {"intro", "outro"} or c.get("chapter") in {"intro", "outro"})}
    covered = set()
    for i,s in enumerate(plan["segments"]):
        p = f"visual story segment {i+1}"
        if not isinstance(s,dict):
            errors.append(f"{p}: must be an object."); continue
        ids = s.get("cueIds") or []
        if not isinstance(ids,list) or not ids or any(not isinstance(cid,str) or cid not in all_cues for cid in ids):
            errors.append(f"{p}: bind the actual cueIds of this continuous paragraph."); continue
        overlap = covered.intersection(ids)
        if overlap:
            errors.append(f"{p}: duplicate planned cues: {sorted(overlap)}")
        covered.update(ids)
        if s.get("intent") not in {"demonstration", "proof", "context"} or not str(s.get("reason", "")).strip():
            errors.append(f"{p}: record demonstration/proof/context and the concrete viewing goal.")
        candidates = [r for r in rows if r["cueId"] in ids]
        if s.get("intent") != "demonstration" and any(all_cues[cid].get("visualIntent") == "demonstration" for cid in ids):
            errors.append(f"{p}: a demonstration paragraph may not be relabelled as generic proof/context.")
        if version == 2:
            continue  # Each actual example is checked below, including suitable stills.
        if s.get("intent") != "demonstration":
            if any(all_cues[cid].get("visualIntent") == "demonstration" for cid in ids):
                errors.append(f"{p}: a demonstration paragraph may not be relabelled as generic proof/context.")
            continue
        if s.get("status") == "selected":
            try:
                asset_rel = s.get("asset", "")
                asset = local(episode / "public", asset_rel)
                if asset.suffix.lower() not in VIDEO_SUFFIXES:
                    raise ValueError("select an actual video, not an animated still/scroll")
                if str(s.get("assetSha256", "")).lower() != sha(asset):
                    raise ValueError("selected asset hash is stale")
                matches = [r["media"] for r in candidates if r["media"].get("asset") == asset_rel and
                           r["media"].get("purpose") == "evidence" and
                           r["media"].get("footageType") == "demo"]
                if not matches:
                    raise ValueError("the acquired demo is not actually used as direct evidence in this paragraph")
                receipt = json.loads(local(episode,s.get("receiptFile", "")).read_text(encoding="utf-8-sig"))
                if not isinstance(receipt, dict):
                    raise ValueError("acquisition receipt must be an object")
                if receipt.get("status") not in {"recorded", "downloaded", "user-provided"} or str(receipt.get("sha256", "")).lower() != sha(asset):
                    raise ValueError("the acquisition receipt does not bind a completed download/recording to this asset")
                if not receipt.get("sourceUrl") or receipt.get("sourceUrl") != s.get("sourceUrl"):
                    raise ValueError("use the acquisition receipt's actual source URL")
                if any((m.get("captureUrl") or m.get("sourceUrl")) != s.get("sourceUrl") for m in matches):
                    raise ValueError("the selected media source differs from its acquisition receipt")
                if receipt.get("captureMethod") == "screen-recording":
                    if receipt.get("footageType") != "demo" or not receipt.get("actions") or receipt.get("capturedFrameCount", 0) < 2:
                        raise ValueError("webpage scroll/still footage cannot be registered as a functional demo")
                    if any(m.get("captureMethod") != "screen-recording" for m in matches):
                        raise ValueError("a real web recording cannot be labelled as a publisher-uploaded original video")
            except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
                errors.append(f"{p}: {e}")
        elif s.get("status") == "unavailable":
            attempts = s.get("attempts") or []
            if not isinstance(attempts,list) or not attempts:
                errors.append(f"{p}: a still fallback requires a real bounded acquisition/capture failure, not 'no standalone video found'.")
            for a in attempts:
                try:
                    record = json.loads(local(episode,a.get("receiptFile", "")).read_text(encoding="utf-8-sig"))
                    if not isinstance(record, dict) or record.get("status") != "failed" or not record.get("error") or record.get("sourceUrl") != a.get("url"):
                        raise ValueError("fallback receipt must document the actual failure for this URL")
                except (OSError,ValueError,AttributeError,json.JSONDecodeError) as e:
                    errors.append(f"{p}: {e}")
            if not candidates:
                errors.append(f"{p}: choose a coherent real result/diagram fallback internally.")
            warnings.append(f"{p}: demo unavailable; inspect the selected real fallback. Do not add unrelated video to meet a quota.")
        else:
            errors.append(f"{p}: select the available demo or record a real unavailable fallback. This is an internal repair, not another user approval.")
    if factual-covered:
        errors.append(f"Visual story plan missing paragraphs/cues: {', '.join(sorted(factual-covered))}. Group consecutive cues; one record per sentence is unnecessary.")
    if version == 2:
        from visual_example_coverage import coverage
        errors.extend(coverage(episode, cues, plan['segments'], timeline))
    return list(dict.fromkeys(errors)), list(dict.fromkeys(warnings))


def content_data(episode: Path) -> dict:
    spec = importlib.util.spec_from_file_location("visual_story_content",episode/"script/content.py")
    m = importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return vars(m)


def main() -> None:
    from episode_paths import PROJECT_DIR
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date",required=True)
    a=p.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:-(?:[2-9]|[1-9]\d+))?",a.date):
        p.error("Use the actual episode ID, including the -2 suffix when applicable.")
    episode=PROJECT_DIR/a.date;content=content_data(episode)
    extra=[str(x.get("text", "")) if isinstance(x,dict) else str(x) for x in content.get("TOPIC",{}).get("keyPoints",[])]
    errors,warnings=check_story(episode,content.get("CUE_DEFS",[]),content.get("VISUAL_STORY_POLICY_VERSION"),
                                content.get("VISUAL_STORY_PLAN_FILE",PLAN_FILE),extra)
    report={"status":"needs-changes" if errors else "selection-check-passed", "errors":errors,"warnings":warnings,
            "contentSha256":sha(episode/"script/content.py"),"note":"Selection/provenance check only. Actual source motion, phone-size and full-render QA remain required."}
    dest=episode/"qa/visual-story-check.json";dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
