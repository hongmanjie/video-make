"""Measured source rectangles -> existing daily focusMarks; no inferred coordinates or QA."""
from copy import deepcopy
import math

def apply_daily_text_preset(cue, targets, reason, *, start_ms=240, draw_ms=620):
    media = cue.get('evidence') or {}
    if not media.get('sourceId') or not targets or not reason or cue.get('videoMedia') or media.get('scroll'):
        raise ValueError('Use a stable real text image, sourceId, measured targets and a concrete reason.')
    if cue.get('focusMarks'):
        raise ValueError('Use one measured emphasis treatment, not stacked annotations.')
    result = deepcopy(cue)
    marks = []
    for index,t in enumerate(targets):
        values = [t.get(k) for k in ('x','y','width','height')]
        if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in values):
            raise ValueError('Measure the actual source rectangles.')
        x,y,w,h = values
        if min(x,y)<0 or min(w,h)<=0 or x+w>1 or y+h>1 or not t.get('targetText'):
            raise ValueError('Targets must fit fully inside the original and name the real text.')
        marks.append({'id':f'first-text-underline-{index+1}','type':'underline','x':x,'y':y+h,
            'x2':x+w,'y2':y+h,'sourceId':media['sourceId'],'targetText':t['targetText'],
            'factId':t.get('factId',cue['id']),'reason':reason,'animation':'sweep',
            'startMs':start_ms+index*180,'drawMs':draw_ms,'color':'#e17670','strokeWidth':4})
    result.update(focusMarks=marks,focusMarkRequired=True,effectPreset='underline')
    result.pop('focusMarkReview',None)
    return result
