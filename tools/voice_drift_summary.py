"""Whole-chunk drift diagnostics, independent of GPU/audio libraries."""
import math


def summarize(rows, pitch_limit=4.0, rms_limit=3.5, brightness_limit=350.0):
    comparisons = []
    warnings = []
    for index, left in enumerate(rows):
        for right in rows[index + 1:]:
            a, b = left['acoustics'], right['acoustics']
            pitch = (12 * math.log2(b['f0MedianHz'] / a['f0MedianHz'])
                     if a.get('f0MedianHz') and b.get('f0MedianHz') else None)
            rms = b['rmsDbMedian'] - a['rmsDbMedian'] if all(v.get('rmsDbMedian') is not None for v in (a,b)) else None
            brightness = b['spectralCentroidHzMedian'] - a['spectralCentroidHzMedian'] if all(v.get('spectralCentroidHzMedian') is not None for v in (a,b)) else None
            pair = {'fromChunk':left['chunkId'],'toChunk':right['chunkId'],
                    'pitchDeltaSemitones':round(pitch,2) if pitch is not None else None,
                    'rmsDeltaDb':round(rms,2) if rms is not None else None,
                    'brightnessDeltaHz':round(brightness,2) if brightness is not None else None}
            comparisons.append(pair)
            if any(value is not None and abs(value)>limit for value,limit in
                   ((pitch,pitch_limit),(rms,rms_limit),(brightness,brightness_limit))):
                warnings.append(f"{left['chunkId']} -> {right['chunkId']}: inspect whole-chunk delivery drift; do not assume a passed seam means stable delivery.")
    return {'chunks':rows,'comparisons':comparisons,'warnings':warnings,
            'scope':'Final-audio whole-chunk measurements. Advisory: phonetic content affects these metrics; this is not subjective listening or an additional release threshold.'}
