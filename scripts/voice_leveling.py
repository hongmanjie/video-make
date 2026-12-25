"""Bounded, constant per-chunk level matching; never changes pitch or timing."""
import array
import math
import statistics
import subprocess
from pathlib import Path


def speech_level(ffmpeg, path):
    data = subprocess.check_output([str(ffmpeg), '-v', 'error', '-i', str(path),
                                   '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
    samples = array.array('f'); samples.frombytes(data)
    levels = [20*math.log10(max(math.sqrt(sum(x*x for x in samples[i:i+480])/len(samples[i:i+480])), 1e-12))
              for i in range(0, len(samples), 480)]
    active = [x for x in levels if x > -38]
    if len(active) < 10:
        raise ValueError('Insufficient speech for per-chunk level matching: '+str(path))
    # Reject silence, breathing and soft tails from the measurement.
    gate = max(-38, max(active)-25)
    return statistics.median(x for x in active if x > gate)


def gain_plan(levels, maximum_db=3.0):
    if not levels or any(not math.isfinite(x) for x in levels):
        raise ValueError('Invalid/nonfinite chunk speech levels.')
    target = statistics.median(levels)
    return [max(-maximum_db, min(maximum_db, target-value)) for value in levels]


def match_chunks(ffmpeg, paths, adjustments=None):
    """Median match plus an optional, explicitly recorded per-chunk nudge.

    ``adjustments`` exists for a failed same-story seam: the policy allows a
    bounded constant gain per complete chunk (±3dB) and forbids seed/text/
    threshold changes. The applied gain stays clamped to the same ±3dB bound and
    both the median gain and the nudge are recorded.
    """
    adjustments = adjustments or {}
    if not isinstance(adjustments, dict):
        raise ValueError('Chunk level adjustments must be a mapping of chunkId to dB.')
    levels = [speech_level(ffmpeg, path) for path in paths]
    gains = gain_plan(levels)
    records = []
    for path, level, gain in zip(paths, levels, gains, strict=True):
        chunk_id = Path(path).stem
        try:
            adjust = float(adjustments.get(chunk_id, 0.0))
        except (TypeError, ValueError):
            raise ValueError(f'Chunk level adjustment for {chunk_id} must be finite dB.')
        if not math.isfinite(adjust) or abs(adjust) > 3.0:
            raise ValueError(f'Chunk level adjustment for {chunk_id} must stay within ±3dB.')
        applied = max(-3.0, min(3.0, gain + adjust))
        temp = Path(path).with_suffix('.level.tmp.wav')
        subprocess.run([str(ffmpeg), '-v', 'error', '-y', '-i', str(path), '-af',
                        f'volume={applied:.9f}dB', '-c:a', 'pcm_s16le', str(temp)], check=True)
        temp.replace(path)
        records.append({'chunkId':chunk_id, 'speechLevelDb':round(level,3), 'gainDb':round(gain,3),
                        'adjustDb':round(adjust,3), 'appliedGainDb':round(applied,3)})
    return {'method':'bounded-constant-chunk-gain', 'maxGainDb':3.0, 'records':records,
            'adjustments':{k:round(float(v),3) for k,v in adjustments.items()},
            'note':'Constant gain preserves within-chunk prosody and timing; final normalization and peak protection follow.'}
