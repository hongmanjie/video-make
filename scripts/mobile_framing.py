"""Preview the measured symmetric crop of the tall-phone video viewport."""
import json
from PIL import Image, ImageDraw
from media_stage import CENTERED_PRESENTATION, CURRENT_PRESENTATION, FIXED, PHONE_SAFE, cover_error, dimensions

# The 2026-11-25 feed capture showed the 1080px canvas through a 976px
# centered window.
CANVAS_WIDTH = FIXED['width']
SIDE_CROP = PHONE_SAFE['feedSideCrop']
FEED_SIZE = (390, 768)
# Approximate editor tools from the supplied 1206x2622 capture. Positions
# are in original video pixels. These are not limits on published content.
EDITOR_TOOLS = (223, 431, 557, 718, 864, 1005, 1159, 1330)
EDITOR_TOOL_LEFT = 920


def required(episode, content):
    plan = (content.get('TOPIC') or {}).get('visualPlan') or {}
    if plan.get('presentationVersion', 1) >= 6:
        return True
    marker = episode / 'data/account_motion_policy.json'
    return marker.is_file() and json.loads(marker.read_text(encoding='utf-8-sig')).get('safeEvidenceMotionVersion') in (1, 2)


def layout_errors(episode, content, timeline, captions, topic):
    if not required(episode, content):
        return []
    plans = [(content.get('TOPIC') or {}).get('visualPlan') or {},
             ((topic or {}).get('topic') or {}).get('visualPlan') or {}]
    errors = []
    if content.get('READING_DIRECTOR_VERSION') == 1:
        from reading_director import audit
        if not timeline or timeline.get('readingDirectorVersion') != 1:
            errors.append('请按本期镜头设置重建时间轴。')
        else:
            errors.extend(audit(timeline)['errors'])
    presentation = plans[0].get('presentationVersion')
    if (presentation not in range(6, CURRENT_PRESENTATION + 1) or not timeline or
            any(plan.get('presentationVersion') != presentation or plan.get('layoutVersion') != 5 for plan in plans) or
            (timeline.get('presentationVersion'), timeline.get('width'), timeline.get('height'), timeline.get('fps')) !=
            (presentation, CANVAS_WIDTH, 1920, 30)):
        errors.append('Build the current phone-safe title, evidence and caption layout at 1080×1920 / 30 fps.')
    marker = episode / 'data/account_motion_policy.json'
    if (presentation == 6 and marker.is_file()
            and json.loads(marker.read_text(encoding='utf-8-sig')).get('centeredFramingVersion') == 1):
        errors.append('Use the centered evidence and caption layout provisioned for this episode.')
    if not isinstance(captions, list) or any(type(c.get('phoneSafeFontSize')) is not int for c in captions):
        errors.append('Rebuild captions with their measured phone-safe font sizes.')
    if timeline and presentation in range(CENTERED_PRESENTATION, CURRENT_PRESENTATION + 1):
        for shot in timeline.get('visualShots', []):
            media = shot.get('media') or {}
            width, height = media.get('imageWidth'), media.get('imageHeight')
            if problem := cover_error(media, width, height, presentation):
                errors.append(f"{shot['id']}: {problem}")
            if (media.get('contentKind') in ('visual', 'video') and media.get('purpose') == 'evidence'
                    and not any(media.get(key) for key in ('stageSubjectBounds', 'scroll', 'textSelection', 'attachmentReveal'))
                    and (media.get('evidenceView') or {}).get('mode') != 'overview'
                    and type(width) is int and type(height) is int and width > 0 and height > 0
                    and shot['endMs'] - shot['startMs'] >= 900):
                slot_w, slot_h = dimensions(presentation, media)
                if height * min(slot_w / width, slot_h / height) < .63 * slot_h:
                    errors.append(f"{shot['id']}: the main picture is a small strip in the fixed stage. Measure its "
                                  'complete subject for a wider view, or use a lossless complete detail.')
    return errors


def render_inputs(root, episode):
    from render_artifacts import digest, read
    public = episode / 'public'
    presentation = read(public/'cue.json').get('presentationVersion',1)
    if presentation < 6:
        return None
    inputs = {**{name: digest(public/name) for name in ('cue.json','topic.json','captions.json')},
            'stage': digest(root/'references/media-stage.json')}
    if presentation >= CENTERED_PRESENTATION:
        inputs['cropSafety'] = digest(root/'references/phone-crop-safety.json')
    return inputs


def rendered_errors(root, episode, content, video):
    if not required(episode, content):
        return []
    from render_artifacts import digest, read
    try:
        artifact = read(episode/'qa/render_pipeline.json')['artifacts']['video']
        inputs = render_inputs(root, episode)
        if (inputs and artifact.get('status') == 'completed' and artifact.get('sha256') == digest(video) and
                artifact.get('phoneLayoutInputs') == inputs):
            return []
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return ['Render the official MP4 with the current phone-safe inputs before final packaging.']


def feed_preview(frame: Image.Image) -> Image.Image:
    left = round(SIDE_CROP * frame.width / CANVAS_WIDTH)
    preview = frame.convert('RGB').crop((left, 0, frame.width - left, frame.height))
    return preview.resize(FEED_SIZE, Image.Resampling.LANCZOS)


def editor_preview(frame: Image.Image) -> Image.Image:
    """Same centered crop plus the editing controls, for inspection only."""
    preview = feed_preview(frame)
    draw = ImageDraw.Draw(preview, "RGBA")
    sx, sy = FEED_SIZE[0]/(CANVAS_WIDTH-2*SIDE_CROP), FEED_SIZE[1]/1920
    for y in EDITOR_TOOLS:
        draw.rounded_rectangle(((EDITOR_TOOL_LEFT-SIDE_CROP)*sx, (y-46)*sy,
                                (1009-SIDE_CROP)*sx, (y+49)*sy), radius=11,
                               fill=(37,22,50,98),outline=(255,237,184,200))
    draw.rounded_rectangle(((411-SIDE_CROP)*sx,148*sy,(669-SIDE_CROP)*sx,257*sy),
                           radius=10,fill=(37,22,50,117),outline=(255,237,184,200))
    return preview
