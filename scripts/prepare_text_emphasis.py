"""Prepare source-pixel text rows/complete chart regions for an existing media shot.

The production AI measures actual pixels and selects the complete semantic unit.
This helper neither edits the source nor certifies its visual/semantic review.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from PIL import Image
from episode_paths import resolve_episode_dir
from evidence_presets import PRESETS, apply_evidence_preset
from media_stage import episode_presentation


def normalized(targets, width, height):
    result = deepcopy(targets)
    for target in result:
        rows = target.get('lines') or [target]
        for row in rows:
            if 'bounds' in row:
                row.update(row.pop('bounds'))
            for key, dimension in (('x', width), ('width', width), ('y', height), ('height', height)):
                value = row.get(key)
                if type(value) not in {int, float}:
                    raise ValueError('Measure x/y/width/height in the real source pixels for each row/region.')
                row[key] = value / dimension
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--date')
    p.add_argument('--episode-dir')
    p.add_argument('--asset', required=True, help='Actual image path relative to this episode public/.')
    p.add_argument('--source-id', required=True)
    p.add_argument('--preset', choices=PRESETS, default='marker-focus')
    p.add_argument('--content-kind', choices=['text', 'mixed', 'chart', 'table', 'visual'], default='text')
    p.add_argument('--targets', type=Path, required=True, help='JSON targets[]: targetText/factId and measured lines[] or a complete region.')
    p.add_argument('--coordinates', choices=['pixels', 'normalized'], default='pixels')
    p.add_argument('--reason', required=True)
    p.add_argument('--output', type=Path, required=True, help='Merge this fragment into the existing shot media; retain original provenance.')
    args = p.parse_args()
    episode = resolve_episode_dir(args.episode_dir, args.date)
    public = (episode / 'public').resolve()
    asset = (public / args.asset).resolve()
    if not asset.is_relative_to(public) or not asset.is_file():
        p.error('Use an actual image inside this episode public/.')
    with Image.open(asset) as image:
        width, height = image.size
    raw = json.loads(args.targets.read_text(encoding='utf-8-sig'))
    targets = raw.get('targets') if isinstance(raw, dict) else raw
    if not isinstance(targets, list) or not targets:
        p.error('Provide actual complete targets[].')
    if args.coordinates == 'pixels':
        targets = normalized(targets, width, height)
    media = {'asset':args.asset, 'sourceId':args.source_id, 'kind':'image', 'fit':'contain',
             'imageWidth':width, 'imageHeight':height, 'contentKind':args.content_kind}
    result = apply_evidence_preset(media, args.preset, targets, args.reason, presentation=episode_presentation(episode))
    from glyph_measurement import required, verify_rows
    rows = [{**mark, 'text':mark['targetText']} for mark in result['callouts']
            if mark.get('targetKind') == 'text-line']
    if required(episode):
        if errors := verify_rows(asset, rows, normalized=True):
            p.error('\n'.join(errors))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'output':str(args.output), 'rows':len(result['callouts']),
                      'sourceWidth':width, 'sourceHeight':height, 'qualityReview':'not-performed'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
