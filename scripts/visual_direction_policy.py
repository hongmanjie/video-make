"""Check the chosen text emphasis and reject ribbon-like derived text crops.

An early editorial check, never an automatic semantic or visual approval.
"""
from pathlib import Path
import json
import math
from PIL import Image

START_DATE = '2026-09-29'
EDITORIAL_VIEW_VERSION = 3


def editorial_views(topic):
    return (topic.get('visualPlan') or {}).get('directionPolicyVersion') == EDITORIAL_VIEW_VERSION


def check_direction(episode, topic, cues):
    plan = topic.get('visualPlan') or {}
    if Path(episode).name < START_DATE and plan.get('directionPolicyVersion') != 1:
        return []
    flexible = editorial_views(topic)
    errors, candidates = [], []
    presentation = plan.get('presentationVersion', 1)
    ordered_shots = []
    for cue in cues:
        for shot in cue.get('visuals') or [cue]:
            ordered_shots.append((shot.get('id', cue.get('id')), shot.get('media') or {}))
    for idx, (shot_id, media) in enumerate(ordered_shots):
        if media.get('kind') != 'image':
            continue
        relative = Path(str(media.get('asset', '')).replace('\\', '/'))
        root = (Path(episode) / 'public').resolve()
        asset = (root / relative).resolve()
        if not asset.is_relative_to(root) or not asset.is_file():
            continue  # The asset validator reports missing/unsafe files.
        crop_lineage = media.get('cropLineage') or (media.get('evidenceView') or {}).get('cropLineage')
        derived = crop_lineage or (media.get('userScreenshot') or {}).get('cropBox') or asset.with_suffix(asset.suffix+'.crop.json').is_file()
        # Presentation >= 11: disallow opening directly on a pre-cropped partial evidence image.
        # Partial views must start from the complete parent image (so SourceFocus box-select zoom
        # transitions from full image -> detail) unless it is a continuous scroll view.
        if (presentation >= 11 and not media.get('scroll') and
                (isinstance(crop_lineage, dict) or (media.get('evidenceView') or {}).get('mode') == 'detail')):
            parent_asset = (crop_lineage.get('derivedFromAsset') or crop_lineage.get('sourceAsset')) if isinstance(crop_lineage, dict) else None
            prev_media = ordered_shots[idx - 1][1] if idx > 0 else {}
            prev_asset = prev_media.get('asset')
            prev_crop = prev_media.get('cropLineage') or (prev_media.get('evidenceView') or {}).get('cropLineage')
            prev_parent = (prev_crop.get('derivedFromAsset') or prev_crop.get('sourceAsset')) if isinstance(prev_crop, dict) else None
            follows_same_source = bool(
                prev_media.get('kind') == 'image' and prev_asset and (
                    (parent_asset and (prev_asset == parent_asset or prev_parent == parent_asset))
                    or prev_asset == media.get('asset')
                )
            )
            if not follows_same_source:
                errors.append(
                    f'{shot_id}: do not open directly on a pre-cropped partial evidence image. '
                    'Show the complete evidence image first and use SourceFocus (evidence:prepare-focus) '
                    'box-select zoom, or use in-place text drag / evidence-lift on the full image.'
                )
        if media.get('contentKind') != 'text':
            continue
        candidates.append((shot_id, media))
        if derived:
            with Image.open(asset) as image:
                if image.height / image.width < .20:
                    errors.append(f'{shot_id}: text crop is a thin ribbon '
                        f'({image.width}x{image.height}). Re-crop the complete relevant post/module '
                        'with intact identity, necessary context and natural margins, or hold another '
                        'relevant source. Do not pad, distort, or add unrelated post fragments.')
    if flexible or not candidates:
        return errors  # An all-video/visual episode has no text-image quota.
    # V2 may add a later emphasis, but it cannot substitute for the first text image.
    chosen = None if plan.get('directionPolicyVersion') == 2 else plan.get('emphasisShotId')
    matches = [p for p in candidates if p[0] == chosen] if chosen else [candidates[0]]
    if not matches:
        errors.append('visualPlan.emphasisShotId must select an actual text-image shot.')
        return errors
    shot_id, media = matches[0]
    selection=media.get('textSelection')
    if selection:
        from text_selection import metadata_errors
        selection_errors=metadata_errors(media,shot_id,Path(episode)/'public',presentation=plan.get('presentationVersion', 1))
        if selection_errors:return errors+selection_errors
    preset = media.get('effectPreset')
    expected_type = {'marker-focus':'highlight', 'push-highlight':'highlight', 'underline':'underline', 'focus-box':'box'}.get(preset)
    marks = media.get('callouts') or []
    if not selection and (not expected_type or not any(m.get('type') == expected_type and m.get('targetText') and
            m.get('factId') and m.get('sourceId') == media.get('sourceId') and
            isinstance(m.get('drawMs'), (int, float)) and m['drawMs'] > 0 for m in marks)):
        errors.append(f'{shot_id}: apply_evidence_preset must be used on the first text evidence '
            'or on the key text shot selected by visualPlan.emphasisShotId. Measure the real target '
            'on the source, inspect the moving and settled frames, and keep the existing annotation QA. '
            'An effectPreset label alone is insufficient. No user approval is needed for this edit.')
    else:
        timeline_file = Path(episode)/'public/cue.json'
        if timeline_file.is_file():
            timeline = json.loads(timeline_file.read_text(encoding='utf-8'))
            placed = next((s for s in timeline.get('visualShots',[]) if s.get('id') == shot_id and
                (s.get('media') or {}).get('asset') == media.get('asset')), None)
            timings = [m.get('startMs',0)+m.get('drawMs',0) for m in marks if
                all(not isinstance(m.get(k,0),bool) and isinstance(m.get(k,0),(int,float)) and
                    math.isfinite(m.get(k,0)) for k in ('startMs','drawMs'))]
            if selection:timings.extend(r['startMs']+r['durationMs'] for r in selection['selections'])
            duration = placed['endMs']-placed['startMs'] if placed else 0
            if placed and selection and timeline.get('editorialMotionVersion') == 1:
                from text_selection import spans
                fps=timeline.get('fps',30)
                run=next((r for r in spans(timeline.get('visualShots',[]),fps,True) if shot_id in r['shotIds']), None)
                if run:
                    duration=(run['endFrame']-run['startFrame'])*1000/fps
            if placed and timings and duration < max(timings)+700:
                errors.append(f'{shot_id}: chosen emphasis ends without a settled reading hold. '
                    'Use a simpler preset or keep the same relevant image across the passage; '
                    'do not alter aligned speech timing.')
    return list(dict.fromkeys(errors))
