"""Compose the first sound effects from the two user-provided videos."""
import array
import hashlib
import json
import math
from pathlib import Path
import struct
import wave

RATE = 48000
CONFIRMATION_AT_MS = 200
PRESET = 'user-first-clips-v4'


def read_clip(path):
    with wave.open(str(path),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth()) != (RATE,2,2):
            raise ValueError('Follow source excerpt must be 48kHz stereo PCM16.')
        data=array.array('h',w.readframes(w.getnframes()))
    if not data or max(abs(v) for v in data)==0:
        raise ValueError('Follow source excerpt is empty or silent.')
    receipt_path=path.with_suffix('.source.json')
    if not receipt_path.is_file():
        raise ValueError('Missing source provenance: '+str(receipt_path)+'; restore the selected user excerpt before rebuilding.')
    receipt=json.loads(receipt_path.read_text(encoding='utf-8'))
    actual_sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha!=receipt.get('sha256'):
        raise ValueError('User source excerpt changed: '+str(path)+'; restore the bound original excerpt, not a synthesized substitute.')
    duration=len(data)/2/RATE*1000
    declared=receipt.get('durationMs')
    if not isinstance(declared,(int,float)) or not math.isfinite(declared) or abs(declared-duration)>.001:
        raise ValueError('Source excerpt duration/provenance mismatch: '+str(path))
    original=(path.parent/receipt['retainedOriginalAsset']).resolve()
    if not original.is_relative_to(path.parent.resolve()) or hashlib.sha256(original.read_bytes()).hexdigest()!=receipt.get('originalSha256'):
        raise ValueError('Retained user source video is missing/changed: '+str(original))
    receipt.update(asset=path.name,sha256=actual_sha,durationMs=duration)
    return data,receipt


def validate_shared_assets(project):
    """Check current shared defaults cheaply; historical episode assets stay independent."""
    project=Path(project);errors=[]
    try:
        avatar=project/'public/branding/account-avatar.png'
        receipt=json.loads(avatar.with_suffix('.provenance.json').read_text(encoding='utf-8'))
        raw=avatar.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        dimensions=list(struct.unpack('>II',raw[16:24]))
        if raw[:8]!=b'\x89PNG\r\n\x1a\n' or digest!=receipt.get('assetSha256') or digest!=receipt.get('originalSha256') or dimensions!=receipt.get('originalDimensions'):
            raise ValueError('HD avatar differs from the bound complete user original.')
        if receipt.get('cropApplied') is not False or receipt.get('resampled') is not False:
            raise ValueError('Shared avatar must retain the complete user original pixels.')
    except (OSError,ValueError,KeyError,TypeError,struct.error) as exc:
        errors.append('Shared account avatar: '+str(exc)+' Restore public/branding/account-avatar.png and its original provenance.')
    try:
        refs=project/'references/sounds'
        click,click_receipt=read_clip(refs/'follow-click-first.wav')
        confirmation,confirmation_receipt=read_clip(refs/'follow-confirmation-first.wav')
        sound=project/'public/sounds/follow-dingdong.wav'
        receipt=json.loads(sound.with_suffix('.provenance.json').read_text(encoding='utf-8'))
        with wave.open(str(sound),'rb') as w:
            duration=w.getnframes()/w.getframerate()*1000
            shape=(w.getframerate(),w.getnchannels(),w.getsampwidth())
        expected=CONFIRMATION_AT_MS+len(confirmation)/2/RATE*1000
        if receipt.get('preset')!=PRESET or receipt.get('kind')!='user-video-audio-excerpts' or shape!=(RATE,2,2):
            raise ValueError('Follow sound must use the current two user excerpts in stereo.')
        if hashlib.sha256(sound.read_bytes()).hexdigest()!=receipt.get('sha256') or duration!=receipt.get('durationMs') or abs(duration-expected)>.001:
            raise ValueError('Follow sound bytes/duration do not match the current source binding.')
        if any(receipt.get(key,{}).get('sha256')!=source['sha256'] for key,source in [('clickSource',click_receipt),('confirmationSource',confirmation_receipt)]):
            raise ValueError('Follow sound still refers to a different mouse/confirmation excerpt.')
        if receipt.get('generatorSha256')!=hashlib.sha256((project/'scripts/build_account_sfx.py').read_bytes()).hexdigest():
            raise ValueError('Follow generation provenance is stale.')
        if len(click)/2/RATE*1000>CONFIRMATION_AT_MS or receipt.get('confirmationAtMs')!=CONFIRMATION_AT_MS:
            raise ValueError('Follow effects must keep the selected click followed by confirmation.')
    except (OSError,ValueError,KeyError,TypeError,wave.Error) as exc:
        errors.append('Shared follow sound: '+str(exc)+' Restore the named inputs; rerun scripts/build_account_sfx.py only after the source bindings pass.')
    return errors


def write_bell(public,click_source=None,confirmation_source=None):
    # Keep the established entry point and asset path. No synthesized substitute.
    refs=Path(__file__).resolve().parents[1]/'references/sounds'
    click,click_receipt=read_clip(Path(click_source) if click_source else refs/'follow-click-first.wav')
    confirm,confirm_receipt=read_clip(Path(confirmation_source) if confirmation_source else refs/'follow-confirmation-first.wav')
    offset=RATE*CONFIRMATION_AT_MS//1000
    click_frames,confirm_frames=len(click)//2,len(confirm)//2
    if click_frames>offset:
        raise ValueError('The first click must finish before the confirmation starts.')
    total=offset+confirm_frames
    click_gain=.27*32768/max(abs(v) for v in click)
    confirm_gain=.24*32768/max(abs(v) for v in confirm)
    samples=array.array('h')
    for i in range(total):
        for channel in (0,1):
            value=click[i*2+channel]*click_gain if i<click_frames else 0
            if i>=offset:value+=confirm[(i-offset)*2+channel]*confirm_gain
            samples.append(round(max(-32767,min(32767,value))))
    target=Path(public)/'sounds/follow-dingdong.wav'
    target.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(target),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(samples.tobytes())
    receipt={'asset':target.name,'kind':'user-video-audio-excerpts','preset':PRESET,'sourceIntegrityVerified':True,
        'design':'First mouse click from user video 1, followed by the first complete effect from user video 2.',
        'sampleRate':RATE,'channels':2,'durationMs':total/RATE*1000,'confirmationAtMs':CONFIRMATION_AT_MS,
        'clickSource':click_receipt,'confirmationSource':confirm_receipt,
        'clickConstantGain':click_gain,'confirmationConstantGain':confirm_gain,
        'processing':'First-event excerpts and constant level balance only; original speed, pitch and stereo retained.',
        'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'generatorSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'listeningPerformed':False}
    target.with_suffix('.provenance.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    return receipt


if __name__=='__main__':
    print(json.dumps(write_bell(Path(__file__).resolve().parents[1]/'public')))
