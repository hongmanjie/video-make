from __future__ import annotations

import argparse
import filecmp
import json
import shutil
from pathlib import Path

from episode_paths import PROJECT_DIR


SKILLS = ("ai-topic-video-production", "ai-topic-narration-editor")
GLOBAL_ROOT = Path.home() / ".codex" / "skills"


def differences(source: Path, destination: Path) -> list[str]:
    issues: list[str] = []
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        other = destination / relative
        if not other.is_file() or not filecmp.cmp(path, other, shallow=False):
            issues.append(relative.as_posix())
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync project AI topic skills to the global Codex skill catalog.")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    report: dict[str, object] = {"applied": args.apply, "skills": {}}
    failed = False
    for name in SKILLS:
        source = PROJECT_DIR / "skills" / name
        destination = GLOBAL_ROOT / name
        if not source.is_dir():
            raise SystemExit(f"Missing project skill: {source}")
        before = differences(source, destination)
        if args.apply:
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, destination, dirs_exist_ok=True)
        after = differences(source, destination)
        report["skills"][name] = {"before": before, "after": after, "destination": str(destination)}
        failed = failed or bool(after)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
