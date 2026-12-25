"""Plan source pixel views and non-overlapping reading windows on the final speech clock."""
from __future__ import annotations

import itertools
import math
import re

from media_stage import FIXED, PHONE_SAFE, CENTERED_INSET, SAFE_READING_PRESENTATION, dimensions

W, H = FIXED['width'], FIXED['height']
MIN_GLYPH = 30
TARGET = 44
FPS = 30
HOLD = 30
LEAD = 8
FIELDS = ('x', 'y', 'width', 'height')


def frame(ms):
    return math.floor(ms * FPS / 1000 + .5)


def rect(values, sw, sh):
    if isinstance(values, dict):
        values = [values.get(k) for k in FIELDS]
    if not isinstance(values, list) or len(values) != 4 or any(type(n) is not int for n in values):
        raise ValueError('用原图整数像素 [左,上,宽,高] 标出完整上下文。')
    x, y, w, h = values
    if min(w, h) <= 0 or min(x, y) < 0 or x+w > sw or y+h > sh:
        raise ValueError(f'取景框 {values} 超出 {sw}×{sh} 原图或为空。')
    return x, y, w, h


def focus_views(media, sw, sh, presentation=11):
    """Use the same contain transform as source-focus-geometry.cjs. Never trim protected pixels."""
    from chart_context import AXIS_KEYS, TABLE_KEYS, kind
    specs = media.get('readFocus')
    if not isinstance(specs, list) or not specs:
        raise ValueError('readFocus 应是按口播顺序排列的非空列表。')
    if (media.get('kind') != 'image' or media.get('fit', 'contain') != 'contain'
            or media.get('imageEffect', 'none') != 'none'
            or any(media.get(k) for k in ('scroll','textSelection','callouts','focusPush',
                                          'cropLineage','camera','stageSubjectBounds'))
            or (media.get('evidenceView') or {}).get('mode') in ('overview','detail')):
        raise ValueError('readFocus 只接完整原图，使用 full 和 contain。移除冲突的局部、标注或第二套运镜。')
    protected = presentation >= SAFE_READING_PRESENTATION
    base = min((W-2*CENTERED_INSET if protected else W)/sw, H/sh)
    views = []
    for spec in specs:
        if not isinstance(spec, dict) or not isinstance(spec.get('anchorText'), str) or not spec['anchorText'].strip():
            raise ValueError('每处 readFocus 要写能唯一定位的口播 anchorText。')
        avoid_controls = spec.get('controlSafe', False)
        if avoid_controls and (not protected or len(specs) != 1 or 'panel' in spec or
                               spec.get('liftPx') or spec.get('highlightPx') or media.get('attachmentReveal')):
            raise ValueError('controlSafe 仅用于手机版单停点正文，不能与分榜、玻璃、拖选或附件展开叠加。')
        if 'panel' in spec:
            if not isinstance(spec['panel'],dict) or not all(k in spec['panel'] for k in
                    ('sourceSha256','rows','columns','series','selected','legend','index','title','score')):
                raise ValueError('请用 evidence:panels 量整组图，再用 read_panel 登记。')
            from chart_panels import panel_view
            if kind(media) != 'chart' or not spec.get('throughText'):
                raise ValueError('分榜必须保留图表类型和本句读出的完整分数。')
            views.append(panel_view(spec,sw,sh,W,H,CENTERED_INSET,
                                    controls_left=PHONE_SAFE['feedControlsLeft'] if protected else None))
            continue
        boxes = [rect(spec.get('contextPx'), sw, sh)]
        chart = kind(media)
        if chart:
            regions = spec.get('chartContext') or media.get('chartContext')
            keys = AXIS_KEYS if chart == 'chart' else TABLE_KEYS
            if not isinstance(regions, dict) or not keys.issubset(regions):
                raise ValueError(f'在原图量 chartContext 的 {sorted(keys)}，带上相关图例、单位。')
            boxes.extend(rect(value, sw, sh) for value in regions.values())
        x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
        w, h = max(b[0]+b[2] for b in boxes)-x, max(b[1]+b[3] for b in boxes)-y
        glyph = spec.get('glyphPx', (media.get('readability') or {}).get('sourceTextHeightPx'))
        if type(glyph) not in (int,float) or not math.isfinite(glyph) or not 0 < glyph <= h:
            raise ValueError('实测最小关键字的墨迹高度 sourceTextHeightPx，多停点可分别给 glyphPx。')
        # Fit the protected region inside the phone crop. Keep some source around it
        # and prevent a tiny isolated word from becoming a ribbon or a giant billboard.
        safe = PHONE_SAFE['feedControlsLeft']-8-CENTERED_INSET if avoid_controls else W-2*CENTERED_INSET
        target = 56 if w <= 16*glyph and not chart else TARGET
        scale = min(safe/w, (H-48)/h, max(target/glyph, base*1.15), 2.5)
        if scale * glyph < MIN_GLYPH:
            raise ValueError(f'「{spec["anchorText"]}」保留相关内容后字高仅 {scale*glyph:.1f}px，需要 ≥{MIN_GLYPH}px。'
                             f'一处最多容纳 {int(safe*glyph/MIN_GLYPH)}×{int((H-48)*glyph/MIN_GLYPH)} 原图像素。'
                             '换正文列高清源或按完整比较组拆停点，不能丢单位、图例或对照。')
        if scale < base*1.1:
            raise ValueError('该取景无法显著放大，已清楚时去掉 readFocus 直接停读，否则换更适合手机的原件。')
        if avoid_controls:
            # Keep the measured context intact. Only move the settled pose, never the overview.
            viewport = dict(left=CENTERED_INSET+(safe-w*scale)/2, width=w*scale)
            views.append(dict(bounds=dict(zip(FIELDS,(x,y,w,h))), readingViewport=viewport,
                              scale=scale, glyphPx=round(scale*glyph,2), anchorText=spec['anchorText'],
                              sentenceNumber=spec.get('sentenceNumber')))
            continue
        # Expand toward a natural 4:3 panel without borrowing adjacent modules.
        # If a source edge limits one margin, use height fit to keep side text safe.
        bw = min(sw, W/scale, w + max(2*CENTERED_INSET, 0.13*w*scale)/scale)
        bh = min(sh, H/scale, max(h+48/scale, .48*H/scale))
        if bw*scale < W-1e-5 and bh*scale < H-1e-5:
            if W/scale <= sw:
                bw = W/scale
            else:
                bh = H/scale
        def centered(pos, size, extent, limit):
            return max(0, min(limit-extent, pos+(size-extent)/2))
        bx, by = centered(x,w,bw,sw), centered(y,h,bh,sh)
        left = (W-bw*scale)/2 + (x-bx)*scale
        if min(left, W-left-w*scale) < CENTERED_INSET-1e-5:
            # An edge panel cannot gain padding beyond the real source.
            # Narrow the mask and let height determine its contain scale.
            bw = min(bw, safe/scale)
            bh = H/scale
            if bh > sh+1e-5:
                raise ValueError('关键内容贴原图左右边且原图过矮，手机会切字。换带自然边距的原图。')
            bx, by = centered(x,w,bw,sw), centered(y,h,bh,sh)
        bounds = dict(zip(FIELDS, (bx,by,bw,bh)))
        views.append(dict(bounds=bounds, scale=scale, glyphPx=round(scale*glyph, 2),
                          anchorText=spec['anchorText'], sentenceNumber=spec.get('sentenceNumber')))
    return views


def move_frames(media):
    return 40 if media.get('xCaptureLayout') == 'full-interface' else 24


def precut(visual, progress, previous, cue_ms):
    """Only borrow time from the preceding shot when the cut and the focus name the same word."""
    media = visual.get('media') or {}
    specs = media.get('readFocus')
    if (isinstance(specs,list) and specs and isinstance(specs[0],dict)
            and visual.get('anchorText') == specs[0].get('anchorText')):
        desired = progress - (LEAD + move_frames(media)+2)*1000/(FPS*cue_ms)
        return min(progress, max(desired, previous+900/cue_ms))
    return progress


def prepare_opening(timeline):
    """The unmodified intake preset also gets a moving first frame. Never alter a later post."""
    from text_selection import X_VIEWPORT_PRESET
    first = next(image_runs(timeline), [])
    if not first or frame(first[0]['startMs'])!=0:
        return
    m = first[0].get('media') or {}
    if m.get('xCaptureLayout')!='full-interface' or m.get('readFocus'):
        return
    duration = min(44,frame(first[-1]['endMs'])-HOLD)
    if duration < 22:
        raise ValueError('开场 X 推进和停读至少需要 52 帧，跨句沿用或选一张直接可读的原帖。')
    for shot in first:
        media=shot['media']
        selection = media.get('textSelection') or {}
        scroll = media.get('scroll') or {}
        if selection.get('preset')==X_VIEWPORT_PRESET:
            ms=duration*1000/FPS
            if selection.get('selections'):
                ms=min(ms,selection['cameraStartMs']+selection['cameraDurationMs'])
            media['textSelection']={**selection,'cameraStartMs':0,'cameraDurationMs':ms,'openingPost':True}
        elif scroll.get('column') and scroll.get('overviewMs'):
            ms=duration*1000/FPS
            if scroll['from']!=scroll['to']:
                ms=min(ms,scroll['overviewMs'])
            media['scroll']={**scroll,'overviewMs':ms,'holdStartMs':max(ms,scroll.get('holdStartMs',0)),
                             'openingPost':True}


def compile_moves(timeline, sentences, timings, public):
    from align_voiceover import normalized
    from source_focus import sha
    from chinese_evidence import overlay_render_payload
    script = [normalized(s) for s in sentences]
    offsets = list(itertools.accumulate(map(len, script), initial=0))
    def to_frame(at, end=False):
        return frame(at + sum(i['durationMs'] for i in timeline.get('sourceInserts', [])
                              if i['cutNarrationMs'] < at or (not end and i['cutNarrationMs'] == at)))
    for group in image_runs(timeline):
        first = group[0]
        media = first.get('media') or {}
        if 'readFocus' not in media:
            continue
        ident = first['id']
        if not timings or len(timings) != offsets[-1] or timeline['fps'] != FPS:
            raise ValueError(f'{ident} 需要最终音轨逐字对齐及 30fps 时间轴。')
        sw, sh = media['imageWidth'], media['imageHeight']
        origin = dict(x=0,y=0,width=sw,height=sh)
        resource = media['asset']
        asset = (public/resource).resolve()
        asset.relative_to(public.resolve())
        moves = []
        begin, end = frame(first['startMs']), frame(group[-1]['endMs'])
        opening = begin==0 and media.get('xCaptureLayout')=='full-interface'
        earliest = begin if opening else begin + LEAD
        original = origin
        digest = sha(asset)
        grid = None
        try:
            views = focus_views(media,sw,sh,timeline.get('presentationVersion',1))
        except ValueError as error:
            raise ValueError(f'{ident} {resource} {error}') from error
        for index, view in enumerate(views):
            spec = media['readFocus'][index]
            panel = spec.get('panel')
            if panel:
                from chart_panels import panel_map
                if grid is None:
                    grid = panel_map(asset, panel['columns'],panel['rows'],panel['series'],panel['selected'],ocr=False)
                selected = panel.get('index')
                if (not isinstance(selected,int) or not 1<=selected<=len(grid['panels'])
                        or any(panel.get(k)!=grid[k] for k in ('sourceSha256','rows','columns','series','selected','legend'))):
                    raise ValueError('分榜与原图不符，重新运行 evidence:panels。')
                row=grid['panels'][selected-1]
                if row['bounds']!=spec['contextPx'] or any(panel.get(k)!=row[k] for k in ('score','title')):
                    raise ValueError('保留完整标尺、柱组、得分和标题，勿手改已量分榜。')
            needle, number = normalized(view['anchorText']), view['sentenceNumber']
            matches = []
            for cue in sorted({s['cueIndex'] for s in group}):
                if number is not None and (type(number) is not int or number != cue+1):
                    continue
                if needle:
                    for hit in re.finditer('(?='+re.escape(needle)+')', script[cue]):
                        pos = offsets[cue] + hit.start()
                        start = to_frame(timings[pos]['startMs'])
                        finish = to_frame(timings[pos+len(needle)-1]['endMs'],True)
                        if begin <= start < finish <= end:
                            matches.append((start,finish,cue,hit.start()+len(needle)))
            if len(matches) != 1:
                raise ValueError(f'{ident}「{view["anchorText"]}」须在此镜内完整且唯一，必要时指定 sentenceNumber。')
            word, finish, cue, after = matches[0]
            score = None
            if 'throughText' in spec:
                tail = normalized(spec['throughText'])
                rest = script[cue][after:]
                if not tail or rest.count(tail)!=1:
                    raise ValueError(f'{ident} 在同句榜名之后找不到唯一的「{spec["throughText"]}」，用口播分数和单位。')
                pos = offsets[cue]+after+rest.index(tail)
                score = to_frame(timings[pos]['startMs'])
                finish = to_frame(timings[pos+len(tail)-1]['endMs'],True)
                if finish>end:
                    raise ValueError(f'{ident} 还没读完分数就已切走，请延长此镜。')
            via = bool(index and (panel or spec.get('pullBack',media.get('contentKind') in ('chart','table'))
                                  or moves[-1].get('panelLayout')))
            preset = 'same-source-focus-v1' if index else 'pointer-select-focus-v2'
            duration = move_frames(media) if not index else 19
            # Settle two frames ahead when possible. First-word hooks may finish
            # during the opening assertion. Never squeeze a move to a flicker.
            latest = word+6 if index or word-begin >= LEAD+duration else begin+LEAD+duration
            settled = max(earliest+duration, min(word-2, begin+LEAD+duration+10) if not index else word-2)
            if opening and not index:
                _,_,bw,bh=rect(spec['contextPx'],sw,sh)
                if bw<sw*.25 or bh<.28*bw:
                    raise ValueError('开场完整 X 需要账号和整列相关正文。请量正文段落，勿只框名字或发布短句。')
                duration=min(44,end-HOLD)
                if duration < 22:
                    raise ValueError('开场 X 推进和停读至少需要 52 帧。')
                preset='x-post-open-v1'
                settled=latest=duration
            elif via:
                preset='pullback-refocus-v1'
                latest = score if score is not None else word+6
                duration = min(36,max(24,word-2-earliest))
                settled=max(earliest+duration,word-2)
            if panel and score is not None:
                latest=score
                if not index:
                    settled=max(earliest+duration,word-2)
            if not index and begin > 0 and settled > finish+6:
                raise ValueError(f'{ident}「{view["anchorText"]}」说完 {settled-finish} 帧才放大。'
                                 f'至少提前 {settled-word+2} 帧出全图，或跨句接入，或换可直接读的完整材料。')
            if settled > latest or settled+HOLD > end:
                raise ValueError(f'{ident}「{view["anchorText"]}」动作或停读时间不足。'
                                 f'至少再留 {max(settled-latest,settled+HOLD-end)} 帧，提前出图、跨句沿用或减少停点。')
            move = dict(id=ident,previousId=ident,sourceAsset=resource,sourceSha256=digest,
                        sourceWidth=sw,sourceHeight=sh,fromBounds=origin,toBounds=view['bounds'],
                        preset=preset,
                        selectionEndProgress=.42 if preset=='pointer-select-focus-v2' else 0,startFrame=settled-duration,settledFrame=settled,
                        startMs=(settled-duration)*1000/FPS,durationMs=duration*1000/FPS,
                        anchorText=view['anchorText'],wordFrame=word,wordEndFrame=finish,glyphPx=view['glyphPx'])
            if timeline.get('presentationVersion',1) >= SAFE_READING_PRESENTATION and (not index or via):
                move['overviewInset'] = CENTERED_INSET
            if 'readingViewport' in view:
                move['readingViewport'] = view['readingViewport']
            blur=spec.get('contextBlur',False)
            if type(blur) is not bool and blur!='auto':
                raise ValueError('contextBlur 只填 True、False 或 auto。')
            if blur and not panel and timeline.get('presentationVersion',1)>=SAFE_READING_PRESENTATION:
                from chart_context import kind
                text=media.get('contentKind')=='text' or (media.get('contentKind')=='mixed' and
                      (media.get('xCaptureLayout') or (media.get('readability') or {}).get('mode')=='text' or blur is True))
                if text and not kind(media):
                    move['contextBlur']=True
            if via:
                move['viaBounds']=original
                if moves[-1].get('panelLayout'):
                    move['fromPanel']=moves[-1]['panelLayout']
            if 'panelLayout' in view:
                move.update(panelLayout=view['panelLayout'],panelIndex=panel['index'],scoreFrame=score,overviewInset=CENTERED_INSET)
            if panel and spec.get('scoreGlass', True):
                move['liftPx'] = list(panel['score'])
            if spec.get('liftPx') is not None:
                if panel or spec.get('highlightPx') is not None:
                    raise ValueError('同一停点用一次原位玻璃或鼠标拖选，分榜已按原始分数自动取框。')
                move['liftPx'] = list(rect(spec['liftPx'],sw,sh))
            if spec.get('highlightPx') is not None:
                x,y,w,h=rect(spec['highlightPx'],sw,sh)
                b=view['bounds']
                if preset!='x-post-open-v1' or not (x>=b['x'] and y>=b['y'] and x+w<=b['x']+b['width'] and y+h<=b['y']+b['height']):
                    raise ValueError('开场鼠标拖选应在推文正文停点内，框住完整原句。')
                move['highlightPx']=[x,y,w,h]
                move['dragFrame']=max(settled,min(word,end-21))
            if overlay := overlay_render_payload(media):
                move['translationOverlay'] = overlay
            moves.append(move)
            earliest = max(settled+HOLD, finish)
            origin = view['bounds']
        for i, move in enumerate(moves):
            move['holdFrames'] = (moves[i+1]['startFrame'] if i+1<len(moves) else end) - move['settledFrame']
            if 'dragFrame' in move:
                move['dragFrame']=min(move['dragFrame'],move['settledFrame']+move['holdFrames']-21)
        for shot in group:
            shot['readingMoves'] = moves


def image_runs(timeline):
    def key(shot):
        m = shot.get('media') or {}
        if m.get('kind') != 'image':
            return ('other',shot['id'])
        return tuple(m.get(k) for k in ('asset','readFocus','scroll','textSelection','callouts','viewerTextTreatment'))
    for _, items in itertools.groupby(timeline.get('visualShots', []), key=key):
        yield list(items)


def phase_frames(timeline):
    frames = set()
    for shot in timeline.get('visualShots', []):
        for move in shot.get('readingMoves', []):
            first, last = move['startFrame'], move['settledFrame']
            if move.get('viaBounds'):
                frames.update([first+round((last-first)*r) for r in (.2,.5,.8)])
            if 'dragFrame' in move:
                frames.update(move['dragFrame']+n for n in (-3,0,6,15))
            if 'scoreFrame' in move:
                frames.add(move['scoreFrame'])
            if move['preset']=='x-post-open-v1':
                frames.update([first+1,first+6])
            frames.update([max(0,first-1),first,first+round((last-first)*.38),first+round((last-first)*.72),
                           last,last+6,move['wordFrame'],move['wordEndFrame']-1])
    return frames


def chart_framing(media, public):
    """Measure a flat chart. Return a review proposal only, never alter source pixels."""
    from PIL import Image
    if not public or media.get('contentKind') != 'chart' or media.get('fit','contain') != 'contain':
        return None
    if any(media.get(k) for k in ('readFocus','scroll','textSelection','camera','focusPush')):
        return None
    sw, sh = media.get('imageWidth'), media.get('imageHeight')
    if not all(type(n) is int and n>0 for n in (sw,sh)):
        return None
    safe = W-2*CENTERED_INSET
    scale = min(safe/sw,H/sh)
    info = dict(widthPx=round(sw*scale),heightPx=round(sh*scale))
    if (media.get('evidenceView') or {}).get('mode') != 'detail':
        return info
    try:
        path = (public/media['asset']).resolve()
        path.relative_to(public.resolve())
        with Image.open(path) as im:
            if im.size != (sw,sh) or 'A' in im.getbands():
                return info
            # Pale dashed grid lines and white margins can waste most of a narrow crop.
            ink = im.convert('L').point(lambda p: 255 if p < 190 else 0).getbbox()
    except (OSError,KeyError,TypeError,ValueError):
        return info
    if not ink:
        return info
    pad = max(6,round(sh*.035))
    top, bottom = max(0,ink[1]-pad), min(sh,ink[3]+pad)
    gain = min(safe/sw,H/(bottom-top))/scale
    if gain >= 1.12:
        info.update(reviewRows=[top,bottom], potentialGain=round(gain,2))
    return info


def audit(timeline, public=None):
    """Audit the time the viewer can actually read. Count a carried view only once."""
    from probe_media_quality import reading_scale
    from text_selection import timing_factor
    from scroll_reading import column_bounds
    report = {'errors': [], 'warnings': [], 'views': [], 'effectReview': [], 'status': 'needs-inspection'}
    motion = timeline.get('accountMotionPolicy') or {}
    changes = [*motion.get('imageTransitions',[]), *motion.get('focusTransitions',[])]
    if motion.get('openingImage'):
        changes.append(motion['openingImage'])
    entries = {p['id']:frame(p['durationMs']+(p.get('restore') or {}).get('durationMs',0)) for p in changes}
    pairs = {p['previousId'] for p in motion.get('focusTransitions',[])}
    shots = timeline.get('visualShots') or []
    if not shots:
        return report
    beats = [b for b in timeline.get('storyBeats',[]) if b.get('kind') != 'accent']
    if len(shots)>=4 and not any(b.get('variant') in ('text','parameters') for b in beats):
        report['warnings'].append('全片未安排文字卡。检查是否有适合跟读的结论、反差或参数，避免遮挡正在读的原文。')
    still_start = None
    previous = None
    for group in image_runs(timeline):
        first, last = group[0], group[-1]
        m = first.get('media') or {}
        ident = first['id']
        start, end = frame(first['startMs']), frame(last['endMs'])
        span = end-start
        label = f'{ident} {start/FPS:.2f}–{end/FPS:.2f}s {m.get("asset")}'
        issues, tips = report['errors'], report['warnings']
        if m.get('kind') != 'image':
            still_start = None
            if (previous and m.get('kind') == 'video' and previous.get('asset') == m.get('asset')
                    and previous.get('trimStartMs',0) == m.get('trimStartMs',0) and not first.get('sourceInsertId')):
                issues.append(label+' 相邻视频从同一帧重播，换足够长的原片或连续原片区间。')
            previous = m
            continue
        previous = m
        if still_start is None:
            still_start = start
        if len(first.get('readingMoves') or [])>=2:
            still_start = first['readingMoves'][-1]['settledFrame']
        if start-still_start < 9*FPS <= end-still_start:
            tips.append(label+' 连续静图已达 9 秒。把解释段接到同题实测视频或动图，一次播完动作。')
        view = (m.get('evidenceView') or {}).get('mode')
        surface = ((timeline.get('studio') or {}).get('surfaces') or {}).get(m.get('asset'))
        if any(m.get(k) for k in ('readFocus','scroll','textSelection','camera','focusPush','stageFill')):
            surface = None
        if timeline.get('presentationVersion',0) >= SAFE_READING_PRESENTATION:
            framing = chart_framing(m,public)
            if framing:
                if surface:
                    framing.update(widthPx=surface['width'],heightPx=round(surface['height']))
                report.setdefault('chartFraming',[]).append(dict(shot=ident,**framing))
                if 'potentialGain' in framing:
                    tips.append(label+f" 局部上下有大片浅色区域。复核局部图纵向像素范围 {framing['reviewRows']}，"
                                f"可放大到当前的 {framing['potentialGain']} 倍。先核对浅色数据、图例、轴线和斜排名称，再从原图重选。")
                if view=='overview' and framing['heightPx'] < H*.55 and span>2*FPS:
                    tips.append(label+' 超宽图仅作全景。口播点名时在同图内放大完整比较组，不要整段停在小字全景。')
        marks = m.get('callouts') or []
        moves = first.get('readingMoves') or []
        selection = m.get('textSelection') or {}
        scroll = m.get('scroll') or {}
        active = [b for b in beats if b['startFrame'] < end and b['endFrame'] > start]
        if m.get('readFocus') and not moves:
            issues.append(label+' 缺少实际取景时钟，重建时间轴。')
        pos = shots.index(first)
        prev = (shots[pos-1].get('media') or {}) if pos else {}
        if moves and pos and prev.get('asset') == m.get('asset'):
            issues.append(label+' 同图会重新从全景开始。把所有停点放进同一个 readFocus，并跨句复用。')
        if moves:
            from reading_effects import overlap
            if any(b['kind'] not in ('labels','evidence-lift') or
                   overlap(moves,b['startFrame'],b['endFrame']) for b in active):
                issues.append(label+' 把文字卡或玻璃叠层放在停稳后，避开拖选和下一次移动。')
            if entries.get(ident,0) > moves[0]['startFrame']-start:
                issues.append(label+' 换图尚未完成就开始框选，前移入镜或缩短转场。')
        reading = m.get('readability') or {}
        needs_text = m.get('contentKind') in ('text','mixed','chart','table') or reading.get('mode')=='text'
        if (not (moves or marks or selection.get('selections') or scroll or active) and span >= 2*FPS
                and needs_text and ident not in pairs and m.get('purpose') != 'illustration'):
            target = str(reading.get('targetText') or '')[:90]
            if m.get('contentKind') in ('chart','table'):
                hint = '若点名分数，分榜用 read_panel，单个数字和单位用原位玻璃。核对题头、图例和比较对象。'
            else:
                hint = '若引述原话，拖选完整行或原位玻璃凸起。总结短语可用 text_card 跟读。'
            report['effectReview'].append(dict(shot=ident,asset=m.get('asset'),target=target,
                                               sentenceNumber=first.get('cueIndex',0)+1,suggestion=hint))
        if not (moves or marks or selection or scroll or active) and span > 5*FPS:
            tips.append(label+f' 单图静止 {span/FPS:.1f} 秒。按实际引文做停点，或缩到证据句，其余改连续实录。')
        if not needs_text or m.get('purpose') == 'illustration':
            continue
        if m.get('cropLineage') and view=='detail' and ident not in {p['id'] for p in motion.get('focusTransitions',[])}:
            if not scroll and prev.get('asset') != m.get('asset'):
                issues.append(label+' 局部缺少原图框选过程。去掉局部的 cut，用完整图 read_focus 或 prepare-focus。')
        if view == 'overview' or (ident in pairs and view != 'detail'):
            if span > 2*FPS and not active:
                tips.append(label+' 全景停得较久。只讲结构可保留，点名数字或原话要在同图内推近。')
            continue
        glyph = reading.get('sourceTextHeightPx')
        sw, sh = m.get('imageWidth'), m.get('imageHeight')
        if not all(type(v) in (float,int) and math.isfinite(v) and v>0 for v in (glyph,sw,sh)) or glyph>sh:
            issues.append(label+' 量最小关键字墨迹高度，填 readability.sourceTextHeightPx。')
            continue
        if moves:
            for i, move in enumerate(moves):
                until = moves[i+1]['startFrame'] if i+1<len(moves) else end
                hold = until-move['settledFrame']
                report['views'].append(dict(shot=ident,holdFrames=hold,**{k:move[k] for k in
                    ('anchorText','wordFrame','settledFrame','glyphPx','toBounds','readingViewport','contextBlur','preset','panelIndex','scoreFrame','wordEndFrame') if k in move}))
                if hold < HOLD or move['glyphPx'] < MIN_GLYPH or until < move['wordEndFrame']:
                    issues.append(label+' 停稳后字高或读完时间不足，保留完整原句并延长该视图。')
                if move['settledFrame'] < move['wordFrame']-2*FPS:
                    tips.append(label+f' 「{move["anchorText"]}」放大后超过 2 秒才读到。考虑用 visual 的 anchor_text 让前段原片多播一会。')
                if (move['preset']!='x-post-open-v1' and
                        move['settledFrame'] > move.get('scoreFrame',move['wordFrame']+6)):
                    tips.append(label+f' 「{move["anchorText"]}」读出后才落稳，优先前移出图或换更靠后的重点词。')
            continue
        try:
            scale = reading_scale(m,dict(width=sw,height=sh),timeline['presentationVersion'])
            if surface and m.get('fit','contain')=='contain':
                scale = surface['width']/sw
            entry = entries.get(ident,0)
            if selection:
                factor = timing_factor(selection,span*1000/FPS)
                entry = max(entry,frame((selection['cameraStartMs']+selection['cameraDurationMs'])*factor))
            if marks:
                entry = max(entry,max(frame(row.get('startMs',0)+row.get('drawMs',0)) for row in marks))
            if scroll:
                entry += frame(scroll.get('overviewMs',0))
                if scroll['from'] != scroll['to']:
                    hold = frame(scroll.get('holdEndMs',0))
                    travel = span-max(entry,frame(scroll.get('holdStartMs',0)))-hold
                    overflow = sh*dimensions(timeline['presentationVersion'],m)[0]/column_bounds(scroll,sw)[1]-H
                    if travel<=0 or abs(scroll['to']-scroll['from'])*overflow > travel*16:
                        issues.append(label+' 长图滚动过快。缩短两停点的距离或延长移动时间。')
                    entry = max(entry,span-hold)
        except (ValueError,KeyError,TypeError,ZeroDivisionError) as exc:
            issues.append(f'{label} 取景数据不完整 {exc}')
            continue
        size, hold = glyph*scale, span-entry
        report['views'].append(dict(shot=ident,glyphPx=round(size,1),holdFrames=hold,settledFrame=start+entry))
        lens = any(b.get('kind') in ('aa-score','evidence-lift') for b in active)
        if size < MIN_GLYPH and not lens:
            issues.append(label+f' 关键字仅 {size:.1f}px，需 ≥{MIN_GLYPH}px。用 read_focus 包住完整语义，'
                          f'保护范围建议 ≤{int((W-2*CENTERED_INSET)*glyph/MIN_GLYPH)}×{int((H-48)*glyph/MIN_GLYPH)} 原图像素。')
        elif size < 36:
            tips.append(label+f' 原位字高 {size:.1f}px。实看手机停稳帧，核对放大后的字、单位与比较对象。')
        if hold < 24:
            issues.append(label+f' 扣掉进场和动作后只剩 {hold} 帧，至少留 24 帧，跨句沿用同图或减少动作。')
    return report
