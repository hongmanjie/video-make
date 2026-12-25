"""Reusable source-bound emphasis; no source pixel edits or automatic QA approval."""
from copy import deepcopy
import math
from emphasis_targets import POLICY, STYLE, expand_targets, rect

PRESETS = ('marker-focus', 'push-highlight', 'underline', 'focus-box')

def apply_evidence_preset(media, name, targets, reason, *, start_ms=None, presentation=1):
    """targets: complete targetText/factId, with measured lines[] when it wraps.

    start_ms is a local visual delay, not a guessed speech timestamp. For emphasis
    at a spoken phrase, split the visual with the existing aligned anchorText.
    """
    if name not in PRESETS:
        raise ValueError(f'Unknown evidence preset: {name}')
    if media.get('kind') != 'image' or media.get('fit', 'contain') != 'contain':
        raise ValueError('Evidence presets require a contain image.')
    if not media.get('sourceId') or not str(reason).strip() or not targets:
        raise ValueError('Provide sourceId, actual targets and an editorial reason.')
    if media.get('camera') or media.get('callouts') or media.get('focusPush') or media.get('imageEffect', 'none') != 'none':
        raise ValueError('Choose one emphasis treatment instead of stacking effects.')
    delay = (520 if name == 'marker-focus' else 800 if name == 'push-highlight' else 180) if start_ms is None else start_ms
    if isinstance(delay, bool) or not isinstance(delay, (int,float)) or not math.isfinite(delay) or delay < 0:
        raise ValueError('start_ms must be finite and nonnegative.')
    result = deepcopy(media)
    result.update(effectPreset=name, imageEffect='none', transition='cut', focus='50% 50%')
    result['annotationTargetPolicy'] = POLICY
    # Legacy preset names remain readable, but marking never zooms the page.
    # Use a real source-bound detail transition for an actual semantic close-up.
    marks = []
    expanded = expand_targets(targets, name, media.get('contentKind'))
    draw_ms = 440 if name == 'marker-focus' else 420 if name != 'focus-box' else 180
    for index, target in enumerate(expanded):
        vals = [target.get(k) for k in ('x','y','width','height')]
        if not all(not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v) for v in vals):
            raise ValueError('Measure target rectangles on the real source image.')
        x,y,w,h = vals
        if min(x,y) < 0 or min(w,h) <= 0 or x+w > 1 or y+h > 1:
            raise ValueError('Target must fit entirely inside the source image.')
        if not target.get('targetText') or not target.get('factId'):
            raise ValueError('Every target needs its actual text and factId.')
        if name == 'focus-box' and target.get('targetKind') == 'text-line':
            from media_stage import dimensions
            width, height = dimensions(presentation)
            iw, ih = media.get('imageWidth') or width, media.get('imageHeight') or height
            scale = min(width/iw,height/ih)
            dx, dy = 6/(iw*scale), 6/(ih*scale)
            target.update(rect({'x':x-dx,'y':y-dy,'width':w+2*dx,'height':h+2*dy}))
        marks.append({**target, 'id':f'{name}-{index+1}', 'sourceId':media['sourceId'],
            'reason':reason, 'type':{'marker-focus':'highlight','push-highlight':'highlight','underline':'underline','focus-box':'box'}[name],
            'color':STYLE['highlightColor'] if name in {'marker-focus','push-highlight'} else '#EC7E88' if name != 'focus-box' else '#C6A5EE',
            'animation':'sweep' if name != 'focus-box' else 'fade',
            'startMs':delay+index*(draw_ms if name != 'focus-box' else 220),
            'drawMs':draw_ms,
            **({'brushStyle':'windows-selection-v1'} if name in {'marker-focus','push-highlight'} else {})})
    result['callouts'] = marks
    if result.get('scroll'):
        from scroll_reading import annotation_errors
        errors=annotation_errors(result)
        if errors:raise ValueError('; '.join(errors))
    # Any new treatment requires actual inspection; never inherit approval.
    result.pop('annotationReview', None)
    result.pop('qualityReview', None)
    return result
