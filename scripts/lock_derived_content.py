from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path
from types import ModuleType

from episode_paths import PROJECT_DIR, resolve_episode_dir
from account_cover_family import STYLE, title_units
from cover_layout import publish_only


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("derived_lock_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def canonical_narration(sentences: list[str]) -> str:
    return "".join(str(value).strip() for value in sentences)


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def digest_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def derived_snapshot(content: ModuleType, episode_dir: Path) -> dict[str, object]:
    topic = getattr(content, "TOPIC", {})
    topic_dict = dict(topic) if isinstance(topic, dict) else {}
    cover_path = episode_dir / "public" / "cover-data.json"
    cover: dict[str, object] = {}
    if cover_path.is_file():
        try:
            loaded = json.loads(cover_path.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, dict):
                cover = loaded
        except (OSError, json.JSONDecodeError):
            cover = {}
    visual_plan = topic_dict.get('visualPlan', {})
    presentation = visual_plan.get('presentationVersion', 1)
    return {
        **({"coverStyle": STYLE, "coverSeriesKind": str(cover.get("seriesKind", ""))} if cover.get("coverStyle") == STYLE else {}),
        **({"bilibiliTitle": str(getattr(content, "BILIBILI_TITLE", ""))} if int(getattr(content, "PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2 else {}),
        **({"keyPoints": topic_dict.get("keyPoints", [])} if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5 and topic_dict.get("visualPlan",{}).get("presentationVersion",1)<2 else {}),
        "title": str(getattr(content, "TITLE", "")),
        **({"presentationVersion":presentation} if presentation>=2 else {}),
        **({"watermarkText":visual_plan.get("watermarkText", "今天ai圈发生了什么" if presentation>=4 else "AI 热点")} if presentation>=3 else {}),
        "titleLines": [str(value) for value in list(getattr(content, "TITLE_LINES", []))],
        "summary": str(topic_dict.get("summary", "")),
        "audienceValue": str(topic_dict.get("audienceValue", "")),
        "eyebrow": str(topic_dict.get("eyebrow", "")),
        "douyinCopy": str(getattr(content, "DOUYIN_COPY", "")),
        **({"deliveryProfile": cover["deliveryProfile"]} if publish_only(cover) else
           {"wechatCopy": str(getattr(content, "WECHAT_VIDEO_COPY", ""))}),
        "coverOverview": str(cover.get("overview", "")),
        "coverTitleLine1": str(cover.get("titleLine1", "")),
        "coverTitleLine2": str(cover.get("titleLine2", "")),
        "coverSubtitle": str(cover.get("subtitle", "")),
        "coverEyebrow": str(cover.get("eyebrow", "")),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Lock narration-derived display copy after it is regenerated from the user final."
    )
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(None, args.date)
    content = load_content(episode_dir / "script" / "content.py")

    lock_path = episode_dir / str(
        getattr(content, "NARRATION_LOCK_FILE", "data/narration_lock.json")
    )
    if not lock_path.is_file():
        raise SystemExit(f"Run narration:lock first; missing {lock_path}")
    try:
        narration_lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Invalid narration lock: {error}") from error
    if narration_lock.get("status") != "passed":
        raise SystemExit("Narration lock has not passed; regenerate derivatives only from a locked user final.")

    sentences = [str(value).strip() for value in getattr(content, "NARRATION_SENTENCES", [])]
    if not sentences:
        raise SystemExit("NARRATION_SENTENCES is empty.")
    narration_hash = digest_text(canonical_narration(sentences))
    if narration_hash != str(narration_lock.get("narrationTextSha256", "")).upper():
        raise SystemExit(
            "NARRATION_SENTENCES does not match the locked user final. "
            "Re-lock narration first, then regenerate title/summary/publish copy."
        )

    user_final_path = episode_dir / str(
        getattr(content, "NARRATION_USER_FINAL_FILE", "input/narration-user-final.txt")
    )
    if not user_final_path.is_file():
        raise SystemExit(f"Missing user final: {user_final_path}")

    snapshot = derived_snapshot(content, episode_dir)
    if len(snapshot["titleLines"]) != 2 or not all(
        str(value).strip() for value in snapshot["titleLines"]  # type: ignore[union-attr]
    ):
        raise SystemExit("TITLE_LINES must contain exactly two non-empty lines before locking derivatives.")
    required = ("summary", "audienceValue", "eyebrow", "douyinCopy")
    if "wechatCopy" in snapshot:
        required += ("wechatCopy",)
    for key in required:
        if not str(snapshot[key]).strip():
            raise SystemExit(f"Derived field {key} is empty; regenerate it from the user final first.")
    if snapshot.get("coverStyle") == STYLE:
        if snapshot.get("coverSeriesKind") != "topic":
            raise SystemExit("New hotspot covers must declare seriesKind=topic.")
        for key in ("coverTitleLine1", "coverTitleLine2"):
            value = str(snapshot[key]).strip()
            if not value or "\n" in value or title_units(value) > 7.9:
                raise SystemExit(f"{key} must fit the shared two-line large-title cover.")
    elif not str(snapshot["coverOverview"]).strip():
        raise SystemExit("cover-data.json overview is empty; regenerate it from the user final first.")

    derived_hash = digest_text(
        json.dumps(snapshot, ensure_ascii=False, sort_keys=True)
    )
    lock = {
        "version": 1,
        "status": "passed",
        "narrationTextSha256": narration_hash,
        "narrationFileSha256": digest_file(user_final_path),
        "narrationLockedAt": str(narration_lock.get("lockedAt", "")),
        "derivedSha256": derived_hash,
        "derived": snapshot,
        "lockedAt": datetime.now().astimezone().isoformat(),
    }
    output_path = episode_dir / str(
        getattr(content, "DERIVED_LOCK_FILE", "data/derived_content_lock.json")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"status": "passed", "lock": str(output_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
