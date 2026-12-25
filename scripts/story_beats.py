"""Place reactions, progressive labels and sound accents on measured narration."""
import json
import math
from pathlib import Path
import re
import wave

from story_sounds import (ACTION_SOUNDS, REFERENCE_ACTION_SOUNDS, EDITORIAL_SOUNDS, EDITORIAL_OPENING_ASSET,
                          LENGTH_MS, asset_files as sound_files, sound_events)
from media_stage import EDITORIAL_PRESENTATION

PLAN = 'data/story_beats.json'
FIELD = 'storyBeats'
REACTION_REVIEW_POLICY = 'library-review-v1'
EVIDENCE_ACTION_SOUNDS = {
    **ACTION_SOUNDS,
    'image-switch': ACTION_SOUNDS['section-cut'],
    'video-evidence-enter': ACTION_SOUNDS['snap-enter'],
    'post-push-settle': ACTION_SOUNDS['mark-settle'],
}
TEXT_ACTION_SOUNDS = {
    ACTION_SOUNDS['selection-settle']: {'selection-settle'},
    ACTION_SOUNDS['mark-settle']: {'mark-settle', 'focus-settle'},
    ACTION_SOUNDS['text-lift']: {'text-lift'},
    REFERENCE_ACTION_SOUNDS['text-lift']: {'text-lift'},
    ACTION_SOUNDS['attachment-open']: {'attachment-open'},
    EDITORIAL_SOUNDS['selection-start']: {'selection-start', 'mark-start', 'read-drag'},
    EDITORIAL_SOUNDS['text-lift']: {'text-lift'},
    EDITORIAL_SOUNDS['attachment-open']: {'attachment-open'},
}


def _plan_data(episode):
    path = episode / PLAN
    if not path.is_file():
        return {'version': 1, 'beats': []}
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('beats'), list):
        raise ValueError(f'{PLAN} requires version=1 and a beats list.')
    if any(not isinstance(beat, dict) for beat in data['beats']):
        raise ValueError('Each story beat must be an object.')
    return data


def _plan(episode):
    return _plan_data(episode)['beats']


def review_reaction(episode, plan, sentences, policy):
    if policy is None:
        return
    if policy != REACTION_REVIEW_POLICY:
        raise ValueError('Use the current reaction library review policy from the episode scaffold.')
    review = plan.get('reactionReview')
    prefix = f'{PLAN} reactionReview: '
    query = review.get('query') if isinstance(review, dict) else None
    if not isinstance(query, str) or not query.strip():
        raise ValueError(prefix + 'search the meme library using actual topic and scene terms; record the query.')
    candidates = review.get('candidateIds')
    if (not isinstance(candidates, list) or
            any(not isinstance(c, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', c) for c in candidates)):
        raise ValueError(prefix + 'record the relevant catalog IDs (or [] for no match).')
    reason = review.get('reason')
    if not isinstance(reason, str) or len(reason.strip()) < 12:
        raise ValueError(prefix + 'explain why the clip helps this passage, or what makes it unsuitable there.')
    reactions = [beat for beat in plan['beats'] if beat.get('kind') == 'reaction']
    if review.get('decision') == 'use':
        matches = [beat for beat in reactions if beat.get('id') == review.get('beatId')]
        if len(matches) != 1 or not isinstance(matches[0].get('motion'), dict):
            raise ValueError(prefix + 'link the selected clip to its actual motion reaction beatId.')
        from prepare_reaction_clip import read_motion
        row = read_motion(episode, matches[0]['motion'].get('asset'), require_bilibili=True)
        entry = row.get('memeLibrary') or {}
        if entry and entry.get('id') not in candidates:
            raise ValueError(prefix + 'include the imported library ID in candidateIds.')
    elif review.get('decision') == 'skip' and not reactions:
        from align_voiceover import normalized
        point = review.get('consideredAt')
        if not isinstance(point, dict) or type(point.get('sentenceNumber')) is not int:
            raise ValueError(prefix + 'point to the actual opening or transition you considered (consideredAt).')
        number = point['sentenceNumber']
        text = point.get('text')
        phrase = normalized(text) if isinstance(text, str) else ''
        if not (1 <= number <= len(sentences) and phrase and phrase in normalized(sentences[number - 1])):
            raise ValueError(prefix + 'consideredAt.text must match the stated narration sentence.')
    else:
        raise ValueError(prefix + 'choose use with the real beat or skip with the actual attempted placement and reason.')


def _asset(episode, relative):
    if not isinstance(relative, str) or not re.fullmatch(r'editorial/[^/\\:]+\.(png|jpe?g|webp)', relative, re.I):
        raise ValueError('Reaction images must use public/editorial/<file>.png, .jpg or .webp.')
    folder = (episode / 'public/editorial').resolve()
    path = (episode / 'public' / relative).resolve()
    if not path.is_relative_to(folder) or not folder.is_relative_to(episode.resolve()) or not path.is_file():
        raise ValueError(f'Reaction image missing or outside the episode: {relative}')
    return path


def input_files(episode, *, include_catalog=False):
    plan = episode / PLAN
    if not plan.is_file():
        return []
    from prepare_reaction_clip import paths, read_motion
    files = {plan}
    for beat in _plan(episode):
        presets = [beat.get('sound')]
        if beat.get('kind') == 'labels':
            presets.extend(row.get('sound') for row in (beat.get('items') or []) if isinstance(row, dict))
        if include_catalog:
            files.update(sound_files(preset for preset in presets if isinstance(preset, str)))
        if 'asset' in beat:
            files.add(_asset(episode, beat['asset']))
        if 'motion' in beat:
            if not isinstance(beat['motion'], dict):
                raise ValueError('Use motion={asset,trimStartMs?} for a registered clip.')
            relative = beat['motion'].get('asset')
            files.update(paths(episode, relative))
            registered = read_motion(episode, relative)
            if registered.get('bilibili'):
                acquisition = episode / registered['acquisitionReceipt']
                original = json.loads(acquisition.read_text(encoding='utf-8-sig'))['file']
                files.update((acquisition, episode/original))
    return [plan, *sorted(files - {plan})]


def _text(value, field, limit=None):
    if not isinstance(value, str) or not value.strip() or '\n' in value or '\r' in value:
        raise ValueError(f'{field} needs text on one line.')
    value = value.strip()
    if limit and len(value) > limit:
        raise ValueError(f'{field} may contain at most {limit} characters.')
    return value


def _int(value, field, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{field} must be an integer in {low}..{high}.')
    return value


def _frames(at, fps):
    return math.ceil(at * fps / 1000 - 1e-8)


def _shot_frame(at, fps):
    return math.floor(at * fps / 1000 + .5)


def _text_mark(mark, media):
    return (mark.get('targetKind') == 'text-line' or (not mark.get('targetKind') and mark.get('targetText')
            and media.get('contentKind') == 'text'))


def evidence_entry_action(previous, shot, motion, fps, public):
    if not previous or abs(previous['endMs'] - shot['startMs']) > 1000 / fps:
        return None
    incoming, outgoing = shot.get('media') or {}, previous.get('media') or {}
    if not outgoing.get('asset') or not incoming.get('asset') or incoming.get('attachmentReveal'):
        return None
    if any(row['id'] == shot['id'] and row['preset'] == 'attachment-reveal-v1'
           for row in motion.get('imageTransitions', [])):
        return None
    if incoming['asset'] == outgoing['asset']:
        return None
    if incoming.get('kind') == 'image':
        from source_focus import lineage
        def root_asset(media):
            crop = lineage(media,public) or {}
            return crop.get('derivedFromAsset') or crop.get('sourceAsset') or media['asset']

        if root_asset(incoming) != root_asset(outgoing) and not any(
                row['id'] == shot['id'] for row in motion.get('focusTransitions', [])):
            return 'image-switch'
    if (incoming.get('kind') == 'video' and incoming.get('purpose') == 'evidence' and
            incoming.get('videoSync') and not incoming.get('resumeFrom')):
        return 'video-evidence-enter'
    return None


def _visual_only(media):
    return (media.get('purpose') == 'illustration' and media.get('contentKind') in ('visual', 'video')
            and (media.get('readability') or {}).get('mode') not in ('text', 'mixed', 'chart', 'table')
            and not any(media.get(key) for key in ('callouts', 'textSelection', 'scroll', 'videoSync',
                                                  'translationOverlay', 'viewerTextTreatment')))


def _has_stage_space(start, end, shots, timeline, fps):
    covered = start
    for shot in shots:
        left, right = (_shot_frame(shot[key], fps) for key in ('startMs', 'endMs'))
        if left >= end or right <= start:
            continue
        media = shot.get('media') or {}
        if left > covered or not _visual_only(media) or media.get('stageFill') == 'width':
            return False
        covered = max(covered, right)
    transitions = (timeline.get('accountMotionPolicy') or {}).get('imageTransitions') or []
    return covered >= end and not any(
        _shot_frame(p['startMs'], fps) < end and _frames(p['startMs'] + p['durationMs'], fps) > start
        for p in transitions)


def resolve(episode, timeline, sentences, timings, *, reaction_policy=None, reaction_review_policy=None, sound_report=None):
    from align_voiceover import normalized, normalized_with_spans
    from bilibili_reaction import POLICY as BILIBILI_ONLY
    from aa_score_focus import check_coverage, resolve_targets

    plan = _plan_data(episode)
    review_reaction(episode, plan, sentences, reaction_review_policy)
    beats = plan['beats']
    directed = timeline.get('readingDirectorVersion') == 1
    if directed:
        from reading_effects import card_plan, focus_lifts, overlap
        beats = [*beats, *card_plan(timeline.get('visualShots', []))]
    automatic = timeline.get('editorialSoundPolicyVersion') == 1
    fixed_stage = timeline.get('presentationVersion', 1) >= 5
    if not beats and not automatic and not fixed_stage:
        return []
    if timeline.get('presentationVersion', 1) < 2:
        raise ValueError('Story beats require the topic stage (presentationVersion 2 or later).')
    if reaction_policy not in (None, BILIBILI_ONLY):
        raise ValueError('Use the current Bilibili reaction source policy.')
    fps = timeline['fps']
    content_end = _shot_frame(timeline.get('contentDurationMs', timeline['audioDurationMs']), fps)
    shots = timeline.get('visualShots') or []
    regions = timeline.get('sourceInserts') or []
    from text_selection import X_VIEWPORT_PRESET, row_action_ms, spans, timing_factor
    text_runs = spans(shots, fps, timeline.get('editorialMotionVersion') == 1)
    offsets, script = [0], [normalized(s) for s in sentences]
    for sentence in script:
        offsets.append(offsets[-1] + len(sentence))
    if beats and (not isinstance(timings, list) or not offsets[-1] or len(timings) != offsets[-1]):
        raise ValueError('Story beats need character timings for the final aligned narration.')

    def frame_for_narration(at, edge):
        at += sum(r['durationMs'] for r in regions if r['cutNarrationMs'] < at or
                  (edge == 'start' and r['cutNarrationMs'] == at))
        return _frames(at, fps)

    def anchor(spec, fragment=None):
        if not isinstance(spec, dict):
            raise ValueError('Use at={sentenceNumber,text,edge?} with a real narration phrase.')
        index = _int(spec.get('sentenceNumber'), 'sentenceNumber', 1, len(script)) - 1
        phrase = normalized(_text(spec.get('text'), 'Anchor text'))
        edge = spec.get('edge', 'start')
        if edge not in ('start', 'end'):
            raise ValueError('Anchor edge must be start or end.')
        locations = [m.start() for m in re.finditer('(?=' + re.escape(phrase) + ')', script[index])] if phrase else []
        if len(locations) != 1:
            raise ValueError(f'Anchor {spec["text"]!r} must occur once in sentence {index + 1}.')
        first = offsets[index] + locations[0]
        last = first + len(phrase) - 1
        if fragment:
            _, spans = normalized_with_spans(spec['text'])
            subset = [i for i, (a, b) in enumerate(spans) if a < fragment[1] and b > fragment[0]]
            last = first + subset[-1]
            first += subset[0]
        start, end = timings[first]['startMs'], timings[last]['endMs']
        if not 0 <= start < end:
            raise ValueError(f'Anchor {spec["text"]!r} has no measured span.')
        at = start if edge == 'start' else end
        return frame_for_narration(at, edge)

    def stable_view(start, expected=None):
        fields = ('asset', 'kind', 'imageWidth', 'imageHeight', 'fit', 'focus', 'scroll',
                  'textSelection', 'viewerTextTreatment', 'callouts')
        covered = start
        current = expected
        for shot in shots:
            left, right = (_shot_frame(shot[k], fps) for k in ('startMs', 'endMs'))
            if right <= covered:
                continue
            media = shot.get('media') or {}
            if left > covered or not media.get('asset'):
                break
            if current is None:
                current = media
            if any(media.get(k) != current.get(k) for k in fields):
                break
            covered = right
        return covered

    def transition_overlaps(start, end):
        if directed and any(overlap(s['readingMoves'],start,end) for s in shots
                            if s.get('readingMoves') and s['readingMoves'][0]['id']==s['id']):
            return True
        if directed:
            for run in text_runs:
                left, right = run['startFrame'],run['endFrame']
                if end <= left or start >= right:
                    continue
                plan = run['plan']
                factor = timing_factor(plan,(right-left)*1000/fps)
                windows = [(plan['cameraStartMs'],plan['cameraDurationMs'])]
                windows.extend((r['startMs'],r['durationMs']) for r in plan['selections'])
                if any(duration>0 and left+_frames(at*factor,fps) < end and
                       left+_frames((at+duration)*factor,fps) > start for at,duration in windows):
                    return True
        motion = timeline.get('accountMotionPolicy') or {}
        transitions = (motion.get('imageTransitions') or []) + (motion.get('focusTransitions') or [])
        opening = motion.get('openingImage')
        if opening and opening.get('preset') != 'opacity-only':
            transitions = [opening, *transitions]
        return any(_shot_frame(p['startMs'], fps) < end and
                   _frames(p['startMs'] + p['durationMs'] + (p.get('restore') or {}).get('durationMs',0), fps) > start
                   for p in transitions)

    def motion_anchor(spec):
        if not isinstance(spec, dict):
            raise ValueError('Use on={shotId,event,selectionId?} for a real rendered action.')
        matching = [shot for shot in shots if shot.get('id') == spec.get('shotId')]
        if len(matching) != 1 or not spec.get('shotId'):
            raise ValueError('A sound action needs one existing visual shot ID.')
        shot, event = matching[0], spec.get('event', 'shot-enter')
        first = _shot_frame(shot['startMs'], fps)
        if event in ('read-focus','read-drag','read-press'):
            moves = shot.get('readingMoves') or []
            if not moves or moves[0]['id'] != shot['id']:
                raise ValueError('read-focus needs a compiled pointer movement.')
            n=spec.get('moveIndex',0)
            if type(n) is not int or not 0<=n<len(moves):
                raise ValueError('read-focus needs an actual stop.')
            if event == 'read-drag':
                if 'dragFrame' not in moves[n]:
                    raise ValueError('read-drag needs a measured text selection.')
                return moves[n]['dragFrame']
            if event == 'read-press':
                if moves[n]['preset'] != 'pointer-select-focus-v2':
                    raise ValueError('read-press needs a real pointer.')
                return moves[n]['startFrame'] + _frames(moves[n]['durationMs']*.12,fps)
            return moves[n]['settledFrame']
        if event == 'shot-enter':
            return first
        if event in ('image-switch', 'video-evidence-enter'):
            index = shots.index(shot)
            previous = shots[index-1] if index else None
            if evidence_entry_action(previous, shot, timeline.get('accountMotionPolicy') or {}, fps, episode/'public') != event:
                raise ValueError(f'{event} needs its actual independent source entry.')
            return first
        if event in ('attachment-open','snap-enter','section-cut','focus-settle','focus-press'):
            motion = timeline.get('accountMotionPolicy') or {}
            candidates = motion.get('focusTransitions',[]) if event in ('focus-press','focus-settle') else motion.get('imageTransitions',[])
            desired = {'attachment-open':'attachment-reveal-v1','snap-enter':'evidence-snap-v1',
                       'section-cut':'stack-cover-up-v1','focus-press':'pointer-select-focus-v2','focus-settle':'pointer-select-focus-v2'}[event]
            bound = next((move for move in candidates if move['id']==shot['id'] and (move['preset']==desired or (event=='section-cut' and move['preset']=='stack-roll-up-v2'))),None)
            if not bound:
                raise ValueError(f'{event} needs its actual compiled motion on this shot.')
            if event == 'focus-press':
                return first + _frames(bound['durationMs']*.12,fps)
            if event == 'focus-settle':
                return first + _frames(bound['durationMs'], fps)
            if event == 'attachment-open' and timeline.get('presentationVersion',1) >= EDITORIAL_PRESENTATION:
                return first + math.ceil((bound.get('restore') or {}).get('durationMs',0) * fps / 1000)
            if event == 'attachment-open' and timeline.get('presentationVersion',1) >= 6:
                return first + _frames(bound['durationMs'] * .24, fps)
            return first
        if event in ('mark-start','mark-settle'):
            marks = (shot.get('media') or {}).get('callouts') or []
            targets = [mark for mark in marks if mark.get('id') == spec.get('markId')]
            if len(targets) != 1:
                raise ValueError('mark-settle needs the actual measured callout markId on that shot.')
            mark = targets[0]
            start, draw = mark.get('startMs',0), mark.get('drawMs')
            if (type(start) not in (int,float) or type(draw) not in (int,float) or
                    not 0 <= start <= shot['endMs']-shot['startMs'] or not 1 <= draw <= 1000):
                raise ValueError('mark-settle needs a measured and timed annotation.')
            if event == 'mark-start' and not _text_mark(mark, shot.get('media') or {}):
                raise ValueError('A pen sound needs an actual measured text-row drag.')
            settled = first + _frames(start if event == 'mark-start' else start + draw, fps)
            if settled >= _shot_frame(shot['endMs'], fps):
                raise ValueError('The marked target must settle while its evidence is still on screen.')
            return settled
        if event not in ('selection-start','selection-settle','text-lift','post-push-settle'):
            raise ValueError('Use a shot, text, mark or attachment action from the effects library.')
        run = next((item for item in text_runs if shot['id'] in item['shotIds']),None)
        if run is None:
            raise ValueError('A text sound needs a measured text motion on its shot.')
        plan = run['plan']
        duration_ms = max(1, run['endFrame']-run['startFrame'])*1000/fps
        factor = timing_factor(plan,duration_ms)
        if event == 'post-push-settle':
            if timeline.get('presentationVersion',1) >= 6:
                raise ValueError('Bind confirmation sounds to a rendered text selection or glass lift.')
            if plan.get('preset') != X_VIEWPORT_PRESET:
                raise ValueError('post-push-settle needs the full X interface pushing to its post.')
            return run['startFrame'] + _frames((plan['cameraStartMs']+plan['cameraDurationMs'])*factor,fps)
        rows = plan['selections']
        target = [row for row in rows if row.get('id') == spec.get('selectionId')]
        if len(target) != 1:
            raise ValueError('selection-settle needs the actual measured selectionId on that text shot.')
        return run['startFrame'] + _frames(row_action_ms(target[0],event)*factor,fps)

    def sound(value, required=False, action=None):
        if value is None and not required:
            return None
        if not isinstance(value, str) or value not in LENGTH_MS:
            raise ValueError('Use an existing sound preset: ' + ', '.join(LENGTH_MS))
        if (timeline.get('presentationVersion',1) >= 6 and value in TEXT_ACTION_SOUNDS and
                action not in TEXT_ACTION_SOUNDS[value]):
            raise ValueError(f'{value} must follow the actual {"/".join(sorted(TEXT_ACTION_SOUNDS[value]))} action.')
        return value

    result, aa_scores, identities = [], [], set()
    for beat in beats:
        ident = _text(beat.get('id'), 'Beat id', 64)
        if ident in identities or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', ident):
            raise ValueError(f'Beat id must be unique and kebab-case: {ident}')
        identities.add(ident)
        kind = beat.get('kind')
        try:
            entry = {'id': ident, 'kind': kind, 'reason': _text(beat.get('reason'), 'Editorial reason')}
            if kind == 'labels':
                items = beat.get('items')
                variant = beat.get('variant')
                parameters = variant == 'parameters'
                if variant not in (None, 'parameters', 'text') or (variant and not fixed_stage):
                    raise ValueError('Parameter and text cards use the current fixed evidence stage.')
                minimum, maximum = (1, 3) if variant else (2, 4)
                if not isinstance(items, list) or not minimum <= len(items) <= maximum or any(not isinstance(x, dict) for x in items):
                    raise ValueError(f'Use {minimum}–{maximum} ordered label items for one visual comparison or list.')
                hold = _int(beat.get('holdMs', 900), 'holdMs', 600, 1800)
                align = beat.get('align', 'center')
                if align not in ('left', 'center', 'right'):
                    raise ValueError('Label align must be left, center or right.')
                labels = [{'frame': anchor(item.get('at')), 'text': _text(item.get('text'), 'Label text', 20),
                           'sound': sound(item.get('sound'))} for item in items]
                if variant:
                    entry['variant'] = variant
                if 'diagram' in beat:
                    from studio_design import diagram
                    if variant != 'text' or not isinstance(beat['diagram'],dict) or not directed or timeline.get('presentationVersion',1)<12:
                        raise ValueError('motion_card 需要手机剪辑和真实短语时间。')
                    for item in items:
                        number=item['at'].get('sentenceNumber')
                        if (type(number) is not int or not 1<=number<=len(sentences)
                                or item['at'].get('text') != item['text'] or sentences[number-1].count(item['text'])!=1):
                            raise ValueError('motion_card 按锁稿逐字引用唯一的原词，核对句序、数字、小数点和单位。')
                    entry['diagram'] = diagram(beat['diagram'].get('style'),[label['text'] for label in labels])
                if parameters:
                    for label, item in zip(labels, items):
                        label['label'] = _text(item.get('label'), 'Parameter name', 12)
                if any(b['frame'] - a['frame'] < _frames(200, fps) for a, b in zip(labels, labels[1:])):
                    raise ValueError('Labels need ordered real anchors at least 200ms apart.')
                end = labels[-1]['frame'] + _frames(hold, fps)
                if variant == 'text':
                    end = max(end, anchor({**items[-1]['at'], 'edge':'end'}) + _frames(185, fps))
                entry.update(startFrame=labels[0]['frame'], endFrame=end, align=align, labels=labels)
            elif kind == 'aa-scores' and fixed_stage:
                aa_scores.extend(resolve_targets(episode, timeline, entry, beat, anchor, stable_view, transition_overlaps))
                continue
            elif kind == 'evidence-lift' and fixed_stage:
                from evidence_text_lift import resolve as resolve_lift
                entry = resolve_lift(episode,timeline,entry,beat,anchor,transition_overlaps)
            elif kind == 'reaction':
                start = anchor(beat.get('at'))
                variant = beat.get('variant')
                wants_motion = 'motion' in beat
                if reaction_policy == BILIBILI_ONLY and not wants_motion:
                    raise ValueError('Use an actual matching Bilibili clip, or leave out the reaction beat.')
                if variant not in (None, 'gray-punch'):
                    raise ValueError('Reaction variant must be gray-punch or omitted.')
                duration = _int(beat.get('durationMs', 850), 'durationMs', 500,
                                2500 if wants_motion or variant else 1700)
                end = start + _frames(duration, fps)
                entry.update(startFrame=start, endFrame=end, text=_text(beat.get('text'), 'Reaction text', 14),
                             sound=sound(beat.get('sound')))
                if variant:
                    reveal = anchor(beat['revealAt']) if 'revealAt' in beat else start
                    if not start <= reveal or end - reveal < _frames(250, fps):
                        raise ValueError('Gray punch needs a reveal in the reaction with at least 250ms to read.')
                    entry.update(variant=variant, revealFrame=reveal)
                elif 'revealAt' in beat:
                    raise ValueError('revealAt is for the gray-punch variant.')
                if wants_motion:
                    from prepare_reaction_clip import read_motion
                    motion = beat['motion']
                    if not isinstance(motion, dict) or 'asset' in beat:
                        raise ValueError('Choose one registered motion clip or one still reaction.')
                    relative = motion.get('asset')
                    registered = read_motion(episode, relative, require_bilibili=reaction_policy == BILIBILI_ONLY)
                    trim = _shot_frame(_int(motion.get('trimStartMs', 0), 'trimStartMs', 0,
                                            registered['durationMs']), fps)
                    if trim + end - start > math.floor(registered['durationMs'] * fps / 1000 + 1e-8):
                        raise ValueError('Reaction exceeds real source frames; shorten the beat or choose a longer segment.')
                    entry['motion'] = {'asset': relative, 'trimBefore': trim, 'sourcePage': registered['sourcePage'],
                                       'credit': registered['credit']}
                    if beat.get('captionInAsset') is not None:
                        existing = ((registered.get('memeLibrary') or {}).get('overlays') or {}).get('caption')
                        if beat['captionInAsset'] is not True or existing != entry['text']:
                            raise ValueError('captionInAsset requires the same existing caption in the catalog variant.')
                        entry['captionInAsset'] = True
                    if 'zoom' in motion:
                        zoom = motion['zoom']
                        if type(zoom) not in (int, float) or not math.isfinite(zoom) or not 1 <= zoom <= 2.5:
                            raise ValueError('Reaction zoom must be in 1..2.5; keep the action visible in the rendered crop.')
                        entry['motion']['zoom'] = zoom
                if 'asset' in beat:
                    from PIL import Image
                    asset = _asset(episode, beat['asset'])
                    with Image.open(asset) as image:
                        if image.format not in ('PNG', 'JPEG', 'WEBP') or getattr(image, 'is_animated', False):
                            raise ValueError('A reaction needs one still PNG, JPEG or WebP image.')
                        image.verify()
                    entry.update(asset=beat['asset'], credit=_text(beat.get('credit'), 'Reaction image origin/authorization'))
            elif kind == 'accent':
                if 'on' in beat and 'at' in beat:
                    raise ValueError('Use either a visual action or a narration anchor for an accent.')
                start = motion_anchor(beat['on']) if 'on' in beat else anchor(beat.get('at'))
                preset = sound(beat.get('sound'), required=True, action=(beat.get('on') or {}).get('event'))
                entry.update(startFrame=start, endFrame=start + _frames(LENGTH_MS[preset], fps), sound=preset)
                if 'on' in beat:
                    entry['on'] = beat['on']
            else:
                raise ValueError('Use reaction, labels, accent, aa-scores or evidence-lift on the current evidence stage.')
            start, end = entry['startFrame'], entry['endFrame']
            if not 0 <= start < end <= content_end:
                raise ValueError('Beat would overrun the narration programme or intrude on the follow ending.')
            if any(start * 1000 / fps < r['endMs'] and r['startMs'] < end * 1000 / fps for r in regions):
                raise ValueError('Beat would overlap an independent original clip.')
            if entry.get('variant') in ('parameters', 'text'):
                if beat.get('sourceAsset') and not any(
                        (s.get('media') or {}).get('asset') == beat['sourceAsset'] and
                        _shot_frame(s['startMs'],fps) <= start < _shot_frame(s['endMs'],fps) for s in shots):
                    raise ValueError('文字卡锚点不在指定素材上，核对实际句序和画面。')
                if stable_view(start) < end or transition_overlaps(start, end):
                    raise ValueError('Keep cards on one settled source, then clear them before the evidence changes.')
            elif kind not in ('accent','evidence-lift') and not _has_stage_space(start, end, shots, timeline, fps):
                raise ValueError('Use an illustration interval with clear space; do not cover evidence, a transition, or demonstration detail.')
            result.append(entry)
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise ValueError(f'{ident}: {exc}') from exc

    if directed:
        for lift in focus_lifts(shots):
            if lift['id'] in identities or transition_overlaps(lift['startFrame'],lift['endFrame']):
                raise ValueError(f'{lift["id"]} 请避开同名标记和正在移动的画面。')
            result.append(lift)
    from text_emphasis_timing import check as check_text_actions
    check_text_actions(timeline, sentences, timings, text_runs, result, beats, frame_for_narration)
    if directed:
        result.extend(aa_scores)
    if automatic:
        add_preferred_sounds(timeline, result, content_end, motion_anchor, text_runs, episode/'public', sound_report)
    for row in aa_scores:
        start, end = row['startFrame'], row['endFrame']
        if not 0 <= start < end <= content_end or any(
                start * 1000 / fps < r['endMs'] and r['startMs'] < end * 1000 / fps for r in regions):
            raise ValueError(f'{row["id"]}: the AA score lens must stay in the aligned narration programme.')
    if fixed_stage:
        check_coverage(sentences, timings, timeline, aa_scores, frame_for_narration)
    if not directed:
        result.extend(aa_scores)
    result.sort(key=lambda entry: entry['startFrame'])
    overlays = [entry for entry in result if entry['kind'] != 'accent']
    if any(a['endFrame'] > b['startFrame'] for a, b in zip(overlays, overlays[1:])):
        raise ValueError('Cards, reactions and score lenses need separate visual beats.')
    events = sound_events(result)
    for idx, item in enumerate(events):
        end = item['frame'] + _frames(LENGTH_MS[item['sound']], fps)
        if not 0 < item['frame'] < end <= content_end:
            raise ValueError(f'{item["id"]}: leave room for the opening click, sound tail and follow ending.')
        if idx and item['frame'] < events[idx-1]['frame'] + _frames(LENGTH_MS[events[idx-1]['sound']], fps):
            raise ValueError(f'{item["id"]}: sound accents overlap; keep one sound at this action.')
        if any(item['frame'] * 1000 / fps < r['endMs'] and r['startMs'] < end * 1000 / fps for r in regions):
            raise ValueError(f'{item["id"]}: sound tail would interfere with an original clip.')
    return result


def add_preferred_sounds(timeline, result, content_end, motion_anchor, text_runs, public, report=None):
    """Schedule the selected sounds on actual timeline actions."""
    from episode_paths import PROJECT_DIR
    from text_selection import X_VIEWPORT_PRESET
    from topic_soundtrack import CONFIG
    fps = timeline['fps']
    presentation = timeline.get('presentationVersion', 1)
    editorial = presentation >= EDITORIAL_PRESENTATION
    config = json.loads((PROJECT_DIR/CONFIG).read_text(encoding='utf-8-sig'))
    click_source = EDITORIAL_OPENING_ASSET if editorial else config['openingClickSource']
    with wave.open(str(PROJECT_DIR/click_source), 'rb') as click:
        opening_end = math.ceil(click.getnframes()*fps/click.getframerate())
    occupied = [(row['frame'],row['frame']+_frames(LENGTH_MS[row['sound']],fps)) for row in sound_events(result)]
    regions = timeline.get('sourceInserts') or []
    motion = timeline.get('accountMotionPolicy') or {}
    switches = {move['id']:move['preset'] for move in motion.get('imageTransitions',[])}
    focus = {move['id'] for move in motion.get('focusTransitions',[]) if move['preset']=='pointer-select-focus-v2'}
    by_first_shot = {run['shotIds'][0]:run for run in text_runs}
    existing = {row['id'] for row in result}
    previous_section, previous_mark = None, None
    current_evidence_sounds = presentation >= 3
    sounds = (EDITORIAL_SOUNDS if editorial else
              {**EVIDENCE_ACTION_SOUNDS, **REFERENCE_ACTION_SOUNDS} if presentation >= 4 else
              EVIDENCE_ACTION_SOUNDS if current_evidence_sounds else ACTION_SOUNDS)

    directed = timeline.get('readingDirectorVersion') == 1
    if report is not None and editorial:
        report.append(dict(action='opening-click',frame=0,sound=sounds['opening-click'],status='scheduled'))

    def reserve(start, preset, limit, action):
        end = start + _frames(LENGTH_MS[preset],fps)
        reason = None
        if start < max(1,opening_end):
            reason = '与片头点击重合'
        elif end > min(content_end,limit):
            reason = '动作结束前放不完原声'
        elif any(start < right and left < end for left,right in occupied):
            reason = '与已安排的声音重合'
        elif any(start*1000/fps < r['endMs'] and r['startMs'] < end*1000/fps for r in regions):
            reason = '与独立原片重合'
        if report is not None:
            report.append(dict(action=action,frame=start,sound=preset,
                               status='skipped' if reason else 'scheduled',reason=reason))
        if reason:
            return None
        occupied.append((start,end))
        return end

    shots = timeline.get('visualShots') or []
    for beat in result:
        if beat['kind'] == 'evidence-lift' or (directed and beat['kind']=='aa-score'):
            preset = sounds['text-lift']
            if reserve(beat['startFrame'],preset,beat['endFrame'],beat['id']):
                beat['sound'] = preset
        elif editorial and (beat.get('variant') == 'text' or (directed and beat.get('variant') == 'parameters')):
            preset = sounds['text-card']
            for label in beat['labels']:
                if not label.get('sound') and reserve(label['frame'],preset,beat['endFrame'],beat['id']):
                    label['sound'] = preset

    for index, shot in enumerate(shots):
        ident, media = shot['id'], shot.get('media') or {}
        section = shot.get('sectionKey')
        section_turn = bool(previous_section and section and previous_section!=section)
        previous_section = section
        limit = _shot_frame(shot['endMs'],fps)
        switch = switches.get(ident)
        choices = []
        if switch=='attachment-reveal-v1':
            choices.append(('attachment-open','attachment-open',{},limit))
        moves = shot.get('readingMoves') or []
        if moves and moves[0]['id'] == ident:
            for n,move in enumerate(moves):
                target = {'moveIndex':n} if n else {}
                if 'dragFrame' in move:
                    choices.append(('read-drag','selection-start',target,move['settledFrame']+move['holdFrames']))
                if move['preset']=='pointer-select-focus-v2':
                    choices.append(('read-press','opening-click',target,move['settledFrame']))
        if directed and ident in focus:
            choices.append(('focus-press','opening-click',{},limit))
        if current_evidence_sounds:
            entry = evidence_entry_action(shots[index-1] if index else None, shot, motion, fps, public)
            if directed and entry == 'image-switch' and media.get('imageSwitch') == 'cut':
                entry = None
            if entry in sounds:
                choices.append((entry,entry,{},content_end))
        run = by_first_shot.get(ident)
        if run:
            for row in run['plan']['selections']:
                if directed and row.get('treatment')=='select-lift':
                    choices.append(('selection-start','selection-start',{'selectionId':row['id']},run['endFrame']))
                event = ('text-lift' if row.get('treatment') in ('lift','select-lift') else
                         'selection-start' if editorial else 'selection-settle')
                choices.append((event,event,{'selectionId':row['id']},run['endFrame']))
            if (3 <= presentation < 6 and run['plan'].get('preset') == X_VIEWPORT_PRESET and
                    not run['plan']['selections']):
                choices.append(('post-push-settle','post-push-settle',{},run['endFrame']))
        if not current_evidence_sounds and switch=='evidence-snap-v1':
            choices.append(('snap-enter','snap-enter',{},limit))
        if not current_evidence_sounds and section_turn and switch=='stack-cover-up-v1':
            choices.append(('section-cut','section-cut',{},limit))
        if not editorial and ident in focus:
            choices.append(('focus-settle','mark-settle',{},limit))
        marks = media.get('callouts') or []
        candidates = [mark for mark in marks if mark.get('id') and type(mark.get('drawMs')) in (int,float) and
                          type(mark.get('startMs',0)) in (int,float) and
                          1 <= mark['drawMs'] <= 1000 and 0 <= mark.get('startMs',0)]
        if editorial:
            selected = [mark for mark in candidates if _text_mark(mark,media) and mark.get('lineIndex',0)==0]
            marker = (media.get('asset'), media.get('scroll'), selected) if selected else None
            if marker and marker != previous_mark:
                choices.extend(('mark-start','selection-start',{'markId':m['id']},limit) for m in selected)
        else:
            completed = next((m for m in candidates if m.get('startMs',0)+m['drawMs'] < shot['endMs']-shot['startMs'] and
                              m.get('lineIndex',0)==m.get('lineCount',1)-1),None)
            marker = (media.get('asset'), completed) if completed else None
            if marker and marker!=previous_mark and ident not in focus:
                choices.append(('mark-settle','mark-settle',{'markId':completed['id']},limit))
        previous_mark = marker

        for event, role, target, end_of_view in choices:
            on = {'shotId':ident,'event':event,**target}
            try:
                start = motion_anchor(on)
            except ValueError as exc:
                if report is not None:
                    report.append(dict(action=on,status='skipped',reason=str(exc),sound=sounds[role]))
                continue
            preset = sounds[role]
            end = reserve(start,preset,end_of_view,on)
            if end is None:
                continue
            beat_id = f'preferred-sound-{len(result)+1}'
            while beat_id in existing:
                beat_id += '-auto'
            existing.add(beat_id)
            result.append({'id':beat_id,'kind':'accent','reason':'User-selected sound on a rendered action',
                           'on':on,'sound':preset,'startFrame':start,'endFrame':end})


def validate(episode, timeline, content):
    review_policy = content.get('TOPIC_REACTION_REVIEW_POLICY')
    aligned_editorial = timeline.get('presentationVersion',1) >= 5 or timeline.get('editorialSoundPolicyVersion') == 1
    if not review_policy and not timeline.get(FIELD) and not (episode / PLAN).is_file() and not aligned_editorial:
        return []
    try:
        from build_timeline import display_char_timings
        from spoken_aliases import effective_spoken_alias_pairs, text_policy
        if not _plan(episode) and not aligned_editorial:
            review_reaction(episode, _plan_data(episode), content.get('NARRATION_SENTENCES') or [], review_policy)
            expected = []
        else:
            boundary = Path(content.get('BOUNDARY_FILE') or 'voiceover/final_voice-boundaries.json')
            raw = json.loads((episode / 'public' / boundary).read_text(encoding='utf-8-sig'))
            review_path = episode / content.get('NARRATION_REVIEW_FILE', 'data/narration_review.json')
            review = json.loads(review_path.read_text(encoding='utf-8-sig')) if review_path.is_file() else {}
            sentences = content['NARRATION_SENTENCES']
            timings = display_char_timings(raw, sentences, effective_spoken_alias_pairs(content, review),
                                          policy=text_policy(content))
            if content.get('READING_DIRECTOR_VERSION') == 1:
                from reading_director import compile_moves
                check = {**timeline, 'visualShots':[{k:v for k,v in s.items() if k!='readingMoves'}
                                                  for s in timeline.get('visualShots',[])]}
                compile_moves(check, sentences, timings, episode/'public')
                if check['visualShots'] != timeline.get('visualShots'):
                    raise ValueError('原图或口播停点已改变，重建时间轴后再检查。')
            expected = resolve(episode, timeline, sentences, timings,
                               reaction_policy=content.get('TOPIC_REACTION_SOURCE_POLICY'),
                               reaction_review_policy=review_policy)
        if (timeline.get(FIELD) or []) != expected:
            raise ValueError('Story beats no longer match the plan and aligned narration; rebuild the timeline.')
        if sound_events(expected):
            from topic_soundtrack import enabled, PROGRAM
            if not enabled(content) or timeline.get('renderAudioFile') != PROGRAM:
                raise ValueError('Build editorial sounds into the current render soundtrack.')
    except (KeyError, OSError, TypeError, ValueError, SystemExit) as exc:
        return [f'Story beats: {exc}']
    return []


def phase_frames(timeline):
    fps = timeline.get('fps', 30)
    frames = set()
    for beat in timeline.get(FIELD, []):
        if beat['kind'] == 'accent':
            if 'on' in beat:
                frames.update((beat['startFrame']-1, beat['startFrame']))
            continue
        frames.update((beat['startFrame'] - 1, beat['startFrame'] + 2,
                       beat['endFrame'] - 2, beat['endFrame']))
        if 'revealFrame' in beat:
            frames.update((beat['revealFrame'] - 1, beat['revealFrame'],
                           beat['revealFrame'] + _frames(130, fps)))
        if beat['kind'] in ('aa-score','evidence-lift'):
            frames.add(min(beat['endFrame']-1, beat['startFrame'] + _frames(230, fps)))
        for label in beat.get('labels') or [{'frame': beat['startFrame']}]:
            frames.add(label['frame'] + _frames(180, fps))
    return frames
