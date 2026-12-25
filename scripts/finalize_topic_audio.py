"""Measure AAC priming against the real mix and compensate by lossless remux."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np

RATE = 48000
MIN_CORRELATION = .98
MAX_LAG = RATE // 10


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest().upper()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def _ffmpeg():
    from process_voiceover import find_binary
    return str(find_binary('ffmpeg.exe'))


def _decode(path, duration, start=0):
    args = [_ffmpeg(), '-v', 'error', '-xerror', '-i', str(path)]
    if start:
        args += ['-ss', f'{start:.12f}']
    args += ['-t', f'{duration:.12f}', '-vn', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-']
    value = np.frombuffer(subprocess.check_output(args, timeout=90), dtype='<f4').astype(np.float64)
    if not len(value) or not np.all(np.isfinite(value)):
        raise ValueError('Audio alignment requires finite real decoded audio.')
    return value


def _correlation(reference, observed, lag):
    count = min(len(reference), len(observed) - lag)
    if count <= 0:
        return 0.0
    a, b = reference[:count], observed[lag:lag + count]
    a, b = a - a.mean(), b - b.mean()
    denominator = math.sqrt(float(np.sum(a * a) * np.sum(b * b)))
    return float(np.sum(a * b) / denominator) if denominator else 0.0


def detect_alignment(video, expected_mix, start_seconds=0):
    """Use real content, never a hard-coded codec offset or an all-zero match."""
    for seconds in (.5, 1, 2):
        expected = _decode(expected_mix, seconds, start_seconds)
        observed = _decode(video, seconds + MAX_LAG / RATE)
        if len(expected) < RATE // 10 or float(np.std(expected)) < 1e-6:
            continue
        # FFT cross-correlation finds the actual offset; normalized comparison
        # then guards against unrelated tracks and coincidental energy peaks.
        n = 1 << (len(expected) + len(observed) - 1).bit_length()
        raw = np.fft.irfft(np.fft.rfft(observed, n) * np.conj(np.fft.rfft(expected, n)), n)
        maximum = min(MAX_LAG, len(observed) - len(expected))
        if maximum < 0:
            continue
        lag = int(np.argmax(raw[:maximum + 1]))
        correlation = _correlation(expected, observed, lag)
        if correlation < MIN_CORRELATION:
            raise ValueError(f'Rendered audio does not match its real mix: correlation={correlation:.8f}.')
        return {'lagSamples': lag, 'lagMs': lag * 1000 / RATE,
                'correlation': correlation, 'zeroLagCorrelation': _correlation(expected, observed, 0),
                'comparisonDurationMs': len(expected) * 1000 / RATE, 'sampleRate': RATE}
    raise ValueError('No informative real audio within the first two seconds; alignment was not verified.')


def _video_bitstream_sha(video):
    result = subprocess.check_output([_ffmpeg(), '-v', 'error', '-i', str(video), '-map', '0:v:0',
        '-c:v', 'copy', '-an', '-f', 'hash', '-hash', 'sha256', '-'], timeout=90)
    return result.decode('ascii').strip().split('=', 1)[-1].upper()


def _expected(episode):
    episode = Path(episode)
    cue = _read(episode / 'public/cue.json')
    if not cue.get('renderAudioFile'):
        return cue, None
    public = (episode / 'public').resolve()
    expected = (public / cue['renderAudioFile']).resolve()
    if not expected.is_relative_to(public) or not expected.is_file():
        raise ValueError('The declared render mix is missing or outside public.')
    return cue, expected


def _save(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def finalize(video, episode, start_frame=0, receipt=None):
    video, episode = Path(video), Path(episode)
    if isinstance(start_frame, bool) or not isinstance(start_frame, int) or start_frame < 0:
        raise ValueError('start_frame must be a nonnegative integer.')
    cue, expected = _expected(episode)
    if expected is None:
        return {'status': 'not-required', 'reason': 'Historical episode has no independent render mix.'}
    before_sha, expected_sha = sha(video), sha(expected)
    before = detect_alignment(video, expected, start_frame / cue.get('fps', 30))
    video_bits = _video_bitstream_sha(video)
    corrected = before['lagSamples'] > 0
    after = before
    if corrected:
        with tempfile.NamedTemporaryFile(suffix='.mp4', dir=video.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            subprocess.run([_ffmpeg(), '-v', 'error', '-xerror', '-i', str(video),
                '-itsoffset', f'{-before["lagSamples"] / RATE:.12f}', '-i', str(video),
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-movflags', '+faststart',
                '-y', str(temporary)], check=True, capture_output=True, timeout=90)
            after = detect_alignment(temporary, expected, start_frame / cue.get('fps', 30))
            if after['lagSamples'] > 1 or after['zeroLagCorrelation'] < MIN_CORRELATION:
                raise ValueError('Lossless AAC priming correction did not achieve zero-lag audio.')
            if _video_bitstream_sha(temporary) != video_bits:
                raise ValueError('Audio remux unexpectedly changed the video bitstream.')
            if sha(video) != before_sha or sha(expected) != expected_sha:
                raise ValueError('Video or expected mix changed during audio synchronization.')
            temporary.replace(video)
        finally:
            temporary.unlink(missing_ok=True)
    result = {'version': 1, 'status': 'passed', 'corrected': corrected, 'startFrame': start_frame,
              'beforeSha256': before_sha, 'afterSha256': sha(video), 'expectedMixSha256': expected_sha,
              'validatorSha256': sha(Path(__file__)), 'videoBitstreamSha256': video_bits,
              'videoBitstreamUnchanged': True, 'measuredBefore': before, 'measuredAfter': after,
              'remainingLagSamples': after['lagSamples'], 'zeroLagCorrelation': after['zeroLagCorrelation'],
              'method': 'Measured FFT correlation against declared real mix; timestamp-only remux, no re-encoding.'}
    _save(receipt or Path(str(video) + '.audio-sync.json'), result)
    return result


def validate_receipt(video, episode, receipt=None):
    try:
        cue, expected = _expected(episode)
        if expected is None:
            return []
        value = _read(receipt or Path(str(video) + '.audio-sync.json'))
        if value.get('status') != 'passed' or value.get('version') != 1:
            raise ValueError('Current render audio synchronization has not passed.')
        for key, actual in [('afterSha256', sha(video)), ('expectedMixSha256', sha(expected)),
                            ('validatorSha256', sha(Path(__file__)))]:
            if value.get(key) != actual:
                raise ValueError('Audio synchronization receipt is stale: ' + key)
        if (value.get('startFrame') != 0 or value.get('remainingLagSamples', 999) > 1 or
                value.get('remainingLagSamples', -1) < 0 or
                not isinstance(value.get('zeroLagCorrelation'), (int, float)) or
                not math.isfinite(value['zeroLagCorrelation']) or value['zeroLagCorrelation'] < MIN_CORRELATION or
                value.get('videoBitstreamUnchanged') is not True):
            raise ValueError('Final programme must have a verified zero-lag audio receipt from frame zero.')
    except (OSError, ValueError, KeyError, TypeError) as error:
        return ['Final audio synchronization failed: ' + str(error)]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', required=True)
    parser.add_argument('--episode', required=True)
    parser.add_argument('--receipt')
    parser.add_argument('--start-frame', type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(finalize(args.video, args.episode, args.start_frame, args.receipt), ensure_ascii=False))


if __name__ == '__main__':
    main()
