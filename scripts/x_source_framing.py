"""Keep the source X layout through intake and its first rendered shot."""
import json

from PIL import Image


def required(episode, content=None):
    if (content or {}).get('MOTION_SEARCH_POLICY') == 'topic-motion-search-v2':
        return True
    marker = episode / 'data/account_motion_policy.json'
    if not marker.is_file():
        return False
    value = json.loads(marker.read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError(f'Invalid episode account motion policy: {marker}')
    return value.get('retainedXLayoutVersion') == 1


def errors(episode, timeline, content):
    if not required(episode, content):
        return []
    from text_selection import X_VIEWPORT_PRESET, metadata_errors
    from visual_v5 import local_file

    results, seen, previous = [], {}, None
    for shot in timeline.get('visualShots', []):
        media = shot.get('media') or {}
        is_x = (media.get('visualSourceType') == 'x-post' or media.get('assetKind') == 'x-screenshot')
        if media.get('captureMethod') != 'user-supplied-screenshot' or not is_x:
            previous = None
            continue
        provenance = media.get('userScreenshot') or {}
        original = provenance.get('originalFile')
        layout = provenance.get('sourceLayout')
        prefix = f"{shot.get('id')}: user X source"
        if not original or layout not in ('full-interface', 'post-only') or media.get('xCaptureLayout') != layout:
            results.append(f'{prefix}: keep the original layout from evidence:import-screenshot; do not reset it after cropping.')
            previous = None
            continue
        if original in seen and seen[original] != layout:
            results.append(f'{prefix}: all views of the same original must retain its recorded layout.')
        if original not in seen:
            seen[original] = layout
            source = local_file(episode, original)
            receipt = local_file(episode, provenance.get('layoutReceiptFile') or '')
            try:
                record = json.loads(receipt.read_text(encoding='utf-8-sig')) if receipt else {}
                saved = record.get('userScreenshot', {})
                if (record.get('xCaptureLayout') != layout or saved.get('originalFile') != original or
                        saved.get('cropBox') != provenance.get('cropBox') or
                        saved.get('originalSha256') != provenance.get('originalSha256')):
                    results.append(f'{prefix}: the first rendered view must match the saved original/layout from intake.')
            except (OSError, ValueError, AttributeError) as exc:
                results.append(f'{prefix}: cannot read the saved layout from intake: {exc}')
            if source is None or not source.is_relative_to((episode/'input').resolve()):
                results.append(f'{prefix}: preserve the supplied image in the episode input.')
            else:
                try:
                    with Image.open(source) as image:
                        width = image.width
                    crop = provenance.get('cropBox')
                    if (not isinstance(crop, list) or len(crop) != 4 or crop[0] != 0 or crop[2] != width or
                            media.get('imageWidth') != width):
                        results.append(f'{prefix}: use the whole original width on first appearance; later position the viewport on the post.')
                except OSError as exc:
                    results.append(f'{prefix}: cannot read the original image: {exc}')
            if layout == 'full-interface':
                scroll = media.get('scroll') or {}
                selection = media.get('textSelection') or {}
                if (not media.get('readFocus') and selection.get('preset') != X_VIEWPORT_PRESET and
                        not (scroll.get('column') and isinstance(scroll.get('overviewMs'), (int, float)) and scroll['overviewMs'] > 0)):
                    results.append(f'{prefix}: first show the full X page, then push to the measured post or reading column.')
        if (previous and previous[0] == original and previous[1].get('scroll') and
                not media.get('scroll') and media.get('cropLineage') and media.get('contentKind') == 'text'):
            results.append(f'{prefix}: continue the same article viewport to its next paragraph instead of replacing it with a short crop.')
        results.extend(metadata_errors(media, prefix, episode / 'public', presentation=timeline.get('presentationVersion', 1)))
        previous = (original, media)
    return results


def subject_push_required(episode):
    marker = episode / 'data/account_motion_policy.json'
    return marker.is_file() and json.loads(marker.read_text(encoding='utf-8-sig')).get('safeEvidenceMotionVersion') == 2


def subject_push_errors(runs, frame_ms, presentation):
    from probe_media_quality import overview_push_scales
    from text_selection import SUBJECT_VIEWPORT_PRESET, timing_factor

    errors = []
    for run in runs:
        plan = run['plan']
        if plan.get('preset') != SUBJECT_VIEWPORT_PRESET:
            continue
        shot_id = run['shotIds'][0]
        try:
            duration = (run['endFrame'] - run['startFrame']) * frame_ms
            factor = timing_factor(plan, duration)
            lead, move = plan['cameraStartMs'] * factor, plan['cameraDurationMs'] * factor
            hold = duration - lead - move
            overview, settled = overview_push_scales(
                plan, {'width':plan['sourceWidth'], 'height':plan['sourceHeight']}, presentation)
            if settled < overview * 1.1:
                errors.append(f'{shot_id}: subject push enlarges the source by only {(settled / overview - 1) * 100:.1f}%. '
                              'Measure the region carrying the current narration. For full-width text use a complete measured lift or hold the overview.')
            if lead < 4 * frame_ms or move < 16 * frame_ms or hold < 6 * frame_ms:
                errors.append(f'{shot_id}: subject push needs 4 overview, 16 movement and 6 settled frames. '
                              'Hold this evidence across the matching narration or use a still reading view.')
        except (ValueError, TypeError, KeyError, ZeroDivisionError) as exc:
            errors.append(f'{shot_id}: invalid measured subject push ({exc}).')
    return errors


def wide_post_errors(shots, width, height, presentation):
    from media_stage import PAPER_PRESENTATION
    from probe_media_quality import reading_scale

    errors = []
    for shot in shots:
        media = shot.get('media') or {}
        if (media.get('xCaptureLayout') != 'post-only' or media.get('contentKind') != 'text'
                or media.get('purpose') != 'evidence' or (media.get('evidenceView') or {}).get('mode') == 'overview'
                or shot['endMs'] - shot['startMs'] < 1600):
            continue
        sw, sh = media.get('imageWidth'), media.get('imageHeight')
        if not all(type(n) is int and n > 0 for n in (sw, sh)):
            continue  # Source geometry is checked by the evidence validator.
        contain = min(width / sw, height / sh)
        glyph = (media.get('readability') or {}).get('sourceTextHeightPx')
        if (contain * sh >= height * .7 or
                (type(glyph) in (int, float) and glyph * contain >= 36)):
            continue
        plan = media.get('textSelection') or {}
        # Keep a complete wide post when the measured focus can be read with a
        # local lift. The existing rendered text review checks actual legibility.
        if (presentation >= PAPER_PRESENTATION and plan.get('cameraMode') == 'front'
                and any(row.get('treatment') == 'lift' for row in plan.get('selections', []))):
            continue
        try:
            scale = reading_scale(media, {'width': sw, 'height': sh}, presentation)
        except (ValueError, TypeError, KeyError):
            continue  # Invalid source-selection metadata is reported separately.
        if scale < contain * 1.1:
            errors.append(f"{shot['id']}: the wide post is held as readable evidence but only fills "
                          f"{contain * sh / height:.0%} of the stage height. Use a genuine subject push, measured "
                          "reading crop or complete stacked quote. Use an overview for brief source orientation.")
    return errors


def first_full_x_shots(shots, *, canonical=False):
    """The first full view of a post owns its introductory push."""
    from attachment_reveal import source_key

    seen = set()
    for shot in shots:
        media = shot.get('media') or {}
        if media.get('xCaptureLayout') != 'full-interface':
            continue
        original = media.get('userScreenshot') or {}
        if canonical:
            key = source_key(media.get('captureUrl') or media.get('sourceUrl'))
            source = key if key and key[0] == 'x' else original.get('originalSha256') or media.get('asset')
        else:
            source = original.get('originalFile') or media.get('asset')
        if source not in seen:
            seen.add(source)
            yield shot


def motion_errors(timeline, *, check_subject_push=False):
    """Check the actual first viewport, including time compressed by the cut."""
    if timeline.get('presentationVersion', 1) < 6 or timeline.get('fps') != 30:
        return []
    from media_stage import CONTINUOUS_PRESENTATION, dimensions
    from probe_media_quality import overview_push_scales
    from scroll_reading import column_bounds, reading_runs
    from text_selection import X_VIEWPORT_PRESET, spans, timing_factor

    shots = timeline.get('visualShots', [])
    fps = timeline.get('fps', 30)
    frame_ms = 1000 / fps
    width, height = dimensions(timeline['presentationVersion'])
    moves = (timeline.get('accountMotionPolicy') or {}).get('imageTransitions', [])
    entrances = {move['id']: move['durationMs'] for move in moves}
    text_runs = {run['shotIds'][0]: run for run in spans(shots, fps, timeline.get('editorialMotionVersion') == 1)}
    scroll_runs = {run['id']: run for run in reading_runs(shots, fps)}
    problems = []
    if check_subject_push:
        problems.extend(subject_push_errors(text_runs.values(), frame_ms, timeline['presentationVersion']))
        problems.extend(wide_post_errors(shots, width, height, timeline['presentationVersion']))
    for shot in first_full_x_shots(shots, canonical=timeline['presentationVersion'] >= CONTINUOUS_PRESENTATION):
        media = shot['media']
        ident = shot['id']
        plan = media.get('textSelection') or {}
        sw, sh = media.get('imageWidth'), media.get('imageHeight')
        if not all(type(size) is int and size > 0 for size in (sw, sh)):
            problems.append(f'{ident}: full X overview needs the real source dimensions.')
            continue
        try:
            if shot.get('readingMoves'):
                first = shot['readingMoves'][0]
                lead = first['startMs'] - shot['startMs']
                move = first['durationMs'] * (1-first['selectionEndProgress'])
                hold = first['holdFrames'] * frame_ms
                start_scale = min(width/sw, height/sh)
                final_scale = min(width/first['toBounds']['width'], height/first['toBounds']['height'])
            elif plan.get('preset') == X_VIEWPORT_PRESET and ident in text_runs:
                run = text_runs[ident]
                duration = (run['endFrame'] - run['startFrame']) * frame_ms
                factor = timing_factor(plan, duration)
                lead = plan['cameraStartMs'] * factor
                move = plan['cameraDurationMs'] * factor
                hold = duration - lead - move
                start_scale, final_scale = overview_push_scales(plan, {'width':sw,'height':sh}, timeline['presentationVersion'])
            elif ident in scroll_runs and (media.get('scroll') or {}).get('column'):
                run = scroll_runs[ident]
                scroll = run['scroll']
                overview = scroll.get('overviewMs', 0)
                lead = min(180, overview/4)
                move = overview - lead
                hold = run['endMs'] - run['startMs'] - entrances.get(ident, 0) - overview
                _, column_width = column_bounds(scroll, sw)
                start_scale = min(width/sw, height/sh)
                final_scale = width/column_width
            else:
                problems.append(f'{ident}: show the complete X interface first, then use the measured post or reading-column push.')
                continue
            opening = timeline.get('readingDirectorVersion')==1 and shot['startMs']==0
            if opening and ident in scroll_runs and (media.get('scroll') or {}).get('openingPost'):
                lead,move=0,overview
            if opening and (lead!=0 or hold<30*frame_ms-.01 or move>1500):
                problems.append(f'{ident}: 开场从完整 X 第一帧直接推向正文，停稳至少 30 帧。')
            if (not opening and lead < 4*frame_ms) or move < 22*frame_ms-.01 or hold < 6*frame_ms:
                problems.append(f'{ident}: keep the overview for at least 4 frames, the continuous push for 22, and the settled post for 6. Extend the visual across the matching narration if needed.')
            if final_scale < start_scale * 1.1:
                problems.append(f'{ident}: the camera only crops the sidebars. Measure the readable post body or use the full-width reading column.')
        except (ValueError, TypeError, KeyError) as exc:
            problems.append(f'{ident}: invalid measured X push ({exc}).')
    return problems
