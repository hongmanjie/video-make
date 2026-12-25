"""Browse Bilibili reactions and reuse selected clips in an episode."""
import argparse
import json
from pathlib import Path
import tempfile

from acquire_visual_media import probe, run, sha, tools
from episode_paths import PROJECT_DIR
from prepare_reaction_clip import paths, read_motion


LIBRARY = PROJECT_DIR / 'references/meme-library'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def catalog(root):
    data = read_json(root / 'catalog.json')
    if data['version'] != 1:
        raise ValueError('Meme catalog must use version 1.')
    entries = {}
    for entry in data['clips']:
        clip_id = entry['id']
        video, _ = paths(root, f'editorial/{clip_id}.mp4')
        if clip_id in entries or not video.is_file() or not entry['suitableFor'].strip():
            raise ValueError(f'Invalid or incomplete meme catalog entry: {clip_id}')
        entries[clip_id] = entry
    return entries


def search_library(root, query=''):
    tokens = query.casefold().split()
    results = []
    for entry in catalog(root).values():
        fields = [entry['id'], entry['name'], entry['suitableFor'], *entry['tags']]
        searchable = ' '.join(fields).casefold()
        if all(token in searchable for token in tokens):
            results.append({**entry, 'preview': str(root / 'public/editorial' / (entry['id'] + '.mp4'))})
    return results


def json_bytes(payload):
    return (json.dumps(payload, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def install(path, data):
    """Commit a complete file without replacing a different episode asset."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            staged = Path(stream.name)
            stream.write(data)
        try:
            path.hardlink_to(staged)
        except FileExistsError:
            pass  # Another import of the same clip may have finished first.
        finally:
            staged.unlink(missing_ok=True)
    if path.read_bytes() != data:
        raise ValueError(f'{path} already contains a different asset. Choose a new episode name for the clip.')


def install_reaction(episode, name, source_root, original, media, library_edit=None):
    episode = episode.resolve(strict=True)
    asset = f'editorial/{name}.mp4'
    video, sidecar = paths(episode, asset)
    folder = (episode / 'input/editorial' / name).resolve()
    if not folder.is_relative_to(episode / 'input/editorial'):
        raise ValueError('The acquisition must stay inside the episode input/editorial directory.')
    acquisition = read_json(source_root / original['acquisitionReceipt'])
    raw = source_root / acquisition['file']
    local_raw = folder / ('bilibili-section' + raw.suffix.lower())
    local_acquisition = folder / 'acquisition.receipt.json'
    row = {**original, 'asset': asset, 'sha256': sha(media),
           'acquisitionReceipt': local_acquisition.relative_to(episode).as_posix()}
    if library_edit:
        row['memeLibrary'] = library_edit
    files = {local_raw: raw.read_bytes(),
             local_acquisition: json_bytes({**acquisition, 'file': local_raw.relative_to(episode).as_posix()}),
             video: media.read_bytes(), sidecar: json_bytes(row)}
    for path, data in files.items():
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f'{path} already contains a different asset. Choose a new episode name for the clip.')
    for path, data in files.items():
        install(path, data)
    return read_motion(episode, asset, require_bilibili=True)


def use_clip(episode, clip_id, *, name=None, root=LIBRARY):
    entries = catalog(root)
    if clip_id not in entries:
        raise ValueError(f'Unknown meme {clip_id}. Run media:meme list to see the catalog.')
    entry = entries[clip_id]
    source_id = entry.get('basedOn', clip_id)
    if source_id not in entries or 'basedOn' in entries[source_id]:
        raise ValueError(f'{clip_id} must point to its registered Bilibili original.')
    original = read_motion(root, f'editorial/{source_id}.mp4', require_bilibili=True)
    media, _ = paths(root, f'editorial/{clip_id}.mp4')
    edit = {key: entry[key] for key in ('id', 'name', 'suitableFor')}
    if source_id != clip_id:
        if sha(media) != entry['sha256'] or original['sha256'] != entry['sourceClipSha256']:
            raise ValueError(f'The edited clip or its registered original changed: {clip_id}')
        # The edit layers artwork above the same moving frames at the same size and time.
        runtime = tools()
        measured = probe(media, runtime)
        audio_streams = run([runtime['ffprobe'], '-v', 'error', '-select_streams', 'a',
                             '-show_entries', 'stream=index', '-of', 'csv=p=0', str(media)], 30)
        if (measured['codec'] != 'h264' or measured['fps'] != 30 or audio_streams.strip()
                or any(measured[k] != original[k] for k in ('durationMs', 'width', 'height'))):
            raise ValueError(f'{clip_id} does not match its silent Bilibili source timing and dimensions.')
        edit.update(basedOn=source_id, sourceClipSha256=original['sha256'], overlays=entry['overlays'])
    row = install_reaction(episode, name or clip_id, root, original, media, edit)
    return {'id': clip_id, 'name': entry['name'], 'suitableFor': entry['suitableFor'],
            'durationMs': row['durationMs'], 'suggestedDurationMs': entry['suggestedDurationMs'],
            'motion': {'asset': row['asset'], 'trimStartMs': 0}, 'sourcePage': row['sourcePage'],
            'credit': row['credit'], 'library': row['memeLibrary']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    listing = actions.add_parser('list', help='List library clips and their suitable uses.')
    listing.add_argument('--query', default='')
    use = actions.add_parser('use', help='Register a selected clip in an episode without downloading it again.')
    use.add_argument('--episode-dir', type=Path, required=True)
    use.add_argument('--id', required=True)
    use.add_argument('--name', help='Optional episode-local name if the default name is already used.')
    args = parser.parse_args()
    try:
        result = (search_library(LIBRARY, args.query) if args.action == 'list'
                  else use_clip(args.episode_dir, args.id, name=args.name))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        parser.exit(1, f'{exc}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
