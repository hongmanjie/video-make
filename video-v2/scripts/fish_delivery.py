"""Match delivery on original Fish takes. Do not modify pitch, gain or pace."""
import hashlib
import math
from pathlib import Path
import wave

POLICY = 'fish-delivery-2'
MAGIC = 'magic-voice-ultimate-20261204'
DIRECTION = '像跟朋友兴致勃勃地分享发现，带点调侃'
SAMPLE = 'references/voice/magic-voice-20261204/delivery.wav'
ANCHOR = Path(__file__).resolve().parents[1] / SAMPLE
ANCHOR_SHA = 'c8488112eb5c4fca9a0e512b59aa3a098cf2714bf3ec03a252475f7d18be5f2f'
SYLLABLE_LIMIT = 140
# Soft selection preference only. Estimated 88 syllables in 12.4455 seconds at 1.37x.
ANCHOR_PACE = 88 / 12.4455


def applies(content):
    return content.get('TTS_FISH_SELECTION') == POLICY and content.get('VOICE_ID') == MAGIC


def measure(path):
    """Measure voiced frames in raw mono PCM, independently of playback volume."""
    import numpy as np

    with wave.open(str(path), 'rb') as f:
        sr = f.getframerate()
        if (sr, f.getnchannels(), f.getsampwidth()) != (44100, 1, 2):
            raise ValueError('Delivery matching requires original 44100 Hz mono PCM16')
        signal = np.frombuffer(f.readframes(f.getnframes()), dtype='<i2').astype('f4') / 32768
    width, hop = round(sr * .04), round(sr * .02)
    if len(signal) < width:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(signal, width)[::hop]
    spectrum = abs(np.fft.rfft(frames * np.hanning(width))) ** 2
    hz = np.fft.rfftfreq(width, 1 / sr)
    intensity = 10 * np.log10(1e-12 + (frames ** 2).mean(axis=1))
    ac = np.fft.irfft(spectrum)
    ac /= np.maximum(1e-9, ac[:, :1])
    # This pitch search interval is specific to the selected voice.
    lo, hi = int(sr / 420), int(sr / 155)
    periods = ac[:, lo:hi].argmax(axis=1) + lo
    pitch = sr / periods
    active = ((ac[np.arange(len(periods)), periods] > .49) &
              (intensity > np.percentile(intensity, 85) - 11) & (pitch > 157) & (pitch < 416))

    def band(a, b):
        return 10 * np.log10(1e-10 + spectrum[:, (hz >= a) & (hz < b)].sum(axis=1))

    presence = band(1000, 3800) - band(140, 1000)

    def profile(start, stop):
        mask = active[start:stop]
        if mask.sum() < max(20, .12 * len(mask)):
            return None
        low, median, high, crest = np.percentile(pitch[start:stop][mask], [10, 50, 90, 97])
        return dict(medianHz=round(float(median), 1), spanSt=round(12 * math.log2(high / low), 2),
                    crestHz=round(float(crest), 1),
                    presenceDb=round(float(np.median(presence[start:stop][mask])), 2))

    total = len(frames)
    full = profile(0, total)
    if not full:
        return None
    # Evaluate the first five seconds separately, then use overlapping windows through the end.
    last = max(0, total - 250)
    windows = []
    for start in sorted(set(range(0, last + 1, 125)) | {last}):
        section = profile(start, start + 250)
        if section:
            windows.append(dict(startMs=start * 20, **section))
    return dict(full=full, opening=profile(0, 250), windows=windows)


def anchor():
    if hashlib.sha256(ANCHOR.read_bytes()).hexdigest() != ANCHOR_SHA:
        raise ValueError('魔性配音的本地听感样本有变动，请恢复锁定的 delivery.wav。')
    return measure(ANCHOR)


def assess(features, target, *, first, seconds):
    """Heuristics for ordering and retakes. Actual listening is a separate step."""
    if not features or not features['opening']:
        return dict(cost=4., retry=True, issues=['insufficient voiced delivery'], weakestMs=0)
    ref = target['full']
    whole = features['full']
    head = features['opening']
    head_ref = target['opening']
    short = seconds < 4.

    def distance(x, y):
        # Penalize differences in either direction so a shrill reading cannot win by being higher.
        return (abs(x['spanSt'] - y['spanSt']) * .38 +
                abs(x['presenceDb'] - y['presenceDb']) * .34 +
                abs(12 * math.log2(x['crestHz'] / y['crestHz'])) * .26 +
                abs(12 * math.log2(x['medianHz'] / y['medianHz'])) * .36)

    def weak(x, y):
        return (x['spanSt'] < y['spanSt'] - 1.65 and x['crestHz'] < .89 * y['crestHz']
                and x['presenceDb'] < y['presenceDb'] - 1.25)

    def fade(x):
        return (max(0., ref['presenceDb'] - x['presenceDb'] - 2.) * .45 +
                max(0., ref['spanSt'] - x['spanSt'] - 1.) * .5)

    low = max(features['windows'], key=fade)
    # Allow the normal easing of the speaker at the end of a sentence.
    drift = max(0., fade(low) - max(map(fade, target['windows'])))
    cost = distance(whole, ref) + (.72 if first else .36) * distance(head, head_ref) + .55 * drift
    issues = []
    if not short:
        if first and weak(head, head_ref):
            issues.append('flat opening')
        if weak(whole, ref) or (fade(low) > 1.4 and whole['presenceDb'] < ref['presenceDb'] - 2.5):
            issues.append('subdued delivery')
    return dict(cost=round(cost * (.45 if short else 1), 3),
                retry=bool(issues) or (not short and (cost > 2.55 or fade(low) > 1.25)),
                issues=issues, weakestMs=low['startMs'], full=whole, opening=head)
