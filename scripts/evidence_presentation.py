"""Separate an overview, a faithful detail, and a readable full evidence frame."""
from PIL import Image
from visual_v5 import local_file, sha


def scoped(media):
    return media.get('presentationPolicyVersion') == 2


def validate_scope(media, episode, asset, prefix, errors):
    if not scoped(media):
        return
    presentation = media.get('evidenceView') or {}
    if not isinstance(presentation, dict):
        errors.append(f'{prefix}: evidenceView must be an object.')
        return
    mode = presentation.get('mode')
    if mode not in ('full', 'overview', 'detail'):
        errors.append(f'{prefix}: evidenceView.mode must be full, overview or detail.')
        return
    if not str(presentation.get('claim', '')).strip():
        errors.append(f'{prefix}: state the claim supported by this view.')
    if mode in ('overview', 'detail'):
        original = local_file(episode / 'public', presentation.get('contextAsset', ''))
        if not original or presentation.get('contextSha256', '').upper() != sha(original):
            errors.append(f'{prefix}: overview/detail needs the preserved, hash-bound full context image.')
        for key in ('preservedContext', 'omittedContext', 'scopeReason'):
            if not str(presentation.get(key, '')).strip():
                errors.append(f'{prefix}: explicitly record evidenceView.{key}.')
        if presentation.get('contextReviewed') is not True:
            errors.append(f'{prefix}: inspect the full context for omitted qualifiers and comparison scope.')
    if mode == 'detail' and not media.get('cropLineage'):
        errors.append(f'{prefix}: a detail requires an exact source-pixel crop and lineage.')
    if mode == 'overview' and not presentation.get('readingStrategy'):
        errors.append(f'{prefix}: overview must explain what is visible and how key details are conveyed; tiny text is not readable proof.')
    lineage = media.get('cropLineage')
    if lineage:
        parent = local_file(episode / 'public', lineage.get('derivedFromAsset', ''))
        rect = lineage.get('crop') or {}
        try:
            values = [rect[k] for k in ('x', 'y', 'width', 'height')]
            if not all(type(v) is int for v in values):
                raise ValueError('crop coordinates must be integers')
            x, y, w, h = values
            if not parent or sha(parent) != str(lineage.get('sourceSha256', '')).upper():
                raise ValueError('parent hash mismatch')
            with Image.open(parent) as full, Image.open(asset) as part:
                if (lineage.get('sourceWidth'), lineage.get('sourceHeight')) != full.size:
                    raise ValueError('parent dimensions mismatch')
                if x < 0 or y < 0 or min(w, h) <= 0 or x+w > full.width or y+h > full.height:
                    raise ValueError('crop outside original')
                if part.size != (w, h) or part.convert('RGB').tobytes() != full.crop((x,y,x+w,y+h)).convert('RGB').tobytes():
                    raise ValueError('crop must be a lossless pixel subset, without resizing or repainting')
            if sha(asset) != str(lineage.get('cropSha256', '')).upper():
                raise ValueError('crop hash mismatch')
            if lineage.get('cropPolicy') == 'blank-margins-only':
                from chart_whitespace import validate_blank_crop
                validate_blank_crop(parent, asset, (x, y, x+w, y+h))
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f'{prefix}: {error}.')


def observation_errors(review, prefix, errors):
    # Pixel metrics do not imply that anyone saw the source or phone preview.
    if review.get('perceptualViewing') != 'performed':
        errors.append(f'{prefix}: actual image observation is required; objective measurements cannot approve visual quality.')
    if review.get('verificationMethod') != 'visual-inspection':
        errors.append(f'{prefix}: record visual-inspection separately from objective metrics.')
    if not str(review.get('observations', '')).strip():
        errors.append(f'{prefix}: describe actual source/output/phone observations.')
