"""One first text emphasis, one image entrance, and actual daily topic click cues.

Uses existing source targets and reviews; never measures/approves evidence for the AI.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import wave

POLICY = 2
CLICK = 'sounds/click.wav'
CLICK_SOURCE = 'references/sounds/follow-click-first.wav'
CLICK_VOLUME = .6

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def entries(cues):
    """Inspect the media the renderer actually shows, including daily subshots."""
    from source_focus import visual_key
    result = []
    for cue in cues:
        if cue.get('visuals'):
            for index, visual in enumerate(cue['visuals']):
                media = visual.get('media') or {}
                key = visual_key(cue, visual, index)
                owner = {**cue, 'startMs': visual.get('startMs', cue.get('startMs', 0)),
                         'endMs': visual.get('endMs', cue.get('endMs', 0))}
                marks = visual.get('focusMarks') if isinstance(visual.get('focusMarks'), list) else media.get('callouts')
                if not isinstance(marks, list):
                    same_asset = 'trimStartMs' not in media and (cue.get('evidence') or {}).get('asset') == media.get('asset')
                    marks = cue.get('focusMarks') if same_asset else []
                result.append((key, media, marks or [], owner))
        elif cue.get('evidence') and not cue.get('videoMedia'):
            result.append((cue['id'], cue['evidence'], cue.get('focusMarks') or [], cue))
        elif cue.get('media'):
            result.append((cue['id'], cue['media'], cue['media'].get('callouts') or [], cue))
    return result

def is_text(media):
    kind = media.get('contentKind')
    return (media.get('kind','image') == 'image' and (kind in {'text','mixed'} or
        (not kind and (media.get('readability') or {}).get('mode') in {'text','mixed'})))

def first_text(cues):
    return next((s for s in entries(cues) if is_text(s[1])),None)

def target_errors(cues):
    first = first_text(cues)
    if not first: return []
    key,media,marks,cue = first
    valid = [m for m in marks if isinstance(m,dict) and m.get('type') in {'underline','highlight','box','rect','circle'} and
        m.get('animation') in {'sweep','fade'} and isinstance(m.get('drawMs'),(int,float)) and
        not isinstance(m.get('drawMs'),bool) and math.isfinite(m['drawMs']) and m['drawMs']>0 and
        m.get('sourceId') == media.get('sourceId') and m.get('targetText') and m.get('reason')]
    if valid: return []
    helper = 'apply_daily_text_preset' if cue.get('evidence') else 'apply_evidence_preset'
    return [f'{key}: FIRST text image ({media.get("asset")}) must have a real animated source-bound target. '
        f'Measure the target on this original and use {helper}; inspect moving/settled frames with the existing review. '
        'emphasisShotId on a later picture does not replace the first. Do this internally before TTS; no extra approval.']

def enabled(content, episode=None):
    return content.get('ACCOUNT_MOTION_POLICY_VERSION',0)>=POLICY or (episode is not None and (episode/'data/account_motion_policy.json').is_file())

def provision_policy(episode):
    target = episode/'data/account_motion_policy.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        target.write_text(json.dumps({'version':POLICY,'firstTextEmphasis':'required','topicFirstImageEntrance':'required',
            'dailyTopicClick':'required','followEnding':'after-narration-v2'},indent=2),encoding='utf-8')

def early_errors(content, episode=None):
    return target_errors(content.get('CUE_DEFS') or []) if enabled(content,episode) else []

def mark_signature(media, marks, public):
    payload = {'asset':media.get('asset'),'assetSha256':sha(public/media['asset']),
        'sourceId':media.get('sourceId'),'imageWidth':media.get('imageWidth'),'imageHeight':media.get('imageHeight'),'marks':marks}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def story_cues(timeline):
    seen = set()
    for c in timeline['cues']:
        kind = str(c.get('kind','')).lower()
        if kind.startswith('outro') or kind in {'fixedintro','intro'} or c.get('visualType') in {'intro','outro'}:
            continue
        chapter = c.get('chapter')
        if chapter and chapter not in seen:
            seen.add(chapter);yield c

def sound_events(timeline, public):
    sound = public/CLICK
    with wave.open(str(sound),'rb') as w:
        duration = w.getnframes()/w.getframerate()*1000
    fps = timeline.get('fps',30)
    return [{'id':'select-'+str(c['chapter']),'role':'daily-topic-select','cueId':c['id'],'chapter':c['chapter'],
        'startMs':round(c['startMs']*fps/1000)*1000/fps,'asset':CLICK,'assetSha256':sha(sound),
        'durationMs':duration,'volume':CLICK_VOLUME} for c in story_cues(timeline)]

def planned(timeline, episode):
    from source_focus import planned as focus_plan
    public = episode/'public'
    first = first_text(timeline['cues'])
    result = {'version':POLICY,'firstTextEvidence':None,'openingImage':None,
              'focusTransitions':focus_plan(timeline,episode)}
    if first:
        key,media,marks,_ = first
        result['firstTextEvidence'] = {'id':key,'asset':media['asset'],'sourceId':media.get('sourceId'),
            'annotationSignature':mark_signature(media,marks,public)}
    if timeline.get('visualShots'):
        images = [s for s in timeline['visualShots'] if (s.get('media') or {}).get('kind')=='image']
        if images:
            first_image = min(images,key=lambda s:s['startMs'])
            media = first_image['media']
            result['openingImage'] = {'id':first_image['id'],'asset':media['asset'],'assetSha256':sha(public/media['asset']),
                'startMs':first_image['startMs'],'durationMs':min(420,math.floor(first_image['durationMs']*.20)),
                'preset':'opacity-only' if media.get('contentKind') in {'chart','table'} else 'mask-reveal-v4'}
    return result

def apply(timeline, content, episode):
    if not enabled(content,episode): return
    errors = target_errors(timeline['cues'])
    if errors: raise ValueError('; '.join(errors))
    if timeline.get('layoutProfile')=='landscape-daily-v1' or not timeline.get('visualShots'):
        source = episode.parent/CLICK_SOURCE
        target = episode/'public'/CLICK
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.is_file() or sha(target)!=sha(source): shutil.copy2(source,target)
        timeline['uiSounds'] = sound_events(timeline,episode/'public')
    timeline['accountMotionPolicy'] = planned(timeline,episode)

def validate(timeline, content, episode):
    if not enabled(content,episode): return []
    errors = early_errors(content,episode)+target_errors(timeline.get('cues') or [])
    if (timeline.get('followEnding') or {}).get('version',0) != 2:
        errors.append('New account-motion episodes require the post-narration follow tail; rebuild with the current template.')
    try:
        if timeline.get('accountMotionPolicy') != planned(timeline,episode):
            errors.append('First-text/entrance binding is missing or changed; rebuild, then inspect the actual phases.')
        if timeline.get('layoutProfile')=='landscape-daily-v1' or not timeline.get('visualShots'):
            if timeline.get('uiSounds') != sound_events(timeline,episode/'public'):
                errors.append('Daily topic-click events must match each actual new chapter once; rebuild the timeline.')
        first = first_text(timeline.get('cues') or [])
        if first:
            key,_,marks,cue = first
            shot = next((s for s in timeline.get('visualShots',[]) if s['id']==key),cue)
            length = shot['endMs']-shot['startMs']
            completed = max(m.get('startMs',0)+m.get('drawMs',0) for m in marks)
            if length < completed+700:
                errors.append(f'{key}: keep the first text image across the real passage so its annotation finishes and holds for reading; do not change speech timing.')
    except (OSError,ValueError,KeyError,TypeError,wave.Error) as exc:
        errors.append('Account motion binding failed: '+str(exc))
    return list(dict.fromkeys(errors))

def phase_frames(timeline):
    from source_focus import phase_frames as focus_frames
    frames = focus_frames(timeline)
    fps = timeline.get('fps',30)
    entry = (timeline.get('accountMotionPolicy') or {}).get('openingImage')
    if entry:
        frames.update(round((entry['startMs']+entry['durationMs']*t)*fps/1000) for t in (0,.35,.65,1))
    for key,_,marks,cue in entries(timeline.get('cues', [])):
        start = next((s['startMs'] for s in timeline.get('visualShots',[]) if s.get('id')==key),cue['startMs'])
        for m in marks:
            delay,draw = m.get('startMs',240),m.get('drawMs',620)
            frames.update(round((start+delay+draw*t)*fps/1000) for t in (0,.5,1))
    return frames
