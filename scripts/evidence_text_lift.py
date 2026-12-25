"""Place a measured source-text lift on aligned narration while its source is still."""
from math import ceil

from attachment_reveal import RECT
from media_stage import dimensions
from scroll_reading import column_bounds, reading_runs
from text_selection import frame_at, readable_rows_errors
from visual_v5 import local_file, sha


def resolve(episode, timeline, entry, beat, anchor, transition_overlaps):
    attention = beat.get('attention')
    if attention not in (None, 'blur-context'):
        raise ValueError('Text lift attention must be blur-context or omitted.')
    shots = timeline.get('visualShots', [])
    matches = [shot for shot in shots if beat.get('shotId') and shot.get('id') == beat['shotId']]
    if len(matches) != 1:
        raise ValueError('Text lift needs one actual text evidence shotId.')
    shot = matches[0]
    media = shot['media']
    presentation = timeline.get('presentationVersion',1)
    kinds = ('text','mixed','chart','table') if presentation >= 7 else ('text','mixed')
    if (media.get('kind') != 'image' or media.get('contentKind') not in kinds or
            media.get('fit','contain') != 'contain' or media.get('textSelection') or
            media.get('focus','50% 50%') != '50% 50%'):
        raise ValueError('Lift a complete phrase on a still or held text viewport.')
    if presentation >= 7 and attention == 'blur-context' and (
            media.get('contentKind') not in ('text', 'mixed') or not str(beat.get('attentionReason') or '').strip()):
        raise ValueError('Only soften a dense text source if its complete quote can stand alone. Preserve chart and table context.')
    asset = local_file(episode/'public',media['asset'])
    if not asset:
        raise ValueError('Locate the actual saved text screenshot.')
    sw,sh = media.get('imageWidth'),media.get('imageHeight')
    if not all(type(n) is int and n > 0 for n in (sw,sh)):
        raise ValueError('Lift coordinates need the actual screenshot dimensions.')
    from PIL import Image
    with Image.open(asset) as img:
        if img.size != (sw,sh):
            raise ValueError('The screenshot dimensions changed; remeasure the target.')

    region = beat.get('region')
    lines = beat.get('lines')
    if region is not None:
        if (presentation < 10 or media.get('contentKind') not in ('chart', 'table') or lines is not None or
                not isinstance(region, dict) or set(region) != set(RECT) or
                any(type(region[key]) is not int for key in RECT)):
            raise ValueError('Measure one chart or table region in source pixels with x, y, width and height.')
        left, top, width, height = (region[key] for key in RECT)
        right, bottom = left + width, top + height
        if min(left, top) < 0 or min(width, height) <= 0 or right > sw or bottom > sh:
            raise ValueError('Keep the complete chart focus region inside the actual evidence image.')
    else:
        problems = readable_rows_errors(lines, dict(x=0, y=0, width=sw, height=sh))
        from glyph_measurement import required, verify_rows
        if not problems and required(episode):
            problems = verify_rows(asset, lines)
        if problems:
            raise ValueError(' '.join(problems))
        if any(first['bounds']['y'] + first['bounds']['height'] > second['bounds']['y']
               for first, second in zip(lines, lines[1:])):
            raise ValueError('Measure wrapped lines separately in reading order.')
        left, top = (min(row['bounds'][key] for row in lines) for key in ('x', 'y'))
        right = max(row['bounds']['x'] + row['bounds']['width'] for row in lines)
        bottom = max(row['bounds']['y'] + row['bounds']['height'] for row in lines)
    bounds = dict(zip(RECT,(left,top,right-left,bottom-top)))

    fps = timeline['fps']
    at = beat.get('at')
    start = anchor(at)
    spoken_end = anchor({**at,'edge':'end'})
    first,last = (frame_at(shot[k],fps) for k in ('startMs','endMs'))
    if not first <= start < spoken_end <= last:
        raise ValueError('Place this phrase and its complete reading hold on the named shot.')
    hold_ms = beat.get('holdMs',240)
    if type(hold_ms) is not int or hold_ms < 0:
        raise ValueError('holdMs is a nonnegative duration after the spoken phrase.')
    end = min(last,max(start+ceil(.65*fps),spoken_end+ceil(hold_ms*fps/1000)))
    if transition_overlaps(start,end):
        raise ValueError('Let the evidence switch settle before lifting its text.')
    stage_w,stage_h = dimensions(presentation)
    scroll = media.get('scroll')
    if moves := shot.get('readingMoves'):
        from reading_effects import held_pose
        settled = [m for m in moves if m['settledFrame'] <= start]
        if not settled:
            raise ValueError('等待取景停稳后再凸起。')
        x,y,scale = held_pose(settled[-1],bounds)
    elif scroll:
        run = next(r for r in reading_runs(shots,fps) if r['startMs'] <= shot['startMs'] < r['endMs'])
        column_x,column_w = column_bounds(scroll,sw)
        scale = stage_w/column_w
        overflow = sh*scale-stage_h
        overview = scroll.get('overviewMs',0)
        transitions = (timeline.get('accountMotionPolicy') or {}).get('imageTransitions',[])
        delay = next((move['durationMs'] for move in transitions if move['id']==run['id']),0) if overview else 0
        first_frame = frame_at(run['startMs'],fps)
        ready = first_frame + ceil((overview+delay)*fps/1000)
        initial_end = first_frame + int(max(scroll.get('holdStartMs',0),overview+delay)*fps/1000)
        final_start = frame_at(run['endMs'],fps) - int(scroll.get('holdEndMs',0)*fps/1000)
        if start < ready:
            raise ValueError('Lift the phrase after the column reaches full width.')
        if scroll['from'] == scroll['to'] or end <= initial_end:
            offset = scroll['from']*overflow
        elif start >= final_start:
            offset = scroll['to']*overflow
        else:
            raise ValueError('Finish the scroll before the quoted phrase, then hold the complete viewport.')
        x,y = -column_x*scale,-offset
    else:
        scale = min(stage_w/sw,stage_h/sh)
        x,y = (stage_w-sw*scale)/2,(stage_h-sh*scale)/2

    if min(x+left*scale,y+top*scale,stage_w-x-right*scale,stage_h-y-bottom*scale) < 7:
        raise ValueError('Frame the full phrase with a little room for the glass edge.')
    return {**entry,'startFrame':start,'endFrame':end,'shotId':shot['id'],
            **({'attention':attention} if attention else {}),
            'target':{'asset':media['asset'],'sourceSha256':sha(asset),'sourceWidth':sw,'sourceHeight':sh,
                      'x':x,'y':y,'scale':scale,'bounds':bounds,
                      **({'region': True} if region is not None else {'lines': [row['bounds'] for row in lines]}),
                      'viewerTextTreatment':media.get('viewerTextTreatment')}}
