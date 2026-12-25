"""Fixed-width long-source reading, with emphasis only while its viewport holds."""
import math


def column_bounds(scroll, width):
    column = scroll.get('column', {'x': 0, 'width': width})
    if (not isinstance(column, dict) or type(column.get('x')) is not int or
            type(column.get('width')) is not int or column['x'] < 0 or column['width'] <= 0 or
            column['x'] + column['width'] > width):
        raise ValueError('Measure the complete reading column in source pixels as column.x and column.width.')
    return column['x'], column['width']


def has_reading_column(media):
    scroll = media.get('scroll')
    return isinstance(scroll, dict) and bool(scroll.get('column'))


def viewport_errors(media, prefix, presentation):
    scroll = media.get('scroll')
    if not scroll:
        return []
    if not isinstance(scroll, dict):
        return [prefix+': scroll must be an object.']
    if not any(key in scroll for key in ('column', 'overviewMs')):
        return []  # Keep the historical scroll contract.
    if presentation < 5:
        return [prefix+': the reading column uses the current 4:3 evidence stage.']
    w, h = media.get('imageWidth'), media.get('imageHeight')
    if not all(type(n) is int and n > 0 for n in (w,h)):
        return [prefix+': the reading column needs actual image dimensions.']
    from media_stage import dimensions
    stage_width, stage_height = dimensions(presentation)
    try:
        _, width = column_bounds(scroll,w)
    except ValueError as exc:
        return [f'{prefix}: {exc}']
    if h*stage_width/width-stage_height <= 24:
        return [prefix+': this image fits at the reading width already; use a still contain view.']
    if media.get('fit','contain') != 'contain' or media.get('textSelection') or media.get('stageFill'):
        return [prefix+': use just the reading viewport for this source.']
    start, end = scroll.get('from'), scroll.get('to')
    if not all(type(n) in (int,float) and math.isfinite(n) and 0 <= n <= 1 for n in (start,end)) or start > end:
        return [prefix+': choose forward, in-bounds reading stops.']
    overview = scroll.get('overviewMs',0)
    hold_start = scroll.get('holdStartMs',0)
    if not all(type(n) in (int,float) and math.isfinite(n) and n >= 0 for n in (overview, hold_start)):
        return [prefix+': overview and initial hold must be finite nonnegative milliseconds.']
    if start != end and overview > hold_start:
        return [prefix+': finish entering the first viewport before scrolling.']
    return []


def reading_runs(shots, fps):
    run = None
    for shot in shots:
        media = shot.get('media') or {}
        view = media.get('scroll')
        if not view:
            if run:
                yield run
                run = None
            continue
        signature = tuple(media.get(key) for key in ('asset','scroll','viewerTextTreatment','imageWidth','imageHeight','fit','focus'))
        if run and signature == run['signature'] and abs(shot['startMs']-run['endMs']) <= 1000/fps+.01:
            run['endMs'] = shot['endMs']
        else:
            if run:
                yield run
            run = {'id':shot.get('id'),'startMs':shot['startMs'],'endMs':shot['endMs'],'scroll':view,'signature':signature}
    if run:
        yield run


def timing_errors(timeline):
    if timeline.get('presentationVersion',1) < 5:
        return []
    fps = timeline.get('fps',30)
    errors = []
    runs = list(reading_runs(timeline.get('visualShots') or [],fps))
    for previous,current in zip(runs,runs[1:]):
        prior,scroll = previous['scroll'],current['scroll']
        if (isinstance(prior,dict) and isinstance(scroll,dict) and prior.get('column') and
                prior['column']==scroll.get('column') and previous['signature'][0]==current['signature'][0] and
                abs(previous['endMs']-current['startMs'])<=1000/fps+.01 and
                (prior.get('to')!=scroll.get('from') or scroll.get('overviewMs',0))):
            errors.append(f'{current["id"]}: continue from the previous held reading stop on the same source.')
    for run in runs:
        scroll = run['scroll']
        if not isinstance(scroll,dict) or not (scroll.get('column') or scroll.get('overviewMs')):
            continue
        duration = run['endMs'] - run['startMs']
        overview = scroll.get('overviewMs',0)
        if overview and duration-overview < 1000/fps:
            errors.append(f'{run["id"]}: keep at least one settled reading frame after entering the column.')
        if scroll['from'] != scroll['to'] and duration-scroll.get('holdStartMs',0)-scroll.get('holdEndMs',0) < 1000/fps:
            errors.append(f'{run["id"]}: the held reading stops leave no time to move between them. Use a longer cue or a shorter hold.')
    return errors


def phase_frames(timeline):
    fps = timeline.get('fps',30)
    result = set()
    switches = {p['id']:p['durationMs'] for p in (timeline.get('accountMotionPolicy') or {}).get('imageTransitions',[])}
    for run in reading_runs(timeline.get('visualShots') or timeline.get('cues',[]),fps):
        start,end,scroll = run['startMs'],run['endMs'],run['scroll']
        overview = scroll.get('overviewMs',0)
        delay = switches.get(run['id'],0) if overview else 0
        if overview:
            result.update(round((start+delay+offset)*fps/1000) for offset in (overview/2,overview))
        if scroll['from'] != scroll['to']:
            move_start = start+max(scroll.get('holdStartMs',0),overview+delay)
            move_end = end-scroll.get('holdEndMs',0)
            result.update(round(t*fps/1000) for t in (move_start,(move_start+move_end)/2,move_end))
    return result

def annotation_errors(media,prefix='Long-source reading'):
    scroll=media.get('scroll');marks=media.get('callouts') or []
    if not scroll or not marks:return []
    errors=[]
    for name in ('holdStartMs','holdEndMs'):
        value=scroll.get(name,0)
        if type(value) not in {int,float} or not math.isfinite(value) or value<0:return [prefix+': scroll holds need finite nonnegative milliseconds.']
    if media.get('camera') or media.get('focusPush') or media.get('imageEffect','none')!='none':errors.append(prefix+': keep one fixed-width scroll viewport; remove camera/push/image effects.')
    fixed=scroll.get('from')==scroll.get('to')
    for mark in marks:
        if mark.get('type') not in {'highlight','underline','box','circle'}:errors.append(prefix+': only source-bound marks on the same scroll image are supported.');continue
        start=mark.get('startMs');draw=mark.get('drawMs')
        if not all(type(n) in {int,float} and math.isfinite(n) and n>=0 for n in [start,draw]):errors.append(prefix+': use measured local startMs/drawMs for scroll emphasis.');continue
        if isinstance(scroll.get('overviewMs'),(int,float)) and start < scroll['overviewMs']:
            errors.append(prefix+': begin the mark after the reading width has settled.')
        # A fixed viewport can hold indefinitely. For an initial hold the whole
        # drawing must finish before scrolling resumes; never chase moving text.
        if not fixed and start+draw>float(scroll.get('holdStartMs',0)):errors.append(prefix+': draw the mark while held (from=to or holdStartMs covers its complete drawing); do not cut to a zoomed copy.')
    return errors

def is_reading_pair(pm,cm,parent,detail):
    if pm.get('scroll') or cm.get('scroll'):return True
    if {pm.get('contentKind'),cm.get('contentKind')}&{'chart','table'}:return False
    return parent['sourceHeight']/parent['sourceWidth']>1.8 and all(v['bounds']['x']==0 and v['bounds']['width']==v['sourceWidth'] for v in (parent,detail))

def annotation_bounds_errors(media,prefix='Long-source reading',presentation=1):
    """Match the real full-width scroll canvas and the held visible viewport."""
    scroll=media.get('scroll');marks=media.get('callouts') or []
    if not scroll or not marks:return []
    from media_stage import dimensions
    w,h=media.get('imageWidth'),media.get('imageHeight')
    if not all(type(n) in {int,float} and math.isfinite(n) and n>0 for n in [w,h]):return []
    start=scroll.get('from')
    if type(start) not in {int,float} or not math.isfinite(start):return []
    width,height=dimensions(presentation)
    try:
        column_x, column_width = column_bounds(scroll,w)
    except ValueError:
        return []
    scale=width/column_width;offset=start*max(0,h*scale-height);errors=[]
    for mark in marks:
        vals=[mark.get(k) for k in ('x','y','width','height')]
        if not all(type(n) in {int,float} and math.isfinite(n) for n in vals):continue
        x,y,rw,rh=vals;top=y*h*scale-offset;bottom=(y+rh)*h*scale-offset
        left,right=(x*w-column_x)*scale,((x+rw)*w-column_x)*scale
        if top<8 or bottom>height-8 or left<4 or right>width-4:
            errors.append(prefix+': draw the complete source target inside the held viewport, with a margin around the full line.')
    return errors
