from __future__ import annotations

import argparse
import hashlib
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from episode_paths import resolve_episode_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from resource_paths import resource
from spoken_aliases import SpokenAliasError, effective_spoken_alias_pairs, spoken_sentences, text_policy, ORIGINAL_TERM_POLICIES


_BASE_TRADITIONAL_TO_SIMPLIFIED = {
        "蘋": "苹",
        "來": "来",
        "庫": "库",
        "將": "将",
        "轉": "转",
        "執": "执",
        "長": "长",
        "並": "并",
        "離": "离",
        "開": "开",
        "這": "这",
        "會": "会",
        "從": "从",
        "繼": "继",
        "續": "续",
        "擴": "扩",
        "產": "产",
        "務": "务",
        "賬": "账",
        "觀": "观",
        "約": "约",
        "漲": "涨",
        "億": "亿",
        "則": "则",
        "業": "业",
        "時": "时",
        "過": "过",
        "類": "类",
        "設": "设",
        "備": "备",
        "經": "经",
        "與": "与",
        "換": "换",
        "責": "责",
        "參": "参",
        "為": "为",
        "見": "见",
        "實": "实",
        "應": "应",
        "機": "机",
        "極": "极",
        "龐": "庞",
        "規": "规",
        "模": "模",
        "證": "证",
        "明": "明",
        "變": "变",
        "用": "用",
        "戶": "户",
        "觀": "观",
        "察": "察",
        "系": "系",
        "統": "统",
        "裡": "里",
        "煙": "烟",
}

# Whisper's own writing noise, not speech defects: traditional variants, and
# number spellings (Whisper emits Arabic digits for spoken Chinese numerals).
# Folding both sides of the comparison keeps these out of the similarity score
# and out of the legacy omission/insertion gate. The folded text is only used
# for alignment and comparison, never for display.
_EXTRA_TRADITIONAL_TO_SIMPLIFIED = {
    "殺": "杀", "瘋": "疯", "發": "发", "預": "预", "測": "测", "單": "单",
    "頭": "头", "戲": "戏", "僅": "仅", "還": "还", "體": "体", "麼": "么",
    "內": "内", "網": "网", "極": "极", "實": "实", "從": "从", "個": "个",
    "話": "话", "們": "们", "組": "组", "圖": "图", "說": "说", "為": "为",
    "東": "东", "車": "车", "馬": "马", "鳥": "鸟", "雞": "鸡", "劉": "刘",
    "葉": "叶", "萬": "万", "與": "与", "醜": "丑", "蓋": "盖", "蘇": "苏",
    "範": "范", "業": "业", "叢": "丛", "書": "书", "後": "后", "終": "终",
    "於": "于", "爭": "争", "議": "议", "論": "论", "關": "关", "問": "问",
    "題": "题", "現": "现", "報": "报", "導": "导", "稱": "称", "數": "数",
    "據": "据", "點": "点", "擊": "击", "眾": "众", "學": "学", "習": "习",
    "環": "环", "評": "评", "試": "试", "驗": "验", "價": "价", "錢": "钱",
    "優": "优", "勢": "势", "項": "项", "鏈": "链", "頁": "页", "顯": "显",
    "頻": "频", "質": "质", "號": "号", "碼": "码", "達": "达", "標": "标",
    "準": "准", "確": "确", "認": "认", "識": "识", "錯": "错", "誤": "误",
    "專": "专", "屬": "属", "臺": "台", "灣": "湾", "聽": "听", "讀": "读",
    "寫": "写", "語": "语", "詞": "词", "節": "节", "選": "选", "擇": "择",
    "決": "决", "動": "动", "畫": "画", "聲": "声", "響": "响", "樂": "乐",
    "輕": "轻", "鬆": "松", "緊": "紧", "難": "难", "簡": "简", "複": "复",
    "雜": "杂", "舊": "旧", "佈": "布", "線": "线", "歷": "历", "曆": "历",
    "臉": "脸", "記": "记", "錄": "录", "檔": "档", "視": "视", "聯": "联",
    "繫": "系", "計": "计", "電": "电", "腦": "脑", "軟": "软", "雲": "云",
    "邊": "边", "緣": "缘", "虛": "虚", "擬": "拟", "強": "强", "調": "调",
    "對": "对", "該": "该", "夠": "够", "沒": "没", "無": "无", "講": "讲",
    "聞": "闻", "譜": "谱", "穩": "稳", "態": "态", "幣": "币", "買": "买",
    "賣": "卖", "賺": "赚", "虧": "亏", "損": "损", "風": "风", "險": "险",
    "資": "资",
}

# Whisper writes a spoken Latin product name with the closest Chinese syllable.
# The TTS receives the original Latin term (TTS_TEXT_POLICY=original-terms-v1),
# so the reference keeps "qwen" while Whisper-small transcribes it as 昆; that
# script difference alone drains the similarity score and trips the caption
# confidence gate (2026-10-11: 0.8981 -> 0.9619 once folded). This is a script
# choice, not a speech defect, and folding both sides keeps omissions,
# insertions and repetitions fully covered by the ASR quality gate.
_ASR_LATIN_TERM_RENDERINGS = {
    "昆": "qwen",
}

TRADITIONAL_TO_SIMPLIFIED = str.maketrans(
    {
        **_BASE_TRADITIONAL_TO_SIMPLIFIED,
        **_EXTRA_TRADITIONAL_TO_SIMPLIFIED,
        # 2026-10-10：Whisper small 在同一份中文旁白里混出了这批繁体字形，
        # 旧表漏掉它们，字形差异被算进相似度（真实语音相似度 0.857 被压低，
        # 触发字幕置信度门禁）。这些是转写字形噪声，不是发音缺陷，按该表
        # 既定用途补齐；两边同时折叠，不会掩盖真实错读。
        "區": "区", "國": "国", "壓": "压", "擠": "挤", "構": "构",
        "檻": "槛", "營": "营", "當": "当", "礎": "础", "禦": "御",
        "築": "筑", "臨": "临", "著": "着", "託": "托", "費": "费",
        "賽": "赛", "輸": "输", "門": "门", "陣": "阵", "隨": "随",
        "雙": "双", "齊": "齐", "億": "亿", "覺": "觉", "規": "规",
    }
)

_CN_DIGIT = {
    "零": "0", "〇": "0", "一": "1", "二": "2", "两": "2", "三": "3",
    "四": "4", "五": "5", "六": "6", "七": "7", "八": "8", "九": "9",
}
_CN_UNIT = {"十": 10, "百": 100, "千": 1000}
_CN_BIG_UNIT = {"万": 10000, "亿": 100000000}
_CN_NUMERAL_CHARS = frozenset([*_CN_DIGIT, *_CN_UNIT, *_CN_BIG_UNIT, "点"])
_CN_SUFFIX_MULTIPLIER = {"万亿": 10**12, "万": 10**4, "亿": 10**8}
_ARABIC_WITH_SUFFIX = re.compile(r"(\d+(?:\.\d+)?)(万亿|万|亿)")
# A numeric run may mix Arabic digits, the decimal point and Chinese numeral
# characters. Runs must be maximal across all of these so that folding sees
# across Whisper word boundaries (Whisper often splits "75" and "万").
_NUMERIC_RUN_CHARS = frozenset([*_CN_NUMERAL_CHARS, *"0123456789."])


def _parse_chinese_numeral(run: str) -> str | None:
    """Fold a Chinese numeral run to Arabic; only comparison-safe, never displayed."""
    if not any(char in _CN_DIGIT for char in run):
        return None
    integer, dot, fraction = run.partition("点")
    suffix = ""
    if dot:
        while fraction and fraction[-1] in _CN_BIG_UNIT:
            suffix = fraction[-1] + suffix
            fraction = fraction[:-1]
        if not fraction or any(char not in _CN_DIGIT for char in fraction):
            return None
    if any(char in _CN_UNIT or char in _CN_BIG_UNIT for char in integer):
        total = section = number = 0
        for char in integer:
            if char in _CN_DIGIT:
                number = int(_CN_DIGIT[char])
            elif char in _CN_UNIT:
                section += (number or 1) * _CN_UNIT[char]
                number = 0
            elif char in _CN_BIG_UNIT:
                section = (section + number) * _CN_BIG_UNIT[char]
                total += section
                section = number = 0
            else:
                return None
        value = str(total + section + number)
    else:
        if not integer or any(char not in _CN_DIGIT for char in integer):
            return None
        # Positional reading, e.g. years: 二零二四 -> 2024.
        value = "".join(_CN_DIGIT[char] for char in integer)
    if dot:
        value += "." + "".join(_CN_DIGIT[char] for char in fraction)
    return value + suffix


def _expand_arabic_suffix(match: re.Match[str]) -> str:
    result = float(match.group(1)) * _CN_SUFFIX_MULTIPLIER[match.group(2)]
    return str(int(result)) if result.is_integer() else f"{result:.10f}".rstrip("0")


def _fold_numeric_run(run: str) -> str:
    """Fold one maximal numeric run; equivalent to the old two-stage pipeline."""
    # Scripts may space-pad numbers for TTS pacing ("75 万条"); the padding is
    # not meaningful, so fold the compacted run.
    compact = "".join(run.split())
    if _ARABIC_WITH_SUFFIX.fullmatch(compact):
        return _expand_arabic_suffix(_ARABIC_WITH_SUFFIX.fullmatch(compact))
    parsed = _parse_chinese_numeral(compact)
    if parsed is not None:
        # Chinese numerals with a big-unit suffix parse to e.g. "3.5万";
        # expand that suffix just like the old second stage did.
        return _ARABIC_WITH_SUFFIX.sub(_expand_arabic_suffix, parsed)
    return run


def normalized_with_spans(value: str) -> tuple[str, list[tuple[int, int]]]:
    """Fold once over the whole string and keep a source span per output char.

    Number folding is N:1 (75万 -> 750000) and can span Whisper word
    boundaries, so callers that need per-character timestamps must use this
    mapping instead of folding each word separately. Every output char of an
    expanded run carries the whole run's [start, end) source span.
    """
    source = value.lower().translate(TRADITIONAL_TO_SIMPLIFIED)
    chars: list[str] = []
    spans: list[tuple[int, int]] = []

    def emit(text: str, start: int, end: int) -> None:
        for char in text:
            category = unicodedata.category(char)
            if char.isalnum() or "CJK" in unicodedata.name(char, ""):
                chars.append(char)
                spans.append((start, end))
            elif category.startswith("L") or category.startswith("N"):
                chars.append(char)
                spans.append((start, end))

    index = 0
    while index < len(source):
        if source[index] in _ASR_LATIN_TERM_RENDERINGS:
            # Keep the source span at the single folded character so the
            # char/timestamp mapping in fold_word_stream stays in the same
            # coordinate system as the raw word offsets.
            emit(_ASR_LATIN_TERM_RENDERINGS[source[index]], index, index + 1)
            index += 1
        elif source[index] in _NUMERIC_RUN_CHARS:
            end = index
            while end < len(source):
                if source[end] in _NUMERIC_RUN_CHARS:
                    end += 1
                    continue
                # Tolerate spacing inside a numeric run ("75 万", "二百 六十二 万"):
                # extend through whitespace only if a numeric character follows.
                if source[end].isspace():
                    ahead = end
                    while ahead < len(source) and source[ahead].isspace():
                        ahead += 1
                    if ahead < len(source) and source[ahead] in _NUMERIC_RUN_CHARS:
                        end = ahead
                        continue
                break
            emit(_fold_numeric_run(source[index:end]), index, end)
            index = end
        else:
            emit(source[index], index, index + 1)
            index += 1
    return "".join(chars), spans


def normalized(value: str) -> str:
    return normalized_with_spans(value)[0]


def fold_word_stream(raw_words: list[dict[str, Any]]) -> tuple[str, list[tuple[str, int, int]]]:
    """Fold the raw ASR word stream once and carry timestamps through the fold.

    Each returned char is (char, startMs, endMs); chars from an expanded
    number run inherit the union window of every source word in the run.
    """
    words = [word for word in raw_words if str(word.get("raw", ""))]
    offsets: list[tuple[int, int]] = []
    parts: list[str] = []
    position = 0
    for word in words:
        raw = str(word["raw"])
        offsets.append((position, position + len(raw)))
        parts.append(raw)
        position += len(raw)
    asr_text, spans = normalized_with_spans("".join(parts))
    asr_chars: list[tuple[str, int, int]] = []
    word_index = 0
    for char_index, (start, end) in enumerate(spans):
        while offsets[word_index][1] <= start:
            word_index += 1
        last = word_index
        while last + 1 < len(offsets) and offsets[last + 1][0] < end:
            last += 1
        asr_chars.append(
            (asr_text[char_index], int(words[word_index]["startMs"]), int(words[last]["endMs"]))
        )
    return asr_text, asr_chars


def find_reusable_runtime(episode_dir: Path) -> Path | None:
    project_dir = episode_dir.parent
    runtime_config = project_dir / "runtime.paths.json"
    configured: list[Path] = []
    if runtime_config.is_file():
        value = json.loads(runtime_config.read_text(encoding="utf-8")).get("alignmentRuntime")
        if value:
            configured.append(Path(value))
    candidates = [
        *configured,
        episode_dir / "input" / "alignment_runtime",
        project_dir / "runtime" / "alignment_runtime",
    ]
    candidates.extend(
        sorted(
            project_dir.glob("*/input/alignment_runtime"),
            key=lambda path: path.as_posix(),
            reverse=True,
        )
    )
    for candidate in candidates:
        if candidate.is_dir() and (candidate / "faster_whisper").is_dir():
            return candidate
    return None


def find_reusable_model_dir(episode_dir: Path) -> Path:
    shared = resource("models", "whisperRoot")
    shared.mkdir(parents=True, exist_ok=True)
    return shared


def load_faster_whisper(episode_dir: Path):
    runtime_dir = find_reusable_runtime(episode_dir)
    if runtime_dir is not None:
        sys.path.insert(0, str(runtime_dir))
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise SystemExit(
            "faster-whisper is not available in the episode or a reusable project runtime."
        ) from error
    return WhisperModel


def transcribe(
    model: Any,
    audio_path: Path,
    *,
    carry_context: bool = False,
) -> tuple[str, list[tuple[str, int, int]], list[dict[str, Any]]]:
    segments, info = model.transcribe(
        str(audio_path),
        language="zh",
        beam_size=5,
        word_timestamps=True,
        vad_filter=False,
        # Long Chinese news voiceovers can make Whisper continue a familiar
        # outro after clean final silence when it carries prior transcript
        # context forward. Each segment already has its own audio context;
        # disabling transcript carry-over keeps the local omission/insertion
        # gate focused on what was actually spoken. carry_context=True is a
        # bounded fallback for the opposite failure: long-form decoding can
        # skip a whole spoken sentence after a question mark, which leaves the
        # reference unsupported even though the audio is complete.
        condition_on_previous_text=carry_context,
    )
    raw_words: list[dict[str, Any]] = []
    for segment in segments:
        if segment.words:
            for word in segment.words:
                raw = str(word.word or "")
                if not raw:
                    continue
                raw_words.append(
                    {
                        "raw": raw,
                        "startMs": round(float(word.start) * 1000),
                        "endMs": round(float(word.end) * 1000),
                        "probability": float(getattr(word, "probability", 0.0) or 0.0),
                    }
                )
    # Fold the whole word stream once so number folding sees across Whisper
    # word boundaries, and carry each word's timestamp through the fold.
    asr_text, asr_chars = fold_word_stream(raw_words)
    words = [
        {
            "text": normalized(word["raw"]),
            "startMs": word["startMs"],
            "endMs": word["endMs"],
            "probability": word["probability"],
        }
        for word in raw_words
    ]
    words = [word for word in words if word["text"]]
    return asr_text, asr_chars, words


def align_reference(
    reference: str,
    asr_text: str,
    asr_chars: list[tuple[str, int, int]],
    minimum_similarity: float,
    *,
    validate_observed_coverage: bool = True,
) -> tuple[list[dict[str, Any]], float]:
    if not asr_text or not asr_chars:
        raise SystemExit("ASR returned no timestamped words; refusing to create boundaries.")
    if len(asr_chars) != len(asr_text):
        raise SystemExit("ASR word timestamp text length mismatch; refusing to align.")

    matcher = difflib.SequenceMatcher(None, reference, asr_text, autojunk=False)
    similarity = matcher.ratio()
    if similarity < minimum_similarity:
        raise SystemExit(
            f"ASR/reference similarity is only {similarity:.3f}, below "
            f"the required {minimum_similarity:.3f}; refusing unreliable alignment."
        )

    from alignment_integrity import unsupported_phrases
    missing = unsupported_phrases(reference, asr_text)
    if validate_observed_coverage and missing:
        raise SystemExit("Refusing unsupported phrase timestamps: " + json.dumps(missing, ensure_ascii=False))
    mapped: list[tuple[int, int] | None] = [None] * len(reference)
    for tag, ref_start, ref_end, asr_start, asr_end in matcher.get_opcodes():
        if tag == "equal":
            for ref_index, asr_index in zip(
                range(ref_start, ref_end), range(asr_start, asr_end)
            ):
                mapped[ref_index] = (
                    asr_chars[asr_index][1],
                    asr_chars[asr_index][2],
                )
        elif tag == "replace" and asr_start < asr_end:
            span = (asr_chars[asr_start][1], asr_chars[asr_end - 1][2])
            for ref_index in range(ref_start, ref_end):
                mapped[ref_index] = span

    known = [index for index, value in enumerate(mapped) if value is not None]
    if not known:
        raise SystemExit("No reference characters could be aligned; refusing to create boundaries.")
    first_known = known[0]
    last_known = known[-1]
    for index in range(0, first_known):
        mapped[index] = mapped[first_known]
    for index in range(last_known + 1, len(mapped)):
        mapped[index] = mapped[last_known]
    for index in range(1, len(mapped)):
        if mapped[index] is None:
            mapped[index] = mapped[index - 1]
    for index in range(len(mapped) - 2, -1, -1):
        if mapped[index] is None:
            mapped[index] = mapped[index + 1]

    return mapped, similarity


def find_consecutive_repetitions(value: str, minimum_unit: int = 4) -> list[dict[str, Any]]:
    """Find phrase-level TTS loops while ignoring normal one-character repetition."""
    findings: list[dict[str, Any]] = []
    index = 0
    while index < len(value):
        best: dict[str, Any] | None = None
        maximum_unit = min(24, (len(value) - index) // 2)
        for unit_length in range(minimum_unit, maximum_unit + 1):
            unit = value[index : index + unit_length]
            count = 1
            while value[
                index + count * unit_length : index + (count + 1) * unit_length
            ] == unit:
                count += 1
            if count >= 2 and (best is None or unit_length * count > best["spanLength"]):
                best = {
                    "start": index,
                    "text": unit,
                    "count": count,
                    "spanLength": unit_length * count,
                }
        if best is None:
            index += 1
        else:
            findings.append(best)
            index += int(best["spanLength"])
    return findings


def assess_asr_quality(reference: str, asr_text: str) -> dict[str, Any]:
    matcher = difflib.SequenceMatcher(None, reference, asr_text, autojunk=False)
    insertions: list[dict[str, Any]] = []
    deletions: list[dict[str, Any]] = []
    replacements: list[dict[str, Any]] = []
    for tag, ref_start, ref_end, asr_start, asr_end in matcher.get_opcodes():
        if tag == "insert" and asr_end - asr_start >= 4:
            insertions.append(
                {"asrStart": asr_start, "text": asr_text[asr_start:asr_end]}
            )
        elif tag == "delete" and ref_end - ref_start >= 4:
            deletions.append(
                {"referenceStart": ref_start, "text": reference[ref_start:ref_end]}
            )
        elif tag == "replace" and min(ref_end-ref_start, asr_end-asr_start) >= 4:
            replacements.append({'referenceStart':ref_start, 'expected':reference[ref_start:ref_end], 'heard':asr_text[asr_start:asr_end]})
    repetitions = [
        finding
        for finding in find_consecutive_repetitions(asr_text)
        if reference.count(str(finding["text"])) < int(finding["count"])
    ]
    status = "passed" if not insertions and not deletions and not repetitions and not replacements else "failed"
    return {
        "status": status,
        "maxUnmatchedPhraseChars": 3,
        "minimumRepeatedPhraseChars": 4,
        "suspiciousInsertions": insertions,
        "suspiciousDeletions": deletions,
        "suspiciousConsecutiveRepetitions": repetitions,
        "suspiciousReplacements": replacements,
    }


def pronunciation_checks(lines, heard, chars):
    """Locate number/model differences in the observed audio, including single syllables."""
    from tts_direction import model_separator_errors
    raw=''.join(lines)
    ref,spans=normalized_with_spans(raw)
    def window(a,b):
        left=max(0,a-1)
        right=min(len(chars)-1,b)
        if not chars or left>right:
            return {}
        return dict(startMs=max(0,chars[left][1]-400),endMs=chars[right][2]+450)
    errors=model_separator_errors(lines,heard)
    for item in errors:
        item.update(window(item['offset'],item['offset']+len(item['heard'])))
    checks=[]
    for tag,i,j,a,b in difflib.SequenceMatcher(None,ref,heard,autojunk=False).get_opcodes():
        if tag=='equal' or not spans:
            continue
        before,after=ref[max(0,i-2):j+2],heard[a:b]
        if not (re.search('[a-z0-9]',before+after) or (tag=='insert' and len(after)<=3)):
            continue
        start=spans[max(0,i-5)][0]
        end=spans[min(len(spans)-1,j+4)][1]
        checks.append(dict(context=raw[start:end],expected=ref[i:j],heard=after,**window(a,b)))
    return errors, checks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate sentence boundaries from final audio with timestamped ASR."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--model", default="small")
    parser.add_argument("--allow-model-download", action="store_true",
                        help="Only if local cache is missing, allow downloading the alignment model.")
    parser.add_argument("--audio-file", default="voiceover/final_voice.mp3")
    parser.add_argument("--min-similarity", type=float, default=None)
    parser.add_argument("--boundary-file", default=None, help="Output boundary JSON relative to public/voiceover.")
    parser.add_argument("--analysis-file", default="data/audio_analysis.json", help="Audio analysis path relative to the episode.")
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    content_path = episode_dir / "script" / "content.py"
    from episode_content import load_namespace
    namespace = load_namespace(content_path)
    sentences = list(namespace.get("NARRATION_SENTENCES", []))
    if not sentences:
        raise SystemExit("NARRATION_SENTENCES is empty")
    review_path = episode_dir / str(
        namespace.get("NARRATION_REVIEW_FILE", "data/narration_review.json")
    )
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.is_file() else {}
    try:
        aliases = effective_spoken_alias_pairs(namespace, review)
        policy = text_policy(namespace)
        tts_sentences = spoken_sentences(sentences, aliases, policy=policy,
                                         sentence_pauses=namespace.get("TTS_SENTENCE_PAUSES"))
    except SpokenAliasError as error:
        raise SystemExit(str(error)) from error
    reference = normalized("".join(tts_sentences))
    audio_policy = int(namespace.get("AUDIO_QA_POLICY_VERSION", 1))
    minimum_similarity = float(
        args.min_similarity
        if args.min_similarity is not None
        else namespace.get(
            "ALIGNMENT_MIN_SIMILARITY", 0.80 if audio_policy >= 3 else 0.90
        )
    )
    audio_path = episode_dir / "public" / args.audio_file
    if not audio_path.exists():
        raise SystemExit(f"Missing final audio: {audio_path}")

    WhisperModel = load_faster_whisper(episode_dir)
    model_dir = find_reusable_model_dir(episode_dir)
    from faster_whisper.utils import download_model
    from alignment_model import resolve_model
    model_path = resolve_model(args.model, model_dir, download_model, args.allow_model_download)
    print(json.dumps({"alignmentModel": str(model_path), "cacheFirst": True}), flush=True)
    model = WhisperModel(
        str(model_path),
        device="cpu",
        compute_type="int8",
        local_files_only=True,
    )
    asr_text, asr_chars, words = transcribe(model, audio_path)
    asr_quality = assess_asr_quality(reference, asr_text)
    from alignment_integrity import unsupported_phrases
    missing = unsupported_phrases(reference, asr_text)
    alignment_pass = "primary-no-context"
    if missing:
        # One bounded retry: long-form decoding without carry-over can drop a
        # whole sentence after a question mark even when the audio is complete.
        # Accept the retry only if it strictly reduces unsupported phrases; the
        # reference text and the timestamps still come from observed ASR words.
        retry_text, retry_chars, retry_words = transcribe(model, audio_path, carry_context=True)
        retry_missing = unsupported_phrases(reference, retry_text)
        if len(retry_missing) < len(missing):
            asr_text, asr_chars, words = retry_text, retry_chars, retry_words
            asr_quality = assess_asr_quality(reference, asr_text)
            missing = retry_missing
            alignment_pass = "retry-with-context"
    punctuation,checks=[],[]
    if namespace.get('TTS_MODEL_SEPARATORS'):
        punctuation,checks=pronunciation_checks(tts_sentences,asr_text,asr_chars)
        if checks:
            print(f'有 {len(checks)} 处短插音、数字或英文转写差异，按 data/alignment_coverage.json 的 listenWindows 复听。')
    (episode_dir / 'data' / 'alignment_coverage.json').write_text(json.dumps({
        'status': 'failed' if missing or punctuation else 'passed',
        **({'spokenModelSeparators':punctuation} if punctuation else {}),
        **({'listenWindows':checks} if checks else {}),
        'audioSha256': hashlib.sha256(audio_path.read_bytes()).hexdigest().upper(),
        'unsupportedPhrases': missing,
        'method': 'existing-alignment-observed-coverage',
        'alignmentPass': alignment_pass,
        'note': 'No additional transcription; this does not certify fine pronunciation.'
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    if punctuation:
        raise SystemExit('型号中疑似多读连接符，请复听并重配对应组：'+json.dumps(punctuation,ensure_ascii=False))
    # Policy 3 keeps general transcript differences diagnostic. The mapper
    # separately refuses long unsupported phrases instead of inventing timings.
    # Rate plausibility alone cannot prove sentence completeness.
    if audio_policy < 3 and asr_quality["status"] != "passed":
        raise SystemExit(
            "ASR found a likely omitted, inserted, or repeated phrase; refusing alignment: "
            + json.dumps(asr_quality, ensure_ascii=False)
        )
    mapped, similarity = align_reference(
        reference,
        asr_text,
        asr_chars,
        minimum_similarity,
    )

    sentence_boundaries: list[dict[str, Any]] = []
    cursor = 0
    for index, sentence in enumerate(tts_sentences):
        sentence_text = normalized(sentence)
        end_cursor = cursor + len(sentence_text)
        if end_cursor > len(mapped):
            raise SystemExit(f"Sentence {index} exceeds aligned reference range")
        start_ms = int(mapped[cursor][0])
        end_ms = int(mapped[end_cursor - 1][1])
        if end_ms <= start_ms:
            raise SystemExit(f"Non-monotonic aligned timing at sentence {index}")
        sentence_boundaries.append(
            {
                "index": index,
                "startMs": start_ms,
                "endMs": end_ms,
                "alignmentConfidence": round(similarity, 4),
            }
        )
        cursor = end_cursor

    boundary_relative = Path(args.boundary_file or "final_voice-boundaries.json")
    if boundary_relative.is_absolute() or ".." in boundary_relative.parts:
        raise SystemExit("--boundary-file must stay within public/voiceover.")
    boundary_path = episode_dir / "public" / "voiceover" / boundary_relative
    boundary_path.parent.mkdir(parents=True, exist_ok=True)
    boundary_payload = {
        "version": 3,
        "episodeDate": episode_dir.name,
        "audioFile": args.audio_file,
        "audioSha256": hashlib.sha256(audio_path.read_bytes()).hexdigest().upper(),
        "method": "faster-whisper timestamped ASR plus noise-folded (traditional/number-spelling) reference-text sequence alignment",
        "alignmentPass": alignment_pass,
        "model": args.model,
        "language": "zh",
        "audioQaPolicyVersion": audio_policy,
        "spokenAliasesApplied": any(
            str(display) != str(spoken)
            for display, spoken in zip(sentences, tts_sentences, strict=True)
        ),
        "referenceAsrSimilarity": round(similarity, 4),
        "minimumSimilarity": minimum_similarity,
        "referenceText": reference,
        "referenceCharTimings": [
            {"startMs": int(start_ms), "endMs": int(end_ms)}
            for start_ms, end_ms in mapped
        ],
        "sentences": sentence_boundaries,
        "asr": {"text": asr_text, "words": words},
        "asrQuality": asr_quality,
    }
    if policy in ORIGINAL_TERM_POLICIES:
        boundary_payload["ttsTextPolicy"] = policy
        boundary_payload["ttsTextNormalized"] = boundary_payload["spokenAliasesApplied"]
        boundary_payload["spokenAliasesApplied"] = False
    boundary_path.write_text(json.dumps(boundary_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    analysis_file = Path(args.analysis_file)
    if analysis_file.is_absolute() or ".." in analysis_file.parts:
        raise SystemExit("--analysis-file must stay within the episode.")
    analysis_path = episode_dir / analysis_file
    analysis = json.loads(analysis_path.read_text(encoding="utf-8")) if analysis_path.exists() else {}
    analysis["alignment"] = {
        "method": boundary_payload["method"],
        "model": args.model,
        "language": "zh",
        "referenceAsrSimilarity": round(similarity, 4),
        "asrQuality": asr_quality,
        "sentenceCount": len(sentence_boundaries),
    }
    analysis_path.write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"boundaries": len(sentence_boundaries), "similarity": round(similarity, 4), "output": str(boundary_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
