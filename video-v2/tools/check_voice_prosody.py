"""Find unusually high starts in VoxCPM2 takes, before any final audio mixing."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

RATE = 24_000
HOP = 240
HEAD_SECONDS = 1.2
SCOPE_SECONDS = 3.0
MIN_PEER_SEMITONES = 3.0
MIN_LOCAL_SEMITONES = 3.0
OPENING_PITCH_LIMIT = 3.0


def measure(path):
    audio, source_rate = sf.read(path, stop=round(SCOPE_SECONDS * sf.info(path).samplerate), dtype='float32', always_2d=True)
    audio = librosa.resample(audio.mean(axis=1), orig_sr=source_rate, target_sr=RATE)
    missing = {'onsetP95Hz': None, 'onsetSustainedHz': None, 'onsetOffsetMs': None, 'laterMedianHz': None}
    if len(audio) < RATE // 2:
        return missing
    f0, voiced, probability = librosa.pyin(
        audio, fmin=105, fmax=575, sr=RATE, frame_length=1024, hop_length=HOP,
    )
    times = np.arange(len(f0)) * HOP / RATE
    valid = voiced & np.isfinite(f0) & (probability >= .35)
    if not np.any(valid):
        return missing
    start = times[np.flatnonzero(valid)[0]]
    head = valid & (times < start + HEAD_SECONDS)
    later = valid & (times >= start + HEAD_SECONDS + .15)
    # Keep only groups with enough voiced frames to distinguish a short rise
    # from one spurious octave or an isolated consonant.
    sustained = []
    for at in np.arange(start, start + HEAD_SECONDS - .12, .06):
        window = f0[head & (times >= at) & (times < at + .18)]
        if len(window) >= 11:
            sustained.append((float(np.median(window)), at))
    peak, at = max(sustained, default=(None, None), key=lambda item: item[0])
    return {'onsetP95Hz': round(float(np.quantile(f0[head], .95)), 1),
            'onsetSustainedHz': None if peak is None else round(peak, 1),
            'onsetOffsetMs': None if at is None else round(at * 1000),
            'laterMedianHz': round(float(np.median(f0[later])), 1) if np.sum(later) >= 18 else None}


def can_compare(row, rows):
    return (row['onsetSustainedHz'] is not None and row['laterMedianHz'] is not None
            and sum(other is not row and other['onsetSustainedHz'] is not None for other in rows) >= 2)


def voiced_pitch(audio, source_rate):
    if len(audio) < source_rate // 2:
        return np.array([])
    mono = librosa.resample(audio.mean(axis=1), orig_sr=source_rate, target_sr=RATE)
    pitch, voiced, probability = librosa.pyin(mono, fmin=105, fmax=575,
                                             sr=RATE, frame_length=2048, hop_length=HOP)
    # The Viterbi voicing mask already removes unvoiced frames. A .20
    # probability floor keeps typical short syllables in the span median.
    return pitch[voiced & np.isfinite(pitch) & (probability >= .20)]


def measure_opening(path, start_ms, end_ms):
    result = {'startMs': start_ms, 'endMs': end_ms, 'limitSemitones': OPENING_PITCH_LIMIT}
    with sf.SoundFile(path) as audio:
        rate = audio.samplerate
        start, end = round(start_ms * rate / 1000), min(len(audio), round(end_ms * rate / 1000))
        if len(audio) - end < rate:
            return {**result, 'status': 'no-comparable-body'}
        audio.seek(start)
        head = voiced_pitch(audio.read(end - start, dtype='float32', always_2d=True), rate)
        # Sample the body throughout the track, independent of model group boundaries.
        window = min(rate * 3, len(audio) - end)
        starts = np.linspace(end, len(audio) - window, 3, dtype=int) if len(audio) - end >= 2 * window else [end]
        body = []
        for at in starts:
            audio.seek(int(at))
            body.append(voiced_pitch(audio.read(window, dtype='float32', always_2d=True), rate))
    body = np.concatenate(body)
    result.update(openingVoicedFrames=len(head), bodyVoicedFrames=len(body))
    if min(len(head), len(body)) < 25:
        return {**result, 'status': 'insufficient-voiced-coverage'}
    first, reference = float(np.median(head)), float(np.median(body))
    delta = 12 * math.log2(first / reference)
    return {**result, 'openingMedianHz': round(first, 2), 'bodyMedianHz': round(reference, 2),
            'deltaSemitones': round(delta, 2), 'status': 'review' if delta >= OPENING_PITCH_LIMIT else 'measured'}


def outliers(rows):
    flags = []
    for row in rows:
        peak, local = row['onsetSustainedHz'], row['laterMedianHz']
        peers = [other['onsetSustainedHz'] for other in rows if other is not row and other['onsetSustainedHz']]
        if not can_compare(row, rows):
            continue
        peer = float(np.median(peers))
        peer_delta, local_delta = (12 * float(np.log2(peak / baseline)) for baseline in (peer, local))
        if peer_delta >= MIN_PEER_SEMITONES and local_delta >= MIN_LOCAL_SEMITONES:
            flags.append({**row, 'peerOnsetMedianHz': round(peer, 1),
                          'onsetVsPeersSemitones': round(peer_delta, 2),
                          'onsetVsLaterSemitones': round(local_delta, 2)})
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chunks', required=True, type=Path)
    parser.add_argument('--raw-dir', required=True, type=Path)
    parser.add_argument('--analysis', type=Path, help='Bind the matching final narration chunk time ranges.')
    parser.add_argument('--audio', type=Path, help='Final unmixed narration for an aligned opening pitch comparison.')
    parser.add_argument('--boundary', type=Path)
    parser.add_argument('--opening-sentence-count', type=int)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    manifest_bytes = args.chunks.read_bytes()
    manifest = json.loads(manifest_bytes.decode('utf-8-sig'))
    analysis_bytes = args.analysis.read_bytes() if args.analysis else None
    analysis = json.loads(analysis_bytes.decode('utf-8-sig')) if analysis_bytes else {}
    timing = {item['chunkId']: item for item in analysis.get('chunkBoundaries', [])}
    rows = []
    for chunk in manifest['chunks']:
        chunk_id = chunk['chunkId']
        path = args.raw_dir / f'{chunk_id}.wav'
        facts = measure(path)
        row = {'chunkId': chunk_id, 'charCount': chunk['charCount'], 'sentenceIndexes': chunk.get('sentenceIndexes', []),
               'rawSha256': hashlib.sha256(path.read_bytes()).hexdigest(), **facts}
        if chunk_id in timing:
            row.update({key: timing[chunk_id][key] for key in ('startMs', 'endMs')})
        rows.append(row)
    flags = outliers(rows)
    comparable = [item['chunkId'] for item in rows if can_compare(item, rows)]
    status = 'review' if flags else 'no-onset-outlier' if len(comparable) == len(rows) and comparable else 'insufficient-voiced-coverage'
    payload = {'version': 2, 'status': status, 'comparableOnsets': comparable,
               'chunksSha256': hashlib.sha256(manifest_bytes).hexdigest(),
               'analysisSha256': hashlib.sha256(analysis_bytes).hexdigest() if analysis_bytes else None,
               'chunks': rows, 'flaggedOnsets': flags,
               'note': 'Acoustic triage only. Review the preceding sentence and this complete sentence at the reported join before using the take.'}
    if any(value is not None for value in (args.audio, args.boundary, args.opening_sentence_count)):
        if not args.audio or not args.boundary or not args.opening_sentence_count:
            parser.error('--audio, --boundary and --opening-sentence-count are used together')
        boundary_bytes = args.boundary.read_bytes()
        boundary = json.loads(boundary_bytes.decode('utf-8-sig'))
        sentences = boundary['sentences']
        if not 1 <= args.opening_sentence_count <= len(sentences):
            raise ValueError('Opening comparison needs the aligned opening sentences.')
        audio_digest = hashlib.sha256(args.audio.read_bytes()).hexdigest().upper()
        if boundary['audioSha256'].upper() != audio_digest:
            raise ValueError('Opening pitch requires timing for this narration.')
        payload['openingPitch'] = {
            **measure_opening(args.audio, sentences[0]['startMs'], sentences[args.opening_sentence_count - 1]['endMs']),
            'audioSha256': audio_digest, 'boundarySha256': hashlib.sha256(boundary_bytes).hexdigest().upper(),
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(args.output), 'status': payload['status'],
                      'flagged': [row['chunkId'] for row in flags]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
