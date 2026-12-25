"""Verify that a webpage scroll is a real, evenly paced capture on the render clock."""
import json
import math
from subprocess import SubprocessError

from attachment_reveal import source_key
from media_stage import FIXED, SAFE_READING_PRESENTATION, CENTERED_INSET, stage_scale
from probe_media_quality import measure_media
from visual_v5 import local_file, sha

METHOD = 'browser-scroll-fixed-frame-capture'
PAGE_TYPES = ('webpage-scroll', 'answer-scroll')


def scroll_trace_errors(record, fps, presentation=11, media=None):
    if record.get('recordingMethod') != METHOD or record.get('frameRate') != fps:
        return ['Recapture the actual page with media:record-page at the timeline frame rate.']
    count = record.get('frameCount')
    times, positions = record.get('frameTimesMs'), record.get('scrollPositions')
    if (type(count) is not int or count < 2 or record.get('capturedFrameCount') != count or
            not isinstance(times, list) or not isinstance(positions, list) or len(times) != count or len(positions) != count):
        return ['The recorder must retain one actual scroll position and a clock timestamp for every frame.']
    finite = lambda n: type(n) in (int, float) and math.isfinite(n)
    start, end = record.get('startY'), record.get('endY')
    click_frame = record.get('clickFrame')
    if (not all(map(finite, (start, end))) or abs(end-start) < 2 or
            bool(record.get('click')) != (click_frame is not None) or
            (click_frame is not None and (not record.get('click') or type(click_frame) is not int or
                                          not .88*(count-1) <= click_frame < count))):
        return ['The viewport trace must show actual scrolling and any click must follow the completed move.']
    window = record.get('readingWindow')
    begin, last, dpr = .12*(count-1), .88*(count-1), 1
    if window is not None:
        if not isinstance(window,dict) or window.get('version') != 1:
            return ['重新录制网页并保存有效的阅读窗口。']
        begin, last = window.get('beginFrame'), window.get('settledFrame')
        visible = window.get('visibleThroughFrame')
        dpr = record.get('deviceScale')
        if (not all(type(n) is int for n in (begin,last,visible)) or not finite(dpr) or dpr<=0 or
                begin < 9 or last-begin < 18 or not last+29 <= visible < (click_frame or count)):
            return ['网页需要真实起停、连续移动和至少 30 帧可读的终点。']
        crop = record.get('viewportCrop') or {}
        if not isinstance(crop,dict) or (crop and not finite(crop.get('width'))):
            return ['网页裁列尺寸无效。']
        width, height = crop.get('width',0)/dpr if crop else record.get('width'), record.get('height')
        if not all(finite(n) and n>0 for n in (width,height,window.get('glyphCss'))):
            return ['网页缺少实测字高或视口尺寸。']
        safe = presentation >= SAFE_READING_PRESENTATION
        scale = stage_scale(media or {},width,height,presentation) if safe else min(1080/width,810/height)
        edge = CENTERED_INSET if safe else 52
        target = window.get('target') or {}
        values = [target.get(k) if isinstance(target,dict) else None for k in ('x','y','width','height')]
        if not all(map(finite,values)):
            return ['网页缺少真实目标坐标。']
        x,y,w,h = values
        if (min(w,h)<=0 or min(x,y)<0 or x+w>width+.01 or y+h>height+.01
                or min(x,width-x-w)*scale+(FIXED['width']-width*scale)/2 < edge-.1
                or min(y,height-y-h)*scale+(FIXED['height']-height*scale)/2 < -.1 or scale*window['glyphCss']<29.95
                or abs(end-start)*scale > (last-begin)*12+.1):
            return ['网页字太小、目标出界或滚速过高。用 media:record-page 默认窄窗重新取景。']
    for frame, (at, position) in enumerate(zip(times, positions)):
        if not finite(at) or abs(at - frame*1000/fps) > .05 or not finite(position):
            return [f'Frame {frame} has an invalid or uneven presentation time. Recapture the page.']
        if click_frame is not None and frame >= click_frame:
            continue
        progress = min(1, max(0, (frame-begin)/(last-begin)))
        expected = math.floor((start + (end-start)*progress**2*(3-2*progress))*dpr + .5)/dpr
        if abs(position - expected) > 1:
            return [f'Frame {frame} jumps or stalls along the viewport path. Recapture the page.']
    return []


def timeline_errors(episode, timeline):
    if timeline.get('presentationVersion', 1) < 6:
        return []
    issues, verified = [], {}
    fps = timeline.get('fps', 30)
    for shot in timeline.get('visualShots') or []:
        media = shot.get('media') or {}
        if not (media.get('visualSourceType') == 'official-page-recording' or
                media.get('footageType') in PAGE_TYPES or media.get('captureMethod') == 'screen-recording'):
            continue
        name = media.get('asset')
        key = (name, media.get('captureReceiptFile'), media.get('footageType'), media.get('captureUrl'),
               media.get('fit'), str(media.get('stageSubjectBounds')))
        if key not in verified:
            try:
                verified[key] = check_recording(episode, media, fps, timeline['presentationVersion'])
            except (OSError, ValueError, KeyError, TypeError, SubprocessError) as error:
                verified[key] = (False, [str(error)])
        is_scroll, errors = verified[key]
        if is_scroll and (media.get('playbackRate', 1) != 1 or media.get('loop')):
            errors = [*errors, 'Use its native frame cadence and a real trim range for the scroll.']
        issues.extend(f'{shot["id"]}: {error}' for error in errors)
    if timeline.get('readingDirectorVersion') == 1 and not issues:
        issues.extend(trim_errors(episode,timeline))
    return issues


def trim_errors(episode, timeline):
    """Measure the actual on-air span, merging continuous trims across sentences."""
    from reading_director import frame
    from attachment_reveal import playback_leads
    leads = playback_leads(timeline)
    runs, issues = [], []
    for shot in timeline.get('visualShots',[]):
        m = shot.get('media') or {}
        if not (m.get('captureMethod')=='screen-recording' or m.get('footageType') in PAGE_TYPES
                or m.get('visualSourceType')=='official-page-recording'):
            continue
        receipt = local_file(episode,m.get('captureReceiptFile') or '')
        if not receipt:
            issues.append(f'{shot["id"]} 缺少网页录制回执。')
            continue
        record = json.loads(receipt.read_text(encoding='utf-8-sig'))
        if record.get('recordingMethod')!=METHOD:
            continue
        win = record.get('readingWindow')
        if not win or m.get('stageSubjectBounds') or m.get('fit','contain')!='contain':
            issues.append(f'{shot["id"]} 用 media:record-page 重录并保留已量好的网页视口。')
            continue
        start = frame(m.get('trimStartMs') or 0)
        left, right = frame(shot['startMs'])+leads.get(shot['id'],0),frame(shot['endMs'])
        if runs and (receipt,start,left)==(runs[-1]['receipt'],runs[-1]['end'],runs[-1]['right']):
            runs[-1].update(end=start+right-left,right=right)
        else:
            runs.append(dict(id=shot['id'],receipt=receipt,start=start,end=start+right-left,right=right,window=win))
    for run in runs:
        win = run['window']
        readable = min(run['end'],win['visibleThroughFrame']+1)-max(run['start'],win['settledFrame'])
        if readable < 30 or win['beginFrame']-6 < run['start'] < win['settledFrame']:
            issues.append(f"{run['id']} 网页剪掉起停或只留 {max(0,readable)} 帧终点。保留起滚前 6 帧和终点 30 帧，"
                          "按镜头实际时长重录，或仅用已停稳的完整区间。")
    return issues


def check_recording(episode, media, fps, presentation=11):
    receipt = local_file(episode, media.get('captureReceiptFile') or '')
    asset = local_file(episode/'public', media.get('asset') or '')
    if not receipt or not asset:
        return False, ['Keep the real page recording and its captureReceiptFile in this episode.']
    record = json.loads(receipt.read_text(encoding='utf-8-sig'))
    if (record.get('status') != 'recorded' or record.get('captureMethod') != 'screen-recording' or
            str(record.get('sha256', '')).upper() != sha(asset).upper()):
        return False, ['The page recording must match the SHA-256 in its actual capture receipt.']
    page = source_key(media.get('captureUrl'))
    if not page or not any(source_key(record.get(key)) == page for key in ('sourceUrl', 'finalUrl')):
        return False, ['Bind the capture receipt to the actual page recorded.']
    actions = record.get('actions') or []
    only_scroll = any(row.get('type') in ('scroll', 'wheel') for row in actions) and not any(
        row.get('type') not in ('scroll', 'wheel', 'wait', 'move') for row in actions)
    is_scroll = (only_scroll or record.get('recordingMethod') == METHOD or
                 media.get('footageType') in PAGE_TYPES or record.get('footageType') in PAGE_TYPES)
    if not is_scroll:
        return False, []
    if issues := scroll_trace_errors(record, fps, presentation, media):
        return True, issues
    video = measure_media(asset)
    if (video.get('kind') != 'video' or abs(video.get('fps', 0)-fps) > .01 or
            abs(video['durationMs'] - record['frameCount']*1000/fps) > 2):
        return True, ['The actual scroll video must preserve the recorded frame rate, frame count and length.']
    crop = record.get('viewportCrop')
    if record.get('readingWindow'):
        w,h = (round(record[key]*record['deviceScale']) for key in ('width','height'))
        if (crop and (w,h)!=(crop['sourceWidth'],crop['sourceHeight'])) or (not crop and (w,h)!=(video['width'],video['height'])):
            return True, ['实际录屏分辨率与阅读视窗不符。']
    if crop is not None:
        if (not isinstance(crop, dict) or any(type(crop.get(key)) is not int for key in
                ('x', 'y', 'width', 'height', 'sourceWidth', 'sourceHeight'))
                or min(crop['x'], crop['y']) < 0 or crop['width'] <= 0 or crop['height'] <= 0
                or crop['x'] + crop['width'] > crop['sourceWidth']
                or crop['y'] + crop['height'] > crop['sourceHeight']
                or (video.get('width'), video.get('height')) != (crop['width'], crop['height'])):
            return True, ['The recorded content column must match the measured crop and video dimensions.']
    return True, []
