"""A frame-aligned follow tail after actual programme audio (user 2026-10-11)."""
import hashlib
import math
from pathlib import Path
import shutil
import wave

ASSET = "branding/account-avatar.png"
SOUND = "sounds/follow-dingdong.wav"
TAIL_FRAMES = 108

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def phase_frames(timeline):
    data = timeline.get("followEnding")
    if not data:
        return []
    fps = timeline.get("fps", 30)
    frames = [round((data["startMs"] + (data["endMs"]-data["startMs"])*t)*fps/1000)
              for t in (.08,.32,.405,.50,.70,.80,.96)]
    if data.get('version',1) >= 2:
        frames += [math.ceil(data['startMs']*fps/1000)-1,round(data['tapMs']*fps/1000),round(data['endMs']*fps/1000)-1]
    card = timeline.get('closingCard') or {}
    if card:
        frames += [math.ceil(card['startMs']*fps/1000), round(card['endMs']*fps/1000)-1]
    return sorted(set(frames))

def validate(timeline, episode):
    data = timeline.get("followEnding")
    if not data:
        return []
    try:
        public = (episode/"public").resolve()
        asset = (public/data["avatarAsset"]).resolve()
        if not asset.is_relative_to(public) or sha(asset) != data.get("avatarSha256"):
            raise ValueError("Follow avatar is missing/changed; provision the intended original and rebuild the timeline.")
        if data.get('version',1) < 2:
            final = timeline['cues'][-1]
            if data.get('cueId') != final['id'] or not (final['startMs'] <= data['startMs'] < data['endMs'] <= min(final['endMs'],timeline['durationMs'])):
                raise ValueError('Legacy follow ending exceeds its closing cue.')
            return []
        for value in [data.get(k) for k in ('startMs','endMs','contentEndMs','tapMs','soundDurationMs','soundVolume')] + [timeline.get(k) for k in ('audioDurationMs','contentDurationMs','durationMs')]:
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                raise ValueError('Follow timing/level must be finite real numbers.')
        fps = timeline.get('fps',30)
        content_end = timeline['contentDurationMs']
        card = timeline.get('closingCard')
        card_frames = 0
        if card:
            duration = card.get('durationMs')
            if isinstance(duration, bool) or not isinstance(duration, (int,float)) or not math.isfinite(duration) or not 0 < duration <= 15000:
                raise ValueError('Closing card duration must be a real value within 15 seconds.')
            card_frames = max(1, round(duration*fps/1000))
            card_start = math.ceil(content_end*fps/1000-1e-8)*1000/fps
            card_end = (math.ceil(content_end*fps/1000-1e-8)+card_frames)*1000/fps
            if (abs(card.get('startMs',0)-card_start)>.001 or abs(card.get('endMs',0)-card_end)>.001 or
                    not str(card.get('text','')).strip()):
                raise ValueError('Closing card must sit on the frame after the programme track and stay on its declared frames.')
        start_frame = math.ceil(content_end*fps/1000-1e-8) + card_frames
        expected_start, expected_end = start_frame*1000/fps,(start_frame+TAIL_FRAMES)*1000/fps
        if (abs(data['startMs']-expected_start)>.001 or abs(data['endMs']-expected_end)>.001 or
                abs(timeline['durationMs']-expected_end)>.001 or data.get('contentEndMs') != content_end or
                content_end != timeline['audioDurationMs'] or any(c['endMs']>content_end+.001 for c in timeline['cues'])):
            raise ValueError('Follow tail must begin after the checked programme track without shifting speech/captions; rebuild.')
        if abs(data['tapMs']-(start_frame+round(TAIL_FRAMES*.405))*1000/fps)>.001:
            raise ValueError('Follow ding must start on the actual button press frame.')
        sound = (public/data['soundAsset']).resolve()
        if not sound.is_relative_to(public) or sha(sound) != data.get('soundSha256'):
            raise ValueError('Follow sound is missing/changed; restore the bound sound and rebuild.')
        with wave.open(str(sound),'rb') as w:
            duration = w.getnframes()/w.getframerate()*1000
        if abs(duration-data['soundDurationMs'])>.001 or data['tapMs']+duration>data['endMs'] or data.get('soundVolume') != .6:
            raise ValueError('Follow sound duration/level is invalid or extends beyond the declared tail.')
    except (OSError,KeyError,TypeError,ValueError,wave.Error) as exc:
        return [str(exc)]
    return []

def tail_windows(timeline, episode):
    """Only the validated UI tail is exempt from narration-pause detection."""
    if (timeline.get('followEnding') or {}).get('version',1) < 2 or validate(timeline, episode):
        return []
    return [(timeline['contentDurationMs'], timeline['followEnding']['endMs'])]

def provision(project: Path, public: Path):
    # An explicit rebuild refreshes brand assets; delivered files stay intact.
    for name in (ASSET,SOUND,'branding/account-avatar.provenance.json','sounds/follow-dingdong.provenance.json'):
        source, target = project/'public'/name, public/name
        if not source.is_file():
            if name.endswith('.json'):
                continue
            raise ValueError('Missing shared account asset: '+str(source))
        target.parent.mkdir(parents=True,exist_ok=True)
        if source.resolve()!=target.resolve() and (not target.is_file() or sha(source)!=sha(target)):
            shutil.copy2(source,target)

def attach(timeline: dict, content: dict, episode: Path):
    required = (episode/'data/account_motion_policy.json').is_file()
    if not (content.get('FOLLOW_ENDING_ENABLED',False) or required) or not timeline.get('cues'):
        return
    # Reattaching is idempotent, not another added tail.
    content_end = timeline.get('contentDurationMs',timeline.get('audioDurationMs',timeline['durationMs']))
    fps = timeline.get('fps',30)
    card = content.get('CLOSING_CARD') if isinstance(content, dict) else None
    card_frames, card_text = 0, ''
    if isinstance(card, dict) and str(card.get('text','')).strip():
        duration = card.get('durationMs')
        if isinstance(duration, bool) or not isinstance(duration,(int,float)) or not math.isfinite(duration) or not 0 < duration <= 15000:
            raise ValueError('CLOSING_CARD.durationMs must be a real duration within 15 seconds.')
        card_frames, card_text = max(1, round(duration*fps/1000)), str(card['text']).strip()
    base_frame = math.ceil(content_end*fps/1000-1e-8)
    start_frame = base_frame + card_frames
    start, end = start_frame*1000/fps,(start_frame+TAIL_FRAMES)*1000/fps
    public = episode/'public'
    provision(episode.parent,public)
    with wave.open(str(public/SOUND),'rb') as w:
        sound_duration = w.getnframes()/w.getframerate()*1000
    timeline.update(contentDurationMs=content_end,audioDurationMs=content_end,durationMs=end)
    timeline.pop('followEndingNote',None)
    timeline.pop('closingCard',None)
    if card_frames:
        timeline['closingCard'] = {'text':card_text,'durationMs':card_frames*1000/fps,
            'startMs':base_frame*1000/fps,'endMs':start_frame*1000/fps}
    timeline['followEnding'] = {'version':2,'startMs':start,'endMs':end,'contentEndMs':content_end,
        'avatarAsset':ASSET,'avatarSha256':sha(public/ASSET),'message':'点一下，跟上AI新变化',
        'interaction':'plus-tap-check-dismiss','tapMs':(start_frame+round(TAIL_FRAMES*.405))*1000/fps,
        'soundAsset':SOUND,'soundSha256':sha(public/SOUND),'soundDurationMs':sound_duration,'soundVolume':.6,
        'policy':'after-narration-v2'}
