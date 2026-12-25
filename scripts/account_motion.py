"""One first text emphasis, one image entrance, and actual daily topic click cues.

Uses existing source targets and reviews; never measures/approves evidence for the AI.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import wave

from visual_direction_policy import EDITORIAL_VIEW_VERSION, editorial_views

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

def target_errors(cues, presentation=1):
    first = first_text(cues)
    if not first: return []
    key,media,marks,cue = first
    if media.get('textSelection'):
        from text_selection import metadata_errors
        return metadata_errors(media,key,presentation=presentation)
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

def editorial_motion(episode):
    marker = episode/'data/account_motion_policy.json'
    return marker.is_file() and json.loads(marker.read_text(encoding='utf-8-sig')).get('editorialMotionVersion') == 1


def provision_policy(episode, *, retained_x_layout=False, measure_text=False, safe_evidence=False, optional_effects=False):
    from topic_image_motion import CURRENT_VERSION
    from glyph_measurement import POLICY as GLYPH_POLICY
    target = episode/'data/account_motion_policy.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        emphasis = 'optional' if optional_effects else 'required'
        target.write_text(json.dumps({'version':POLICY,'firstTextEmphasis':emphasis,'topicFirstImageEntrance':emphasis,
            'dailyTopicClick':'required','followEnding':'after-narration-v2','topicImageSwitchVersion':CURRENT_VERSION if retained_x_layout else 1,
            'chartContextVersion':1,'editorialMotionVersion':1,
            **({'retainedXLayoutVersion':1} if retained_x_layout else {}),
            **({'safeEvidenceMotionVersion':2,'centeredFramingVersion':1} if safe_evidence else {}),
            **({'glyphMeasurementPolicy':GLYPH_POLICY} if measure_text else {})},indent=2),encoding='utf-8')

def early_errors(content, episode=None):
    if not enabled(content,episode):return []
    presentation = (content.get('TOPIC') or {}).get('visualPlan', {}).get('presentationVersion', 1)
    if editorial_views(content.get('TOPIC') or {}):
        return []
    errors=target_errors(content.get('CUE_DEFS') or [],presentation)
    from media_stage import EDITORIAL_PRESENTATION
    if presentation < EDITORIAL_PRESENTATION and content.get('TOPIC_EVIDENCE_MOTION_VERSION')==3:
        first=first_text(content.get('CUE_DEFS') or [])
        if first and not first[1].get('textSelection') and not any(m.get('type')=='highlight' and m.get('brushStyle') in {'marker-ink-v1','windows-selection-v1'} for m in first[2]):
            errors.append(f'{first[0]}: new hotspot text emphasis uses marker-focus on the measured text rows. '
                          'Replace the thin underline internally with apply_evidence_preset; keep source pixels and inspect the sweep/settled frames.')
    return errors

def mark_signature(media, marks, public):
    payload = {'asset':media.get('asset'),'assetSha256':sha(public/media['asset']),
        'sourceId':media.get('sourceId'),'imageWidth':media.get('imageWidth'),'imageHeight':media.get('imageHeight'),'marks':marks}
    if media.get('textSelection'):payload['textSelection']=media['textSelection']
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
    if timeline.get('imageSwitchPolicyVersion',0)>=1:
        from topic_image_motion import planned as image_plan
        result['imageTransitions']=image_plan(timeline,episode,result['focusTransitions'])
        from attachment_reveal import PRESET
        attachment_ids = {row['id'] for row in result['imageTransitions'] if row['preset'] == PRESET}
        result['focusTransitions'] = [row for row in result['focusTransitions'] if row['id'] not in attachment_ids]
    if timeline.get('visualShots'):
        images = [s for s in timeline['visualShots'] if (s.get('media') or {}).get('kind') in ({'image','video'} if timeline.get('imageSwitchPolicyVersion',0)>=1 else {'image'})]
        if images:
            first_image = min(images,key=lambda s:s['startMs'])
            media = first_image['media']
            result['openingImage'] = {'id':first_image['id'],'asset':media['asset'],'assetSha256':sha(public/media['asset']),
                'startMs':first_image['startMs'],'durationMs':min(460 if timeline.get('evidenceMotionVersion')==3 else 420,math.floor(first_image['durationMs']*.20)),
                'preset':'opacity-only' if media.get('contentKind') in {'chart','table'} else
                    'evidence-deck-v1' if timeline.get('evidenceMotionVersion')==3 else 'mask-reveal-v4'}
            if timeline.get('imageSwitchPolicyVersion',0)>=1:
                from topic_image_motion import duration
                result['openingImage'].update(durationMs=duration(first_image,True),preset='evidence-rise-v1')
    if timeline.get('presentationVersion',1)>=2 and result.get('openingImage'):
        result['openingImage'].update(preset='impact-reveal-v2',durationMs=min(680,round(images[0]['durationMs']*.5)))
    if timeline.get('chartContextVersion') and result.get('openingImage'):
        from chart_context import kind as chart_kind
        if chart_kind(first_image['media']):
            result['openingImage'].update(preset='opacity-only', durationMs=min(240,result['openingImage']['durationMs']))
    if (timeline.get('visualDirectionPolicyVersion') == EDITORIAL_VIEW_VERSION
            and result['openingImage'] and first_image['media'].get('imageSwitch') == 'cut'):
        result['openingImage'] = None
    if result.get('openingImage'):
        from text_selection import has_overview_push
        media = first_image['media']
        if (media.get('readFocus') or (timeline.get('readingDirectorVersion') == 1
                and not media.get('imageSwitch') and not has_overview_push(media)
                and not media.get('scroll') and (media.get('kind')=='video' or media.get('textSelection') or media.get('callouts')))):
            result['openingImage'] = None
        elif has_overview_push(media):
            camera = media['textSelection']
            result['openingImage'].update(preset=camera['preset'], durationMs=camera['cameraStartMs']+camera['cameraDurationMs'])
        elif timeline.get('presentationVersion',1) >= 5 and media.get('scroll'):
            result['openingImage'].update(preset='width-reading-v1', durationMs=media['scroll'].get('overviewMs',0))
    return result

def apply(timeline, content, episode):
    if not enabled(content,episode): return
    if editorial_views(content.get('TOPIC') or {}):
        timeline['visualDirectionPolicyVersion'] = EDITORIAL_VIEW_VERSION
    else:
        errors = target_errors(timeline['cues'],timeline.get('presentationVersion',1))
        if errors: raise ValueError('; '.join(errors))
    if timeline.get('layoutProfile')=='landscape-daily-v1' or not timeline.get('visualShots'):
        source = episode.parent/CLICK_SOURCE
        target = episode/'public'/CLICK
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.is_file() or sha(target)!=sha(source): shutil.copy2(source,target)
        timeline['uiSounds'] = sound_events(timeline,episode/'public')
    if content.get('TOPIC_EVIDENCE_MOTION_VERSION')==3:
        timeline['evidenceMotionVersion']=3
    from chart_context import enabled as chart_context_enabled
    if chart_context_enabled(episode):
        timeline['chartContextVersion'] = 1
    if editorial_motion(episode):
        timeline['editorialMotionVersion'] = 1
        from topic_soundtrack import enabled as soundtrack_enabled
        if soundtrack_enabled(content):
            timeline['editorialSoundPolicyVersion'] = 1
    from topic_image_motion import version as image_motion_version
    if version := image_motion_version(content,episode):
        timeline['imageSwitchPolicyVersion']=version
    timeline['accountMotionPolicy'] = planned(timeline,episode)

def validate(timeline, content, episode):
    if not enabled(content,episode): return []
    flexible = editorial_views(content.get('TOPIC') or {})
    errors = early_errors(content,episode)
    if not flexible:
        errors.extend(target_errors(timeline.get('cues') or [],timeline.get('presentationVersion',1)))
    if (timeline.get('visualDirectionPolicyVersion') == EDITORIAL_VIEW_VERSION) != flexible:
        errors.append('Rebuild with the episode’s declared visual direction policy.')
    if editorial_motion(episode):
        from topic_soundtrack import enabled as soundtrack_enabled
        if timeline.get('editorialMotionVersion') != 1 or (timeline.get('editorialSoundPolicyVersion') == 1) != soundtrack_enabled(content):
            errors.append('Rebuild the timeline with continuous evidence reading and the current soundtrack choices.')
    from chart_context import enabled as chart_context_enabled, errors as chart_context_errors
    if chart_context_enabled(episode):
        if timeline.get('chartContextVersion') != 1:
            errors.append('Rebuild the timeline with full-frame quantitative evidence.')
        for shot in timeline.get('visualShots') or []:
            errors.extend(chart_context_errors(shot.get('media') or {}, episode/'public', shot['id']))
    from topic_image_motion import version as image_motion_version
    if timeline.get('imageSwitchPolicyVersion',0)<image_motion_version(content,episode):
        errors.append('Current image switch policy is missing; rebuild the timeline internally, preserving voice/alignment.')
    if (timeline.get('followEnding') or {}).get('version',0) != 2:
        errors.append('New account-motion episodes require the post-narration follow tail; rebuild with the current template.')
    try:
        from topic_image_motion import reentry_errors
        errors.extend(reentry_errors(timeline,episode/'public',content.get('NARRATION_SENTENCES') or []))
        if timeline.get('accountMotionPolicy') != planned(timeline,episode):
            errors.append('First-text/entrance binding is missing or changed; rebuild, then inspect the actual phases.')
        if timeline.get('layoutProfile')=='landscape-daily-v1' or not timeline.get('visualShots'):
            if timeline.get('uiSounds') != sound_events(timeline,episode/'public'):
                errors.append('Daily topic-click events must match each actual new chapter once; rebuild the timeline.')
        first = first_text(timeline.get('cues') or [])
        if first and (not flexible or first[1].get('textSelection') or any(
                mark.get('animation') in {'sweep', 'fade'} for mark in first[2])):
            key,_,marks,cue = first
            shot = next((s for s in timeline.get('visualShots',[]) if s['id']==key),cue)
            length = shot['endMs']-shot['startMs']
            plan = first[1].get('textSelection') or {}
            selection = plan.get('selections', [])
            if plan and timeline.get('editorialMotionVersion') == 1:
                from text_selection import spans
                fps = timeline.get('fps',30)
                run = next((r for r in spans(timeline.get('visualShots') or [],fps,True) if key in r['shotIds']),None)
                if run:
                    length = (run['endFrame']-run['startFrame'])*1000/fps
            camera_end=plan.get('cameraStartMs',0)+plan.get('cameraDurationMs',0)
            if first[1].get('scroll'):
                from scroll_reading import reading_runs
                run = next((r for r in reading_runs(timeline.get('visualShots') or [],timeline.get('fps',30))
                            if r['id'] == key),None)
                if run:
                    length = run['endMs']-run['startMs']
                    camera_end = run['scroll'].get('overviewMs',0)
            completed = max([camera_end]+[m.get('startMs',0)+m.get('drawMs',0) for m in marks]+[m['startMs']+m['durationMs'] for m in selection])
            if length < completed+700:
                errors.append(f'{key}: keep the first text image across the real passage so its annotation finishes and holds for reading; do not change speech timing.')
    except (OSError,ValueError,KeyError,TypeError,wave.Error) as exc:
        errors.append('Account motion binding failed: '+str(exc))
    return list(dict.fromkeys(errors))

def phase_frames(timeline):
    from source_focus import phase_frames as focus_frames
    frames = focus_frames(timeline)
    from topic_image_motion import phase_frames as image_motion_frames
    frames.update(image_motion_frames(timeline))
    from text_selection import phase_frames as selection_frames
    frames.update(selection_frames(timeline))
    fps = timeline.get('fps',30)
    entry = (timeline.get('accountMotionPolicy') or {}).get('openingImage')
    if entry:
        frames.update(round((entry['startMs']+entry['durationMs']*t)*fps/1000) for t in (0,.35,.65,1))
    for key,media,marks,cue in entries(timeline.get('cues', [])):
        start = next((s['startMs'] for s in timeline.get('visualShots',[]) if s.get('id')==key),cue['startMs'])
        push=media.get('focusPush') or {}
        if push:
            delay,duration=push.get('startMs',0),push.get('durationMs',700)
            frames.update(round((start+delay+duration*t)*fps/1000) for t in (0,.5,1))
        for m in marks:
            delay,draw = m.get('startMs',240),m.get('drawMs',620)
            frames.update(round((start+delay+draw*t)*fps/1000) for t in (0,.5,1))
    return frames
