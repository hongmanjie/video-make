"""Activate the authorized engine/speed on an explicitly regenerated episode.

Completed historical episodes are never rewritten during deployment. Narration
and its approval lock remain intact; the original audio settings are backed up.
"""
import argparse
import ast
from datetime import datetime
import json
from pathlib import Path
import shutil
from episode_paths import resolve_episode_dir
from episode_content import load_namespace
from narration_pace import declared as declared_pace
from voice_profiles import load_profile, constants, validate_assets

def activate(episode, voice=None):
    path = episode / 'script/content.py'
    namespace = load_namespace(path)
    if voice is None:
        profile = load_profile(namespace['VOICE_ID'])
    else:
        profile = load_profile(voice, selectable=True)
        errors = validate_assets(profile)
        if errors:
            raise ValueError('\n'.join(errors))
    desired = {**constants(profile),
               'VOICE_VERSION': profile['modelVersion']+' reference clone',
               'TTS_SEED_BASE': profile['generation']['seed'], 'TTS_AUDITION_SEED': profile['generation']['seed'], 'TTS_SEED_STRATEGY': 'fixed',
               'TTS_SEED_LOCK': profile['generation']['seed'], 'TTS_SEED_OVERRIDES': {}, 'TTS_MAX_ATTEMPTS': 1}
    if not declared_pace(namespace):
        speed = profile.get('postprocessSpeed', profile['defaultSpeed'])
        desired.update(AUDIO_SPEED=speed, AUDIO_SPEED_REASON='沿用旧期 VoxCPM2 原生指令和已授权的后期配置。')
        acceleration = profile.get('postprocessAcceleration')
        if speed != 1.0 and acceleration:
            desired['AUDIO_POST_SPEED_AUTHORIZATION'] = acceleration['userInstruction']
    if all(namespace.get(k) == v for k,v in desired.items()):
        return
    if voice is not None:
        from audio_parameter_lock import validate_parameters
        validate_parameters({**namespace, **desired}, episode_date=episode.name)
    source = path.read_text(encoding='utf-8-sig')
    lines = source.splitlines(keepends=True)
    edits, found = [], set()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in desired:
                edits.append((node.lineno-1, node.end_lineno, f'{key} = {desired[key]!r}\n'))
                found.add(key)
    for start,end,value in reversed(edits):lines[start:end]=[value]
    updated = ''.join(lines).rstrip()+'\n'
    updated += ''.join(f'{key} = {value!r}\n' for key,value in desired.items() if key not in found)
    backup = episode/'input'/('voice-selection' if voice is not None else 'voxcpm2-change-20261031')
    backup.mkdir(parents=True,exist_ok=True)
    if not (backup/'content.before.py').exists():shutil.copy2(path,backup/'content.before.py')
    temporary = path.with_name('content.tts-pending.py')
    temporary.write_text(updated,encoding='utf-8')
    temporary.replace(path)
    (backup/'activation.json').write_text(json.dumps({'engine':desired['TTS_ENGINE'],'speed':desired.get('AUDIO_SPEED'),'prosodyPolicy':desired['TTS_PROSODY_POLICY'],'automaticEmotion':desired['TTS_AUTOMATIC_EMOTION'],'voiceId':profile['voiceId'],'previousVoiceId':namespace['VOICE_ID'],
        'readingPolicy':desired.get('TTS_READING_POLICY'),'modelSpeed':desired.get('TTS_INFERENCE_SPEED',1.0),'postprocessSpeed':desired.get('AUDIO_SPEED'),
        'postprocessPacePolicy':namespace.get('AUDIO_PACE_POLICY'),
        'effectiveSpeed':None,'speedMode':'instruction','controlInstruction':desired.get('TTS_CONTROL_INSTRUCTION'),'speedTarget':desired.get('TTS_SPEED_TARGET'),'speedRatioGuaranteed':False,
        'narrationModified':False,'generationPerformed':False,'activatedAt':datetime.now().astimezone().isoformat()},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date',required=True)
    parser.add_argument('--voice',help='Explicit episode choice: longanhuan or magic-voice.')
    args = parser.parse_args()
    try:
        activate(resolve_episode_dir(None,args.date), args.voice)
    except ValueError as exc:
        parser.error(str(exc))
