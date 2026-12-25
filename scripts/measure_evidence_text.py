"""Locate exact screenshot text (or accept a search window) and measure source glyphs."""
import argparse
import json
from pathlib import Path

from episode_paths import resolve_episode_dir
from glyph_measurement import prepare
from visual_v5 import local_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date')
    parser.add_argument('--episode-dir')
    parser.add_argument('--asset', required=True, help='Still image inside this episode public/.')
    request = parser.add_mutually_exclusive_group(required=True)
    request.add_argument('--text', help='One exact text line or phrase for local OCR to locate.')
    request.add_argument('--requests', type=Path, help='JSON list of text rows with optional source-pixel search windows.')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--anchor-text',help='给出实际口播原词时同时建议完整原图的 readFocus。')
    parser.add_argument('--keep', help='补充必须保留的上下文 x,y,width,height，原图像素。')
    args = parser.parse_args()
    episode = resolve_episode_dir(args.episode_dir, args.date)
    source = local_file(episode / 'public', args.asset)
    if not source:
        parser.error('Use a real source image inside this episode public/.')
    try:
        requests = [{'text': args.text}] if args.text is not None else json.loads(args.requests.read_text(encoding='utf-8-sig'))
        if not isinstance(requests, list) or not requests:
            raise ValueError('Provide a nonempty list of actual text rows.')
        lines = prepare(source, requests)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = {'asset':args.asset,'lines':lines}
    if args.anchor_text:
        from PIL import Image
        from reading_director import focus_views, rect
        from media_stage import episode_presentation
        with Image.open(source) as image:
            sw,sh = image.size
        boxes = [rect(line['bounds'],sw,sh) for line in lines]
        glyph = min(b[3] for b in boxes)
        if args.keep:
            try:
                boxes.append(rect([int(n) for n in args.keep.split(',')],sw,sh))
            except ValueError as error:
                parser.error(str(error))
        left,top = min(b[0] for b in boxes),min(b[1] for b in boxes)
        context = [left,top,max(b[0]+b[2] for b in boxes)-left,max(b[1]+b[3] for b in boxes)-top]
        spec = dict(anchorText=args.anchor_text,contextPx=context,glyphPx=glyph)
        try:
            view = focus_views(dict(kind='image',readFocus=[spec]),sw,sh,episode_presentation(episode))[0]
            result.update(readFocus=[spec],estimatedGlyphPx=view['glyphPx'])
            print(json.dumps(dict(readFocus=[spec],estimatedGlyphPx=view['glyphPx']),ensure_ascii=False))
        except ValueError as error:
            result['framingIssue'] = str(error)
            print('需要调整取景 '+str(error))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output':str(args.output), 'measuredRows':len(lines), 'review':'needs-rendered-inspection'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
