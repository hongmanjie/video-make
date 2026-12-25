"""Register a real moving reaction from a verified source page; reuse media acquisition."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile

from acquire_visual_media import acquire, public_url, run, sha, tools

PROFILE = 'editorial-reaction-v1'
ASSET = re.compile(r'editorial/[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}\.mp4')


def paths(episode, relative):
    if not isinstance(relative, str) or not ASSET.fullmatch(relative):
        raise ValueError('Use the registered motion asset editorial/<name>.mp4.')
    root = (episode / 'public').resolve()
    target = (root / relative).resolve()
    receipt = (root / Path(relative).with_suffix('.receipt.json')).resolve()
    if not root.is_relative_to(episode.resolve()) or not all(
            p.is_relative_to(root / 'editorial') for p in (target, receipt)):
        raise ValueError('Reaction asset and receipt must stay inside this episode public/editorial.')
    return target, receipt


def _credit(credit):
    if not isinstance(credit, dict):
        raise ValueError('Record the original title, creator and reuse terms from the source page.')
    for key in ('title', 'creator', 'license'):
        value = credit.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 200 or len(value.splitlines()) != 1:
            raise ValueError(f'Reaction credit requires a one-line {key}.')
    public_url(credit.get('licenseUrl'))
    return {key: credit[key].strip() for key in ('title', 'creator', 'license', 'licenseUrl')}


def read_motion(episode, relative, *, require_bilibili=False):
    asset, receipt = paths(episode, relative)
    row = json.loads(receipt.read_text(encoding='utf-8-sig'))
    if (row.get('profile') != PROFILE or row.get('purpose') != 'illustration' or row.get('asset') != relative
            or row.get('silent') is not True or row.get('looped') is not False
            or row.get('sha256') != sha(asset) or type(row.get('distinctFrames')) is not int or row['distinctFrames'] < 2
            or type(row.get('durationMs')) is not int or row['durationMs'] <= 0):
        raise ValueError('Missing or changed motion receipt; register and inspect the actual clip.')
    _credit(row.get('credit'))
    public_url(row.get('sourcePage'))
    if require_bilibili or row.get('bilibili'):
        from bilibili_reaction import verify
        verify(episode,row)
    return row


def register(episode, name, plan, timeout=75):
    relative = f'editorial/{name}.mp4'
    asset, receipt = paths(episode, relative)
    if plan.get('mediaRole') != 'context':
        raise ValueError('A reaction must use mediaRole=context; it cannot be result footage or evidence.')
    credit = _credit(plan.get('credit'))
    source_page = public_url(plan.get('sourceUrl'))
    # Reuse the project downloader for observed direct files/players. Its
    # normalization keeps one animation cycle and strips all source audio.
    folder = (episode / 'input/editorial' / name).resolve()
    if not folder.is_relative_to(episode.resolve() / 'input/editorial'):
        raise ValueError('Reaction acquisition must stay inside this episode input/editorial.')
    runtime = tools()
    acquired = acquire(plan, folder, timeout, runtime)
    if acquired['status'] not in ('downloaded', 'recorded'):
        raise ValueError(f'Acquisition failed; see {folder / "acquisition.receipt.json"}.')
    if receipt.is_file():
        row = read_motion(episode, relative)
        if row['sourcePage'] == source_page and row['credit'] == credit and row['sha256'] == acquired['sha256']:
            return row
        raise ValueError('The existing reaction name has different input; keep the original receipt and use a new name.')
    source = Path(acquired['file'])
    measured = acquired['measured']
    if (not acquired.get('audioMutedForNarration') or acquired.get('looped')
            or not acquired.get('fullDecodeCompleted') or measured.get('codec') != 'h264'
            or measured['durationMs'] > 30000):
        raise ValueError('Use a short normalized, muted H.264 source segment (up to 30 seconds).')
    hashes = run([runtime["ffmpeg"], "-v", "error", "-i", str(source), "-map", "0:v:0",
                  "-an", "-f", "framemd5", "-"], 45)
    distinct = len({line.rsplit(',', 1)[-1].strip() for line in hashes.splitlines() if line and not line.startswith('#')})
    if distinct < 2:
        raise ValueError('The result contains no changing video frames; do not treat a poster as a moving reaction.')
    if asset.exists():
        if sha(asset) != acquired['sha256']:
            raise ValueError(f'{asset.name} exists with other content; use a new name.')
    else:
        asset.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=asset.parent, suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
        try:
            shutil.copyfile(source, temporary)
            temporary.replace(asset)
        finally:
            temporary.unlink(missing_ok=True)
    record = {'profile': PROFILE, 'purpose': 'illustration', 'asset': relative,
              'sha256': sha(asset), 'sourcePage': source_page, 'credit': credit,
              'acquisitionReceipt': (folder / 'acquisition.receipt.json').relative_to(episode.resolve()).as_posix(),
              'sourceCodec': acquired['originalMeasured']['codec'], 'durationMs': measured['durationMs'],
              'width': measured['width'], 'height': measured['height'], 'distinctFrames': distinct,
              'silent': True, 'looped': False}
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--episode-dir', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True, help='Observed acquisition routes plus real source credit.')
    p.add_argument('--name', required=True)
    a = p.parse_args()
    try:
        from bilibili_reaction import register as register_bilibili
        row = register_bilibili(a.episode_dir.resolve(strict=True), a.name, json.loads(a.plan.read_text(encoding='utf-8-sig')))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(1, f'{exc}\n')
    print(json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
