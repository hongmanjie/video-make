"""Evidence v5: source-bound annotations and truthful screenshot provenance."""
from pathlib import Path
import hashlib
import json
import math
import re
from media_stage import dimensions

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()

def annotation_signature(media):
    payload = {key: media.get(key) for key in ('asset', 'sourceId', 'imageWidth', 'imageHeight', 'fit', 'focus', 'callouts', 'imageEffect', 'camera', 'scroll')}
    if media.get('textSelection'):payload['textSelection']=media['textSelection']
    if media.get('focusPush'): payload['focusPush'] = media['focusPush']
    if media.get('effectPreset'): payload['effectPreset'] = media['effectPreset']
    from emphasis_targets import style_signature
    style = style_signature(media)
    if style is not None: payload['emphasisStyle'] = style
    if media.get('annotationTargetPolicy'): payload['annotationTargetPolicy'] = media['annotationTargetPolicy']
    from chinese_evidence import overlay_render_payload
    overlay = overlay_render_payload(media)
    if overlay is not None: payload['translationOverlay'] = overlay
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest().upper()

def local_file(root, relative):
    p = (root / str(relative)).resolve()
    return p if str(relative) and p.is_relative_to(root.resolve()) and p.is_file() else None

def write_timeline_binding(episode, files):
    receipt = {'version': 1, 'files': {p.relative_to(episode).as_posix(): sha(p) for p in files}}
    (episode / 'data/timeline_build.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')

def validate_timeline_binding(episode, content, errors):
    receipt = local_file(episode, 'data/timeline_build.json')
    try:
        records = json.loads(receipt.read_text(encoding='utf-8'))['files'] if receipt else {}
    except (ValueError, KeyError, TypeError): records = {}
    required = ['script/content.py','public/cue.json','public/captions.json','public/topic.json','public/sources.json',
                'public/' + str(getattr(content, 'AUDIO_FILE', 'voiceover/final_voice.mp3')),
                'public/' + str(getattr(content, 'BOUNDARY_FILE', 'voiceover/final_voice-boundaries.json'))]
    from source_inserts import PLAN, RECEIPT, PROGRAM
    if (episode/PLAN).is_file():
        required += [PLAN, RECEIPT, 'public/'+PROGRAM]
    from story_beats import input_files as beat_files
    try:
        required += [p.relative_to(episode).as_posix() for p in beat_files(episode)]
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f'Story beat inputs: {exc}')
    from topic_soundtrack import enabled as soundtrack_enabled, outputs as soundtrack_outputs
    if soundtrack_enabled(vars(content)):
        required += [p.relative_to(episode).as_posix() for p in soundtrack_outputs(episode)]
    for rel in required:
        actual = local_file(episode, rel)
        if not actual or str(records.get(rel, '')).upper() != sha(actual):
            errors.append(f'V5 timeline binding stale/missing: {rel}; rebuild from the final aligned audio.')

def validate_points(topic, cues, errors):
    if topic.get('visualPlan',{}).get('presentationVersion',1)>=2:
        if topic.get('keyPoints'):errors.append('Current topic-stage layout has no numbered footer; leave keyPoints empty.')
        return
    points = topic.get('keyPoints', [])
    if not isinstance(points, list) or not points:
        errors.append('V5 requires nonempty numbered keyPoints from the locked narration; actual layout must remain readable.')
        return
    known = {str(c.get('id', '')) for c in cues}
    ids = set()
    bound = set()
    for p in points:
        if not isinstance(p, dict):
            errors.append('keyPoints entries must be objects.')
            continue
        ident, text = p.get('id'), str(p.get('text', '')).strip()
        if not ident or ident in ids: errors.append('keyPoints IDs must be unique and nonempty.')
        ids.add(ident)
        if not text or re.search('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u20E3]', text):
            errors.append('Each keyPoint must have nonempty text and contain no emoji; rendering checks actual fit.')
        refs = p.get('cueIds', [])
        if not isinstance(refs, list) or not refs or any(not r or r not in known for r in refs):
            errors.append('Each keyPoint must bind existing nonempty cueIds.')
        elif bound.intersection(refs): errors.append('One cue cannot activate two keyPoints.')
        else: bound.update(refs)
    if topic.get('visualPlan', {}).get('layoutVersion') != 5:
        errors.append('V5 requires visualPlan.layoutVersion=5.')

def validate_v5_media(media, asset, episode, prefix, errors, presentation=1):
    from text_selection import metadata_errors
    from account_motion import editorial_motion
    full_targets = editorial_motion(episode)
    errors.extend(metadata_errors(media,prefix,episode/'public',require_complete=full_targets,presentation=presentation))
    from chart_context import enabled as chart_context_enabled, errors as chart_context_errors
    if chart_context_enabled(episode):
        errors.extend(chart_context_errors(media,episode/'public',prefix))
    if media.get('transition', 'cut') not in ('cut','dissolve'):
        errors.append(f'{prefix}: transition must be cut or dissolve.')
    if 'imageSwitch' in media and (media.get('kind') != 'image' or media['imageSwitch'] not in ('quick', 'cut', 'snap')):
        errors.append(f'{prefix}: imageSwitch must be quick, cut or snap on a still image.')
    if media.get('imageReentryReason') is not None and (not isinstance(media['imageReentryReason'], str) or not media['imageReentryReason'].strip()):
        errors.append(f'{prefix}: imageReentryReason must give the reason for returning to this still.')
    marks = media.get('callouts', [])
    if not isinstance(marks, list):
        errors.append(f'{prefix}: callouts must be a list.')
        marks = []
    if media.get('camera'):
        errors.append(f'{prefix}: use gentle-reveal on visual images; arbitrary camera/scroll is disabled.')
    if media.get('scroll'):
        # A factual same-source scroll is the sanctioned treatment for a long
        # text document (see validate_motion_policy and validate_readability);
        # it must declare that presentation and stay off charts/tables.
        readability = media.get('readability') or {}
        if readability.get('presentation') != 'scroll':
            errors.append(f'{prefix}: scroll requires readability.presentation=scroll.')
        if str(media.get('contentKind', '')) not in {'text', 'mixed'}:
            errors.append(f'{prefix}: scroll is only allowed on long text evidence.')
    if media.get('scroll'):
        from scroll_reading import annotation_errors, annotation_bounds_errors, viewport_errors
        problems = viewport_errors(media,prefix,presentation)
        errors.extend(problems)
        if not isinstance(media['scroll'],dict):
            return
        errors.extend(annotation_errors(media,prefix))
        errors.extend(annotation_bounds_errors(media,prefix,presentation))
        for name in ('holdStartMs','holdEndMs'):
            value=media['scroll'].get(name,0)
            if type(value) not in {int,float} or not math.isfinite(value) or value<0:errors.append(prefix+': scroll holds need finite nonnegative milliseconds.')
    push = media.get('focusPush')
    if push is not None:
        if not isinstance(push, dict):
            errors.append(f'{prefix}: focusPush must be an object.')
        else:
            scale, duration = push.get('fromScale'), push.get('durationMs')
            if media.get('kind') != 'image' or media.get('fit', 'contain') != 'contain':
                errors.append(f'{prefix}: focusPush requires a contain image.')
            if not isinstance(scale, (int, float)) or not math.isfinite(scale) or not .8 <= scale < 1:
                errors.append(f'{prefix}: focusPush starts at 0.8..1 and ends at the complete contain frame.')
            if not isinstance(duration, (int,float)) or not math.isfinite(duration) or not 0 < duration <= 1000:
                errors.append(f'{prefix}: focusPush duration must be within 1 second, then hold still.')
            if not str(push.get('editorialReason') or push.get('userInstruction') or '').strip():
                errors.append(f'{prefix}: focusPush needs a concrete editorial reason or actual user instruction.')
            if media.get('imageEffect', 'none') != 'none':
                errors.append(f'{prefix}: focusPush cannot combine with another image effect.')
    effect = media.get('imageEffect', 'none')
    if effect not in ('none', 'gentle-reveal'):
        errors.append(f'{prefix}: unknown imageEffect.')
    if effect == 'gentle-reveal' and (media.get('kind') != 'image' or media.get('contentKind') != 'visual' or marks):
        errors.append(f'{prefix}: gentle-reveal requires an unannotated visual image.')
    if marks:
        from emphasis_targets import POLICY, geometry_errors, review_checks, shape_keeps_glyphs
        if full_targets and media.get('annotationTargetPolicy') != POLICY:
            errors.append(f'{prefix}: use complete-target-v1 with all measured rows or one complete semantic region.')
        errors.extend(geometry_errors(media, prefix))
        if media.get('kind') != 'image' or media.get('fit', 'contain') != 'contain' or media.get('focus', '50% 50%') != '50% 50%':
            errors.append(f'{prefix}: annotations require a centered contain image.')
        w, h = media.get('imageWidth', 0), media.get('imageHeight', 0)
        dims_ok = all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (w, h))
        if not dims_ok: errors.append(f'{prefix}: annotation image dimensions missing/invalid.')
        for mark in marks:
            if not isinstance(mark, dict): continue
            if mark.get('type') not in ('circle', 'box', 'underline', 'highlight'):
                errors.append(f'{prefix}: use closed circle/box, underline or translucent highlight; no guessed pointers.')
            if mark.get('animation', 'fade') not in ('fade', 'sweep'):
                errors.append(f'{prefix}: unsupported annotation animation.')
            if mark.get('animation') == 'sweep' and mark.get('type') not in ('underline', 'highlight'):
                errors.append(f'{prefix}: closed shapes must stay complete; only underline/highlight may sweep.')
            if mark.get('type') == 'highlight' or mark.get('animation') == 'sweep' or 'startMs' in mark:
                for key, minimum, maximum in (('startMs', 0, float('inf')), ('drawMs', 1, 1000)):
                    value = mark.get(key)
                    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value) or not minimum <= value <= maximum:
                        errors.append(f'{prefix}: {key} must be a finite visual timing value ({minimum}..{maximum}).')
            if not media.get('sourceId') or mark.get('sourceId') != media.get('sourceId'):
                errors.append(f'{prefix}: annotation sourceId must match the evidence.')
            vals = [mark.get(k) for k in ('x', 'y', 'width', 'height')]
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in vals):
                errors.append(f'{prefix}: invalid annotation coordinates.'); continue
            x, y, rw, rh = vals
            if dims_ok:
                stage_width, stage_height = dimensions(presentation)
                scale = min(stage_width / w, stage_height / h)
                if media.get('scroll'):
                    from scroll_reading import column_bounds
                    try:
                        scale = stage_width / column_bounds(media['scroll'],int(w))[1]
                    except ValueError:
                        continue
                if rw*w*scale < 12 or rh*h*scale < 12 or min(x*w*scale, y*h*scale, (1-x-rw)*w*scale, (1-y-rh)*h*scale) < 4:
                    errors.append(f'{prefix}: annotation must fit inside the actual image with a 4px stroke margin.')
                if (full_targets and mark.get('type') in ('circle','box') and mark.get('targetKind')=='text-line'
                        and not shape_keeps_glyphs(mark,w,h,scale)):
                    errors.append(f'{prefix}: keep the full measured text inside the closed stroke, including the first and last glyphs.')
            a, b = mark.get('startProgress', .18), mark.get('endProgress', .9)
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (a, b)) or not 0 <= a < b <= 1:
                errors.append(f'{prefix}: annotation progress must satisfy 0 <= start < end <= 1.')
        review = media.get('annotationReview') or {}
        for key in review_checks(media):
            if review.get(key) is not True:
                errors.append(f'{prefix}: actually inspect the complete semantic target, neighboring rows and underline baseline; record {key}=true only after viewing.')
        if review.get('signature') != annotation_signature(media):
            errors.append(f'{prefix}: annotation signature missing or stale.')
        frame = local_file(episode, review.get('renderedFrame', ''))
        if not frame or review.get('renderedFrameSha256', '').upper() != sha(frame):
            errors.append(f'{prefix}: annotation needs an actual hash-bound rendered inspection frame.')
    if media.get('captureMethod') == 'user-supplied-screenshot':
        provenance = media.get('userScreenshot', {})
        if not isinstance(provenance, dict):
            errors.append(f'{prefix}: userScreenshot provenance is missing.'); return
        original = local_file(episode, provenance.get('originalFile', ''))
        if not original or sha(original) != str(provenance.get('originalSha256', '')).upper():
            errors.append(f'{prefix}: user screenshot original is missing or changed.'); return
        from PIL import Image
        with Image.open(original) as im, Image.open(asset) as shown:
            box = provenance.get('cropBox', [0, 0, im.width, im.height])
            if len(box) != 4 or not all(isinstance(v, int) for v in box) or not (0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height):
                errors.append(f'{prefix}: invalid original screenshot crop.'); return
            expected = im.crop(box).convert('RGB')
            if expected.size != shown.size or expected.tobytes() != shown.convert('RGB').tobytes():
                errors.append(f'{prefix}: screenshot pixels do not match the original crop.')
        if provenance.get('contextPreserved') is not True:
            errors.append(f'{prefix}: inspect account, text, date and context after cropping.')
        if media.get('translation') != 'not-needed' and media.get('translation') != 'unavailable':
            errors.append(f'{prefix}: do not claim a live translation action for user-supplied screenshots.')
