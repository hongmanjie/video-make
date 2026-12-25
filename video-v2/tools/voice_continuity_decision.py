"""Classify measured pitch without treating intonation as speaker identity."""
import math

POLICY = 'speaker-and-context-v1'


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def pitch_delta(before, after):
    if not all(number(v) and v > 0 for v in (before, after)):
        return None
    return round(12 * math.log2(after / before), 2)


def speaker_problems(left, right, limits):
    problems = []
    for row in (left, right):
        for field, threshold in [('referenceSimilarity','minReferenceSimilarity'),
                ('auditionSimilarity','minAuditionSimilarity'),('identityMargin','minIdentityMargin')]:
            value = row.get(field)
            if not number(value) or value < limits[threshold]:
                problems.append(f"{row.get('chunkId', 'missing chunk')}: {field} is below its floor or unavailable")
    seam = right.get('seamSimilarity')
    if not number(seam) or seam < limits['minAdjacentSimilarity']:
        problems.append('seam speaker identity is below its floor or unavailable')
    return problems


def assess_pitch(local_delta, left, right, whole_left, whole_right, limits):
    """Existing identity gates remain independent hard checks in the caller.

    A pitch warning is allowed only with positive speaker evidence and valid,
    stable whole-chunk pitch. No threshold or waveform is changed here.
    """
    problems = speaker_problems(left, right, limits)
    whole_delta = pitch_delta(whole_left.get('f0MedianHz'), whole_right.get('f0MedianHz'))
    result = {'localDeltaSemitones':local_delta, 'wholeChunkDeltaSemitones':whole_delta,
              'speakerEvidencePassed':not problems, 'speakerEvidenceProblems':problems,
              'classification':'within-pitch-range', 'errors':[], 'warnings':[]}
    if not number(local_delta):
        result['classification'] = 'insufficient-pitch-evidence'
        result['errors'].append('Pitch could not be measured; retain the failure and inspect the source audio, without changing voice parameters.')
    elif abs(local_delta) <= limits['maxF0DeltaSemitones']:
        pass
    elif problems:
        result['classification'] = 'speaker-evidence-failed'
        result['errors'].append('Pitch exceeds its alert line and speaker evidence is weak/incomplete; keep the existing identity failure for review. Do not pitch-shift or loosen thresholds.')
    elif whole_delta is None:
        result['classification'] = 'insufficient-whole-chunk-evidence'
        result['errors'].append('Pitch exceeds its alert line without measurable whole-chunk context; inspect the original full chunks. Do not modify TTS parameters.')
    elif abs(whole_delta) > limits['maxF0DeltaSemitones']:
        result['classification'] = 'persistent-delivery-change'
        result['errors'].append('Both local and whole-chunk pitch changed beyond the existing alert line; review the sustained delivery change with the approved voice parameters.')
    else:
        result['classification'] = 'prosody-advisory'
        result['warnings'].append('Local pitch exceeds its alert line, but speaker checks passed and whole-chunk pitch is stable: prosody advisory only. This is not a subjective listening approval and must not trigger pitch shifting or parameter tuning.')
    return result


def narration_intervals(boundary, original_regions):
    """Whole-chunk context must exclude declared original footage voices."""
    intervals = [list(row) for row in (boundary.get('spans') or [[boundary.get('startMs',0),boundary['endMs']]])]
    for region in original_regions:
        start, end = region['startMs'], region['endMs']
        cleaned = []
        for left, right in intervals:
            if end <= left or start >= right:
                cleaned.append([left,right])
            else:
                if left < start: cleaned.append([left,start])
                if end < right: cleaned.append([end,right])
        intervals = cleaned
    return intervals


def report_errors(report):
    """Recompute the classification from the recorded measurements, not a flag."""
    errors = []
    if report.get('continuityPolicy') != 'robust-v2' or report.get('decisionPolicy') != POLICY:
        return ['Re-run continuity with the current speaker/context decision policy; do not relabel an old report.']
    chunks = {row['chunkId']:row for row in report.get('chunks',[])}
    whole = {row['chunkId']:row.get('acoustics',{}) for row in report.get('wholeChunkDrift',{}).get('chunks',[])}
    for boundary in report.get('boundaries',[]):
        if boundary.get('skippedDeclaredOriginalAudio'):
            continue
        left, right = boundary.get('fromChunk'), boundary.get('toChunk')
        local = pitch_delta((boundary.get('before') or {}).get('f0MedianHz'),
                            (boundary.get('after') or {}).get('f0MedianHz'))
        if not number(local) or boundary.get('f0DeltaSemitones') != local:
            errors.append(f'{left}->{right}: missing or inconsistent measured pitch delta.')
        expected = assess_pitch(local,chunks.get(left,{}),chunks.get(right,{}),
                                whole.get(left,{}),whole.get(right,{}),report['thresholds'])
        if boundary.get('pitchAssessment') != expected:
            errors.append(f'{left}->{right}: missing/stale pitch assessment; recompute actual checks, do not edit a passed flag.')
        errors.extend(f'{left}->{right}: {message}' for message in expected['errors'])
    return errors
