"""Script-faithful caption segmentation and measured, at-most-two-line layout."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re
import json
import math
import shutil
import subprocess
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
TOPIC = ROOT.name == 'video-v2'
FONT_SIZE = 62 if TOPIC else 50
MAX_WIDTH = 948 if TOPIC else 824
SPACING = -0.8 if TOPIC else 0.35
VERSION = 2


@lru_cache(maxsize=1)
def protected_terms() -> list[str]:
    return json.loads((ROOT / 'references/caption-protected-terms.json').read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def font():
    path = ROOT / 'public/fonts/NotoSansSC-VF.ttf' if TOPIC else Path('C:/Windows/Fonts/msyhbd.ttc')
    loaded = ImageFont.truetype(str(path), FONT_SIZE)
    if TOPIC:
        loaded.set_variation_by_axes([900])
    return loaded


@lru_cache(maxsize=8192)
def width(text: str) -> float:
    return float(font().getlength(text)) + max(0, len(text) - 1) * SPACING


@lru_cache(maxsize=4096)
def word_boundaries(text: str) -> set[int]:
    """Use the existing Node/ICU Chinese word segmenter, without a new NLP dependency."""
    runtime = ROOT / 'runtime.paths.json'
    configured = json.loads(runtime.read_text(encoding='utf-8')).get('nodeExecutable') if runtime.is_file() else None
    node = configured or shutil.which('node') or str(Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
    script = "const t=JSON.parse(process.argv[1]); const s=new Intl.Segmenter('zh',{granularity:'word'}); console.log(JSON.stringify([...s.segment(t)].map(x=>[...t.slice(0,x.index)].length)));"
    result = subprocess.run([node, '-e', script, json.dumps(text, ensure_ascii=False)],
                            check=True, capture_output=True, encoding='utf-8')
    return set(json.loads(result.stdout))


def boundaries(text: str, additional_terms: tuple[str, ...] = ()) -> list[int]:
    # Keep model/SKU tokens, number+unit expressions and closing punctuation intact.
    # Independent scans: an ASCII-number match must not consume the prefix
    # before the number+unit matcher can protect the entire expression.
    patterns = (
        r'[A-Za-z0-9]+(?:[._+/-][A-Za-z0-9]+)*',
        r'\d+(?:\.\d+)?\s*(?:分钟|小时|美元|人民币|毫秒|个月|月|日|号|年|秒|元|倍|%|％|GB|MB|TB|B)',
    )
    spans = [m.span() for pattern in patterns for m in re.finditer(pattern, text)]
    for term in (*protected_terms(), *additional_terms):
        spans.extend(m.span() for m in re.finditer(re.escape(term), text))
    safe_words = word_boundaries(text)
    return [i for i in range(1, len(text)) if i in safe_words
            if not any(a < i < b for a, b in spans)
            and text[i] not in '，。！？；：、,.!?;:%）】》”’'
            and not text[i - 1].isspace() and text[i - 1] not in '（【《“‘']


def lines(text: str, available_width: int = MAX_WIDTH, additional_terms: tuple[str, ...] = ()) -> list[str] | None:
    if width(text.strip()) <= available_width:
        return [text.strip()]
    choices = []
    for i in boundaries(text, additional_terms):
        left, right = text[:i].strip(), text[i:].strip()
        if not left or not right or max(width(left), width(right)) > available_width:
            continue
        if len(re.sub(r'\W', '', right)) < 3:
            continue
        score = abs(width(left) - width(right))
        if text[i - 1] in '，。！？；：、':
            score -= 180
        choices.append((score, i, left, right))
    if not choices:
        return None
    _, _, left, right = min(choices)
    return [left, right]


def split_clause(text: str) -> list[str]:
    if lines(text) is not None:
        return [text]
    candidates = [i for i in boundaries(text) if lines(text[:i]) is not None
                  and len(re.sub(r'\W', '', text[i:])) >= 4]
    if not candidates:
        raise ValueError(f'Caption has an indivisible token wider than the display: {text!r}')
    # Prefer a meaning boundary when available; otherwise fill the card without a short tail.
    preferred = [i for i in candidates if text[i - 1] in '，。！？；：、 '
                 or text[i:i + 2] in ('并且', '但是', '而且', '以及', '同时', '所以', '已经', '终于')]
    i = max(preferred or candidates)
    return [text[:i]] + split_clause(text[i:])


def split_text(text: str, max_chars: int = 20) -> list[str]:
    # max_chars retained for callers; rendered width is the actual capacity.
    parts = re.findall(r'.+?[，。！？；：]+(?:[”’」』])?|.+$', text, re.S)
    pieces = [part for clause in parts for part in split_clause(clause)]
    return pieces


def phone_font_size(rendered_lines: list[str], presentation: int = 6) -> int:
    from media_stage import dimensions
    # Reserve room for the existing outline and shadow inside the safe width.
    available = dimensions(max(presentation, 6))[0] - 20
    widest = max(map(width, rendered_lines))
    return FONT_SIZE if widest <= available else math.floor(FONT_SIZE * available / widest)


def render_lines(text: str, presentation: int) -> list[str] | None:
    if TOPIC and presentation >= 7:
        from media_stage import CENTERED_WIDTH
        short_quotes = re.findall(r'"[^"\n]{1,12}"', text)
        terms = ('开源', '起草器', '吞吐量', '上下文', *short_quotes)
        fallback_width = max(MAX_WIDTH, math.ceil(width(text) * .6))
        return lines(text, CENTERED_WIDTH - 20, terms) or lines(text, fallback_width, terms) or lines(text)
    return lines(text)


def prepare(captions: list[dict], *, presentation: int = 1) -> list[dict]:
    result = [dict(c) for c in captions]
    i = 0
    while i < len(result):
        current = result[i]
        count = len(re.sub(r'\W', '', current['text']))
        short = count <= 2 or current['endMs'] - current['startMs'] < 600
        if short and len(result) > 1:
            # A dangling tail belongs to the previous words; an introductory clause to the next.
            neighbors = (i - 1, i + 1) if count <= 2 else (i + 1, i - 1)
            for j in neighbors:
                if not 0 <= j < len(result):
                    continue
                a, b = sorted((i, j))
                first, second = result[a], result[b]
                combined = first['text'] + second['text']
                if second['startMs'] - first['endMs'] > 120 or lines(combined) is None:
                    continue
                result[a] = {**first, 'text': combined, 'endMs': second['endMs'],
                             'confidence': min(first['confidence'], second['confidence'])}
                result.pop(b)
                i = max(0, a - 1)
                break
            else:
                i += 1
        else:
            i += 1
    for c in result:
        arranged = render_lines(c['text'], presentation)
        if arranged is None:
            raise ValueError(f'Caption exceeds two lines: {c["text"]!r}')
        c.update(lines=arranged, fontSize=FONT_SIZE, layoutVersion=VERSION)
        if TOPIC and presentation >= 6:
            c['phoneSafeFontSize'] = phone_font_size(arranged, presentation)
    return result


def validate(caption: dict, *, presentation: int = 6) -> list[str]:
    errors = []
    if not re.search(r'[\w\u3400-\u9fff]', caption.get('text', '')):
        errors.append('punctuation-only caption')
    if caption.get('layoutVersion') == VERSION:
        expected = render_lines(caption['text'], presentation)
        if expected is None or caption.get('lines') != expected or caption.get('fontSize') != FONT_SIZE:
            errors.append('stale/overflowing measured caption layout')
        elif TOPIC and 'phoneSafeFontSize' in caption and caption['phoneSafeFontSize'] != phone_font_size(expected, presentation):
            errors.append('stale measured phone-safe caption size')
    return errors


def same_text(actual: str, expected: str) -> bool:
    return re.sub(r'\s', '', actual) == re.sub(r'\s', '', expected)
