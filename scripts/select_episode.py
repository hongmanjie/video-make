from __future__ import annotations

import argparse
import json
import shutil

from episode_paths import PROJECT_DIR, validate_date
from release_check import validate_pre_render, write_report


def provision_shared_fonts(episode_dir) -> None:
    source_dir = PROJECT_DIR / "public" / "fonts"
    target_dir = episode_dir / "public" / "fonts"
    if not source_dir.is_dir():
        raise SystemExit(f"Missing shared font directory: {source_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    for source in source_dir.iterdir():
        if source.is_file():
            target = target_dir / source.name
            if not target.is_file() or target.stat().st_size != source.stat().st_size:
                shutil.copy2(source, target)


def select_current(episode_date) -> None:
    """Caller holds the shared render lock through selection and bundling."""
    episode_date = validate_date(episode_date)
    episode_dir = PROJECT_DIR / episode_date
    provision_shared_fonts(episode_dir)
    errors, facts = validate_pre_render(episode_dir)
    status = "failed" if errors else "passed"
    write_report(episode_dir, "pre-render", status, errors, facts)
    if errors:
        raise SystemExit("Cannot select episode:\n- " + "\n- ".join(errors))
    public = episode_dir / "public"
    for name in ("captions.json", "cue.json", "topic.json", "sources.json", "cover-data.json"):
        if not (public / name).is_file():
            raise SystemExit(f"Missing public data: {name}")
    config = PROJECT_DIR / 'episode.config.json'
    payload = json.dumps({'activeDate':episode_date}, ensure_ascii=False, indent=2)+'\n'
    if not config.is_file() or config.read_text(encoding='utf-8') != payload:
        config.write_text(payload, encoding='utf-8')
    relative = f'../{episode_date}/public'
    imports = PROJECT_DIR/'src/episode-data.ts'
    source = (''.join(f'import {var} from "{relative}/{file}.json";\n' for var, file in (
                ('captionsData','captions'), ('cueData','cue'), ('topicData','topic'), ('coverData','cover-data')))
              + '\nexport {captionsData, cueData, topicData, coverData};\n')
    if not imports.is_file() or imports.read_text(encoding='utf-8') != source:
        imports.write_text(source, encoding='utf-8')
    print(json.dumps({"activeDate": episode_date, "episodeDir": str(episode_dir)}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Select a release-gated AI topic episode for Remotion.")
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    from render_workspace import shared_render_lock
    with shared_render_lock(PROJECT_DIR):
        select_current(args.date)


if __name__ == "__main__":
    main()
