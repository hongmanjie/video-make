"""Shared evidence stage and phone viewport geometry."""
import json
import math
from pathlib import Path
import re

_REFERENCES = Path(__file__).resolve().parent.parent / 'references'
_GEOMETRY = json.loads((_REFERENCES / 'media-stage.json').read_text(encoding='utf-8'))
CROP_SAFETY = json.loads((_REFERENCES / 'phone-crop-safety.json').read_text(encoding='utf-8'))
FIXED = _GEOMETRY['fixed']
PHONE_SAFE = _GEOMETRY['phoneSafe']
STAGE = {key: value for key, value in _GEOMETRY.items() if key not in ('fixed', 'phoneSafe')}
WIDTH = STAGE['width'] - 2 * STAGE['insetX']
HEIGHT = STAGE['height'] - 2 * STAGE['insetY']


CENTERED_PRESENTATION = 7
PAPER_PRESENTATION = 8
CONTINUOUS_PRESENTATION = 9
EDITORIAL_PRESENTATION = 10
EDGE_TO_EDGE_PRESENTATION = 11
SAFE_READING_PRESENTATION = 12
CURRENT_PRESENTATION = SAFE_READING_PRESENTATION
CENTERED_INSET = PHONE_SAFE['feedSideCrop'] + CROP_SAFETY['edgeReservePx']
CENTERED_WIDTH = FIXED['width'] - 2 * CENTERED_INSET


def dimensions(presentation=1, media=None):
    if presentation >= SAFE_READING_PRESENTATION:
        # Guided views use full-stage source coordinates and their own protected mask.
        if media and (media.get('readFocus') or media.get('fit') == 'cover' or measured_video(media, presentation)
                      or (media.get('kind') == 'video' and media.get('purpose') == 'illustration'
                          and media.get('visualSourceType') != 'official-page-recording'
                          and media.get('footageType') not in ('webpage-scroll','answer-scroll')
                          and media.get('captureMethod') != 'screen-recording')):
            return FIXED['width'], FIXED['height']
        return CENTERED_WIDTH, FIXED['height']
    if presentation >= EDGE_TO_EDGE_PRESENTATION:
        return FIXED['width'], FIXED['height']
    if presentation >= CENTERED_PRESENTATION:
        full_stage = media and (media.get('fit') == 'cover' or measured_video(media, presentation))
        width = FIXED['width'] if full_stage else CENTERED_WIDTH
        return width, FIXED['height']
    if presentation >= 6:
        return PHONE_SAFE['width'], PHONE_SAFE['height']
    return (FIXED['width'], FIXED['height']) if presentation >= 5 else (WIDTH, HEIGHT)


def episode_presentation(episode):
    content = episode / 'script/content.py'
    if not content.is_file():
        return 1
    from episode_content import load_namespace
    topic = load_namespace(content).get('TOPIC', {})
    return topic.get('visualPlan', {}).get('presentationVersion', 1)


def cover_error(media, width, height, presentation):
    if presentation >= CENTERED_PRESENTATION:
        return picture_framing_error(media, width, height, presentation)
    if presentation < 5 or media.get('fit') != 'cover' or not width or not height:
        return None
    stage_width, stage_height = dimensions(presentation)
    if media.get('focus', '50% 50%') != '50% 50%':
        return 'Use centered cover; reposition the subject with a measured source view instead.'
    if abs(width * stage_height - height * stage_width) <= max(width, height):
        return None
    bounds = media.get('stageSubjectBounds') or (media.get('framingReview') or {}).get('subjectBounds')
    if (media.get('contentKind') not in ('visual', 'video') or media.get('scroll') or
            media.get('textSelection') or media.get('callouts') or media.get('viewerTextTreatment') or
            not isinstance(bounds, dict)):
        return 'Use contain, or measure stageSubjectBounds for a centered photo/video with only background outside the evidence area.'
    vals = [bounds.get(key) for key in ('x', 'y', 'width', 'height')]
    if all(type(value) in (int, float) and math.isfinite(value) for value in vals):
        x, y, w, h = vals
        scale = max(stage_width / width, stage_height / height)
        pad_x, pad_y = (1 - stage_width / (width * scale)) / 2, (1 - stage_height / (height * scale)) / 2
        if w > 0 and h > 0 and x >= pad_x and y >= pad_y and x + w <= 1 - pad_x and y + h <= 1 - pad_y:
            return None
    return 'Cover would cut the measured subject. Use contain or select a complete source view.'


def measured_video(media, presentation):
    return (presentation >= CONTINUOUS_PRESENTATION and media.get('kind') == 'video'
            and media.get('fit', 'contain') == 'contain' and media.get('stageSubjectBounds') is not None)


def stage_scale(media, width, height, presentation):
    """Largest centered view that keeps the measured video action in the phone-safe area."""
    stage_w, stage_h = dimensions(presentation, media)
    if media.get('fit') == 'cover':
        return max(stage_w / width, stage_h / height)
    if not measured_video(media, presentation):
        return min(stage_w / width, stage_h / height)
    subject = media['stageSubjectBounds']
    x, y, w, h = (subject[key] for key in ('x', 'y', 'width', 'height'))
    horizontal = max(.5-x, x+w-.5) * width
    vertical = max(.5-y, y+h-.5) * height
    return min(max(stage_w / width, stage_h / height),
               CENTERED_WIDTH / (2*horizontal), stage_h / (2*vertical))


def picture_framing_error(media, width, height, presentation):
    matte = media.get('stageMatte')
    if matte is not None and (not isinstance(matte, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', matte)):
        return 'stageMatte must be a solid #RRGGBB color sampled from the source margin.'

    bounds = media.get('stageSubjectBounds')
    fit = media.get('fit', 'contain')
    if bounds is None:
        if fit == 'cover':
            return 'Measure stageSubjectBounds on the source before using edge-to-edge cover.'
        return None
    if (media.get('focus', '50% 50%') != '50% 50%' or media.get('contentKind') not in ('visual', 'video', 'chart', 'table')
            or any(media.get(key) for key in ('camera', 'scroll', 'textSelection', 'callouts', 'focusPush', 'viewerTextTreatment',
                                              'xCaptureLayout'))):
        return 'Use the measured reading viewport for posts, guided zooms and annotations.'

    values = [bounds.get(key) for key in ('x', 'y', 'width', 'height')] if isinstance(bounds, dict) else []
    if len(values) != 4 or not all(type(n) in (int, float) and math.isfinite(n) for n in values):
        return 'Measure stageSubjectBounds as finite normalized source coordinates.'
    x, y, w, h = values
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > 1 or y + h > 1 or not width or not height:
        return 'The complete protected subject must fit inside the actual source.'
    stage_w, stage_h = dimensions(presentation, media)
    scale = stage_scale(media, width, height, presentation)
    drawn_w, drawn_h = width * scale, height * scale
    left, top = (FIXED['width'] - drawn_w) / 2, (stage_h - drawn_h) / 2
    if (left + x * drawn_w < CENTERED_INSET - 1e-6
            or left + (x + w) * drawn_w > FIXED['width'] - CENTERED_INSET + 1e-6
            or top + y * drawn_h < -1e-6 or top + (y + h) * drawn_h > stage_h + 1e-6):
        return 'This framing can crop the required subject at the screen edges. Widen the source view or isolate a complete detail.'
    return None
