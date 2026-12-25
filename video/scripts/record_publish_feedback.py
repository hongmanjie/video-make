"""Record post-publish performance data for an episode.

发布完成后登记标题与平台，发布后第 3 天补充播放、互动、完播和评论区主题，
写入本期 ``data/publish_feedback.json``。下一期选题复核和标题迭代必须先读
上一期这份文件；本脚本只记录数据，不做任何发布动作。
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, validate_date


FEEDBACK_VERSION = 2
PLATFORMS = ("douyin", "wechat", "bilibili")
CN_TZ = timezone(timedelta(hours=8))


def _now() -> str:
    return datetime.now(CN_TZ).strftime("%Y-%m-%d %H:%M+08:00")


def _default_title(episode_dir: Path, platform: str = "douyin") -> str:
    copy_path = episode_dir / "output" / {"douyin": "douyin-copy.txt", "wechat": "wechat-video-copy.txt", "bilibili": "bilibili-copy.txt"}[platform]
    if copy_path.is_file():
        lines = [line.strip() for line in copy_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for index, line in enumerate(lines):
            if line.startswith("【标题】"):
                return line.removeprefix("【标题】").strip() or (lines[index + 1] if index + 1 < len(lines) and not lines[index + 1].startswith("【") else "")
        if lines and not lines[0].startswith("【"):
            return lines[0]
    return ""


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"Cannot parse existing {path}: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit(f"Existing {path} is not a JSON object")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description="Record publish-layer feedback for an episode.")
    parser.add_argument("--date", required=True, help="Episode date in YYYY-MM-DD format")
    parser.add_argument("--platform", choices=PLATFORMS, default="douyin")
    parser.add_argument("--title", default="", help="Actual title on this platform; otherwise use that platform's copy")
    parser.add_argument("--published-at", default="", help="Actual publish time, e.g. 2026-08-29 20:41")
    parser.add_argument("--views", type=int, default=None)
    parser.add_argument("--likes", type=int, default=None)
    parser.add_argument("--comments", type=int, default=None)
    parser.add_argument("--shares", type=int, default=None)
    parser.add_argument("--favorites", type=int, default=None)
    parser.add_argument("--completion-rate", type=float, default=None, help="0-1, e.g. 0.42")
    parser.add_argument("--exit-2s-rate", type=float, default=None, help="0-1; omit if not supplied by platform analytics")
    parser.add_argument("--retention-5s-rate", type=float, default=None, help="0-1; omit if unavailable")
    parser.add_argument("--average-watch-seconds", type=float, default=None)
    parser.add_argument("--new-followers", type=int, default=None)
    parser.add_argument("--profile-visits", type=int, default=None)
    parser.add_argument("--traffic", choices=("organic", "paid", "mixed", "unknown"), default=None)
    parser.add_argument("--snapshot", choices=("24h", "72h", "other"), default="other")
    parser.add_argument("--experiment", default="", help="One changed variable and its hypothesis")
    parser.add_argument("--comment-theme", action="append", default=[], help="Top comment theme; repeatable")
    parser.add_argument("--lesson", default="", help="One-line lesson for the next episode")
    args = parser.parse_args()
    for key in ("completion_rate", "exit_2s_rate", "retention_5s_rate"):
        value = getattr(args, key)
        if value is not None and (not math.isfinite(value) or not 0 <= value <= 1):
            parser.error(f"--{key.replace('_', '-')} must be a finite proportion from 0 to 1")
    for key in ("views", "likes", "comments", "shares", "favorites", "average_watch_seconds", "new_followers", "profile_visits"):
        value = getattr(args, key)
        if value is not None and (not math.isfinite(value) or value < 0):
            parser.error(f"--{key.replace('_', '-')} must be nonnegative")

    episode_dir = PROJECT_DIR / validate_date(args.date)
    data_dir = episode_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / "publish_feedback.json"

    record = _load(path)
    if record is None:
        record = {
            "version": FEEDBACK_VERSION,
            "episodeDate": episode_dir.name,
            "title": "",
            "platforms": {name: {} for name in PLATFORMS},
            "commentThemes": [],
            "lessons": [],
        }
    record.setdefault("platforms", {name: {} for name in PLATFORMS})
    record.setdefault("commentThemes", [])
    record.setdefault("lessons", [])

    platform: dict[str, Any] = dict(record["platforms"].get(args.platform) or {})
    record["version"] = FEEDBACK_VERSION
    title = args.title.strip() or str(platform.get("title") or "") or _default_title(episode_dir, args.platform)
    if title:
        platform["title"] = title
    if args.traffic:
        platform["traffic"] = args.traffic
    if args.experiment:
        platform["experiment"] = args.experiment
    metrics_recorded = False
    for key, value in (
        ("views", args.views),
        ("likes", args.likes),
        ("comments", args.comments),
        ("shares", args.shares),
        ("favorites", args.favorites),
        ("completionRate", args.completion_rate),
        ("exit2sRate", args.exit_2s_rate),
        ("retention5sRate", args.retention_5s_rate),
        ("averageWatchSeconds", args.average_watch_seconds),
        ("newFollowers", args.new_followers),
        ("profileVisits", args.profile_visits),
    ):
        if value is not None:
            platform[key] = value
            metrics_recorded = True
    if args.published_at:
        platform["publishedAt"] = args.published_at
    if metrics_recorded or args.comment_theme:
        platform["collectedAt"] = _now()
        # Store only measurements supplied in this observation. An unavailable
        # metric stays absent instead of inheriting a stale 24h value at 72h.
        snapshot = {"at": _now(), "window": args.snapshot, "title": platform.get("title", ""), "traffic": platform.get("traffic", "unknown")}
        for key, arg in (("views", "views"), ("likes", "likes"), ("comments", "comments"), ("shares", "shares"), ("favorites", "favorites"), ("completionRate", "completion_rate"), ("exit2sRate", "exit_2s_rate"), ("retention5sRate", "retention_5s_rate"), ("averageWatchSeconds", "average_watch_seconds"), ("newFollowers", "new_followers"), ("profileVisits", "profile_visits")):
            if getattr(args, arg) is not None:
                snapshot[key] = getattr(args, arg)
        snapshot["commentThemes"] = [theme.strip() for theme in args.comment_theme if theme.strip()]
        platform.setdefault("snapshots", []).append(snapshot)
    record["platforms"][args.platform] = platform

    for theme in args.comment_theme:
        if theme.strip() and theme.strip() not in record["commentThemes"]:
            record["commentThemes"].append(theme.strip())
    if args.lesson.strip():
        record["lessons"].append({"at": _now(), "note": args.lesson.strip()})

    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "recorded", "path": str(path), "record": record}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
