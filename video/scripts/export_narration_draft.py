"""Export the spoken text for user review without exposing production settings."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from episode_paths import PROJECT_DIR, validate_date
from narration_approval import narration_digest
from narration_review import load_content


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def export_text(content: dict, date: str) -> dict[str, str]:
    sentences = content.get("NARRATION_SENTENCES", [])
    if not sentences or any(not isinstance(s, str) or not s.strip() for s in sentences):
        raise ValueError("NARRATION_SENTENCES must contain nonempty spoken sentences.")
    cues = content.get("CUE_DEFS", [])
    if len(cues) != len(sentences):
        raise ValueError("Cue/sentence counts differ; fix the mapping before exporting.")
    lines = [f"# {date} 旁白稿", ""]
    last_chapter = None
    for sentence, cue in zip(sentences, cues):
        chapter = str(cue.get("chapter", ""))
        if chapter != last_chapter:
            if chapter == "intro":
                heading = "开场"
            elif chapter == "outro":
                heading = "结尾"
            else:
                heading = str(cue.get("label") or chapter)
            lines.extend([f"## {heading}", ""])
            last_chapter = chapter
        lines.extend([sentence, ""])
    return {
        "旁白稿.md": "\n".join(lines),
        "旁白稿.txt": "\n\n".join(sentences) + "\n",
    }


def export_reviewed_titles(content: dict, review: dict) -> str:
    from title_policy import validate_auto_titles
    candidates = review.get('titleCandidates', []) if isinstance(review, dict) else []
    selected = [c for c in candidates if isinstance(c, dict) and c.get('selected') is True] if isinstance(candidates, list) else []
    if not isinstance(review, dict) or review.get('status') != 'passed' or len(selected) != 1:
        raise ValueError('Review and internally select one publish title before draft handoff.')
    errors = validate_auto_titles(review, selected_text=selected[0].get('text'), bilibili_title=content.get('BILIBILI_TITLE', ''))
    if errors:
        raise ValueError('\n'.join(errors))
    platforms = review['platformTitles']
    return '# 发布标题\n\n抖音：'+platforms['douyin']+'\n\nB 站：'+platforms['bilibili']+'\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--check", action="store_true", help="Verify exports match the current script.")
    args = parser.parse_args()
    date = validate_date(args.date)
    episode = PROJECT_DIR / date
    content = load_content(episode / "script/content.py")
    exports = export_text(content, date)
    if int(content.get('PUBLISH_TITLE_POLICY_VERSION', 0)) >= 2:
        title_review_path = episode / 'data/publish_copy_review.json'
        try:
            title_review = json.loads(title_review_path.read_text(encoding='utf-8'))
            exports['发布标题.md'] = export_reviewed_titles(content, title_review)
        except (OSError, ValueError) as error:
            raise SystemExit(f'Cannot hand off current platform titles: {error}') from error
    record_path = episode / "data/narration_handoff.json"
    previous = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else {}
    for name, expected in exports.items():
        path = episode / "script" / name
        actual = path.read_text(encoding="utf-8") if path.exists() else None
        if args.check:
            if actual != expected:
                raise SystemExit(f"Draft missing or stale: {path}")
        elif actual is not None and actual != expected:
            if digest(actual) != previous.get("files", {}).get(name):
                raise SystemExit(f"Draft contains untracked edits; reconcile user edits before exporting: {path}")
    if not args.check:
        for name, value in exports.items():
            (episode / "script" / name).write_text(value, encoding="utf-8", newline="\n")
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps({
            "narrationSha256": narration_digest(content),
            "files": {name: digest(value) for name, value in exports.items()},
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"date": date, "status": "matched" if args.check else "exported",
                      "files": [str(episode / "script" / name) for name in exports]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
