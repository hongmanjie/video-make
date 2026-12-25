"""Bind a glass magnifier to an actual AA Intelligence Index column and spoken score."""
import math
import re

from PIL import Image

from attachment_reveal import RECT, contains
from caption_format import chinese_number_to_arabic
from text_selection import frame_at
from visual_v5 import local_file, sha

METRIC = 'aa-intelligence-index'
HEADING = re.compile(r'artificial\s*analysis\s*intelligence\s*index|aa\s*(?:智商榜|(?:榜单)?\s*的?\s*智能(?:指数|得分|评分))', re.I)
SCORE = re.compile(
    r'(?<![\d.])([0-9]+(?:\.[0-9]+)?|[零〇一二两三四五六七八九十百]+(?:点[零〇一二三四五六七八九]+)?)'
    r'\s*分(?!钟|半钟|析|开|组|之一|布|别|差|制|比)'
)


def metric(media):
    return (media.get('chartMetric') == METRIC or
            (media.get('contentKind') == 'chart' and HEADING.search(str((media.get('readability') or {}).get('targetText', '')))))


def score_matches(text):
    for match in SCORE.finditer(text):
        try:
            yield match, float(chinese_number_to_arabic(match[1]))
        except ValueError:
            continue


def measured_rect(rect, outer, label):
    if (not isinstance(rect, dict) or any(type(rect.get(k)) is not int for k in RECT) or
            min(rect['width'], rect['height']) <= 0 or not contains(outer, rect)):
        raise ValueError(f'{label}: measure the complete rectangle in the chart’s original pixels.')
    return {key: rect[key] for key in RECT}


def resolve_targets(episode, timeline, entry, beat, anchor, stable_view, transition_overlaps):
    shots = timeline.get('visualShots') or []
    matching = [shot for shot in shots if shot.get('id') == beat.get('shotId')]
    if len(matching) != 1:
        raise ValueError('AA glasses need the existing shotId of the real Intelligence Index chart.')
    shot = matching[0]
    media = shot['media']
    if (not metric(media) or media.get('kind') != 'image' or media.get('contentKind') != 'chart' or
            media.get('fit', 'contain') != 'contain' or media.get('focus', '50% 50%') != '50% 50%' or
            any(media.get(k) for k in ('textSelection', 'scroll', 'callouts', 'viewerTextTreatment','readFocus'))):
        raise ValueError('Use a centered original or the relevant region of the AA Intelligence Index chart; retain complete labels, scores, and comparison context.')
    asset = local_file(episode / 'public', media['asset'])
    if asset is None:
        raise ValueError('Use a registered local AA chart image.')
    with Image.open(asset) as img:
        width, height = img.size
    if (width, height) != (media.get('imageWidth'), media.get('imageHeight')):
        raise ValueError('AA chart dimensions changed; remeasure the actual source.')
    view = {'x': 0, 'y': 0, 'width': width, 'height': height}
    coordinate_space = beat.get('coordinateSpace','shot')
    if coordinate_space not in ('shot','retained-original'):
        raise ValueError('Use coordinateSpace=shot or retained-original for source pixel measurements.')
    if media.get('cropLineage'):
        from chart_context import errors as chart_errors
        from source_focus import retained_view
        if problems := chart_errors(media,episode/'public',shot['id']):
            raise ValueError(' '.join(problems))
        if coordinate_space == 'retained-original':
            view = retained_view(media,episode/'public')['bounds']
    fps = timeline['fps']
    first_frame = frame_at(shot['startMs'], fps)
    last_frame = stable_view(first_frame, media)
    items = beat.get('items')
    if not isinstance(items, list) or not items or any(not isinstance(row, dict) for row in items):
        raise ValueError('Add one measured AA column for each model score spoken on this chart.')
    chart = {'asset': media['asset'], 'sourceSha256': sha(asset), 'sourceWidth': width, 'sourceHeight': height}
    result = []
    for index, row in enumerate(items, 1):
        model, score = row.get('model'), row.get('score')
        if not isinstance(model, str) or not model.strip() or not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score):
            raise ValueError('Record the exact model name and score shown in this column.')
        at = row.get('at')
        start = anchor(at)
        mention = [m for m, value in score_matches(at['text']) if value == score]
        if at.get('edge', 'start') != 'start' or len(mention) != 1:
            raise ValueError(f'{model}: anchor to the actual model and score phrase, including the number followed by 分.')
        spoken_end = anchor({**at, 'edge': 'end'})
        if not first_frame <= start < spoken_end <= last_frame or (result and start <= result[-1]['startFrame']):
            raise ValueError(f'{model}: put the ordered score phrases on one continuous view of the same chart.')
        bar = measured_rect(row.get('bar'), view, f'{model} bar')
        number = measured_rect(row.get('number'), bar, f'{model} number')
        # A measured region stays visible throughout the chart shot. Only the
        # glass target is rebased from retained original pixels to that region.
        for rect in (bar,number):
            rect['x'] -= view['x']
            rect['y'] -= view['y']
        result.append({**entry, 'kind': 'aa-score', 'id': f'{entry["id"]}.{index}', 'shotId': shot['id'],
                       'startFrame': start, 'mentionFrame': anchor(at, mention[0].span()),
                       'endFrame': min(last_frame, max(start + frame_at(950, fps), spoken_end + frame_at(250, fps))),
                       'target': {**chart, 'model': model, 'score': score, 'bar': bar, 'number': number}})
    for current, next_target in zip(result, result[1:]):
        current['endFrame'] = min(current['endFrame'], next_target['startFrame'])
    for row in result:
        if row['mentionFrame'] >= row['endFrame']:
            raise ValueError(f'{row["target"]["model"]}: the next lens may only start after this score is spoken.')
        if transition_overlaps(row['startFrame'], row['endFrame']):
            raise ValueError(f'{row["target"]["model"]}: let the chart settle before magnifying the score.')
    return result


def check_coverage(sentences, timings, timeline, targets, frame_for_narration):
    """Every explicit score spoken over a marked chart must have its own matching lens."""
    from align_voiceover import normalized_with_spans

    if not timings:
        return
    fps = timeline['fps']
    score_shots = [(frame_at(shot['startMs'], fps), frame_at(shot['endMs'], fps))
                   for shot in timeline.get('visualShots', []) if metric(shot.get('media') or {})]
    offset = 0
    for index, sentence in enumerate(sentences, 1):
        names_metric = HEADING.search(sentence)
        folded, spans = normalized_with_spans(sentence)
        if score_shots or names_metric:
            for match, value in score_matches(sentence):
                # A difference between two scores is not a model's bar value.
                if re.search(r'(?:差|超出|超过了|高出|高了|低了|低于|少了|多了|领先|落后|提升|下降|降了|涨了)\s*$', sentence[:match.start()]):
                    continue
                char = next((i for i, (start, end) in enumerate(spans) if start < match.end() and end > match.start()), None)
                if char is None:
                    continue
                frame = frame_for_narration(timings[offset + char]['startMs'], 'start')
                if not names_metric and not any(left <= frame < right for left, right in score_shots):
                    continue
                if not any(row['mentionFrame'] == frame and row['target']['score'] == value for row in targets):
                    raise ValueError(f'Sentence {index}: bind {match[0]!r} to its own AA Intelligence Index column and aligned phrase.')
        offset += len(folded)
