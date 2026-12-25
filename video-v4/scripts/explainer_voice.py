"""Use the user-selected teaching voice in local mode and on a Fish outage."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT.parent / 'video-v2/scripts'))
import local_voice_take as takes
import longcheng_take as longcheng


def spoken(text):
    # A soft boundary only if another clause follows in the SAME recording.
    text = re.sub(r'(?<![A-Za-z0-9_./-])nginx(?![A-Za-z0-9_/-]|\.[A-Za-z0-9])',
                  'engine X', text, flags=re.I)
    return re.sub(r'engine X[。.]\s*(?=[\u3400-\u9fff])', 'engine X，', text)


def selected(profile):
    return profile['voiceId'] in (takes.EXPLAINER_ID, longcheng.VOICE_ID)


def manifest(lesson, profile):
    import teaching_voice
    if not selected(profile) or profile['generation'] != dict(seed=42, cfgValue=2.0, inferenceTimesteps=10):
        raise ValueError('Unexpected voice or explainer parameters')
    if profile['voiceId'] == longcheng.VOICE_ID:
        if (lesson.get('voiceRoute','voxcpm2-local') != 'voxcpm2-local'
                or profile['engine'] != 'voxcpm2-local' or profile['cloudSynthesis'] is not False
                or profile['referenceSpeed'] != 1.07 or profile['inferenceSpeed'] != 1.0
                or profile['postprocessSpeed'] != 1.0 or profile['controlInstruction'] != ''):
            raise ValueError('Use the selected offline Longcheng settings without extra speed changes')
        preset, params = longcheng.PRESET, longcheng.inputs()
    else:
        preset, params = takes.EXPLAINER, takes.inputs(takes.EXPLAINER)
    for name, file in [('reference','reference.wav'), ('transcript','reference-transcript.txt')]:
        asset = profile['assets'][name]
        path = (Path(profile['assetRoot']) / asset['path']).resolve()
        expected = (takes.digest(params['reference_wav_path']) if name == 'reference'
                    else hashlib.sha256(params['prompt_text'].encode()).hexdigest())
        if path != Path(params['reference_wav_path']).with_name(file) or expected != asset['sha256']:
            raise ValueError('Unexpected explainer asset ' + name)
    return dict(version=1, voiceId=profile['voiceId'], ttsPreset=preset,
                inferenceSpeed=1.0, controlInstruction='', seedBase=42, seedStrategy='fixed',
                seedLock=42, seedOverrides={}, chunks=teaching_voice.plan(lesson, local=True))


def run(ep, lesson, profile, runtime, write, fallback=None):
    data = manifest(lesson, profile)
    source = ep / 'input/tts_chunks.json'
    if not data['chunks'] or json.loads(source.read_text(encoding='utf-8')) != data:
        raise ValueError('Rebuild this lesson’s local voice manifest')
    use_longcheng = data['ttsPreset'] == longcheng.PRESET
    raw = ep / ('input/local-longcheng' if use_longcheng else 'input/local-explainer')
    raw.mkdir(parents=True, exist_ok=True)
    settings = longcheng.settings(runtime) if use_longcheng else takes.settings(runtime, takes.EXPLAINER)
    params = longcheng.inputs() if use_longcheng else takes.inputs(takes.EXPLAINER)
    jobs, entries = [], []

    def valid(path, text):
        try:
            meta = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            return (meta.get('parameters') == dict(params,text=text) and meta.get('actualSeed') == 42
                    and meta.get('sampleRate') == 48000 and meta.get('outputSha256') == takes.digest(path)
                    and meta.get('promptSha256') == settings['promptSha256'] and meta.get('settings') == settings)
        except (OSError, ValueError, AttributeError):
            return False

    for chunk in data['chunks']:
        path = raw / (chunk['chunkId'] + '.wav')
        if not valid(path,chunk['text']):
            jobs.append(dict(chunkId=chunk['chunkId'], text=chunk['text'], output=str(path)))
    if jobs:
        if use_longcheng:
            longcheng.run(runtime, raw, jobs)
        else:
            takes.run(runtime, takes.EXPLAINER, raw, jobs)
    for chunk in data['chunks']:
        path = raw / (chunk['chunkId'] + '.wav')
        if not valid(path,chunk['text']):
            raise ValueError('Stale local voice take ' + path.name)
        entries.append(dict(file=path.name,sha256=takes.digest(path)))
    listing = raw / 'takes.txt'
    listing.write_text(''.join("file '" + row['file'] + "'\n" for row in entries), encoding='utf-8')
    audio = ep / 'public/voiceover/final_voice.mp3'
    audio.parent.mkdir(exist_ok=True, parents=True)
    pending = audio.with_suffix('.pending.mp3')
    ff = runtime['ffmpegExecutable']
    subprocess.run([ff,'-loglevel','error','-y','-f','concat','-safe','1','-i',listing,
                    '-af','loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000','-c:a','libmp3lame','-q:a','2',pending],check=True)
    subprocess.run([ff,'-v','error','-xerror','-i',pending,'-f','null','-'],check=True)
    pending.replace(audio)
    write(ep / 'data/voice-source.json',dict(voiceId=profile['voiceId'],engine='voxcpm2-local',
          settings=settings,cloudSynthesis=False, fallbackReason=fallback,postprocessSpeed=1.0,
          audioSha256=takes.digest(audio),planSha256=takes.digest(source),chunks=entries))
