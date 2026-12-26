"""Detect changes to the shared production workflow independently of episode files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parent.parent
APPROVED = PROJECT.parent / '.migrations/video-v2-workflow/approved.json'
APPROVED_COMMAND = 'an explicitly requested video-v2 workflow maintenance task'
ROOT_FILES = ('make.cjs', 'animations.json', 'example.json',
              'AGENTS.md', 'README.md', 'START-HERE.md', 'LOCAL-TTS.md',
              'AI单热点深讲视频制作工作流.md', 'package.json', 'pnpm-lock.yaml',
              'pnpm-workspace.yaml', 'project.identity.json', 'runtime.paths.json',
              'remotion.config.ts', 'tsconfig.json')
DIRECTORIES = ('lib', 'wallpaper', 'fx', 'shared', 'public/topic-marks',
               'scripts', 'src', 'tools', 'skills', '.codebuddy/rules',
               'references/effects-library', 'references/editing-templates',
               'references/heya-upstream', 'references/music', 'references/sounds/editorial',
               'references/voice', 'public/fonts', 'public/branding', 'public/sounds')
EXCLUDED = {'src/episode-data.ts'}
TEXT_FORMATS = {'.md', '.py', '.js', '.mjs', '.cjs', '.ts', '.cts', '.tsx', '.json',
                '.jsonl', '.yml', '.yaml', '.ps1', '.txt', '.css'}


def snapshot(root: Path) -> dict[str, str]:
    candidates = [root / name for name in ROOT_FILES]
    candidates.extend(path for path in (root / 'references').glob('*') if path.is_file())
    for dirname in DIRECTORIES:
        candidates.extend(path for path in (root / dirname).rglob('*') if path.is_file())
    files = {}
    for path in sorted(candidates):
        name = path.relative_to(root).as_posix()
        if (name in EXCLUDED or '__pycache__' in path.parts or path.suffix == '.pyc' or
                any(part.startswith('.') for part in name.split('/')[1:])):
            continue
        if not path.is_file():
            continue  # the manifest reports approved files removed since the snapshot
        with path.open('rb') as stream:
            files[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
    return files


def issues(root: Path = PROJECT, approved: Path = APPROVED) -> list[str]:
    try:
        record = json.loads(approved.read_text(encoding='utf-8'))
        before = record.get('files') if isinstance(record, dict) and record.get('version') == 1 else None
        if not isinstance(before, dict) or not before:
            raise ValueError('invalid approved file list')
        current = snapshot(root)
    except (OSError, ValueError) as exc:
        return [f'Shared workflow check failed ({exc}); use {APPROVED_COMMAND}.']
    errors = [f'Shared workflow file {action}: {name}'
              for action, names in (
                  ('added', current.keys() - before.keys()),
                  ('removed', before.keys() - current.keys()),
                  ('changed', {name for name in before.keys() & current.keys() if current[name] != before[name]}),
              ) for name in sorted(names)]
    if root == PROJECT:
        from sync_ai_topic_skills import GLOBAL_ROOT, SKILLS, differences
        for name in SKILLS:
            errors.extend(f'Installed production instruction changed: {name}/{relative}'
                          for relative in differences(root / 'skills' / name, GLOBAL_ROOT / name))
    if errors:
        errors.append(f'Keep the episode files; restore the shared workflow in {APPROVED_COMMAND}.')
    return errors


def episode_issues(episode: Path) -> list[str]:
    if episode.resolve().is_relative_to(PROJECT):
        return issues()
    return []


def require(episode: Path) -> None:
    errors = episode_issues(episode)
    if errors:
        raise SystemExit('\n'.join(errors))


def record_approved(root: Path = PROJECT, approved: Path = APPROVED) -> None:
    files = snapshot(root)
    if not files:
        raise ValueError('Cannot record an empty shared workflow.')
    approved.parent.mkdir(parents=True, exist_ok=True)
    archive = approved.with_name('approved-workflow-source.zip')
    with NamedTemporaryFile(dir=approved.parent, delete=False) as stream:
        archive_temp = Path(stream.name)
    try:
        with ZipFile(archive_temp, 'w', ZIP_DEFLATED) as source:
            for name in files:
                if Path(name).suffix in TEXT_FORMATS:
                    source.write(root / name, arcname=name)
        os.replace(archive_temp, archive)
    finally:
        archive_temp.unlink(missing_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=approved.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(json.dumps({'version': 1, 'files': files}, ensure_ascii=False, indent=2) + '\n')
    try:
        os.replace(temp, approved)
    finally:
        temp.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-approved', action='store_true',
                        help='Record a reviewed baseline after separately requested workflow maintenance.')
    args = parser.parse_args()
    if args.record_approved:
        record_approved()
    errors = issues()
    if errors:
        raise SystemExit('\n'.join(errors))
    print('Shared video-v2 workflow matches its approved baseline.')


if __name__ == '__main__':
    main()
