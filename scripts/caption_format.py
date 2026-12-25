"""Display-only caption formatting helpers.

The spoken narration remains the source text for forced alignment and TTS. This
module changes only the text shown on screen, so natural Chinese pronunciation
does not have to become unnatural just to make subtitles numeric.
"""

from __future__ import annotations

import re


CAPTION_NUMERIC_STYLES = {"arabic", "legacy-native", "verbatim"}
CAPTION_NUMERIC_POLICY_START_DATE = "2026-08-19"


def default_caption_numeric_style(episode_date: str | None) -> str:
    """Keep pre-policy episodes stable while making new episodes Arabic by default."""

    if episode_date and episode_date >= "2026-09-23":
        return "verbatim"
    if episode_date and episode_date >= CAPTION_NUMERIC_POLICY_START_DATE:
        return "arabic"
    return "legacy-native"

_DIGITS = {
    "零": "0",
    "〇": "0",
    "一": "1",
    "二": "2",
    "两": "2",
    "三": "3",
    "四": "4",
    "五": "5",
    "六": "6",
    "七": "7",
    "八": "8",
    "九": "9",
}
_DIGIT_CHARS = set(_DIGITS)
_NUMBER_CHARS = _DIGIT_CHARS | {"十", "百", "千", "万", "亿", "点"}
_NUMBER_SPAN = re.compile(r"[零〇一二三四五六七八九十百千万亿两点]+")

# Only convert Chinese numbers when the surrounding text clearly uses them as
# a quantity/date/version. This avoids changing idioms such as “一回事”.
_NUMERIC_SUFFIXES = tuple(
    sorted(
        {
            "%",
            "亿美元",
            "美元",
            "人民币",
            "亿元",
            "万元",
            "元",
            "吉瓦",
            "兆瓦",
            "千瓦",
            "瓦",
            "KB",
            "MB",
            "GB",
            "TB",
            "PB",
            "B",
            "分钟",
            "秒钟",
            "秒",
            "小时",
            "天",
            "周",
            "季度",
            "年",
            "月",
            "日",
            "毫秒",
            "项",
            "条",
            "个",
            "次",
            "位",
            "人",
            "家",
            "座",
            "份",
            "件",
            "组",
            "张",
            "台",
            "块",
            "段",
            "层",
            "级",
            "版",
            "档",
            "代",
            "款",
            "种",
            "类",
            "页",
            "岁",
            "公里",
            "米",
            "倍",
            "号",
            "用户",
            "模型",
            "功能",
            "版本",
            "股",
            "财年",
        },
        key=len,
        reverse=True,
    )
)
_VERSION_SUFFIXES = ("高级版", "专业版", "基础版", "标准版", "快速版")
_NUMERIC_MODIFIERS = ("多", "余", "左右", "以上", "以下", "来")


def _parse_integer(token: str) -> int | None:
    if not token:
        return None
    if all(char in _DIGIT_CHARS for char in token):
        return int("".join(_DIGITS[char] for char in token))

    small_units = {"十": 10, "百": 100, "千": 1000}
    large_units = {"万": 10_000, "亿": 100_000_000}
    total = 0
    section = 0
    number = 0
    for char in token:
        if char in _DIGITS:
            number = int(_DIGITS[char])
        elif char in small_units:
            if number == 0:
                number = 1
            section += number * small_units[char]
            number = 0
        elif char in large_units:
            section += number
            if section == 0:
                section = 1
            total += section * large_units[char]
            section = 0
            number = 0
        else:
            return None
    return total + section + number


def chinese_number_to_arabic(token: str) -> str:
    """Convert a Chinese numeric token while leaving unsupported text intact."""

    # Keep Chinese large-number units as units: “十五亿美元” should display as
    # “15亿美元”, not as the much less readable “1500000000美元”.
    if token.endswith(("万", "亿")) and len(token) > 1:
        coefficient_token = token[:-1]
        if "点" in coefficient_token:
            # Decimal amounts such as “二点五亿” are common in reported
            # revenue/valuation figures. Convert only the coefficient and
            # keep the large-number unit visible for readability.
            coefficient = chinese_number_to_arabic(coefficient_token)
            if coefficient != coefficient_token:
                return f"{coefficient}{token[-1]}"
        else:
            coefficient = _parse_integer(coefficient_token)
            if coefficient is not None:
                return f"{coefficient}{token[-1]}"
    if "点" in token:
        integer_part, decimal_part = token.split("点", 1)
        integer_value = _parse_integer(integer_part)
        if integer_value is None or not decimal_part or not all(char in _DIGIT_CHARS for char in decimal_part):
            return token
        decimals = "".join(_DIGITS[char] for char in decimal_part)
        return f"{integer_value}.{decimals}"
    value = _parse_integer(token)
    return str(value) if value is not None else token


def display_numeric_phrase_end(text: str, start: int, end: int) -> int:
    """Return the end of a quantity phrase so caption splitting keeps it intact."""

    token = text[start:end]
    if not _is_numeric_context(text, start, end, token):
        return end
    tail = text[end:]
    consumed = 0
    for modifier in _NUMERIC_MODIFIERS:
        if tail.startswith(modifier):
            consumed += len(modifier)
            tail = tail[len(modifier) :]
            break
    for suffix in _NUMERIC_SUFFIXES:
        if tail.startswith(suffix):
            return end + consumed + len(suffix)
    for suffix in _VERSION_SUFFIXES:
        if tail.startswith(suffix):
            return end + consumed + len(suffix)
    return end


def _is_numeric_context(text: str, start: int, end: int, token: str) -> bool:
    # These are lexicalized phrases, not quantities. Turning them into
    # ``2次开发`` or ``同1组题`` makes otherwise natural Chinese subtitles look
    # machine-normalized.
    if token == "二" and text[end:].startswith("次开发"):
        return False
    if token == "一" and start > 0 and text[start - 1] == "同":
        return False
    if token == "一" and start > 0 and text[start - 1] == "下" and text[end:].startswith("代"):
        return False
    if start > 0 and text[start - 1] == "第":
        return True
    tail = text[end:]
    # Chinese quantity phrases often insert a range modifier before the
    # classifier: “四百多个模型”, “八十多亿美元”, “三十余家提供商”. The
    # number is still an explicit quantity and must render as 400多个/80多亿/30余.
    tail_without_modifier = tail
    for modifier in _NUMERIC_MODIFIERS:
        if tail_without_modifier.startswith(modifier):
            tail_without_modifier = tail_without_modifier[len(modifier) :]
            break
    if any(tail_without_modifier.startswith(suffix) for suffix in _NUMERIC_SUFFIXES):
        return True
    if len(token) >= 2 and any(tail.startswith(suffix) for suffix in _VERSION_SUFFIXES):
        return True
    # Version aliases are often spoken as “三点八的二十七B版本”. The first
    # number has no suffix of its own, but the following number makes the
    # version context unambiguous.
    if tail.startswith("的"):
        following = _NUMBER_SPAN.match(tail[1:])
        if following:
            following_tail = tail[1 + following.end() :]
            if any(following_tail.startswith(suffix) for suffix in _NUMERIC_SUFFIXES):
                return True
            if len(following.group(0)) >= 2 and any(
                following_tail.startswith(suffix) for suffix in _VERSION_SUFFIXES
            ):
                return True
    return False


def format_caption_text(text: str, style: str = "arabic") -> str:
    """Format quantity/date/version numerals for visible subtitles only."""

    if style in {"legacy-native", "verbatim"}:
        return text
    if style != "arabic":
        raise ValueError(f"Unsupported caption numeric style: {style!r}")

    output: list[str] = []
    cursor = 0
    for match in _NUMBER_SPAN.finditer(text):
        token = match.group(0)
        output.append(text[cursor : match.start()])
        # When a range modifier separates the coefficient from a large unit,
        # the regex sees “八十多” as “八十” + “亿”. Keep the unit attached to
        # the already-converted coefficient instead of turning bare “亿” into
        # 100000000.
        prefix = text[: match.start()].rstrip()
        separated_large_unit = (
            (token in {"万", "亿"} or token.startswith(("万", "亿")))
            and bool(prefix)
            and (
                prefix[-1] in {"多", "余"}
                or prefix[-1] in {"万", "亿"}
                or (prefix[-1].isascii() and prefix[-1].isdigit())
            )
        )
        if not separated_large_unit and _is_numeric_context(text, match.start(), match.end(), token):
            output.append(chinese_number_to_arabic(token))
        else:
            output.append(token)
        cursor = match.end()
    output.append(text[cursor:])
    return "".join(output)


def caption_numeric_mismatch(text: str, style: str = "arabic") -> str | None:
    """Return the expected display text when a caption still uses Chinese numerals."""

    expected = format_caption_text(text, style)
    return expected if expected != text else None
