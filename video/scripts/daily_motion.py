"""Bake the default motion plan into the real aligned timeline, without choices."""
import hashlib, json
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1]/'src/daily-motion.json'
PRESETS = ['chapter-sweep', 'source-frame', 'source-slide', 'focus-trace', 'ambient-grid']


def source_id(cue):
    ev = cue.get('evidence') or {}
    return ev.get('sourceId') or next(iter(cue.get('sourceIds', [])), '')


def source_transition(cues, start, config):
    """Bind image changes only; never freeze/decode a video for a transition."""
    if start == 0:
        return None
    current, previous = cues[start], cues[start-1]
    ev, previous_ev = current.get('evidence'), previous.get('evidence')
    if any(isinstance(e, dict) and e.get('contentKind') in {'chart', 'table'} for e in (ev, previous_ev)):
        return None
    if previous.get('videoMedia') or not isinstance(previous_ev, dict):
        return None
    if (not previous_ev.get('asset') or not source_id(previous) or
            previous_ev['asset'] == ev['asset'] or
            previous.get('visualLayout', 'split') != current.get('visualLayout', 'split') or
            previous.get('endMs') != current.get('startMs')):
        return None
    end = start
    while end + 1 < len(cues):
        after = cues[end+1]
        if (after.get('videoMedia') or not isinstance(after.get('evidence'), dict) or
                after['evidence'].get('asset') != ev['asset'] or
                after.get('visualLayout', 'split') != current.get('visualLayout', 'split') or
                cues[end].get('endMs') != after.get('startMs')):
            break
        end += 1
    duration = max(0, cues[end].get('endMs', current['startMs']) - current['startMs'])
    # Even an unusually brief source keeps most of its time fully settled.
    transition_ms = min(config['sourceTransitionMs'], int(duration * 0.18))
    if transition_ms <= 0:
        return None
    return {'preset': 'source-slide', 'fromCueId': previous['id'],
            'fromSourceId': source_id(previous), 'fromAsset': previous_ev['asset'],
            'durationMs': transition_ms, 'distancePx': config['sourceSlidePixels'],
            'exitFraction': config['sourceExitFraction']}


def plan_motion(cues):
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    plan = {}
    for index, cue in enumerate(cues):
        ev = cue.get('evidence')
        if not isinstance(ev, dict) or cue.get('videoMedia'): continue
        current_source_id = source_id(cue)
        asset = ev.get('asset')
        if not asset or not current_source_id: continue
        start = index
        while start > 0:
            prev = cues[start-1]
            previous_ev = prev.get('evidence')
            if (prev.get('videoMedia') or not isinstance(previous_ev, dict) or
                    previous_ev.get('asset') != asset or
                    prev.get('visualLayout', 'split') != cue.get('visualLayout', 'split') or
                    (prev.get('endMs') is not None and prev['endMs'] != cues[start]['startMs'])):
                break
            start -= 1
        shot_id = 'source-'+str(cues[start].get('id', start))
        plan[cue.get('id')] = {'preset':'source-frame', 'shotId':shot_id, 'sourceId':current_source_id,
                            'asset':asset, 'startMs':cues[start]['startMs']}
        transition = source_transition(cues, start, config)
        if transition:
            plan[cue.get('id')]['transition'] = transition
    return plan


def apply_motion(timeline):
    plan = plan_motion(timeline['cues'])
    timeline['motionPolicy'] = {'version':1, 'configSha256':hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
                                'presets':PRESETS.copy()}
    for cue in timeline['cues']:
        cue.pop('motion', None)
        if cue.get('id') in plan: cue['motion'] = plan[cue['id']]
    return timeline


def validate_motion(timeline):
    if not isinstance(timeline, dict): return ['Missing motion timeline.']
    errors=[]
    header=timeline.get('motionPolicy',{})
    digest=hashlib.sha256(CONFIG.read_bytes()).hexdigest()
    if not isinstance(header,dict) or header.get('version')!=1 or header.get('configSha256')!=digest:
        errors.append('Motion plan is missing or stale; rebuild the timeline with current presets.')
    if not isinstance(header, dict) or header.get('presets') != PRESETS:
        errors.append('Motion preset list is missing or altered; rebuild the timeline.')
    cues=timeline.get('cues',[])
    if not isinstance(cues,list) or any(not isinstance(c,dict) for c in cues): return errors+['Invalid motion cues.']
    expected=plan_motion(cues)
    for cue in cues:
        if cue.get('motion') != expected.get(cue.get('id')):
            errors.append(f"{cue.get('id')}: source motion binding is missing or altered; rebuild, do not hand-fix hashes.")
    return errors
