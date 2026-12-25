"""Keep screenshot originals and prepare a measured X post/attachment pair."""
import argparse, json, shutil, re
from pathlib import Path
from PIL import Image
from episode_paths import resolve_episode_dir
from attachment_reveal import contains, source_key, validate_thumbnail
from media_stage import dimensions, episode_presentation
from text_selection import SUBJECT_VIEWPORT_PRESET, pixel_rect, x_viewport_plan
from visual_v5 import sha


def attachment_pixels(value):
    rectangle = pixel_rect(value)
    if any(int(v) != v for v in rectangle.values()):
        raise argparse.ArgumentTypeError('Thumbnail bounds must be whole source pixels.')
    return {k: int(v) for k, v in rectangle.items()}


def reading_column(value):
    try:
        x, y, width = map(int, value.split(','))
        if x < 0 or y < 0 or width <= 0:
            raise ValueError()
    except ValueError as exc:
        raise argparse.ArgumentTypeError('Use x,y,width in actual screenshot pixels.') from exc
    return x, y, width


def attachment_media(result, shot_id, thumbnail, attachment, media_size, crop_box=None):
    media = {
        'kind': media_size['kind'], 'asset': attachment,
        'imageWidth': media_size['width'], 'imageHeight': media_size['height'],
        'fit': 'contain', 'captureUrl': result['captureUrl'],
        'attachmentReveal': {
            'fromShotId': shot_id, 'parentSha256': result['assetSha256'].lower(),
            'thumbnail': thumbnail,
            'reason': '展开此帖截图内实测的完整附件区域。' if crop_box else '从实测缩略图打开对应的已入库原附件。',
        },
    }
    if crop_box:
        media.update(captureMethod=result['captureMethod'], userScreenshot={**result['userScreenshot'], 'cropBox': crop_box})
    if media_size['kind'] == 'video':
        media.update(trimStartMs=0, loop=False)
    return media


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--date', required=True)
    p.add_argument('--source', required=True)
    p.add_argument('--id', required=True)
    p.add_argument('--crop', help='left,top,right,bottom in original pixels')
    p.add_argument('--url', default='')
    p.add_argument('--x-layout', choices=('full-interface', 'post-only'), help='Classify an X screenshot by its actual visible layout.')
    p.add_argument('--post-bounds', type=pixel_rect, help='Complete post rectangle x,y,width,height in the shown image after any crop.')
    p.add_argument('--reading-column', type=reading_column,
                   help='For a tall full X page: measure the post column as x,y,width in the shown image.')
    p.add_argument('--subject-bounds', type=pixel_rect, help='Complete subject x,y,width,height for an overview push on a tall or wide screenshot, including a cropped post.')
    p.add_argument('--thumbnail-bounds', type=attachment_pixels, help='Complete attached image/video thumbnail x,y,width,height in the shown image.')
    p.add_argument('--attachment-asset', help='Optional existing matching asset relative to this episode public/. Default: lossless crop from the screenshot.')
    p.add_argument('--attachment-detail-bounds', type=attachment_pixels,
                   help='If the thumbnail shows only part of the original attachment, measure that same region in the attachment pixels.')
    a = p.parse_args()
    if (a.post_bounds and a.reading_column) or (a.x_layout == 'full-interface') != bool(a.post_bounds or a.reading_column):
        p.error('Full X needs exactly one of --post-bounds or --reading-column.')
    if a.subject_bounds and a.x_layout == 'full-interface':
        p.error('Use --post-bounds or --reading-column for a full X interface, or --subject-bounds for a general screenshot.')
    if (a.thumbnail_bounds and not a.x_layout) or (a.attachment_asset and not a.thumbnail_bounds):
        p.error('Attachment reveal requires --x-layout and --thumbnail-bounds.')
    if a.attachment_detail_bounds and not a.attachment_asset:
        p.error('Use --attachment-detail-bounds with a separate original --attachment-asset.')
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', a.id): raise SystemExit('Use an ASCII screenshot ID.')
    episode = resolve_episode_dir(None, a.date)
    presentation = episode_presentation(episode)
    if a.thumbnail_bounds and a.reading_column and presentation < 6:
        p.error('This historical layout uses --post-bounds for attachment reveals.')
    source = Path(a.source).resolve()
    public = episode / 'public'
    original = episode / 'input/user-screenshots' / (a.id + source.suffix.lower())
    shown = public / 'assets' / (a.id + '.png')
    receipt = episode / 'data' / (a.id + '-screenshot.json')
    cropped_attachment = public / 'assets' / (a.id + '-attachment.png') if a.thumbnail_bounds and not a.attachment_asset else None
    targets = [original, shown, receipt, *([cropped_attachment] if cropped_attachment else [])]
    if any(f.exists() for f in targets): raise SystemExit('ID already exists; choose a new ID to preserve originals.')
    capture_url = a.url or f'user-attachment://{a.id}'
    thumb = a.thumbnail_bounds
    attachment_path = None
    attachment_size = None
    attachment_box = None
    viewport = None
    with Image.open(source) as im:
        box = [int(v) for v in a.crop.split(',')] if a.crop else [0, 0, im.width, im.height]
        if len(box) != 4 or not (0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height): raise SystemExit('Invalid crop rectangle.')
        from x_source_framing import required
        if a.x_layout and required(episode) and (box[0] != 0 or box[2] != im.width):
            p.error('Preserve the entire X screenshot width at intake. Trim outside system bars vertically; frame the post in the viewport.')
        width, height = box[2]-box[0], box[3]-box[1]
        if a.reading_column:
            stage_w, stage_h = dimensions(max(5, presentation))
            x, y, column_w = a.reading_column
            visible = column_w*stage_h/stage_w
            if x+column_w > width or visible+y > height or height-visible <= 24*column_w/stage_w:
                p.error('Keep a complete tall reading column and initial viewport inside the shown screenshot.')
            offset = y/(height-visible)
            viewport = {'column': {'x': x, 'width': column_w}, 'from': offset, 'to': offset,
                        'overviewMs': 920, 'holdStartMs': 920}
        scene = a.post_bounds or a.subject_bounds
        if scene and (min(scene['width'], scene['height']) <= 0 or
                not contains({'x': 0, 'y': 0, 'width': width, 'height': height}, scene)):
            p.error('The complete subject must be inside the rendered screenshot.')
        if thumb:
            try:
                validate_thumbnail(thumb, width, height)
            except ValueError as exc:
                p.error(str(exc))
            if scene and not contains(scene, thumb):
                p.error('Include the whole thumbnail inside the planned view so it remains visible after the push.')
            if not source_key(capture_url):
                p.error('Use the actual post URL or the generated user-attachment URL.')
            if a.attachment_asset:
                attachment_path = (public / a.attachment_asset).resolve()
                if not attachment_path.is_relative_to(public.resolve()) or not attachment_path.is_file() or attachment_path == source:
                    p.error('Use an existing separate attachment asset inside this episode public/.')
                from probe_media_quality import measure_media
                attachment_size = measure_media(attachment_path)
                if a.attachment_detail_bounds:
                    try:
                        validate_thumbnail(a.attachment_detail_bounds, attachment_size['width'], attachment_size['height'])
                    except ValueError as exc:
                        p.error(str(exc))
            else:
                attachment_path = cropped_attachment
                attachment_size = {'kind': 'image', 'width': thumb['width'], 'height': thumb['height']}
                x, y = box[0] + thumb['x'], box[1] + thumb['y']
                attachment_box = [x, y, x + thumb['width'], y + thumb['height']]
        original.parent.mkdir(parents=True, exist_ok=True)
        shown.parent.mkdir(parents=True, exist_ok=True)
        receipt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, original)
        im.crop(box).convert('RGB').save(shown)
        if cropped_attachment:
            im.crop(attachment_box).convert('RGB').save(cropped_attachment)
    result = {'asset': shown.relative_to(public).as_posix(), 'captureMethod': 'user-supplied-screenshot', 'captureUrl': capture_url, 'imageWidth': width, 'imageHeight': height, 'userScreenshot': {'originalFile': original.relative_to(episode).as_posix(), 'originalSha256': sha(original), 'cropBox': box, 'contextPreserved': False}, 'status': 'needs-review'}
    if a.x_layout:
        result['xCaptureLayout'] = a.x_layout
        result['userScreenshot']['sourceLayout'] = a.x_layout
        result['userScreenshot']['layoutReceiptFile'] = receipt.relative_to(episode).as_posix()
    if viewport:
        result['scroll'] = viewport
    if a.post_bounds:
        result['textSelection'] = x_viewport_plan(result['asset'], sha(shown).lower(), width, height, a.post_bounds,
                                                  presentation=presentation)
    if a.subject_bounds:
        result['textSelection'] = x_viewport_plan(result['asset'], sha(shown).lower(), width, height, a.subject_bounds,
                                                  preset=SUBJECT_VIEWPORT_PRESET, presentation=presentation)
    if thumb:
        result['assetSha256'] = sha(shown)
        parent = {k: v for k, v in result.items() if k not in ('status', 'assetSha256')}
        relative = attachment_path.resolve().relative_to(public.resolve()).as_posix()
        child = attachment_media(result, a.id, thumb, relative, attachment_size, attachment_box)
        child['attachmentReveal']['attachmentSha256'] = sha(attachment_path).lower()
        if a.attachment_detail_bounds:
            child['attachmentReveal']['detailBounds'] = a.attachment_detail_bounds
        if cropped_attachment:
            child['cropLineage'] = {'derivedFromAsset': result['asset'], 'sourceSha256': result['assetSha256'],
                                    'sourceWidth': width, 'sourceHeight': height, 'crop': thumb,
                                    'cropSha256': sha(cropped_attachment)}
        result['visuals'] = [{'id': a.id, 'media': {**parent, 'kind': 'image', 'fit': 'contain'}},
                             {'id': a.id + '-attachment', 'media': child}]
    receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
