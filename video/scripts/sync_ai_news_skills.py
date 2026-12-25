"""Keep project AI-news skills and the global Codex copies byte-identical."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from episode_paths import PROJECT_DIR


SYNC_FILES = (
    Path("ai-news-video-production/SKILL.md"),
    Path("ai-news-video-production/references/production-contract.md"),
    Path("ai-news-video-production/references/editorial-quality-contract.md"),
    Path("ai-news-video-production/references/visual-shadow-review-contract.md"),
    Path("ai-news-video-production/references/visual-draft-review-contract.md"),
    Path("ai-news-video-production/references/visual-shadow-report.schema.json"),
    Path("ai-news-video-production/references/visual-shadow-human-review.schema.json"),
    Path("ai-news-narration-editor/SKILL.md"),
    Path("ai-news-narration-editor/references/narration-review-schema.md"),
)


def pairs() -> list[tuple[Path, Path]]:
    project_root = PROJECT_DIR / "skills"
    global_root = Path.home() / ".codex" / "skills"
    return [(project_root / relative, global_root / relative) for relative in SYNC_FILES]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check or apply the project-to-global AI-news skill sync."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Copy the canonical project files into the global Codex skill folders.",
    )
    args = parser.parse_args()

    missing_project: list[str] = []
    missing_global: list[str] = []
    mismatched: list[str] = []
    copied: list[str] = []
    for project_file, global_file in pairs():
        if not project_file.is_file():
            missing_project.append(str(project_file))
            continue
        if args.apply:
            global_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(project_file, global_file)
            copied.append(str(global_file))
        if not global_file.is_file():
            missing_global.append(str(global_file))
        elif project_file.read_bytes() != global_file.read_bytes():
            mismatched.append(str(global_file))

    payload = {
        "status": "passed" if not (missing_project or missing_global or mismatched) else "failed",
        "mode": "apply" if args.apply else "check",
        "missingProject": missing_project,
        "missingGlobal": missing_global,
        "mismatched": mismatched,
        "copied": copied,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if payload["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
