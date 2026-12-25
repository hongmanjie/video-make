"""Story actions on the same shot and frame clock as the reading camera."""
from media_stage import FIXED
from reading_director import frame


def card_plan(shots):
    """Expand card shorthand once, even if the same media spans several sentences."""
    seen = set()
    for shot in shots:
        media = shot.get('media') or {}
        for spec in media.get('textCards', []):
            number = spec['sentenceNumber']
            phrases = spec['phrases']
            if (type(number) is not int or number < 1 or not isinstance(phrases,list) or
                    not 1<=len(phrases)<=3 or not all(isinstance(p,str) and p.strip() for p in phrases)):
                raise ValueError('用 text_card 指定实际句序和 1–3 个口播短语。')
            key = (media['asset'], number, tuple(phrases))
            if key in seen:
                continue
            seen.add(key)
            extra = {}
            if 'motionStyle' in spec:
                from studio_design import diagram
                extra['diagram'] = diagram(spec['motionStyle'],phrases)
            yield dict(id=f'reading-card-{len(seen)}', kind='labels', variant='text', **extra,
                       reason='跟随实际口播强调短语', holdMs=spec['holdMs'],
                       items=[dict(text=p, at=dict(sentenceNumber=number,text=p)) for p in phrases],
                       sourceAsset=media['asset'])


def overlap(moves, start, end):
    """Cards and glass may only occupy the settled part of a view."""
    for move in moves:
        if start < move['settledFrame'] and move['startFrame'] < end:
            return True
        drag = move.get('dragFrame')
        if drag is not None and start < drag + 20 and drag - 4 < end:
            return True
    return False


def held_pose(move, bounds):
    """Same settled mask as framed() in src/source-focus-geometry.cjs."""
    view = move['toBounds']
    panel = move.get('panelLayout') or {}
    w, h = FIXED['width'], panel.get('plotHeight', FIXED['height'])
    scale = panel.get('scale', min(w/view['width'],h/view['height']))
    for axis, size in [('x','width'),('y','height')]:
        if (bounds[axis] < view[axis] or
                bounds[axis]+bounds[size] > view[axis]+view[size]):
            raise ValueError('玻璃选区超出当前停稳取景，请量原图中的完整短语或数字。')
    return ((w-view['width']*scale)/2-view['x']*scale,
            (h-view['height']*scale)/2-view['y']*scale, scale)


def focus_lifts(shots):
    """Use the original pixels and measured speech span. Never cover the next move."""
    for index, shot in enumerate(shots):
        for n, move in enumerate(shot.get('readingMoves') or []):
            if move['id'] != shot['id'] or 'liftPx' not in move:
                continue
            start = move.get('scoreFrame',move['wordFrame'])
            end = min(move['settledFrame']+move['holdFrames'], max(start+18,move['wordEndFrame']+6))
            if start < move['settledFrame'] or end-start < 9:
                raise ValueError(f'{shot["id"]} 玻璃需要在停稳后随词抬起，提前出图或延长当前停点。')
            bounds = dict(zip(('x','y','width','height'),move['liftPx']))
            x,y,scale = held_pose(move,bounds)
            left,top = x+scale*bounds['x'], y+scale*bounds['y']
            if min(left,top,FIXED['width']-left-scale*bounds['width'],
                   FIXED['height']-top-scale*bounds['height']) < 7:
                raise ValueError(f'{shot["id"]} 原位玻璃超出画面，请给原文四周留边。')
            current = next((s for s in shots[index:] if frame(s['startMs']) <= start < frame(s['endMs'])),None)
            if not current or (current.get('media') or {}).get('asset') != move['sourceAsset']:
                raise ValueError('玻璃动作未落在对应的原图时段。')
            yield dict(id=f'reading-glass-{index+1}-{n+1}',kind='evidence-lift',shotId=current['id'],
                       **({'attention':'blur-context'} if move.get('contextBlur') else {}),
                       startFrame=start,endFrame=end,reason='按原图位置凸起当前读数或原句',
                       target=dict(asset=move['sourceAsset'],sourceWidth=move['sourceWidth'],
                                   sourceHeight=move['sourceHeight'],sourceSha256=move['sourceSha256'],
                                   x=x,y=y,scale=scale,bounds=bounds,region=True,
                                   viewerTextTreatment=shot['media'].get('viewerTextTreatment')))
