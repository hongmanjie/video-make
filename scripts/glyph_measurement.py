"""Measure a selected screenshot line from its own pixels and recheck that geometry."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import unicodedata

import numpy as np
from PIL import Image


POLICY = 'source-glyphs-v1'
RECT = ('x', 'y', 'width', 'height')
HINT = 'Use pnpm evidence:measure-text on the actual source image.'


def required(episode):
    marker = episode / 'data/account_motion_policy.json'
    if not marker.is_file():
        return False
    config = json.loads(marker.read_text(encoding='utf-8-sig'))
    if not isinstance(config, dict):
        raise ValueError(f'Invalid account motion policy: {marker}')
    return config.get('glyphMeasurementPolicy') == POLICY


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pixel_window(window, size):
    if not isinstance(window, dict) or any(type(window.get(key)) is not int for key in RECT):
        raise ValueError('Provide one search window in integer source pixels (x, y, width, height).')
    x, y, width, height = (window[key] for key in RECT)
    if min(x, y) < 0 or min(width, height) < 3 or x + width > size[0] or y + height > size[1]:
        raise ValueError('The search window must fit the actual source and leave clear pixels around the line.')
    return x, y, x + width, y + height


def background_pixels(gray):
    border = np.concatenate((gray[0], gray[-1], gray[:, 0], gray[:, -1]))
    return int(np.median(border)), border


def ink_pixels(gray, background, polarity):
    dark = polarity == 'dark' or (polarity == 'auto' and background >= 128)
    contrast = background - gray if dark else gray - background
    limit = max(40, min(100, round(int(contrast.max()) * .34)))
    return contrast >= limit


def measure(image, search, polarity='auto'):
    """Read the stroke extent of one fenced line on a locally uniform background."""
    x0, y0, x1, y1 = pixel_window(search, image.size)
    if polarity not in ('auto', 'dark', 'light'):
        raise ValueError('Glyph polarity must be auto, dark or light.')
    gray = np.asarray(image.crop((x0, y0, x1, y1)).convert('L'), dtype=np.int16)
    background, border = background_pixels(gray)
    if np.mean(np.abs(border - background) <= 24) < .88:
        raise ValueError('The search window crosses another object or uneven background. Isolate the actual text line.')
    # Keep visible antialiased strokes while ignoring weaker compression
    # differences. The measured box is tight even if the search spans a column.
    mask = ink_pixels(gray, background, polarity)
    ys, xs = np.nonzero(mask)
    if xs.size < 4:
        raise ValueError('No clear glyphs in this search window. Use the actual source and check the contrast.')
    left, right, top, bottom = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    if min(left, top, x1 - x0 - right, y1 - y0 - bottom) < 1:
        raise ValueError('Glyphs touch the search edge. Move the edge into a blank gap to keep the whole line.')
    occupied = np.unique(ys)
    gaps = np.diff(occupied)
    runs = np.split(occupied, np.flatnonzero(gaps > 1) + 1)
    main_height = max(map(len, runs))
    if gaps.size and int(gaps.max()) > max(4, round(main_height * .28)):
        raise ValueError('The search includes more than one printed row. Measure each actual line separately.')
    return dict(zip(RECT, (x0 + left, y0 + top, right - left, bottom - top)))


def glass_clearance(image, row):
    """Find space beside a measured phrase before the next visible character."""
    proof = row['glyphMeasurement']
    x0, y0, x1, y1 = pixel_window(proof['search'], image.size)
    gray = np.asarray(image.crop((x0, y0, x1, y1)).convert('L'), dtype=np.int16)
    background, _ = background_pixels(gray)
    bounds = row['bounds']
    left = math.floor(bounds['x'])
    right = math.ceil(bounds['x']+bounds['width'])
    ink = row.get('textBounds') or bounds
    top, bottom = math.floor(ink['y']), math.ceil(ink['y']+ink['height'])
    line = np.asarray(image.crop((0, top, image.width, bottom)).convert('L'), dtype=np.int16)
    columns = np.flatnonzero(ink_pixels(line, background, proof.get('polarity','auto')).any(axis=0))
    before, after = columns[columns < left], columns[columns >= right]
    return {'left': left - (int(before[-1])+1 if before.size else 0),
            'right': (int(after[0]) if after.size else image.width) - right}


def text_key(text):
    return ''.join(unicodedata.normalize('NFKC', text).split()).casefold()


def recognize(path):
    exe = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    helper = Path(__file__).with_name('recognize_evidence_text.ps1')
    try:
        result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                                 '-File', str(helper), str(path)], capture_output=True, check=True, timeout=20)
        return json.loads(result.stdout.decode('utf-8-sig'))
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError('Local OCR could not locate this image. Provide one explicit search window per text line.') from exc


def ocr_window(observed, text, size):
    """Use only an exact, unique sequence of recognized words as a search hint."""
    wanted = text_key(text)
    matches = []
    for line in observed['lines']:
        words = line['words']
        keys = [text_key(word['text']) for word in words]
        line_key = ''.join(keys)
        if wanted not in line_key:
            continue
        boundaries = {0: 0}
        offset = 0
        for index, key in enumerate(keys, start=1):
            offset += len(key)
            boundaries[offset] = index
        start = line_key.find(wanted)
        while start >= 0:
            end = start + len(wanted)
            if start in boundaries and end in boundaries:
                matches.append((words, boundaries[start], boundaries[end]))
            start = line_key.find(wanted, start + 1)
    if len(matches) != 1:
        raise ValueError(f'OCR did not find one exact visible line/span for {text!r}. Check the original and supply a search window.')
    words, start, end = matches[0]
    target = words[start:end]
    left = min(word['x'] for word in target)
    top = min(word['y'] for word in target)
    right = max(word['x'] + word['width'] for word in target)
    bottom = max(word['y'] + word['height'] for word in target)
    pad = max(3, round((bottom - top) * .24))
    x0, y0 = max(0, math.floor(left) - pad), max(0, math.floor(top) - pad)
    x1, y1 = min(size[0], math.ceil(right) + pad), min(size[1], math.ceil(bottom) + pad)
    if start:
        neighbor = words[start - 1]
        x0 = max(x0, math.floor((left + neighbor['x'] + neighbor['width']) / 2))
    if end < len(words):
        x1 = min(x1, math.ceil((right + words[end]['x']) / 2))
    return dict(zip(RECT, (x0, y0, x1 - x0, y1 - y0)))


def prepare(source, requests):
    source_hash = digest(source)
    observed = recognize(source) if any(isinstance(row, dict) and 'search' not in row for row in requests) else None
    result = []
    with Image.open(source) as image:
        for request in requests:
            text = request.get('text') if isinstance(request, dict) else None
            if not isinstance(text, str) or not text.strip() or len(text.splitlines()) != 1:
                raise ValueError('Each request needs the exact text of one visible line.')
            search = request['search'] if 'search' in request else ocr_window(observed, text, image.size)
            polarity = request.get('polarity', 'auto')
            row = {'text':text, 'bounds':measure(image, search, polarity),
                   'glyphMeasurement':{'policy':POLICY, 'sourceSha256':source_hash,
                                       'text':text, 'search':search, 'polarity':polarity}}
            if request.get('id'):
                row['id'] = request['id']
            if request.get('joinPrevious') is True:
                row['joinPrevious'] = True
            result.append(row)
    return result


def verify_rows(source, rows, *, normalized=False):
    """Recompute the source rectangle. An annotation may carry small visual padding."""
    if not rows:
        return []
    errors = []
    source_hash = digest(source)
    with Image.open(source) as image:
        for row in rows:
            text = row.get('text') if isinstance(row, dict) else None
            try:
                receipt = row.get('glyphMeasurement') or {}
                if not isinstance(text, str) or not text.strip() or receipt.get('text') != text:
                    raise ValueError('Bind these bounds to the exact complete visible text.')
                if receipt.get('policy') != POLICY or receipt.get('sourceSha256') != source_hash:
                    raise ValueError('Missing or stale source-pixel measurement.')
                actual = measure(image, receipt.get('search'), receipt.get('polarity', 'auto'))
                divisions = image.size * 2 if normalized else (1, 1, 1, 1)
                supplied = row.get('textBounds', row.get('bounds')) or {}
                if any(type(supplied.get(key)) not in (int, float) or
                       not math.isclose(supplied[key] * factor, actual[key], rel_tol=0, abs_tol=.02)
                       for key, factor in zip(RECT, divisions)):
                    raise ValueError(f'Text bounds do not match the actual glyph pixels {actual}.')
                if selection := row.get('selectionBounds'):
                    pad = max(2, math.ceil(actual['height'] * .12))
                    margins = (actual['x'] - selection['x'], actual['y'] - selection['y'],
                               selection['x'] + selection['width'] - actual['x'] - actual['width'],
                               selection['y'] + selection['height'] - actual['y'] - actual['height'])
                    if min(margins) < 0 or max(margins) > pad:
                        raise ValueError('Selection must cover the measured first/last glyphs with only a small margin.')
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                errors.append(f'{text!r}: {exc} {HINT}')
    return errors


def timeline_errors(episode, timeline):
    if not required(episode):
        return []
    from visual_v5 import local_file
    from source_focus import lineage
    from scroll_reading import annotation_bounds_errors
    from emphasis_targets import geometry_errors

    public = episode / 'public'
    errors = []
    focus_shots = {row['id'] for row in (timeline.get('accountMotionPolicy') or {}).get('focusTransitions', [])}
    for shot in timeline.get('visualShots', []):
        media = shot.get('media') or {}
        shot_id = shot['id']
        text_media = media.get('contentKind') in ('text', 'mixed') or (media.get('readability') or {}).get('mode') in ('text', 'mixed')
        marks = [{**mark, 'text':mark.get('targetText')} for mark in media.get('callouts') or []
                 if isinstance(mark, dict) and
                 (text_media or mark.get('targetKind') == 'text-line' or mark.get('type') == 'underline')]
        selections = []
        for row in (media.get('textSelection') or {}).get('selections', []):
            selections.extend(row.get('lines') or [{**row, 'selectionBounds':row.get('bounds')}])
        try:
            if marks or selections:
                source = local_file(public, media.get('asset', ''))
                if not source:
                    raise ValueError('Missing source image for text measurement.')
                issues = verify_rows(source, marks, normalized=True) + verify_rows(source, selections)
                errors.extend(f'{shot_id}: {issue}' for issue in issues)
                if marks:
                    errors.extend(geometry_errors(media, shot_id))
                    errors.extend(annotation_bounds_errors(media, shot_id, timeline.get('presentationVersion', 1)))
            if shot_id in focus_shots and text_media and (crop := lineage(media, public)):
                rows = crop.get('protectedTextRows')
                source = local_file(public, crop.get('derivedFromAsset') or crop.get('sourceAsset') or '')
                if not source or not rows:
                    raise ValueError('Text focus must retain the measured complete rows in its actual original.')
                errors.extend(f'{shot_id}: {issue}' for issue in verify_rows(source, rows))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(f'{shot_id}: {exc} {HINT}')
    return errors
