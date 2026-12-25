"""Hash-bound programme music, without changing narration or source-insert QA.

The music cursor pauses in declared source-only windows and resumes sample for
sample. Only this render track receives music/click and a common peak guard.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import numpy as np

from story_sounds import (EDITORIAL_CATALOG, EDITORIAL_OPENING_ASSET, EDITORIAL_SOUNDS, CATALOG_SOUNDS,
                          LENGTH_MS, asset_files as sound_files, mix as mix_story_sounds, sound_events)
from media_stage import EDITORIAL_PRESENTATION

_BASE_ONLY_SOURCE = 'DDE48260FB86002A3B7811D25A74B9C311642E04E0FC8375674C9A3182A728CA'
_OLD_MIX_SOURCE = '3B149995005A9E6C4E27BEB0F5FC3CEEA5504894BD16795ACACE6813AC550821'
_OLD_SOUNDS_SOURCE = '21201B8C4090C9009C7E6536E16E1994F70515315B0FEA32459B452C059BAE68'
_PRE_CATALOG_MIX_SOURCE = '1D2F20A6F08F75C85A81A3D5B66A4AB31FF7A2E8629DB916B979A42E63386F6B'
_PRE_CATALOG_SOUNDS_SOURCE = 'C95E778E8B4FEA819CDCEE8B15972951C74A2A8FCEA299E6A53AC01F3C498408'
_BEFORE_USER_MIX_SOURCE = '5C71FA73A32B529DA64C5ABC690A763E2F0799317C789B1C9887A945CC968315'
_BEFORE_USER_SOUNDS_SOURCE = 'CD85CA46CEF10741683909DCF33F70686975657FA6D8D6821F34851ADB5C6647'
_BEFORE_REFERENCE_MIX_SOURCE = 'BE0A4DEBADDCB8D38C898F5E54191CAB0427F89EA3560CD617BA2D60E371EA93'
_BEFORE_REFERENCE_SOUNDS_SOURCE = 'EA9B027016C50C44DCDC7CDA347D99E86365B0A04D9FE612CC0A06E8FD249161'
_BEFORE_EDITORIAL_MIX_SOURCE = '43EE0B4D764AE1F3CB5FF0CD9DBB405C2C1F27DEF51BB7356EC5241D28967F2B'
_BEFORE_EDITORIAL_SOUNDS_SOURCE = '3F5312899DD4362C4574927FBBAE7A539AEBF293CD27A521A389754AB7F05DDF'
POLICY = 1
CURRENT_MIX = 2
CONFIG = 'references/topic-soundtrack.json'
RECEIPT = 'data/topic_soundtrack_build.json'
PROGRAM = 'voiceover/final_soundtrack.wav'
MUSIC = 'music/topic-bgm.wav'
CLICK = 'sounds/opening-click.wav'
RATE = 48000
CHANNELS = 2
EDGE_FADE_MS = 3


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def enabled(content):
    return content.get('TOPIC_SOUNDTRACK_POLICY_VERSION', 0) >= POLICY


def _inside(root, relative):
    path = (root / str(relative)).resolve()
    if not relative or not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError('Soundtrack asset missing or outside its root: ' + str(relative))
    return path


def _finite(value, name, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(name + ' must be a finite number.')
    if minimum is not None and value < minimum or maximum is not None and value > maximum:
        raise ValueError(name + ' is outside the allowed range.')
    return float(value)


def _config(episode, version=POLICY, presentation=1):
    root = episode.parent
    value = read(root / CONFIG)
    if value.get('version') != POLICY:
        raise ValueError('topic-soundtrack.json requires version=1.')
    # These values encode the accepted account setting, rather than a per-run guess.
    if value.get('durationMs') != 60000 or value.get('ratio') != .4:
        raise ValueError('Accepted soundtrack requires durationMs=60000 and ratio=0.4.')
    for name, default, low, high in [('openingClickGain', 1.0, 0, 1), ('peakCeiling', .97, .1, .99),
                                    ('finalFadeMs', 150, 0, 1000)]:
        value[name] = _finite(value.get(name, default), name, low, high)
    value['asset'] = str(value.get('asset') or '')
    if presentation >= EDITORIAL_PRESENTATION:
        opening = CATALOG_SOUNDS[EDITORIAL_SOUNDS['opening-click']]
        if sha(_inside(root, EDITORIAL_OPENING_ASSET)).lower() != opening['sha256']:
            raise ValueError('The selected opening click differs from the catalogue asset.')
        value.update(openingClickSource=EDITORIAL_OPENING_ASSET, openingClickProvenance='references/sounds/editorial/action-catalog.json')
    value['openingClickSource'] = str(value.get('openingClickSource') or '')
    _inside(root, value['asset'])
    _inside(root, value['openingClickSource'])
    if version == CURRENT_MIX:
        value.update(version=CURRENT_MIX, ratio=.32, accentRatio=.56, accentPeak=.22, accentDuck=.70)
    elif version != POLICY:
        raise ValueError('Select the approved version of the video-v2 soundtrack.')
    return value


def _windows(timeline):
    duration = _finite(timeline.get('durationMs'), 'durationMs', 1)
    result = []
    for item in timeline.get('sourceInserts') or []:
        start = _finite(item.get('startMs'), 'source startMs', 0, duration)
        end = _finite(item.get('endMs'), 'source endMs', 0, duration)
        if end <= start:
            raise ValueError('Source-only soundtrack windows must have positive duration.')
        result.append({'startMs': start, 'endMs': end})
    result.sort(key=lambda w: w['startMs'])
    if any(a['endMs'] > b['startMs'] for a, b in zip(result, result[1:])):
        raise ValueError('Source-only soundtrack windows must not overlap.')
    return result


def _settings(timeline, content):
    settings = {'durationMs': _finite(timeline.get('durationMs'), 'durationMs', 1),
            'contentDurationMs': _finite(timeline.get('contentDurationMs', timeline.get('audioDurationMs')),
                                         'contentDurationMs', 1),
            'baseAudioFile': timeline['audioFile'],
            'narrationAudioFile': timeline.get('narrationAudioFile') or timeline['audioFile'],
            'offsetMs': _finite(((content.get('TOPIC') or {}).get('visualPlan') or {}).get('rhythmOffsetMs', 0),
                                 'rhythmOffsetMs'),
            'edgeFadeMs': EDGE_FADE_MS,
            'pauseWindows': _windows(timeline)}
    events = sound_events(timeline.get('storyBeats') or [])
    if events:
        settings.update(storySounds=events, fps=timeline['fps'])
    return settings


def dependencies(episode, timeline=None):
    """Expose real files to the existing timeline/render cache, without TTS deps."""
    episode = Path(episode)
    result = [episode.parent / CONFIG, Path(__file__)]
    config_path = episode.parent / CONFIG
    if config_path.is_file():
        config = read(config_path)
        if timeline and timeline.get('presentationVersion', 1) >= EDITORIAL_PRESENTATION:
            config['openingClickSource'] = EDITORIAL_OPENING_ASSET
            result.append(episode.parent / 'references/sounds/editorial' / EDITORIAL_CATALOG.name)
        for key in ('asset', 'openingClickSource'):
            if config.get(key):
                result.append(_inside(episode.parent, config[key]))
    if timeline:
        for name in ('audioFile', 'narrationAudioFile'):
            if timeline.get(name):
                result.append(_inside(episode / 'public', timeline[name]))
        result.extend(sound_files(event['sound'] for event in sound_events(timeline.get('storyBeats') or [])))
    return sorted(set(result))


def outputs(episode):
    episode = Path(episode)
    return [episode / RECEIPT, *(episode / 'public' / path for path in (PROGRAM, MUSIC, CLICK))]


def _same_signature(old, current):
    """Recognize the exact pre-accent source only for the unchanged base recipe."""
    if old == current:
        return True
    if not isinstance(old, dict):
        return False
    mix_version = current.get('config', {}).get('version', POLICY)
    script = str(Path(__file__).resolve())
    files = old.get('files')
    if not isinstance(files, dict):
        return False
    if current['settings'].get('storySounds'):
        sounds = str(Path(__file__).with_name('story_sounds.py').resolve())
        allowed = {(_BEFORE_USER_MIX_SOURCE, _BEFORE_USER_SOUNDS_SOURCE),
                   (_BEFORE_REFERENCE_MIX_SOURCE, _BEFORE_REFERENCE_SOUNDS_SOURCE),
                   (_BEFORE_EDITORIAL_MIX_SOURCE, _BEFORE_EDITORIAL_SOUNDS_SOURCE)}
        if not sound_files(event.get('sound') for event in current['settings']['storySounds']):
            allowed.add((_PRE_CATALOG_MIX_SOURCE, _PRE_CATALOG_SOUNDS_SOURCE))
            if mix_version == POLICY:
                allowed.add((_OLD_MIX_SOURCE, _OLD_SOUNDS_SOURCE))
        if (files.get(script), files.get(sounds)) not in allowed:
            return False
        verified = {**files, script: current['files'][script], sounds: current['files'][sounds]}
    else:
        allowed = {_PRE_CATALOG_MIX_SOURCE, _BEFORE_USER_MIX_SOURCE, _BEFORE_REFERENCE_MIX_SOURCE,
                   _BEFORE_EDITORIAL_MIX_SOURCE}
        if mix_version == POLICY:
            allowed.update((_BASE_ONLY_SOURCE, _OLD_MIX_SOURCE))
        if files.get(script) not in allowed:
            return False
        verified = {**files, script: current['files'][script]}
    return {**old, 'files': verified} == current


def _signature(episode, timeline, content):
    from process_voiceover import find_binary
    paths = dependencies(episode, timeline) + [find_binary('ffmpeg.exe')]
    settings = _settings(timeline, content)
    if settings.get('storySounds'):
        paths.append(Path(__file__).with_name('story_sounds.py'))
    return {'files': {str(p.resolve()): sha(p) for p in sorted(set(paths))},
            'settings': settings, 'config': _config(episode, content.get('TOPIC_SOUNDTRACK_POLICY_VERSION', POLICY),
                                                     timeline.get('presentationVersion', 1))}


def _pcm(path):
    from process_voiceover import find_binary
    data = subprocess.check_output([str(find_binary('ffmpeg.exe')), '-v', 'error', '-xerror',
        '-i', str(path), '-vn', '-ar', str(RATE), '-ac', str(CHANNELS), '-f', 'f32le', '-'], timeout=180)
    value = np.frombuffer(data, dtype='<f4').reshape(-1, CHANNELS).astype(np.float64)
    if not value.size or not np.all(np.isfinite(value)):
        raise ValueError('Soundtrack input decoded to empty or nonfinite PCM: ' + str(path))
    return value


def effective_rms(pcm):
    """RMS of measured 30ms blocks louder than -45dBFS; genuine silence is kept."""
    pcm = np.asarray(pcm, dtype=np.float64)
    count, power = 0, 0.0
    for at in range(0, len(pcm), RATE * 30 // 1000):
        block = pcm[at:at + RATE * 30 // 1000]
        squared = float(np.sum(block * block))
        if squared / block.size > 10 ** (-45 / 10):
            power += squared
            count += block.size
    return math.sqrt(power / count) if count else 0.0


def music_samples(length, period, windows, offset_ms=0):
    """Sample indices into a repeating song; -1 denotes an intentional pause."""
    cursor = np.arange(length, dtype=np.int64)
    paused = np.zeros(length, dtype=bool)
    for window in windows:
        # Half-open programme intervals map to the actual 48kHz sample grid.
        left = round(window['startMs'] * RATE / 1000)
        right = round(window['endMs'] * RATE / 1000)
        cursor -= np.clip(np.arange(length, dtype=np.int64) - left, 0, right - left)
        paused[max(0, left):min(length, right)] = True
    cursor += round(offset_ms * RATE / 1000)
    cursor %= period
    cursor[paused] = -1
    return cursor


def soften_pause_edges(pcm, windows):
    """Ramp outside each source window only; never move its music sample cursor.

    Adjacent/very short narration regions use the lower ramp when two edges
    overlap. A source-only sample remains exactly zero, including silent demos.
    """
    edge = round(EDGE_FADE_MS * RATE / 1000)
    envelope = np.ones(len(pcm), dtype=np.float64)
    for window in windows:
        left = round(window['startMs'] * RATE / 1000)
        right = round(window['endMs'] * RATE / 1000)
        before_start, before_end = max(0, left - edge), min(len(pcm), left)
        if before_end > before_start:
            at = np.arange(before_start, before_end)
            ramp = np.clip((left - 1 - at) / max(1, edge - 1), 0, 1)
            envelope[before_start:before_end] = np.minimum(envelope[before_start:before_end], ramp)
        after_start, after_end = max(0, right), min(len(pcm), right + edge)
        if after_end > after_start:
            at = np.arange(after_start, after_end)
            ramp = np.clip((at - right) / max(1, edge - 1), 0, 1)
            envelope[after_start:after_end] = np.minimum(envelope[after_start:after_end], ramp)
    pcm *= envelope[:, None]


def duck_music_at_accents(pcm, events, fps, floor):
    attack, release = round(.024 * RATE), round(.080 * RATE)
    for event in events:
        left = round(event['frame'] * RATE / fps)
        right = left + round(LENGTH_MS[event['sound']] * RATE / 1000)
        a, b = max(0, left-attack), min(len(pcm), right+release)
        if b <= a:
            continue
        at = np.arange(a, b)
        rise = np.clip(np.maximum((left-at)/attack, (at-right+1)/release), 0, 1)
        pcm[a:b] *= (floor+(1-floor)*rise)[:, None]


def compose(base, narration, music, click, settings, config):
    """Return independent final PCM and measured gain facts; inputs are never edited."""
    total = math.ceil(settings['durationMs'] * RATE / 1000 - 1e-8)
    content = round(settings['contentDurationMs'] * RATE / 1000)
    if content > total or abs(len(base) - content) > RATE * .120:
        raise ValueError('Programme PCM does not match the timeline content duration.')
    period = round(config['durationMs'] * RATE / 1000)
    if len(music) < period:
        raise ValueError('BGM source is shorter than the required real 60000ms; a preview is not a complete song.')
    indices = music_samples(total, period, settings['pauseWindows'], settings['offsetMs'])
    music_pcm = np.zeros((total, CHANNELS), dtype=np.float64)
    active = indices >= 0
    music_pcm[active] = music[indices[active]]
    soften_pause_edges(music_pcm, settings['pauseWindows'])
    fade = min(total, round(config['finalFadeMs'] * RATE / 1000))
    if fade:
        music_pcm[-fade:] *= np.linspace(1, 0, fade)[:, None]
    voice_rms = effective_rms(narration)
    music_rms = effective_rms(music_pcm)
    if voice_rms <= 0 or music_rms <= 0:
        raise ValueError('Measured narration and BGM must both contain real audible signal.')
    music_gain = config['ratio'] * voice_rms / music_rms
    music_pcm *= music_gain
    events = settings.get('storySounds') or []
    if events and config.get('accentDuck') is not None:
        duck_music_at_accents(music_pcm, events, settings['fps'], config['accentDuck'])
    mixed = np.zeros((total, CHANNELS), dtype=np.float64)
    count = min(len(base), content)
    mixed[:count] += base[:count]
    mixed += music_pcm
    click_count = min(len(click), total)
    mixed[:click_count] += click[:click_count] * config['openingClickGain']
    peak = float(np.max(np.abs(mixed)))
    master = min(1.0, config['peakCeiling'] / peak) if peak else 1.0
    mixed *= master
    editorial = {}
    if events:
        editorial['storySounds'] = mix_story_sounds(mixed, events, fps=settings['fps'],
            rate=RATE, voice_rms=voice_rms * master, ceiling=config['peakCeiling'], opening_samples=click_count,
            ratio=config.get('accentRatio', .34), peak=config.get('accentPeak', .13))
    return mixed, {**editorial, 'narrationEffectiveRms': voice_rms, 'musicEffectiveRmsBeforeGain': music_rms,
                   'musicGain': music_gain, 'ratio': config['ratio'], 'masterGain': master,
                   'peakBeforeMaster': peak, 'peakAfterMaster': float(np.max(np.abs(mixed))),
                   'rmsMethod': '30ms blocks above -45 dBFS, across both channels',
                   'openingClickCount': 1, 'openingClickStartMs': 0,
                   'openingClickGain': config['openingClickGain'], 'loopDurationMs': config['durationMs'],
                   'finalFadeMs': config['finalFadeMs'], 'edgeFadeMs': EDGE_FADE_MS,
                   'pauseWindows': settings['pauseWindows'],
                   'sampleRate': RATE, 'channels': CHANNELS, 'sampleCount': total}


def _atomic_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _metadata(receipt):
    return receipt['backgroundMusic']


def attach(timeline, content, episode):
    if not enabled(content):
        return
    episode = Path(episode)
    signature = _signature(episode, timeline, content)
    config = signature['config']
    output, receipt_path = episode / 'public' / PROGRAM, episode / RECEIPT
    if output.is_file() and receipt_path.is_file():
        old = read(receipt_path)
        if old.get('status') == 'completed' and _same_signature(old.get('dependencies'), signature) and old.get('sha256') == sha(output):
            # Public copies are render inputs as well; a changed copy must be restored.
            if all((episode / 'public' / item['asset']).is_file() and
                   sha(episode / 'public' / item['asset']) == item['sha256']
                   for item in (old['backgroundMusic'], old['openingClick'])):
                timeline.update(renderAudioFile=PROGRAM, backgroundMusic=_metadata(old))
                return
    settings = signature['settings']
    public = episode / 'public'
    base = _pcm(_inside(public, settings['baseAudioFile']))
    narration = _pcm(_inside(public, settings['narrationAudioFile']))
    source, click_source = _inside(episode.parent, config['asset']), _inside(episode.parent, config['openingClickSource'])
    music, click = _pcm(source), _pcm(click_source)
    mixed, metrics = compose(base, narration, music, click, settings, config)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.wav', dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with wave.open(str(temporary), 'wb') as stream:
            stream.setnchannels(CHANNELS); stream.setsampwidth(2); stream.setframerate(RATE)
            stream.writeframes(np.rint(mixed * 32767).astype('<i2').tobytes())
        if _signature(episode, timeline, content) != signature:
            raise ValueError('Soundtrack inputs changed during composition; retry after the other writer stops.')
        for original, relative in ((source, MUSIC), (click_source, CLICK)):
            target = public / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    background = {'version': config['version'], 'asset': MUSIC, 'sha256': sha(public / MUSIC), 'audioFile': PROGRAM,
                  'musicDurationMs': config['durationMs'], 'loopDurationMs': config['durationMs'],
                  'loop': True, 'playbackRate': 1, 'offsetMs': settings['offsetMs'],
                  'ratio': config['ratio'], 'musicGain': metrics['musicGain'],
                  'masterGain': metrics['masterGain'], 'pauseWindows': settings['pauseWindows'],
                  'durationMs': settings['durationMs'], 'finalFadeMs': config['finalFadeMs'],
                  'edgeFadeMs': EDGE_FADE_MS, 'receipt': RECEIPT, 'openingClickAsset': CLICK}
    receipt = {'version': config['version'], 'status': 'completed', 'renderAudioFile': PROGRAM,
               'sha256': sha(output), 'dependencies': signature, 'backgroundMusic': background,
               'openingClick': {'asset': CLICK, 'sha256': sha(public / CLICK), 'startMs': 0,
                                'count': 1, 'gain': config['openingClickGain']}, 'metrics': metrics,
               'note': 'Independent render mix. Narration/source programme and measured alignment were not changed; no subjective listening claimed.'}
    _atomic_json(receipt_path, receipt)
    timeline.update(renderAudioFile=PROGRAM, backgroundMusic=background)


def validate(episode, timeline, content):
    if not enabled(content):
        return []
    try:
        episode = Path(episode)
        receipt = read(episode / RECEIPT)
        output = _inside(episode / 'public', PROGRAM)
        signature = _signature(episode, timeline, content)
        config = signature['config']
        if receipt.get('status') != 'completed' or receipt.get('version') != config['version']:
            raise ValueError('Soundtrack receipt is incomplete or from an old mix.')
        if not _same_signature(receipt.get('dependencies'), signature):
            raise ValueError('Soundtrack inputs/settings changed; rebuild the timeline soundtrack.')
        if receipt.get('sha256') != sha(output):
            raise ValueError('Soundtrack output changed; rebuild the timeline soundtrack.')
        if timeline.get('renderAudioFile') != PROGRAM or timeline.get('backgroundMusic') != _metadata(receipt):
            raise ValueError('Rendered soundtrack/clock does not match its measured receipt.')
        for item in (receipt['backgroundMusic'], receipt['openingClick']):
            if sha(_inside(episode / 'public', item['asset'])) != item['sha256']:
                raise ValueError('Soundtrack music/click copy changed; rebuild.')
        metrics = receipt['metrics']
        events = signature['settings'].get('storySounds', [])
        recorded = [{k: item[k] for k in ('id', 'sound', 'frame')} for item in metrics.get('storySounds', [])]
        if events != recorded:
            raise ValueError('Soundtrack accent receipt does not match the resolved story beats.')
        if not 0 < metrics['masterGain'] <= 1 or metrics['peakAfterMaster'] > .970001 or metrics['ratio'] != config['ratio']:
            raise ValueError('Soundtrack level ratio/peak guard is invalid.')
        if receipt['openingClick'].get('startMs') != 0 or receipt['openingClick'].get('count') != 1:
            raise ValueError('Soundtrack opening click must occur exactly once at zero.')
        with wave.open(str(output), 'rb') as stream:
            if (stream.getframerate(), stream.getnchannels(), stream.getsampwidth(), stream.getnframes()) != (
                    RATE, CHANNELS, 2, metrics['sampleCount']):
                raise ValueError('Soundtrack PCM format or sample duration changed.')
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, wave.Error) as error:
        return ['Topic soundtrack validation failed: ' + str(error)]
    return []
