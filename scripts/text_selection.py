"""Source-bound framing and text treatments on the original screenshot."""
import argparse
import hashlib
import math
from pathlib import Path
from attachment_reveal import contains

LIFT_FRACTION = .56  # Shared with readmeSelectionState in src/text-selection.cjs.
TEXT_PRESET = 'side-turn-text-select-v1'
X_VIEWPORT_PRESET = 'x-full-to-post-v1'
SUBJECT_VIEWPORT_PRESET = 'full-image-to-subject-v1'
OVERVIEW_PRESETS = (X_VIEWPORT_PRESET, SUBJECT_VIEWPORT_PRESET)


def pixel_rect(value):
    try:
        values = [float(part) for part in value.split(',')]
    except ValueError as exc:
        raise argparse.ArgumentTypeError('Use x,y,width,height in source-image pixels') from exc
    if len(values) != 4 or not all(math.isfinite(number) for number in values):
        raise argparse.ArgumentTypeError('Use x,y,width,height in source-image pixels')
    return dict(zip(('x', 'y', 'width', 'height'), values))


def x_viewport_plan(asset, digest, width, height, body, *, preset=X_VIEWPORT_PRESET, presentation=1):
    return {'preset': preset, 'sourceAsset': asset, 'sourceSha256': digest,
            'sourceWidth': width, 'sourceHeight': height, 'side': 'right', 'cameraMode': 'front',
            'cameraBounds': body, 'cameraStartMs': 180,
            'cameraDurationMs': 920 if presentation >= 6 else 740, 'selections': []}


def is_full_x_view(media):
    plan = media.get('textSelection')
    return (media.get('xCaptureLayout') == 'full-interface' and isinstance(plan, dict) and
            plan.get('preset') == X_VIEWPORT_PRESET)


def has_overview_push(media):
    plan = media.get('textSelection')
    return is_full_x_view(media) or (isinstance(plan, dict) and plan.get('preset') == SUBJECT_VIEWPORT_PRESET)


def frame_at(ms, fps):
    return math.floor(ms * fps / 1000 + .5)


def spans(shots, fps, continuous=False):
    """Group exact adjacent text views. The first shot owns the shared motions."""
    result = []
    for shot in shots:
        media = shot.get('media') or {}
        plan = media.get('textSelection')
        if not plan:
            continue
        end_ms = shot['endMs'] if 'endMs' in shot else shot['startMs']+shot['durationMs']
        start, end = frame_at(shot['startMs'], fps), frame_at(end_ms, fps)
        if continuous and result:
            previous = result[-1]
            if previous['endMs'] == shot['startMs'] and previous['asset'] == media.get('asset') and previous['plan'] == plan and previous['translation'] == media.get('viewerTextTreatment'):
                previous.update(endMs=end_ms, endFrame=end)
                previous['shotIds'].append(shot.get('id'))
                continue
        result.append({'shotIds': [shot.get('id')], 'startFrame': start, 'endFrame': end, 'endMs': end_ms,
                       'asset': media.get('asset'), 'plan': plan, 'translation': media.get('viewerTextTreatment')})
    return result


def timing_factor(plan, duration_ms):
    end = max([plan['cameraStartMs'] + plan['cameraDurationMs'],
               *(row['startMs'] + row['durationMs'] for row in plan['selections'])])
    return min(1, max(.01, (duration_ms - 400) / max(1, end)))


def prepare_lifts(timeline, public=None):
    """Schedule equal holds and measure room to grow on the original text line."""
    from itertools import groupby
    from media_stage import PAPER_PRESENTATION

    if timeline.get('presentationVersion', 1) < PAPER_PRESENTATION:
        return
    fps = timeline['fps']
    shots = timeline.get('visualShots', [])
    by_id = {shot['id']: shot for shot in shots}
    for run in spans(shots, fps, timeline.get('editorialMotionVersion') == 1):
        plan = run['plan']
        original = plan['selections']
        rows = list(original)
        # Leave breathing room before a new source. A drag also needs its cursor approach.
        scene_end = (run['endFrame'] - run['startFrame']) * 1000 / fps - 400
        for is_lift, group in groupby(range(len(rows)), key=lambda i: rows[i].get('treatment') == 'lift'):
            indices = list(group)
            if not is_lift or len(indices) < 2:
                continue
            first, last = indices[0], indices[-1]
            limit = min(scene_end, rows[last+1]['startMs'] - 340) if last+1 < len(rows) else scene_end
            start = max(plan['cameraStartMs'] + plan['cameraDurationMs'], original[first]['startMs'])
            slot = min(1500, math.floor((limit - start) / len(indices)))
            if slot <= 0:
                continue
            for index in indices:
                latest = limit - slot * (last-index+1)
                start = min(latest, max(start, original[index]['startMs']))
                # The rise uses at most a third of the slot. Most of it is a legible hold.
                rows[index] = {**original[index], 'startMs': start,
                               'durationMs': min(360, slot/3), 'endMs': start + slot}
                start += slot
        measured = [i for i, row in enumerate(rows)
                    if row.get('treatment') == 'lift' and row.get('glyphMeasurement')]
        if measured and public is not None:
            from PIL import Image
            from glyph_measurement import glass_clearance
            from visual_v5 import local_file
            if asset := local_file(public, run['asset']):
                with Image.open(asset) as source:
                    for i in measured:
                        rows[i] = {**rows[i], 'glassClearance': glass_clearance(source, rows[i])}
        if rows != original:
            for shot_id in run['shotIds']:
                shot = by_id[shot_id]
                shot['media'] = {**shot['media'], 'textSelection': {**plan, 'selections': rows}}


def row_action_ms(row, event):
    treatment = row.get('treatment', 'selection')
    if event == 'text-lift' and treatment in ('lift', 'select-lift'):
        return row['startMs'] + (row['durationMs'] * LIFT_FRACTION if treatment == 'select-lift' else 0)
    if event == 'selection-start' and treatment != 'lift':
        return row['startMs']
    if event == 'selection-settle' and treatment != 'lift':
        return row['startMs'] + row['durationMs'] * (LIFT_FRACTION if treatment == 'select-lift' else 1)
    raise ValueError('Bind the sound to an action that actually happens at this text target.')

def stacked_quote_geometry(lines, width):
    sizes = []
    for line in lines:
        w, h = line['bounds']['width'], line['bounds']['height']
        if line.get('joinPrevious') is True and sizes:
            last_width, last_height = sizes.pop()
            sizes.append((last_width + 2 + w, max(last_height, h)))
        else:
            sizes.append((w, h))
    scale = min(1.65, (width - 138) / max(w for w, _ in sizes))
    height = sum(h * scale for _, h in sizes) + (len(sizes) - 1) * 17 + 32
    return scale * 1.065, height * 1.065


def readable_rows_errors(rows, view):
    """Require complete source-measured text rows inside a kept rectangle."""
    if not isinstance(rows,list) or not rows:
        return ['measure the complete text rows that this view must retain']
    errors = []
    keys = ('x','y','width','height')
    for row in rows:
        bounds = row.get('bounds') if isinstance(row,dict) else None
        if (not isinstance(bounds,dict) or not all(type(bounds.get(k)) in (float,int) and math.isfinite(bounds[k]) for k in keys)
                or min(bounds['width'],bounds['height']) <= 0 or
                not isinstance(row.get('text'),str) or not row['text'].strip() or '\n' in row['text']):
            errors.append('each measured row needs its exact complete visible text and a positive pixel rectangle')
        elif not contains(view,bounds):
            errors.append(f'the frame cuts part of the measured text row {row["text"]!r}')
    return errors


def metadata_errors(media,prefix='text selection',public=None,*,require_complete=False,presentation=1):
    plan=media.get('textSelection')
    layout = media.get('xCaptureLayout')
    if layout not in (None, 'full-interface', 'post-only'):
        return [prefix+': classify the X capture as full-interface or post-only']
    if not plan:
        from scroll_reading import has_reading_column
        if presentation >= 11 and media.get('readFocus') and layout == 'full-interface':
            from reading_director import focus_views
            try:
                focus_views(media,media['imageWidth'],media['imageHeight'],presentation)
            except (ValueError,KeyError,TypeError) as exc:
                return [f'{prefix}: {exc}']
            return []
        return [prefix+': a complete X interface needs the measured full-to-post push or reading column'] if layout == 'full-interface' and not has_reading_column(media) else []
    if not isinstance(plan,dict):return [prefix+': textSelection must be an object']
    errors=[]
    preset = plan.get('preset')
    full_window = preset in OVERVIEW_PRESETS
    if media.get('kind')!='image' or preset not in (TEXT_PRESET, *OVERVIEW_PRESETS):
        return [prefix+': use a supported screenshot framing preset']
    if (preset == X_VIEWPORT_PRESET) != (layout == 'full-interface'):
        errors.append(prefix+': only a full-interface X capture uses the full-to-post preset')
    if full_window and (plan.get('cameraMode') != 'front' or media.get('fit','contain') != 'contain' or media.get('stageFill')):
        errors.append(prefix+': open on the complete front-facing picture in the evidence area')
    if plan.get('attention') not in (None, 'blur-context'):
        errors.append(prefix+': selection attention must be blur-context or omitted')
    hold = plan.get('contextHoldMs')
    if hold is not None and (plan.get('attention') != 'blur-context' or type(hold) is not int or not 0 <= hold <= 1800):
        errors.append(prefix+': contextHoldMs is 0..1800ms for a temporary blur-context selection')
    if plan.get('cameraMode') not in (None, 'front'):
        errors.append(prefix+': selection cameraMode must be front or omitted for the original side-turn')
    if plan.get('attention') == 'blur-context' and (media.get('contentKind') in ('chart','table') or
            (media.get('readability') or {}).get('mode') in ('chart','table')):
        errors.append(prefix+': keep chart axes, model names and values sharp; blur-context is for text only')
    if presentation >= 7 and plan.get('attention') == 'blur-context' and (
            media.get('contentKind') not in ('text', 'mixed') or not str(plan.get('attentionReason') or '').strip()):
        errors.append(prefix+': use blur only on a dense text source and explain why the complete target can be read by itself')
    sw,sh=plan.get('sourceWidth',0),plan.get('sourceHeight',0)
    if not all(type(n) in (int,float) and math.isfinite(n) and n>0 for n in (sw,sh)):return [prefix+': actual source dimensions are required']
    if plan.get('sourceAsset')!=media.get('asset') or plan.get('side') not in ('left','right'):errors.append(prefix+': source asset/side is invalid')
    if public is not None:
        from PIL import Image
        asset=(Path(public)/media['asset']).resolve()
        if not asset.is_relative_to(Path(public).resolve()) or not asset.is_file():return [prefix+': source asset missing or outside public']
        with Image.open(asset) as im:
            if im.size!=(sw,sh):errors.append(prefix+': source dimensions changed')
        if hashlib.sha256(asset.read_bytes()).hexdigest()!=plan.get('sourceSha256'):errors.append(prefix+': source hash changed')
    def bounds(b):
        return isinstance(b,dict) and all(type(b.get(k)) in (int,float) and math.isfinite(b[k]) for k in ('x','y','width','height')) and min(b['x'],b['y'])>=0 and min(b['width'],b['height'])>0 and b['x']+b['width']<=sw and b['y']+b['height']<=sh
    if not bounds(plan.get('cameraBounds')):errors.append(prefix+': camera must retain a real complete source region')
    elif presentation >= 11 and full_window:
        cb = plan['cameraBounds']
        if cb['height'] / cb['width'] < 0.28 or cb['height'] < sh * 0.25:
            errors.append(
                prefix + ': cameraBounds slices a thin horizontal strip out of the evidence image; '
                'show the complete image and use SourceFocus (evidence:prepare-focus) or in-place drag/lift instead'
            )
    finite=lambda n:type(n) in (int,float) and math.isfinite(n)
    camera_start,camera_duration=plan.get('cameraStartMs'),plan.get('cameraDurationMs')
    timing_ok=finite(camera_start) and finite(camera_duration) and camera_start>=0 and camera_duration>0
    camera_end=camera_start+camera_duration if timing_ok else 0
    if not timing_ok:errors.append(prefix+': camera timing invalid')
    selections=plan.get('selections')
    if not isinstance(selections,list) or (not selections and not full_window):
        return errors+[prefix+': measure the real text rows for this treatment']
    ids=set()
    emphasis={}
    for row in selections:
        if not isinstance(row,dict):errors.append(prefix+': selected row must be an object');continue
        text, treatment = row.get('text'), row.get('treatment', 'selection')
        stacked = row.get('layout') == 'stacked'
        if stacked and presentation >= 7:
            errors.append(prefix+': lift the complete phrase at its actual source position in the original line order')
        if row.get('layout') is not None and (not stacked or treatment != 'lift' or presentation < 6):
            errors.append(prefix+': a stacked original quote uses a front-facing text lift on the phone-safe stage')
        if not bounds(row.get('bounds')) or not isinstance(text,str) or not text.strip() or not row.get('id'):errors.append(prefix+': selected row needs source bounds, id and actual text')
        if treatment not in ('selection', 'lift', 'select-lift'):
            errors.append(prefix+': text treatment must be selection, lift or select-lift')
        if presentation >= 6 and treatment == 'select-lift':
            errors.append(prefix+': choose one treatment for this phrase, selection or lift')
        if presentation >= 6 and isinstance(text, str) and treatment in ('selection', 'lift'):
            phrase = ' '.join(text.split()).casefold()
            if emphasis.setdefault(phrase, treatment) != treatment:
                errors.append(prefix+': use either selection or lift on the same phrase, including separate rows')
        if treatment != 'lift' and isinstance(text,str) and '\n' in text and (require_complete or treatment=='select-lift'):
            errors.append(prefix+': select an entire single line, or use measured per-row marks/a complete block lift for wrapping')
        measured_row = row.get('textBounds')
        if measured_row is not None or (require_complete and row.get('lines') is None):
            if not bounds(measured_row) or not bounds(row.get('bounds')) or not contains(row['bounds'],measured_row):
                errors.append(prefix+': textBounds must contain the entire measured glyph row inside the final selected area')
        if treatment in ('lift','select-lift'):
            if plan.get('cameraMode') != 'front' or media.get('contentKind') in ('chart','table') or (media.get('readability') or {}).get('mode') in ('chart','table'):
                errors.append(prefix+': lift real text on a front-facing source, with chart/table context kept in its original frame')
            measured = row.get('lines')
            if measured is not None or (isinstance(text,str) and '\n' in text):
                if treatment != 'lift' or not isinstance(measured,list) or len(measured)<2 or not bounds(row.get('bounds')):
                    errors.append(prefix+': a wrapped lift requires measured lines for the complete original block')
                else:
                    previous = None
                    lines = []
                    for line in measured:
                        if (not isinstance(line,dict) or not bounds(line.get('bounds')) or not contains(row['bounds'],line['bounds']) or
                                not isinstance(line.get('text'),str) or not line['text'].strip() or '\n' in line['text']):
                            errors.append(prefix+': lift each complete measured line inside the selected block')
                            break
                        current = line['bounds']
                        if previous:
                            next_line = current['y'] >= previous['y'] + previous['height']
                            next_phrase = stacked and abs(current['y'] - previous['y']) <= 8 and current['x'] >= previous['x'] + previous['width']
                            if not (next_line or next_phrase):
                                errors.append(prefix+': keep the measured quote in original page reading order')
                                break
                        previous = current
                        lines.append(line['text'])
                    if stacked and len(lines) == len(measured):
                        from media_stage import dimensions
                        width, height = dimensions(presentation)
                        scale, displayed = stacked_quote_geometry(measured, width)
                        overview = min(width / sw, height / sh)
                        if scale < overview * 1.18 or displayed > height - 90:
                            errors.append(prefix+': split the exact quote at complete clauses so the lifted lines fit and visibly enlarge')
                    if isinstance(text,str) and text.splitlines() != lines:
                        errors.append(prefix+': measured lines must reproduce the complete lifted text')
        elif require_complete and row.get('lines') is not None:
            errors.append(prefix+': render wrapped phrases with per-row marks or a complete multi-line lift')
        if not stacked and bounds(plan.get('cameraBounds')) and bounds(row.get('bounds')):
            b,c=row['bounds'],plan['cameraBounds']
            if b['x']<c['x'] or b['y']<c['y'] or b['x']+b['width']>c['x']+c['width'] or b['y']+b['height']>c['y']+c['height']:errors.append(prefix+': keep the complete selected text inside the measured camera region')
        if str(row.get('id')) in ids:errors.append(prefix+': selected row ids must be unique')
        ids.add(str(row.get('id')))
        if not finite(row.get('startMs')) or not finite(row.get('durationMs')) or row['durationMs']<=0 or row['startMs']<camera_end:errors.append(prefix+': drag text after the camera settles')
    if media.get('scroll') or media.get('camera') or media.get('callouts') or (full_window and media.get('focusPush')):
        errors.append(prefix+': select one source camera/selection treatment; timed selections can follow the full-to-post push')
    return errors

def phase_frames(timeline):
    fps=timeline.get('fps',30);result=set()
    for run in spans(timeline.get('visualShots',[]),fps,timeline.get('editorialMotionVersion')==1):
        plan = run['plan']
        duration = (run['endFrame']-run['startFrame'])*1000/fps
        factor = timing_factor(plan,duration)
        times=[0,plan['cameraStartMs'],plan['cameraStartMs']+plan['cameraDurationMs']]
        if plan.get('openingPost'):
            result.update([1,6])
        if plan.get('preset') == X_VIEWPORT_PRESET:
            times.append(plan['cameraStartMs'] + plan['cameraDurationMs'] / 2)
        for row in plan['selections']:
            fractions = (0,.35,LIFT_FRACTION,.82,1) if row.get('treatment')=='select-lift' else (0,.5,1)
            times.extend(row['startMs']+row['durationMs']*p for p in fractions)
            if row.get('endMs') is not None:
                times.extend(((row['startMs']+row['durationMs']+row['endMs'])/2, row['endMs']))
        if plan.get('attention') == 'blur-context':
            result.add(max(0,run['endFrame']-2))
            if plan.get('contextHoldMs') is not None:
                for row in plan['selections']:
                    settled = (row['startMs']+row['durationMs'])*factor
                    restored = min(duration-80, settled+plan['contextHoldMs']+220)
                    result.add(max(0,run['startFrame']+frame_at(restored,fps)))
        result.update(max(0,run['startFrame']+frame_at(t*factor,fps)) for t in times)
    return result
