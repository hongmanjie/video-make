"""Bind a reveal to the real thumbnail on its immediately preceding source shot."""
import json
import math
import re
from urllib.parse import urlsplit

from PIL import Image

PRESET = 'attachment-reveal-v1'
RECT = ('x', 'y', 'width', 'height')


def source_key(url):
    if not isinstance(url, str) or not url:
        return None
    parts = urlsplit(url)
    if parts.hostname in ('x.com', 'www.x.com', 'twitter.com', 'www.twitter.com', 'mobile.twitter.com'):
        status = re.search(r'/status/(\d+)(?:/|$)', parts.path)
        return ('x', status[1]) if status else None
    if parts.scheme in ('https', 'http', 'user-attachment') and parts.netloc:
        return (parts.scheme, parts.netloc, parts.path.rstrip('/'), parts.query)
    return None


def contains(outer, inner):
    return (inner['x'] >= outer['x'] and inner['y'] >= outer['y'] and
            inner['x'] + inner['width'] <= outer['x'] + outer['width'] and
            inner['y'] + inner['height'] <= outer['y'] + outer['height'])


def source_asset(media, public):
    from source_focus import lineage
    crop = lineage(media,public) or {}
    return crop.get('derivedFromAsset') or crop.get('sourceAsset') or media.get('asset')


def playback_leads(timeline):
    return {row['id']: row['videoLeadFrames'] for row in
            (timeline.get('accountMotionPolicy') or {}).get('imageTransitions', []) if row.get('videoLeadFrames')}


def validate_thumbnail(thumbnail, width, height):
    if (not isinstance(thumbnail, dict) or not all(type(thumbnail.get(k)) is int for k in RECT) or
            min(thumbnail['width'], thumbnail['height']) < 16 or
            not contains({'x': 0, 'y': 0, 'width': width, 'height': height}, thumbnail)):
        raise ValueError('Measure the complete visible attachment thumbnail in source-image pixels.')


def intake_pairs(episode, shots, sha, *, retained=False):
    """Find measured pairs already registered by the screenshot importer."""
    public = episode / 'public'
    media_rows = [row.get('media') or {} for row in shots]
    assets = {media.get('asset') for media in media_rows}
    if retained:
        assets.update(source_asset(media,public) for media in media_rows if media.get('kind') == 'image')
    pairs, checked = {}, set()
    for shot in shots:
        media = shot.get('media') or {}
        receipt = (media.get('userScreenshot') or {}).get('layoutReceiptFile')
        if media.get('kind') != 'image' or not receipt or receipt in checked:
            continue
        checked.add(receipt)
        path = (episode / receipt).resolve()
        if not path.is_relative_to((episode / 'data').resolve()) or not path.is_file():
            continue  # X intake separately checks the real layout receipt.
        record = json.loads(path.read_text(encoding='utf-8-sig'))
        parent = record.get('asset')
        if parent not in assets:
            continue
        for visual in record.get('visuals', []):
            child = visual.get('media') or {}
            target, plan = child.get('asset'), child.get('attachmentReveal')
            if not target or target not in assets or not plan:
                continue
            if sha(public, parent) != plan.get('parentSha256'):
                raise ValueError(f'{parent}: remeasure the thumbnail against the current screenshot bytes.')
            expected_hash = plan.get('attachmentSha256')
            if expected_hash is not None and sha(public, target) != expected_hash:
                raise ValueError(f'{target}: the attachment changed since the measured intake pair.')
            pairs[parent, target] = plan
    return pairs


def adjacent_x_attachment(parent, target, *, editorial=False):
    post = source_key(parent.get('captureUrl'))
    return (
        parent.get('kind') == 'image' and post and post[0] == 'x' and
        (parent.get('visualSourceType') == 'x-post' or parent.get('xCaptureLayout')) and
        parent.get('asset') != target.get('asset') and
        (target.get('visualSourceType') in ('x-post-image', 'x-post-video') or
         editorial and target.get('visualSourceType') in ('source-image','source-video') and
         source_key(target.get('parentPublicationUrl')) == post) and
        any(source_key(url) == post for url in (target.get('captureUrl'), target.get('parentPublicationUrl')))
    )


def planned(previous, current, public, fps, sha, *, refined=False, intake=None, presentation=6):
    from media_stage import EDITORIAL_PRESENTATION
    editorial = presentation >= EDITORIAL_PRESENTATION
    parent, target = previous.get('media') or {}, current.get('media') or {}
    plan = target.get('attachmentReveal')
    moves = current.get('readingMoves') or []
    if target.get('readFocus') and (not moves or moves[0]['id'] != current['id'] or target.get('kind') != 'image'):
        raise ValueError('附件需要先计算实际出图帧和第一个框选时刻。')
    if intake is not None:
        if plan is not None and (not isinstance(plan, dict) or any(
                plan.get(key) != intake.get(key) for key in ('parentSha256', 'thumbnail', 'detailBounds'))):
            raise ValueError('Use the actual thumbnail and matching region already measured at screenshot intake.')
        plan = {**intake, 'fromShotId': previous['id']}
    if not isinstance(plan, dict) or plan.get('fromShotId') != previous['id']:
        raise ValueError('attachmentReveal.fromShotId must be the immediately preceding screenshot.')
    if parent.get('kind') != 'image' or target.get('kind') not in ('image', 'video') or parent.get('asset') == target.get('asset'):
        raise ValueError('Reveal an actual separate image/video from its visible thumbnail.')
    post = source_key(parent.get('captureUrl'))
    target_keys = [source_key(target.get('captureUrl'))]
    if refined:
        target_keys.append(source_key(target.get('parentPublicationUrl')))
    if not post or (intake is None and post not in target_keys):
        raise ValueError('Use a screenshot and the matching attachment from the same original post or page.')
    if (not isinstance(plan.get('reason'), str) or not plan['reason'].strip() or
            (intake is None and (target.get('imageSwitch') or target.get('transition', 'cut') != 'cut'))):
        raise ValueError('Describe the thumbnail-to-attachment match and select this one transition on the incoming shot.')
    if any(m.get('fit', 'contain') != 'contain' or m.get('focus', '50% 50%') != '50% 50%' or
           m.get('camera') or m.get('focusPush') or m.get('stageFill') or
           m.get('imageEffect', 'none') not in (None, 'none') or
           (m.get('viewerTextTreatment') or {}).get('mode') == 'parallel-translation'
           for m in (parent, target)) or target.get('textSelection') or target.get('scroll') or (
               parent.get('scroll') and not refined):
        raise ValueError('Use stable, centered contain views for the thumbnail and its attachment.')
    source_hash = sha(public, parent['asset'])
    original = None
    if editorial and parent.get('cropLineage'):
        from source_focus import retained_view
        original = retained_view(parent,public)
    original_asset = original['sourceAsset'] if original else parent['asset']
    thumbnail_hash = sha(public,original_asset)
    if thumbnail_hash != plan.get('parentSha256'):
        raise ValueError('Thumbnail coordinates must be measured on and bound to this exact source screenshot.')
    with Image.open(public / parent['asset']) as screenshot:
        sw, sh = screenshot.size
    if (sw, sh) != (parent.get('imageWidth'), parent.get('imageHeight')) or not all(
            type(target.get(k)) in (int, float) and math.isfinite(target[k]) and target[k] > 0
            for k in ('imageWidth', 'imageHeight')):
        raise ValueError('Attachment motion needs the measured source and destination dimensions.')
    original_width, original_height = (original['sourceWidth'], original['sourceHeight']) if original else (sw, sh)
    thumbnail = plan.get('thumbnail')
    validate_thumbnail(thumbnail, original_width, original_height)
    detail_bounds = plan.get('detailBounds')
    if detail_bounds is not None:
        validate_thumbnail(detail_bounds, target['imageWidth'], target['imageHeight'])
    if refined:
        dw, dh = (detail_bounds['width'], detail_bounds['height']) if detail_bounds else (
            target['imageWidth'], target['imageHeight'])
        shape_ratio = thumbnail['width'] * dh / (thumbnail['height'] * dw)
        if abs(math.log(shape_ratio)) > .10:
            raise ValueError('Measure the matching detailBounds on the original attachment when the thumbnail is cropped.')
    selection = parent.get('textSelection')
    if not editorial and selection and (selection.get('cameraMode') != 'front' or not contains(selection['cameraBounds'], thumbnail)):
        raise ValueError('Keep the complete thumbnail in the settled front-facing text view before opening it.')
    from text_selection import frame_at, timing_factor
    continuous = (frame_at(previous['endMs'], fps) == frame_at(current['startMs'], fps) if refined else
                  abs(previous['endMs'] - current['startMs']) <= 1000 / fps)
    if not continuous:
        raise ValueError('Attachment reveal must meet the screenshot at a continuous editorial cut.')
    duration = min(840 if refined else 520,
                   math.floor((current['endMs'] - current['startMs']) * (.46 if refined else .32)))
    minimum = 320 if refined else 200
    if duration < minimum or previous['endMs'] - previous['startMs'] < 350:
        raise ValueError('Leave time to see the original thumbnail and the opened attachment.')
    if refined and selection:
        source_ms = previous['endMs'] - previous['startMs']
        end = (selection['cameraStartMs'] + selection['cameraDurationMs']) * timing_factor(selection, source_ms)
        if end > source_ms - 3 * 1000 / fps:
            raise ValueError('Let the post view settle with the full thumbnail visible before opening it.')
    viewport = selection['cameraBounds'] if selection else {'x':0,'y':0,'width':sw,'height':sh}
    reading = previous.get('readingMoves')
    if reading:
        viewport = reading[-1]['toBounds']
    if scroll := parent.get('scroll'):
        from media_stage import dimensions
        from scroll_reading import column_bounds, viewport_errors
        if not scroll.get('column') or viewport_errors(parent, previous['id'], presentation):
            raise ValueError('Measure the post reading column before opening an attachment from it.')
        column_x, column_w = column_bounds(scroll, sw)
        stage_w, stage_h = dimensions(presentation)
        visible = column_w * stage_h / stage_w
        top = (sh - visible) * scroll['to']
        viewport = {'x': column_x, 'y': top, 'width': column_w, 'height': visible}
        if not editorial and not contains(viewport, thumbnail):
            raise ValueError('Hold the reading viewport where the whole thumbnail is visible.')
        if scroll['from'] != scroll['to'] and scroll.get('holdEndMs', 0) < 200:
            raise ValueError('Hold the finished scroll on the thumbnail for at least 200 ms before opening it.')
    target_hash = sha(public, target['asset'])
    if plan.get('attachmentSha256', target_hash) != target_hash:
        raise ValueError('The original attachment bytes changed; measure the match again.')
    result = {'id': current['id'], 'previousId': previous['id'], 'startMs': current['startMs'],
            'durationMs': duration, 'preset': PRESET, 'asset': target['asset'], 'previousAsset': parent['asset'],
            'assetSha256': target_hash, 'previousAssetSha256': source_hash,
            'attachment': {k: thumbnail[k] for k in RECT},
            **({'detailBounds': {k: detail_bounds[k] for k in RECT}} if detail_bounds is not None else {})}
    if editorial:
        crop = original['bounds'] if original else {'x':0,'y':0,'width':sw,'height':sh}
        view = {**viewport,'x':viewport['x']+crop['x'],'y':viewport['y']+crop['y']}
        if reading or original or not contains(view,thumbnail) or selection and selection.get('cameraMode') != 'front':
            # Pull back only far enough to include the complete attachment and the view just shown.
            margin = min(original_width,original_height)*.025
            left = max(0,min(view['x'],thumbnail['x']-margin))
            top = max(0,min(view['y'],thumbnail['y']-margin))
            right = min(original_width,max(view['x']+view['width'],thumbnail['x']+thumbnail['width']+margin))
            bottom = min(original_height,max(view['y']+view['height'],thumbnail['y']+thumbnail['height']+margin))
            restore_ms = min(520,max(300,round((current['endMs']-current['startMs'])*.22)))
            result['restore'] = {'durationMs':restore_ms,'asset':original_asset,'sha256':thumbnail_hash,
                'width':original_width,'height':original_height,'crop':crop,'fromBounds':view,
                'toBounds':{'x':left,'y':top,'width':right-left,'height':bottom-top}}
        if moves:
            # Finish the restore and reveal before the pointer appears on the full image.
            available = (moves[0]['startFrame']-frame_at(current['startMs'],fps)-4)*1000/fps
            remaining = math.floor(available-(result.get('restore') or {}).get('durationMs',0))
            if remaining < minimum:
                raise ValueError('缩略图还未展开就开始框选，请提前展示附件，或把榜名放在后一句。')
            result['durationMs'] = min(duration,remaining)
            if moves[0].get('overviewInset'):
                result['overviewInset'] = moves[0]['overviewInset']
        if target['kind'] == 'video':
            result['videoLeadFrames'] = math.ceil((duration+(result.get('restore') or {}).get('durationMs',0))*fps/1000)
            if frame_at(current['endMs'],fps) - frame_at(current['startMs'],fps) <= result['videoLeadFrames']:
                raise ValueError('Leave room for the attachment to play after pulling back and opening it.')
    return result
