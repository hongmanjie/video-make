from __future__ import annotations

import re
from typing import Any


ORIGINAL = "original-terms-v1"
SPOKEN_METRICS = "spoken-metrics-v1"
SPOKEN_METRICS_B = "spoken-metrics-podcast-b-v1"
SPOKEN_METRICS_A = "spoken-metrics-magic-a-v1"
# Curly quotation marks make VoxCPM2 drop into a soft quoted register; the
# corner-bracket reading keeps the same words while staying at narration pitch.
SPOKEN_METRICS_CORNER = "spoken-metrics-v1-corner-quotes"
LEGACY = "legacy-aliases"
ORIGINAL_TERM_POLICIES = (ORIGINAL, SPOKEN_METRICS, SPOKEN_METRICS_CORNER, SPOKEN_METRICS_A, SPOKEN_METRICS_B)
# Two unambiguous nonnegative integers attached to this rate unit. Leave
# versions, negative numbers and non-metric dashed names untouched.
_TPS_RANGE = re.compile(
    r"(?<![A-Za-z0-9_.+/%−－–—～~-])(?<![0-9],)"
    r"(?P<low>0|[1-9][0-9]{0,3})[ 	]*[-－–—~～到至][ 	]*"
    r"(?P<high>0|[1-9][0-9]{0,3})[ 	]*(?i:TPS)(?![A-Za-z0-9_/−－–—-]|\.[0-9])"
)


class SpokenAliasError(ValueError):
    pass


def text_policy(content: object) -> str:
    return (content.get("TTS_TEXT_POLICY", LEGACY) if isinstance(content, dict)
            else getattr(content, "TTS_TEXT_POLICY", LEGACY))


def effective_spoken_alias_pairs(content: object, review: object) -> object:
    """Only old episodes consume alias tables."""
    policy = text_policy(content)
    if policy in ORIGINAL_TERM_POLICIES:
        return []
    if policy != LEGACY:
        raise SpokenAliasError(f"Unsupported TTS_TEXT_POLICY: {policy!r}")
    return review.get("spokenAliasPairs", []) if isinstance(review, dict) else []


def normalize_spoken_alias_pairs(value: object) -> list[tuple[str, str]]:
    if not isinstance(value, list):
        raise SpokenAliasError("spokenAliasPairs must be a list.")
    pairs: list[tuple[str, str]] = []
    seen: dict[str, str] = {}
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise SpokenAliasError(f"spokenAliasPairs[{index}] must be an object.")
        surface = str(item.get("surface", "")).strip()
        spoken = str(item.get("spoken", "")).strip()
        if not surface or not spoken:
            raise SpokenAliasError(
                f"spokenAliasPairs[{index}] needs non-empty surface and spoken values."
            )
        key = surface.casefold()
        previous = seen.get(key)
        if previous is not None and previous != spoken:
            raise SpokenAliasError(f"Conflicting spoken aliases for {surface!r}.")
        if previous is None:
            seen[key] = spoken
            pairs.append((surface, spoken))
    return sorted(pairs, key=lambda pair: len(pair[0]), reverse=True)


def apply_spoken_aliases(text: str, value: object) -> str:
    pairs = normalize_spoken_alias_pairs(value)
    if not pairs:
        return text
    mapping = {surface.casefold(): spoken for surface, spoken in pairs}
    alternatives = "|".join(re.escape(surface) for surface, _ in pairs)
    pattern = re.compile(
        rf"(?<![A-Za-z0-9])(?:{alternatives})(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    return pattern.sub(lambda match: mapping[match.group(0).casefold()], text)


def spoken_sentences(sentences: list[Any], value: object, *, policy: str = LEGACY,
                     sentence_pauses: object = None) -> list[str]:
    rendered = [normalize_quantity_reading(normalize_date_reading(apply_spoken_aliases(str(sentence), value)),
                                           preserve_version_space=policy in (SPOKEN_METRICS_A,SPOKEN_METRICS_B))
                for sentence in sentences]
    if sentence_pauses is not None:
        if not isinstance(sentence_pauses, dict):
            raise SpokenAliasError("TTS_SENTENCE_PAUSES must map zero-based sentence indexes to exact clauses.")
        for index, clauses in sentence_pauses.items():
            if type(index) is not int or not 0 <= index < len(rendered) or not isinstance(clauses, (list, tuple)):
                raise SpokenAliasError("TTS sentence pauses need valid sentence indexes and complete clauses.")
            sentence = rendered[index]
            for clause in clauses:
                if not isinstance(clause, str) or not clause.strip() or sentence.count(clause + "，") != 1:
                    raise SpokenAliasError("A TTS sentence pause can only replace a unique existing Chinese comma after the exact clause.")
                sentence = sentence.replace(clause + "，", clause + "。", 1)
            rendered[index] = sentence
    if policy == SPOKEN_METRICS_B:
        from podcast_reading import read_line
        rendered = [read_line(s) for s in rendered]
    if policy == SPOKEN_METRICS_CORNER:
        rendered = [sentence.replace("“", "「").replace("”", "」") for sentence in rendered]
    return [normalize_rate_ranges(s) for s in rendered] if policy in (SPOKEN_METRICS, SPOKEN_METRICS_CORNER, SPOKEN_METRICS_A, SPOKEN_METRICS_B) else rendered


def _small_integer_reading(value: int) -> str:
    digits = '零一二三四五六七八九'
    if value == 0:
        return digits[0]
    result = []
    pending_zero = False
    for digit, unit in zip(f'{value:04d}', '千百十个', strict=True):
        n = int(digit)
        if n == 0:
            pending_zero = bool(result)
            continue
        if pending_zero:
            result.append('零')
            pending_zero = False
        if not (not result and n == 1 and unit == '十'):
            result.append(digits[n])
        if unit != '个':
            result.append(unit)
    return ''.join(result)


def normalize_rate_ranges(text: str) -> str:
    """Make the range explicit without assuming what TPS measures."""
    def replace(match: re.Match[str]) -> str:
        low, high = int(match['low']), int(match['high'])
        if low >= high:
            return match[0]
        return f'{_small_integer_reading(low)}到{_small_integer_reading(high)} TPS'
    return _TPS_RANGE.sub(replace, text)


def speech_draft_hints(sentences: list[str]) -> list[dict]:
    hints = []
    for i, sentence in enumerate(sentences, 1):
        for m in _TPS_RANGE.finditer(sentence):
            if int(m['low']) < int(m['high']):
                hints.append({'sentenceNumber': i, 'phrase': m[0],
                    'hint': '口播写清「到」和每秒测什么；确认是 token/s 时可读「每秒……个 token」。如保留 TPS，模型输入会明确区间。'})
        if re.search(r'倍压\s*[A-Za-z]', sentence):
            hints.append({'sentenceNumber': i, 'phrase': '倍压 + 英文名',
                'hint': '用完整的比较句说清快了多少；例如有两倍证据才写「速度接近 Carbon 的两倍」，英文名保留原样。'})
        if re.search(r'输入[、，,]\s*输出[^。！？]{0,18}?[0-9一二三四五六七八九十]+[、，,]\s*[0-9一二三四五六七八九十]+', sentence):
            hints.append({'sentenceNumber': i, 'phrase': '输入、输出价格并列',
                'hint': '分别说「输入三美元、输出十五美元」之类的完整量价关系，避免连成一个数字。'})
    return hints


def normalize_quantity_reading(text: str, *, preserve_version_space=False) -> str:
    """Explicit small currency amounts only; never rewrite SKU/version tokens."""
    digits = '零一二三四五六七八九'
    def replace(match):
        whole, dot, fraction = match[1].partition('.')
        value = int(whole)
        if value >= 100:  # Leave larger amounts in the original script for TTS.
            return match[0]
        spoken = digits[value] if value < 10 else ('十' if value < 20 else digits[value // 10] + '十') + (digits[value % 10] if value % 10 else '')
        if dot:
            spoken += '点' + ''.join(digits[int(c)] for c in fraction)
        return spoken + match[2]
    result = re.sub(r'(?<![A-Za-z0-9.+-])(\d+(?:\.\d+)?)\s*(美元|人民币|元|刀)(?![A-Za-z0-9])', replace, text)
    if preserve_version_space:
        # Keep a deliberate token boundary such as "V 三 版" in the approved take.
        # No invented pronunciations and no change to numeric SKU tokens or subtitles.
        return re.sub(r'([A-Za-z]\s+[零一二三四五六七八九十点]+)\s+(?=[\u4e00-\u9fff])|(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])',
                      lambda m: m[1] + ' ' if m[1] else '', result)
    # Spaces inserted between Han phrases are presentation whitespace, not pauses.
    return re.sub(r'(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])', '', result)


def normalize_date_reading(text: str) -> str:
    """Keep dates one spoken phrase; display/locked copy remains untouched."""
    def number(value: int) -> str:
        digits = '零一二三四五六七八九'
        if value < 10:
            return digits[value]
        tens = '十' if value < 20 else digits[value // 10] + '十'
        return tens + (digits[value % 10] if value % 10 else '')

    def replace(match: re.Match[str]) -> str:
        month, day = int(match[1]), int(match[2])
        if not 1 <= month <= 12 or not 1 <= day <= 31:
            return match[0]
        return number(month) + '月' + number(day) + match[3]

    return re.sub(r'(?<![\d.])(\d{1,2})\s*月\s*(\d{1,2})\s*([日号])', replace, text)
