"""Complete source text selections and per-row geometry; never approve pixels."""
from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import re

POLICY = 'complete-target-v1'
STYLE = json.loads((Path(__file__).resolve().parents[1] / 'references/emphasis-style.json').read_text(encoding='utf-8'))
RECT_KEYS = ('x', 'y', 'width', 'height')


def text_key(value):
    return re.sub(r'\s+', '', str(value))


def rect(value):
    numbers = [value.get(k) for k in RECT_KEYS]
    if not all(type(v) in {int, float} and math.isfinite(v) for v in numbers):
        raise ValueError('Measure each target on the actual source image; use finite normalized coordinates.')
    x, y, w, h = numbers
    if min(x, y) < 0 or min(w, h) <= 0 or x+w > 1 or y+h > 1:
        raise ValueError('The complete target must fit inside the original image; expand the source crop if necessary.')
    return dict(zip(RECT_KEYS, numbers))


def expand_targets(targets, name, content_kind):
    """A complete phrase can wrap: explicit lines must reproduce all of it.

    Flat targets remain supported for a single complete row. Coordinates always
    describe that row's ink/selection bounds, including for an underline.
    """
    result = []
    for index, target in enumerate(targets):
        if not isinstance(target, dict) or not str(target.get('targetText', '')).strip() or not target.get('factId'):
            raise ValueError('Every complete target needs its actual targetText and factId.')
        kind = target.get('targetKind', 'region' if content_kind in {'chart', 'table'} else 'text-line')
        if kind not in {'text-line', 'region'}:
            raise ValueError('targetKind must identify a text-line or a complete chart/visual region.')
        if name == 'underline' and kind != 'text-line':
            raise ValueError('Underlines require one measured text row at a time; use a complete region box for charts.')
        lines = target.get('lines')
        if lines is None:
            if '\n' in target['targetText']:
                raise ValueError('Wrapped text needs lines[] with one measured rectangle per actual row.')
            lines = [{**rect(target), 'text': target['targetText']}]
        if not isinstance(lines, list) or not lines or (kind == 'region' and len(lines) != 1):
            raise ValueError('Provide actual lines[] for a text phrase, or one complete region rectangle.')
        if any(not isinstance(line, dict) or not isinstance(line.get('text'), str) or not line['text'].strip() or '\n' in line['text'] for line in lines):
            raise ValueError('Each measured line needs its exact visible text; do not put multiple rows in one rectangle.')
        if text_key(''.join(line['text'] for line in lines)) != text_key(target['targetText']):
            raise ValueError('Measured lines must cover the complete targetText, including the first/last characters and necessary qualifiers.')
        previous = None
        for line_index, line in enumerate(lines):
            bounds = rect(line)
            if previous and previous['y'] + previous['height'] > bounds['y'] + 1e-8:
                raise ValueError('Text-row selections must be in reading order without crossing/overlapping adjacent rows.')
            previous = bounds
            item = deepcopy({k:v for k,v in target.items() if k != 'lines'})
            item.update(bounds, targetText=line['text'], targetKind=kind,
                        selectionId=f'{name}-target-{index+1}', selectionText=target['targetText'],
                        lineIndex=line_index, lineCount=len(lines))
            if kind == 'text-line':
                item['textBounds'] = bounds
                if 'glyphMeasurement' in line:
                    item['glyphMeasurement'] = line['glyphMeasurement']
            result.append(item)
    return result


def geometry_errors(media, prefix='annotation'):
    if media.get('annotationTargetPolicy') != POLICY:
        return []
    errors, groups = [], {}
    for mark in media.get('callouts') or []:
        try:
            bounds = rect(mark)
            key = mark.get('selectionId')
            if not key or mark.get('targetKind') not in {'text-line', 'region'}:
                raise ValueError('keep the complete selection identity and measured targetKind')
            if mark['targetKind'] == 'text-line':
                ink = rect(mark.get('textBounds') or {})
                if mark.get('type') in ('box','circle'):
                    from attachment_reveal import contains
                    if not contains(bounds,ink):
                        raise ValueError('the closed mark must contain the whole measured text row')
                elif ink != bounds:
                    raise ValueError('the mark must match the measured row, with no cropped letters or neighboring line')
            if mark.get('type') == 'underline' and mark['targetKind'] != 'text-line':
                raise ValueError('an underline must identify its actual single text row')
            groups.setdefault(key, []).append(mark)
        except (ValueError, TypeError, AttributeError) as exc:
            errors.append(f'{prefix}: {exc}.')
    for key, lines in groups.items():
        try:
            if any(type(m.get('lineIndex')) is not int or type(m.get('lineCount')) is not int for m in lines):
                raise ValueError('keep actual integer line indices/counts')
            ordered = sorted(lines, key=lambda m:m['lineIndex'])
            full = ordered[0].get('selectionText', '')
            if not full or any(m.get('selectionText') != full or m['lineCount'] != len(lines) for m in lines):
                raise ValueError('keep every row of the same complete phrase')
            if [m['lineIndex'] for m in ordered] != list(range(len(lines))):
                raise ValueError('a text selection has a missing/duplicate line')
            if text_key(''.join(m.get('targetText', '') for m in ordered)) != text_key(full):
                raise ValueError('the marked rows omit part of the complete phrase')
            for first, second in zip(ordered, ordered[1:]):
                if first['y'] + first['height'] > second['y'] + 1e-8:
                    raise ValueError('a mark crosses an adjacent text row')
                if first.get('startMs', 0) + first.get('drawMs', 0) > second.get('startMs', 0):
                    raise ValueError('finish the previous row before drawing the next row')
        except (ValueError, TypeError, KeyError) as exc:
            errors.append(f'{prefix}/{key}: {exc}.')
    return errors


def shape_keeps_glyphs(mark,source_width,source_height,scale):
    """The painted closed stroke must stay outside the entire measured glyph box."""
    try:
        ink, shape = rect(mark.get('textBounds') or {}), rect(mark)
    except (ValueError,TypeError,AttributeError):
        return False
    dimensions=(source_width*scale,source_height*scale)
    axes = ('x','y')
    spans = ('width','height')
    center = [(shape[pos]+shape[size]/2)*dim for pos,size,dim in zip(axes,spans,dimensions)]
    radii = [shape[size]*dim/2-5 for size,dim in zip(spans,dimensions)]
    if min(radii) <= 0:
        return False
    offsets = [max(abs(ink[pos]*dim-c),abs((ink[pos]+ink[size])*dim-c))/r
               for pos,size,dim,c,r in zip(axes,spans,dimensions,center,radii)]
    return (sum(offset**2 for offset in offsets) if mark['type']=='circle' else max(offsets)) <= 1+1e-8


def review_checks(media):
    if media.get('annotationTargetPolicy') != POLICY:
        return ()
    checks = ('completeTargetCovered', 'adjacentRowsUntouched')
    if any(m.get('type') == 'underline' for m in media.get('callouts') or []):
        checks += ('underlineAlignedBelowText',)
    return checks


def style_signature(media):
    return STYLE if any(m.get('type') in {'highlight', 'underline'} for m in media.get('callouts') or []) else None
