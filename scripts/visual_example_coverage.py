"""Bind concrete narrated examples to the actual selected and rendered media.

This validates declared selection and measured timing. Semantic truth and final
readability still require inspection of the real source and phone-size frames.
"""
from pathlib import Path
import hashlib
import json

PRESENTATIONS = {'original-video', 'interaction-recording', 'answer-scroll', 'result-still', 'proof-still'}
VIDEO = {'.mp4', '.webm', '.mov', '.m4v'}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().lower()


def inside(root, rel):
    p = (root / str(rel)).resolve()
    if not rel or Path(str(rel)).is_absolute() or not p.is_relative_to(root.resolve()) or not p.is_file():
        raise ValueError(f'missing local file {rel!r}')
    return p


def rendered_shots(timeline):
    """Use the actual topic shots or the daily renderer's timed cue selection."""
    if 'visualShots' in timeline:
        return timeline.get('visualShots') or []
    result = []
    for cue in timeline.get('cues', []):
        start, end = cue.get('startMs'), cue.get('endMs')
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            continue
        visuals = cue.get('visuals') or []
        cuts = {start, end}
        for visual in visuals:
            for k in ('startMs', 'endMs'):
                t = visual.get(k)
                if isinstance(t, (int, float)) and start < t < end:
                    cuts.add(t)
        boundaries = sorted(cuts)
        for left, right in zip(boundaries, boundaries[1:]):
            selected = next((v for v in visuals if v.get('startMs', 1e20) <= left < v.get('endMs', -1)), {})
            media = selected.get('media') or cue.get('videoMedia') or cue.get('evidence') or {}
            result.append({'startMs': left, 'endMs': right, 'media': media})
    return result


def coverage(episode, cues, segments, timeline=None):
    errors, required, selections = [], {}, {}
    all_cues = {str(c.get('id')): c for c in cues}
    for c in cues:
        for obligation in c.get('visualExamples') or []:
            key = (str(c.get('id')), str(obligation.get('id', '')))
            if not key[1] or not str(obligation.get('anchorText', '')).strip() or key in required:
                errors.append(f'{key[0]}: concrete examples need unique id and an actual narration anchorText.')
            else:
                required[key] = obligation
    for segment in segments:
        ids = segment.get('cueIds') or []
        if segment.get('intent') == 'demonstration' and not any(cid in ids for cid, _ in required):
            errors.append(f'{ids}: declare the concrete visualExamples/viewing goal in the cue; related footage alone is insufficient.')
        for e in segment.get('examples') or []:
            key = (str(e.get('cueId')), str(e.get('id')))
            prefix = f'{key[0]} / {key[1]}'
            if key not in required or key[0] not in ids or key in selections:
                errors.append(f'{prefix}: example is unknown, duplicated or outside its paragraph.'); continue
            selections[key] = e
            try:
                if e.get('anchorText') != required[key]['anchorText']:
                    raise ValueError('anchorText differs from the actual narrated example')
                mode = e.get('presentation')
                if mode not in PRESENTATIONS or not str(e.get('reason', '')).strip():
                    raise ValueError('choose an actual presentation and explain what the viewer sees')
                asset = inside(episode / 'public', e.get('asset'))
                h = digest(asset)
                if str(e.get('assetSha256', '')).lower() != h:
                    raise ValueError('source pixels changed; update selection, inspect affected frames and rebuild')
                matches = []
                c = all_cues[key[0]]
                for visual in c.get('visuals') or [c]:
                    m = visual.get('media') or c.get('videoMedia') or c.get('evidence') or {}
                    if (m.get('asset') == e.get('asset') and key[1] in (m.get('exampleIds') or []) and
                        (not e.get('shotId') or visual.get('id') == e['shotId'])):
                        matches.append(m)
                if not matches:
                    raise ValueError('this example has no corresponding in-video shot; replace the mismatched media')
                if any(m.get('purpose') != 'evidence' for m in matches):
                    raise ValueError('generic context footage cannot stand in for this named example')
                if any(m.get('captureUrl') != e.get('sourceUrl') for m in matches):
                    raise ValueError('the actual shot and selected source URL differ')
                video = asset.suffix.lower() in VIDEO
                if video != (mode in {'original-video', 'interaction-recording', 'answer-scroll'}):
                    raise ValueError('presentation differs from the actual media file type')
                r = json.loads(inside(episode, e.get('receiptFile')).read_text(encoding='utf-8-sig'))
                if str(r.get('sha256', '')).lower() != h or r.get('sourceUrl') != e.get('sourceUrl'):
                    raise ValueError('acquisition/capture receipt does not bind this actual asset and source')
                if mode == 'original-video' and r.get('status') not in {'downloaded', 'user-provided'}:
                    raise ValueError('original video needs its completed original-media receipt')
                if mode in {'interaction-recording', 'answer-scroll'}:
                    if r.get('status') != 'recorded' or r.get('captureMethod') != 'screen-recording' or r.get('capturedFrameCount', 0) < 2:
                        raise ValueError('recording lacks real source frames/actions')
                    actions = r.get('actions') or []
                    if mode == 'interaction-recording' and not any(a.get('type') in {'click', 'drag', 'press'} and a.get('moduleChanged') for a in actions):
                        raise ValueError('functional demo needs a real input and changed result')
                    if mode == 'answer-scroll' and not any(a.get('type') == 'scroll' and abs(a.get('scrollDelta', 0)) > 2 for a in actions):
                        raise ValueError('answer scroll needs movement of the actual answer container')
                    archive = r.get('sourceArchive')
                    if archive:
                        if mode != 'answer-scroll' or archive.get('demonstratesFunction') is not False:
                            raise ValueError('an archived answer layout cannot represent functional interaction')
                        def bound_file(value):
                            p = Path(value)
                            p = (p if p.is_absolute() else episode/p).resolve()
                            if not p.is_relative_to(episode.resolve()) or not p.is_file():
                                raise ValueError('source archive file is missing or outside the episode')
                            return p
                        for file_key,hash_key in [('receiptFile','receiptSha256'),
                                ('sourceSnapshotFile','sourceSnapshotSha256'),('archiveFile','archiveSha256')]:
                            if digest(bound_file(archive[file_key])) != str(archive[hash_key]).lower():
                                raise ValueError('source archive changed; keep the original snapshot and repair only its affected capture')
                if not video and r.get('status') not in {'captured', 'user-provided'}:
                    raise ValueError('still needs its actual screenshot/crop receipt; no failed-video requirement')
            except (ValueError, OSError, TypeError, KeyError, AttributeError, json.JSONDecodeError) as exc:
                errors.append(f'{prefix}: {exc}. Repair only this selection, then timeline:build and visual:story.')
    for cue_id, example_id in required.keys() - selections.keys():
        errors.append(f'{cue_id} / {example_id}: missing matching visual. Select the same example as video, real recording or readable result still; do not reuse a different example.')
    if timeline is not None:
        timed_cues = {str(c.get('id')): c for c in timeline.get('cues', [])}
        rendered = rendered_shots(timeline)
        for key, e in selections.items():
            c = timed_cues.get(key[0], {})
            aligned = next((x for x in c.get('visualExamples', []) if x.get('id') == key[1]), {})
            t = aligned.get('startMs')
            if not isinstance(t, (int, float)):
                errors.append(f'{key[0]} / {key[1]}: no measured anchor time. Run timeline:build from the existing audio alignment.'); continue
            # Global frame rounding permits only the unavoidable single-frame
            # boundary difference, never an editorial half-second mismatch.
            matches = [s for s in rendered if (s.get('media') or {}).get('asset') == e.get('asset') and
                       key[1] in ((s.get('media') or {}).get('exampleIds') or []) and
                       s.get('startMs', 1e20) - 34 <= t < s.get('endMs', -1) + 34]
            if not matches:
                errors.append(f'{key[0]} / {key[1]} at {t}ms: corresponding media is absent when this example is spoken. Cut at its actual anchorText and rebuild.')
            if e.get('holdToCueEnd') and matches:
                end = c.get('endMs', t)
                intervals = sorted((s['startMs'], s['endMs']) for s in rendered if
                                   key[1] in ((s.get('media') or {}).get('exampleIds') or []))
                cursor = t
                for left, right in intervals:
                    if left <= cursor + 34 and right > cursor:
                        cursor = right
                if cursor + 34 < end:
                    errors.append(f'{key[0]} / {key[1]}: source ends at {cursor}ms before narration ends at {end}ms. Use available corresponding footage through the sentence, or declare a corresponding result shot; never loop/freeze unrelated footage.')
    return errors
