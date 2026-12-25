"""Reuse unchanged rendered bytes; this never performs or certifies visual review."""
from __future__ import annotations

import argparse
from functools import cache
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time
import uuid

from episode_paths import PROJECT_DIR, resolve_episode_dir
from voiceover_pipeline import atomic_json, exclusive_run


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(path):
    if not path.is_file():
        return None
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest().upper()


def referenced_assets(value):
    result = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('asset', 'audioFile', 'renderAudioFile', 'iconAsset', 'avatarAsset', 'soundAsset',
                       'sourceAsset', 'previousAsset', 'landscapeAsset', 'portraitAsset') and isinstance(item, str) and item:
                result.add(item)
            else:
                result.update(referenced_assets(item))
    elif isinstance(value, list):
        for item in value:
            result.update(referenced_assets(item))
    return result


def asset_path(public, value):
    path = (public / value).resolve()
    if not path.is_relative_to(public.resolve()) or not path.is_file():
        raise ValueError(f'Render source asset is missing or outside public: {value}')
    return path


def render_signature(root, episode, kind, runtime, environment=None, frame_range=None, file_hash=None):
    file_hash = file_hash or digest
    public = episode / 'public'
    names = ['cue.json', 'topic.json', 'captions.json'] if kind in ('video', 'preview') else ['cover-data.json']
    paths = [public / name for name in names]
    for name in names:
        paths.extend(asset_path(public, value) for value in referenced_assets(read(public / name)))
    paths.extend(p for p in (public / 'fonts').rglob('*') if p.is_file())
    # Source changes invalidate every artifact conservatively; daily cover-data
    # and cover-only assets do not invalidate the video.
    paths.extend(p for p in (root / 'src').rglob('*') if p.is_file())
    paths.extend([root / 'remotion.config.ts', root / 'pnpm-lock.yaml',
                  root / 'references/emphasis-style.json',
                  root / 'runtime.paths.json', root / 'scripts/render_artifacts.py',
                  root / 'scripts/render_artifacts_batch.cjs', root / 'scripts/render_public_bundle.cjs',
                  root / 'scripts/finalize_topic_audio.py'])
    if kind in ('video', 'preview'):
        paths.extend(root / 'references' / name for name in ('media-stage.json', 'phone-crop-safety.json'))
    package = read(root / 'package.json')
    environment = os.environ if environment is None else environment
    browser = environment.get('AI_CHROME') or runtime['chromeExecutable']
    # Explicit API settings preserve the project's established render format.
    values = {'version': 1, 'kind': kind, 'episodeDate': episode.name,
              'parameters': {'imageFormat': 'png', 'scale': 1, 'fps': 30, 'concurrency': 1,
                             'codec': 'h264', 'audioCodec': 'aac', 'crf': 20 if kind == 'preview' else 18,
                             'pixelFormat': 'yuv420p', 'frameRange': frame_range},
              'packages': {key: package.get(key) for key in ('dependencies', 'devDependencies')},
              'files': {str(p.resolve()): file_hash(p) for p in sorted(set(paths))},
              'browser': {'path': browser, 'sha256': file_hash(Path(browser))},
              'node': {'path': runtime['nodeExecutable'], 'sha256': file_hash(Path(runtime['nodeExecutable']))}}
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False).encode()).hexdigest().upper()


def reusable(signature, record, output):
    return (record.get('status') == 'completed' and record.get('signature') == signature
            and output.is_file() and output.stat().st_size > 0
            and record.get('sha256') == digest(output))


def run(root, episode, kinds, runtime, force=False, executor=subprocess.run, frame_range=None, outputs=None):
    qa = episode / 'qa'
    state_path = qa / 'render_pipeline.json'
    try:
        state = read(state_path)
    except (OSError, ValueError):
        state = {'version': 1, 'artifacts': {}}
    compact = episode.name.replace('-', '')
    from cover_layout import episode_publish_only
    from release_binding import audio_sync_path
    publish = episode_publish_only(episode)
    defaults = {'bilibili43': episode / f'output/cover-bilibili-4x3-{compact}.png',
                'landscape': episode / f'output/cover-landscape-{compact}.png',
                'portrait': episode / f'output/cover-portrait-{compact}.png',
                'video': episode / f'output/final-ai-topic-{compact}.mp4',
                'preview': episode / ('qa/previews' if publish else 'output') / f'preview-{compact}.mp4'}
    targets = {**defaults, **(outputs or {})}
    pending = []
    # Fresh caches per phase; a post-render pass must observe input mutations.
    before = cache(digest)
    for kind in kinds:
        output = targets[kind]
        output.parent.mkdir(parents=True, exist_ok=True)
        signature = render_signature(root, episode, kind, runtime, frame_range=frame_range, file_hash=before)
        record = state.setdefault('artifacts', {}).get(kind, {})
        sync_receipt = audio_sync_path(episode, output, publish=publish) if kind in ('video', 'preview') else None
        if not force and reusable(signature, record, output):
            # A missing synchronization receipt is repaired from the unchanged
            # mixed audio without drawing a single video frame again.
            if sync_receipt and (not frame_range or frame_range[0] == 0) and read(episode/'public/cue.json').get('renderAudioFile'):
                from finalize_topic_audio import finalize, validate_receipt
                if validate_receipt(output, episode, receipt=sync_receipt):
                    finalize(output, episode, receipt=sync_receipt)
                    record['sha256'] = digest(output)
                    atomic_json(state_path, state)
            print(f'REUSE {kind}: verified unchanged inputs and output hash; visual approval is separate.', flush=True)
            continue
        entry = {'kind': kind, 'signature': signature, 'output': str(output)}
        if sync_receipt:
            entry['syncReceipt'] = str(sync_receipt)
        if kind == 'video':
            from mobile_framing import render_inputs
            if layout := render_inputs(root, episode):
                entry['phoneLayoutInputs'] = layout
        pending.append(entry)
    if not pending:
        return state
    job_path = qa / 'render-job.json'
    batch_path = qa / 'render-batch.json'
    job_id = uuid.uuid4().hex
    atomic_json(job_path, {'jobId': job_id, 'date': episode.name, 'publicDir': str(episode / 'public'),
                          'bundleDir': str(episode / 'build'), 'artifacts': pending,
                          'receipt': str(batch_path), 'frameRange': frame_range})
    for target in pending:
        state['artifacts'][target['kind']] = {'status': 'running', 'signature': target['signature']}
    atomic_json(state_path, state)
    env = dict(os.environ, AI_TOPIC_DATE=episode.name)
    env['PATH'] = str(Path(runtime['nodeExecutable']).parent) + os.pathsep + env.get('PATH', '')
    started = time.perf_counter()
    process = executor([runtime['nodeExecutable'], str(root / 'scripts/render_artifacts_batch.cjs'), str(job_path)],
                       cwd=root, env=env, check=False)
    # A previous batch receipt never certifies a new job or leftover file.
    try:
        batch = read(batch_path)
    except (OSError, ValueError):
        batch = {}
    completed = {item['kind']: item for item in batch.get('artifacts', [])} if batch.get('jobId') == job_id else {}
    errors = []
    after = cache(digest)
    for target in pending:
        kind = target['kind']
        item = completed.get(kind, {})
        output = Path(target['output'])
        if item.get('signature') == target['signature'] and item.get('sha256') == digest(output) and output.is_file():
            state['artifacts'][kind] = {**item, 'status': 'completed'}
        else:
            state['artifacts'][kind]['status'] = 'incomplete'
            errors.append(kind)
        if target['signature'] != render_signature(root, episode, kind, runtime, frame_range=frame_range, file_hash=after):
            state['artifacts'][kind]['status'] = 'incomplete'
            errors.append(kind + ': inputs changed during render')
    state['lastRunSeconds'] = round(time.perf_counter() - started, 3)
    state['lastExitCode'] = process.returncode
    atomic_json(state_path, state)
    if process.returncode or errors:
        raise RuntimeError(f'Render failed or incomplete: exit={process.returncode}, artifacts={errors}; valid completed artifacts can resume.')
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--covers-only', action='store_true')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    if args.covers_only and args.preview:
        raise ValueError('Covers-only and preview cannot be combined.')
    from render_workspace import shared_render_lock
    from select_episode import select_current
    with shared_render_lock(PROJECT_DIR), exclusive_run(episode / 'qa/render-pipeline.lock'):
        # Selection, current-input gate, TypeScript and bundling stay in one
        # critical section. A second episode cannot switch the imported data.
        select_current(args.date)
        runtime = read(PROJECT_DIR/'runtime.paths.json')
        subprocess.run([runtime['nodeExecutable'], str(PROJECT_DIR/'node_modules/typescript/bin/tsc'),
                        '--noEmit'], cwd=PROJECT_DIR, check=True)
        kinds = ['preview']
        if not args.preview:
            from cover_layout import cover_deliverables
            covers = cover_deliverables(episode)
            kinds = [kind for kind in ('bilibili43', 'landscape', 'portrait') if kind in covers]
            if not args.covers_only:
                kinds.append('video')
        run(PROJECT_DIR, episode, kinds, runtime, args.force,
            frame_range=[0, min(449, max(0, math.ceil(read(episode/'public/cue.json')['durationMs']*.03)-1))] if args.preview else None)
        if not args.preview:
            from cover_layout import validate_cover_outputs
            cover_errors, _ = validate_cover_outputs(episode)
            if cover_errors:
                raise RuntimeError('\n'.join(cover_errors))


if __name__ == '__main__':
    main()
