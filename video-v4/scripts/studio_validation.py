"""Fail before synthesis if a desktop scene is missing a cue or will clip."""
import math

def validate_chat(scene, beats, aligned):
    config = scene.get('chat')
    if not isinstance(config, dict):
        raise ValueError('mac-chat needs a chat object')
    def check(value, limit, key):
        if (not isinstance(value,str) or not value.strip() or not value.isprintable()
                or sum(1 if ord(c)>127 else .63 for c in value)>limit):
            raise ValueError(f'{scene["id"]}: shorten or supply {key} (max {limit} units)')
    panel=config.get('panel')
    if panel is not None and not isinstance(panel,dict):
        raise ValueError('Expected a panel object')
    kind=panel.get('kind') if panel is not None else None
    if panel is not None and kind not in ('mail','rose','inspect'):
        raise ValueError('Unknown studio panel')
    for field,width in [('model',18),('prompt',20 if panel else 29),('reply',20 if panel else 30)]:
        check(config.get(field),width,field)
    if 'highlight' in config and (not config['highlight'] or config['highlight'] not in config['reply']):
        raise ValueError('Highlight must be an exact reply substring')
    if panel:
        for key,width in [('action',7),('changeLabel',10),('followup',10)]:
            check(config.get(key),width,key)
    elif any(k in config for k in ('action','changeLabel','followup')):
        raise ValueError('Buttons require a panel')
    if kind=='rose':
        if any(type(panel.get(k)) is not int or panel[k] not in (3,5,7,9) for k in ('before','after')) or panel['before']==panel['after']:
            raise ValueError('Use two distinct odd rose parameters 3, 5, 7 or 9')
    elif kind=='mail':
        for key,width in [('recipient',13),('subject',16),('body',20)]:
            check(panel.get(key),width,key)
    elif kind=='inspect':
        for key,width in [('title',15),('before',19),('after',19)]:
            check(panel.get(key),width,key)
        rows=panel.get('rows')
        if not isinstance(rows,list) or not 1<=len(rows)<=4:
            raise ValueError('Use 1–4 comparison rows')
        for row in rows:
            if not isinstance(row,list) or len(row)!=3:
                raise ValueError('Each row needs label, before, after')
            for value,width in zip(row,(8,13,13)):
                check(value,width,'comparison cell')
    cues=scene['motionCues']
    times=[beats[c['beatId']]-scene['start'] if aligned else c['at'] for c in cues]
    minima=[.65,.4,1.65 if kind=='rose' else 1.1,2.2 if kind=='rose' else 1.5,1.95 if kind=='rose' else 1.3] if panel else [.65,.4,1.65]
    if len(times)!=len(minima):
        raise ValueError(f'{scene["id"]} needs {len(minima)} mac-chat cues')
    for cue,minimum,a,b in zip(cues,minima,times,times[1:]+[scene['end']-scene['start']]):
        if not math.isfinite(a) or a<-.025 or b-a<minimum-.001:
            raise ValueError(f'{scene["id"]} cue {cue["beatId"]} needs {minimum}s before the next action. Rebind it to a suitable beat.')

def validate_exchange(scene,beats,aligned):
    spec=scene.get('exchange',{})
    events=spec.get('events',[])
    cues=scene['motionCues']
    if spec.get('item') not in ('coffee','receipt') or not 1<=len(events)<=3 or len(events)!=len(cues):
        raise ValueError('mac-exchange needs coffee/receipt and 1–3 events with one cue each')
    def label(value,max_len):
        return isinstance(value,str) and value.isprintable() and value.strip() and len(value)<=max_len
    if not all(label(spec.get(k),9) for k in ('client','service')):
        raise ValueError('Use short window titles')
    times=[beats[c['beatId']]-scene['start'] if aligned else c['at'] for c in cues]
    for a,b in zip(times,times[1:]+[scene['end']-scene['start']]):
        if not math.isfinite(a) or a<-.025 or b-a<2.55:
            raise ValueError('Leave at least 2.55s per exchange')
    for e in events:
        if not label(e.get('label'),10) or type(e.get('lost')) is not bool:
            raise ValueError('Provide a short label and lost flag per request')
        for k in ('key','receipt'):
            if not label(e.get(k),5) or not e[k].isascii():
                raise ValueError('Use a short ASCII key and receipt')
    if len({e['receipt'] for e in events})>2:
        raise ValueError('At most two records fit in the result window')
