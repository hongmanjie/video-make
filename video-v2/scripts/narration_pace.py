"""Deliver a measured narration pace while keeping earlier episode policies reproducible."""
import hashlib
import math
import re

POLICY = 'spoken-units-6.2-v1'
WHOLE_TRACK = 'spoken-units-6.2-v2'
# Historical per-episode density. New episodes declare their target explicitly.
WHOLE_TRACK_58 = 'spoken-units-5.8-v2'
MEASURED_TRACK = 'spoken-units-v3'
DEFAULT_TARGET = 5.8
NATIVE = 'native-pace-v1'
TARGET = 6.2
TARGETS = {POLICY: 6.2, WHOLE_TRACK: 6.2, WHOLE_TRACK_58: 5.8}
TOLERANCE = .10
GATEWAY_SLOW_TOLERANCE = .16
TEMPO_RANGE = (.8, 1.65)
OPENING_MIN_UNITS = 18
OPENING_MAX_RATE_FACTOR = 1.15
TEMPO_REVIEW_THRESHOLD = 1.35
FISH_BASE_SYLLABLES_PER_SEC = 6.45
FISH_CHUNK_PACE_DEADBAND = .04
FISH_CHUNK_PACE_RANGE = (.82, 1.18)
FISH_RETRY_DRIFT_THRESHOLD = .15
UNITS = re.compile(r'[\u3400-\u9fff]|[a-zA-Z]+(?:[.\-][a-zA-Z0-9]+)*|\d+(?:[.,]\d+)*')


def spoken_syllables(text):
    """Estimate real spoken syllables (CJK=1, English by vowel groups/acronyms, numbers in Chinese)."""
    s = str(text or '')
    cjk = len(re.findall(r'[\u3400-\u9fff]', s))
    en = 0.0
    for word in re.findall(r'[A-Za-z]+', s):
        if word.isupper() and len(word) <= 5:
            en += len(word)
        else:
            en += max(1, len(re.findall(r'[aeiouyAEIOUY]+', word)))
    num = 0.0
    for token in re.findall(r'\d+(?:\.\d+)?', s):
        if '.' in token:
            whole, frac = token.split('.', 1)
            num += max(1, len(whole)) + 1 + len(frac)
        else:
            value = int(token)
            if value < 10:
                num += 1
            elif value < 100:
                num += 2
            elif value < 1000:
                num += 2.5
            else:
                num += 4
    return float(cjk + en + num)


def fish_target_syllables_per_sec(content):
    from fish_gateway import LEGACY_GATEWAY_SPEED
    speed = content.get('TTS_GATEWAY_SPEED', LEGACY_GATEWAY_SPEED)
    if type(speed) not in (int, float) or not math.isfinite(speed) or speed <= 0:
        speed = LEGACY_GATEWAY_SPEED
    return round(FISH_BASE_SYLLABLES_PER_SEC * (float(speed) / LEGACY_GATEWAY_SPEED), 4)


def chunk_pace_ratio(text, duration_sec, target_syl_per_sec):
    """Return bounded rubberband tempo ratio to level chunk pace, or 1.0 within deadband."""
    syllables = spoken_syllables(text)
    if syllables <= 0 or not math.isfinite(duration_sec) or duration_sec <= 0 or target_syl_per_sec <= 0:
        return 1.0
    actual = syllables / duration_sec
    ratio = target_syl_per_sec / actual
    if abs(ratio - 1.0) <= FISH_CHUNK_PACE_DEADBAND:
        return 1.0
    return round(max(FISH_CHUNK_PACE_RANGE[0], min(FISH_CHUNK_PACE_RANGE[1], ratio)), 4)


def enabled(content):
    policy = content.get('AUDIO_PACE_POLICY')
    return policy == MEASURED_TRACK or policy in TARGETS


def target(content):
    if native(content):
        return None
    if content.get('AUDIO_PACE_POLICY') == MEASURED_TRACK:
        return validate_target(content.get('AUDIO_PACE_TARGET'))
    return TARGETS.get(content.get('AUDIO_PACE_POLICY'), TARGET)


def native(content):
    return content.get('AUDIO_PACE_POLICY') == NATIVE


def whole_track(content):
    return content.get('AUDIO_PACE_POLICY') in {WHOLE_TRACK, WHOLE_TRACK_58, MEASURED_TRACK}


def validate_target(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError('AUDIO_PACE_TARGET must be a positive finite number of spoken units per second.')
    return float(value)


def keeps_raw_chunks(content):
    return native(content) or whole_track(content)


def declared(content):
    return native(content) or enabled(content)


def require_policy(content, override=None):
    if 'AUDIO_PACE_TARGET' in content and content.get('AUDIO_PACE_POLICY') != MEASURED_TRACK:
        raise ValueError(f'AUDIO_PACE_TARGET requires AUDIO_PACE_POLICY={MEASURED_TRACK!r}.')
    if 'AUDIO_PACE_POLICY' not in content:
        return False
    if not declared(content) or content.get('TTS_ENGINE') != 'voxcpm2-local':
        raise ValueError('Use a supported v2 pace policy with the approved VoxCPM2 voice.')
    if native(content):
        if 'AUDIO_SPEED' in content or override is not None or content.get('TTS_PAUSE_EDITING') != 'preserve-native':
            raise ValueError('Native pace requires the original model speed and pauses; remove manual AUDIO_SPEED/--speed.')
        return True
    if whole_track(content) and content.get('TTS_PAUSE_EDITING') != 'preserve-native':
        raise ValueError('The measured whole-track pace preserves all pauses; restore TTS_PAUSE_EDITING.')
    rate = target(content)
    if 'AUDIO_SPEED' in content or override is not None:
        raise ValueError(f'The {rate} pace is measured from the locked script and original audio; remove manual AUDIO_SPEED/--speed.')
    return True


def script_facts(content):
    text = ''.join(content.get('NARRATION_SENTENCES') or [])
    count = len(UNITS.findall(text))
    if not count:
        raise ValueError('The pace calculator needs a real, complete narration script.')
    return count, hashlib.sha256(text.encode('utf-8')).hexdigest().upper()


def opening_sentence_count(sentences):
    units = 0
    for count, sentence in enumerate(sentences, 1):
        units += len(UNITS.findall(sentence))
        if units >= OPENING_MIN_UNITS:
            return count
    return len(sentences)


def opening_measurement(sentences, aligned, pace):
    count = opening_sentence_count(sentences)
    if not count or len(aligned) != len(sentences) or [row.get('index') for row in aligned] != list(range(len(sentences))):
        raise ValueError('Opening pace needs the current, complete sentence alignment.')
    start, end = aligned[0].get('startMs'), aligned[count - 1].get('endMs')
    duration = pace.get('finalDurationMs')
    if not all(type(value) in (int, float) and math.isfinite(value) for value in (start, end, duration)) or not 0 <= start < end <= duration + 80:
        raise ValueError('Opening pace needs valid measured sentence boundaries.')
    units = sum(len(UNITS.findall(sentence)) for sentence in sentences[:count])
    rate = units * 1000 / (end - start)
    from tts_direction import FISH
    base_rate = pace.get('targetUnitsPerSecond', TARGET)
    if pace.get('synthesisBackend') == FISH and isinstance(pace.get('actualUnitsPerSecond'), (int, float)):
        base_rate = max(base_rate, pace['actualUnitsPerSecond'])
    ceiling = base_rate * OPENING_MAX_RATE_FACTOR
    status = 'short-script' if units < OPENING_MIN_UNITS else 'review' if rate > ceiling else 'passed'
    return {
        'startMs': start, 'endMs': end, 'units': units, 'sentenceCount': count,
        'unitsPerSecond': round(rate, 4), 'openingCeiling': round(ceiling, 4), 'status': status,
        'wholeTrackTempo': pace.get('appliedTempo', 1.0),
        'wholeTrackTempoNeedsReview': pace.get('appliedTempo', 1.0) > TEMPO_REVIEW_THRESHOLD,
    }


def multiplier(content, source_ms):
    count, _ = script_facts(content)
    rate = target(content)
    speed = round(source_ms * rate / (1000 * count), 6)
    if not TEMPO_RANGE[0] <= speed <= TEMPO_RANGE[1]:
        raise ValueError(f'{rate} units/s would require {speed:.3f}x. Inspect the original narration and measured input before proceeding.')
    return speed


def gateway_pace_ok(measured, requested):
    # The user preferred the slightly slower gateway take. Preserve headroom
    # on the slow side and apply the limits at the displayed precision.
    return (round(requested - GATEWAY_SLOW_TOLERANCE, 2) <= round(measured, 2)
            <= round(requested + TOLERANCE, 2))


def receipt(content, chunks, final_ms, audio, *, backend=None):
    units, script_sha = script_facts(content)
    source_ms = sum(row['durationBeforeMs'] for row in chunks)
    measured = units * 1000 / final_ms
    from tts_direction import FISH, ROUTE
    if native(content):
        if not chunks or abs(final_ms - source_ms) > 80 + len(chunks):
            raise ValueError('Packaged narration duration differs from the original generated speech, beyond encoder padding.')
        setting = {'policy': NATIVE, 'appliedTempo': 1.0}
    else:
        rate = target(content)
        if backend == FISH:
            if not 3.0 <= measured <= 9.0:
                raise ValueError(f'Gateway narration measured {measured:.2f} units/s, outside plausible speech bounds (3.00–9.00). Check for truncated or repeated audio.')
        elif abs(measured - rate) > TOLERANCE:
            raise ValueError(f'Final narration measured {measured:.2f} units/s, outside {rate} ± {TOLERANCE:.2f}. Check the real duration; do not rewrite the script.')
        expected_after_ms = sum(row.get('durationAfterMs', row['durationBeforeMs']) for row in chunks)
        if backend == FISH and content.get('TTS_ROUTING_POLICY') == ROUTE:
            expected_after_ms = source_ms
        if backend == FISH and abs(final_ms - expected_after_ms) > 80 + len(chunks):
            raise ValueError('Gateway audio must retain its returned duration; remove unapproved local time stretching.')
        setting = {'policy': content['AUDIO_PACE_POLICY'], 'targetUnitsPerSecond': rate,
                   'appliedTempo': 1.0 if backend == FISH else multiplier(content, source_ms)}
        if backend:
            setting['synthesisBackend'] = backend
    return {**setting, 'units': units, 'sourceDurationMs': source_ms, 'actualUnitsPerSecond': round(measured, 4),
            'finalDurationMs': final_ms, 'narrationSha256': script_sha,
            'audioSha256': hashlib.sha256(audio.read_bytes()).hexdigest().upper()}


def valid_whole_track_tempo(filter_str, speed):
    filters = [f for f in str(filter_str or '').split(',') if f.startswith(('atempo=', 'rubberband='))]
    if speed == 1.0:
        return filters == []
    return filters in (
        [f'atempo={speed:.6f}'],
        [f'rubberband=tempo={speed:.6f}:formant=preserved:pitchq=quality:transients=crisp'],
    )


def errors(content, analysis, audio, actual_ms, *, backend=None):
    if not declared(content):
        return []
    try:
        expected = receipt(content, analysis['chunks'], analysis['finalDurationMs'], audio, backend=backend)
        speed = analysis['speed']
        if (actual_ms <= 0 or abs(expected['finalDurationMs']-actual_ms) > 2 or
                not math.isfinite(speed) or abs(speed-expected['appliedTempo']) > .0003 or
                analysis.get('postprocessSpeed') != speed or analysis.get('narrationPace') != expected):
            raise ValueError('The measured pace, final audio or approved narration changed. Rebuild and realign without editing the script.')
        leveling = analysis.get('chunkLeveling')
        bad_leveling = (bool(leveling) if native(content)
                        else bool(leveling and (leveling.get('method') != 'bounded-constant-chunk-gain' or leveling.get('adjustments'))))
        tempo_leveling = analysis.get('chunkTempoLeveling')
        from tts_direction import FISH, LEGACY_ROUTE
        allowed_chunk_tempo = (backend == FISH and content.get('TTS_ROUTING_POLICY') == LEGACY_ROUTE
                               and isinstance(tempo_leveling, dict)
                               and tempo_leveling.get('method') == 'bounded-rubberband-chunk-pace')
        if tempo_leveling and not allowed_chunk_tempo:
            raise ValueError('The current Fish route preserves the original gateway tempo; rebuild without local tempo leveling.')
        if keeps_raw_chunks(content) and (analysis.get('nativePausesPreserved') is not True or bad_leveling or
                any((row.get('filterApplied') and not (allowed_chunk_tempo and valid_whole_track_tempo(row.get('filterApplied'), row.get('tempoRatio', 1.0)))) or
                    row.get('removedNonSpeech') or row.get('acronymFlow') or
                    (not allowed_chunk_tempo and (row.get('durationBeforeMs') != row.get('durationAfterMs') or
                                                  row.get('tempoRatio', 1.0) != 1.0)) or
                    row.get('originalRawFile') != row.get('processingInput') or
                    row.get('pauseCompressionPolicy') != 'preserve-native-pauses'
                    for row in analysis['chunks'])):
            raise ValueError('Narration must keep the raw chunks without pause edits, acronym edits or unapproved leveling.')
        if whole_track(content):
            if not valid_whole_track_tempo(analysis['finalAudioFilter'], speed):
                raise ValueError(f'Apply the measured {target(content)} tempo once on the complete narration track.')
    except (OSError, KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        return [str(exc)]
    return []
