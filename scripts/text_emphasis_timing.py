"""Match rendered text emphasis to the complete throughput number and spoken timing."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import re
import unicodedata

from align_voiceover import normalized_with_spans
from caption_format import chinese_number_to_arabic
from text_selection import frame_at, row_action_ms, timing_factor

NUMBER = r'(?:[0-9０-９]+(?:[.．][0-9０-９]+)?|[零〇一二两三四五六七八九十百千万億亿點点]+)'
RATE = re.compile(
    rf'(?<![0-9A-Za-z.．])(?P<start>每秒\s*(?:(?:可以|可|能|能生成|能输出|生成|输出|跑出|达到|约|大约|近|超过|高达|最多)\s*){{0,4}})?(?P<low>{NUMBER})'
    rf'(?:\s*[-–—~～到至]\s*(?P<high>{NUMBER}))?\s*'
    r'(?:个|枚)?\s*(?P<unit>tokens?|toks?|tps|词元|詞元|令牌)'
    r'(?![A-Za-z])(?:\s*(?P<suffix>[/／]\s*(?:s(?:ec(?:ond)?)?|秒)(?![A-Za-z])|per\s+second|每秒))?',
    re.IGNORECASE,
)


def rates(text):
    for match in RATE.finditer(text):
        if not (match['start'] or match['suffix'] or match['unit'].lower() == 'tps'):
            continue
        numbers = []
        for name in ('low', 'high'):
            if token := match[name]:
                token = unicodedata.normalize('NFKC', token).replace('點', '点').replace('億', '亿')
                try:
                    numbers.append(Decimal(chinese_number_to_arabic(token)))
                except InvalidOperation:
                    break
        else:
            yield tuple(numbers), match.span('low')[0], match.end(), match[0]


def text_actions(timeline, text_runs, planned, explicit):
    fps = timeline['fps']
    frame_ms = 1000/fps
    compiled = {beat['id']: beat for beat in planned if beat['kind'] == 'evidence-lift'}
    for beat in explicit:
        if beat['id'] in compiled and not compiled[beat['id']]['target'].get('region'):
            state = compiled[beat['id']]
            yield {'kind':'lift', 'shotIds':[state['shotId']],
                   'text':' '.join(row['text'] for row in beat['lines']),
                   'bounds':state['target']['bounds'],
                   'action':state['startFrame'], 'end':state['endFrame']}
    for run in text_runs:
        start, end = run['startFrame'], run['endFrame']
        plan = run['plan']
        factor = timing_factor(plan, (end-start)*frame_ms)
        for index, row in enumerate(plan['selections']):
            lift = row.get('treatment') == 'lift'
            event = 'text-lift' if lift else 'selection-settle'
            on = start + frame_at(row_action_ms(row, event)*factor, fps)
            if index+1 < len(plan['selections']):
                next_row = plan['selections'][index+1]
                approach = 0 if next_row.get('treatment') == 'lift' else 340
                visible_until = start + frame_at(next_row['startMs']*factor-approach, fps)
            else:
                visible_until = end
            if row.get('endMs') is not None:
                visible_until = min(visible_until, start + frame_at(row['endMs']*factor, fps))
            yield {'kind':'lift' if lift else 'selection', 'shotIds':run['shotIds'],
                   'text':row['text'], 'bounds':row.get('textBounds') or row.get('bounds'),
                   'action':on, 'end':min(end, visible_until)}


def same_target(left, right):
    if ' '.join(left['text'].split()).casefold() == ' '.join(right['text'].split()).casefold():
        return True
    a, b = left['bounds'], right['bounds']
    if not a or not b:
        return False
    horizontal = min(a['x']+a['width'], b['x']+b['width']) - max(a['x'], b['x'])
    vertical = min(a['y']+a['height'], b['y']+b['height']) - max(a['y'], b['y'])
    return min(horizontal, vertical) > 0 and horizontal*vertical >= .8*min(
        a['width']*a['height'], b['width']*b['height'])


def check(timeline, sentences, timings, text_runs, planned, explicit, frame_for_narration):
    if timeline.get('presentationVersion',1) < 6:
        return
    shots, fps = timeline.get('visualShots', []), timeline['fps']
    by_shot = defaultdict(list)
    treatments = defaultdict(list)
    previous, group = None, 0
    groups = {}
    for shot in shots:
        if (not previous or shot['startMs'] != previous['endMs'] or
                (shot.get('media') or {}).get('asset') != (previous.get('media') or {}).get('asset')):
            group += 1
        groups[shot['id']] = group
        previous = shot
    for action in text_actions(timeline, text_runs, planned, explicit):
        for ident in action['shotIds']:
            by_shot[ident].append(action)
        group = treatments[groups[action['shotIds'][0]]]
        if any(act['kind'] != action['kind'] and same_target(act, action) for act in group):
            raise ValueError(f'{action["shotIds"][0]}: choose one of drag selection or glass lift for the same text in this continuous passage.')
        group.append(action)

    offset = 0
    for index, sentence in enumerate(sentences):
        _, spans = normalized_with_spans(sentence)
        cue = (timeline.get('cues') or [])[index:index+1]
        chapter = (cue[0].get('chapter') or '').lower() if cue else ''
        opening = index < 2 or chapter in ('intro', 'opening', 'hook', '开头', '开场')
        if opening:
            for value, left, right, phrase in rates(sentence):
                chars = [n for n, (a,b) in enumerate(spans) if a < right and b > left]
                if not chars or not timings or offset+chars[-1] >= len(timings):
                    raise ValueError('Opening throughput emphasis needs the real word alignment.')
                start = frame_for_narration(timings[offset+chars[0]]['startMs'], 'start')
                end = frame_for_narration(timings[offset+chars[-1]]['endMs'], 'end')
                midpoint = (start+end)//2
                shot = next((s for s in shots if frame_at(s['startMs'],fps) <= midpoint < frame_at(s['endMs'],fps)), None)
                media = (shot.get('media') or {}) if shot else {}
                if (media.get('kind') != 'image' or media.get('purpose') != 'evidence' or
                        media.get('contentKind') not in ('text', 'mixed')):
                    continue
                actions = by_shot[shot['id']]
                if not any(start-frame_at(250,fps) <= action['action'] <= end and action['end'] >= end and
                           any(candidate == value for candidate, *_ in rates(action['text'])) for action in actions):
                    raise ValueError(f'{shot["id"]}: at the spoken {phrase!r}, measure and emphasize the complete speed value and unit on this evidence using selection or evidence-lift.')
        offset += len(spans)
