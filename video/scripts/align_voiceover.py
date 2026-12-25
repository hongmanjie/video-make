from __future__ import annotations

import argparse
import difflib
import hashlib
from datetime import datetime,timezone
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any

from episode_paths import resolve_episode_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from resource_paths import resource, whisper_model_argument


def normalized(value: str) -> str:
    result: list[str] = []
    for char in value.lower():
        category = unicodedata.category(char)
        if char.isalnum() or "CJK" in unicodedata.name(char, ""):
            result.append(char)
        elif category.startswith("L") or category.startswith("N"):
            result.append(char)
    return "".join(result)


NUMERIC_CHARS = set("零〇一二三四五六七八九十百千万亿两0123456789")
TRADITIONAL_TO_SIMPLIFIED = str.maketrans({
    "並": "并", "來": "来", "個": "个", "價": "价", "優": "优",
    "動": "动", "務": "务", "協": "协", "參": "参", "執": "执",
    "實": "实", "審": "审", "後": "后", "徑": "径", "戶": "户",
    "擊": "击", "攤": "摊", "於": "于", "條": "条", "權": "权",
    "殺": "杀", "測": "测", "為": "为", "獨": "独", "現": "现",
    "發": "发", "碼": "码", "積": "积", "節": "节", "約": "约",
    "細": "细", "統": "统", "經": "经", "網": "网", "線": "线",
    "繞": "绕", "與": "与", "萬": "万", "蓋": "盖", "裡": "里",
    "計": "计", "評": "评", "試": "试", "說": "说", "調": "调",
    "費": "费", "質": "质", "轉": "转", "這": "这", "運": "运",
    "過": "过", "選": "选", "還": "还", "邊": "边", "開": "开",
    "離": "离", "額": "额",
    "幫": "帮", "項": "项", "薦": "荐", "軟": "软",
})


def alignment_key(value: str) -> tuple[str, list[int]]:
    """Make spoken Chinese and ASR Arabic numerals comparable without losing timing indices.

    The narration intentionally uses natural Chinese readings such as ``三点八``
    while Whisper commonly returns ``38`` or ``3.8``.  A similarity check over
    the raw strings therefore reports a false mismatch even when the audio is
    correct.  This key only affects matching: the returned index map keeps
    every original character available for sentence timestamps and captions.
    """

    key_chars: list[str] = []
    original_indices: list[int] = []
    for index, char in enumerate(value):
        # Punctuation is already removed by normalized().  Whisper also drops
        # the decimal point, so the spoken Chinese decimal marker should not
        # count as an unmatched character.
        if char == "点":
            continue
        char = char.translate(TRADITIONAL_TO_SIMPLIFIED)
        key_chars.append("N" if char in NUMERIC_CHARS else char)
        original_indices.append(index)
    return "".join(key_chars), original_indices


def find_reusable_runtime(episode_dir: Path) -> Path | None:
    project_dir = episode_dir.parent
    candidates = [
        Path(__file__).resolve().parents[2] / "tools" / "alignment-runtime",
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
) -> tuple[str, list[dict[str, Any]]]:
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
        # gate focused on what was actually spoken.
        condition_on_previous_text=False,
    )
    words: list[dict[str, Any]] = []
    transcript_parts: list[str] = []
    for segment in segments:
        transcript_parts.append(segment.text)
        if segment.words:
            for word in segment.words:
                text = normalized(word.word)
                if not text:
                    continue
                words.append(
                    {
                        "text": text,
                        "startMs": round(float(word.start) * 1000),
                        "endMs": round(float(word.end) * 1000),
                        "probability": float(getattr(word, "probability", 0.0) or 0.0),
                    }
                )
    return normalized("".join(transcript_parts)), words


def align_reference(
    reference: str,
    asr_text: str,
    words: list[dict[str, Any]],
    minimum_similarity: float,
) -> tuple[list[dict[str, Any]], float]:
    if not asr_text or not words:
        raise SystemExit("ASR returned no timestamped words; refusing to create boundaries.")
    asr_chars: list[tuple[str, int, int]] = []
    for word in words:
        for char in word["text"]:
            asr_chars.append((char, int(word["startMs"]), int(word["endMs"])))
    if len(asr_chars) != len(asr_text):
        raise SystemExit("ASR word timestamp text length mismatch; refusing to align.")

    reference_key, reference_key_indices = alignment_key(reference)
    asr_key, asr_key_indices = alignment_key(asr_text)
    matcher = difflib.SequenceMatcher(None, reference_key, asr_key, autojunk=False)
    similarity = matcher.ratio()
    if similarity < minimum_similarity:
        raise SystemExit(
            f"ASR/reference similarity is only {similarity:.3f}, below "
            f"the required {minimum_similarity:.3f}; refusing unreliable alignment."
        )

    mapped: list[tuple[int, int] | None] = [None] * len(reference)
    for tag, ref_start, ref_end, asr_start, asr_end in matcher.get_opcodes():
        if tag == "equal":
            for ref_key_index, asr_key_index in zip(
                range(ref_start, ref_end), range(asr_start, asr_end)
            ):
                ref_index = reference_key_indices[ref_key_index]
                asr_index = asr_key_indices[asr_key_index]
                mapped[ref_index] = (
                    asr_chars[asr_index][1],
                    asr_chars[asr_index][2],
                )
        elif tag == "replace" and asr_start < asr_end:
            first_asr_index = asr_key_indices[asr_start]
            last_asr_index = asr_key_indices[asr_end - 1]
            span = (asr_chars[first_asr_index][1], asr_chars[last_asr_index][2])
            for ref_key_index in range(ref_start, ref_end):
                mapped[reference_key_indices[ref_key_index]] = span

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
    for tag, ref_start, ref_end, asr_start, asr_end in matcher.get_opcodes():
        if tag == "insert" and asr_end - asr_start >= 4:
            insertions.append(
                {"asrStart": asr_start, "text": asr_text[asr_start:asr_end]}
            )
        elif tag == "delete" and ref_end - ref_start >= 4:
            deletions.append(
                {"referenceStart": ref_start, "text": reference[ref_start:ref_end]}
            )
    repetitions = [
        finding
        for finding in find_consecutive_repetitions(asr_text)
        if reference.count(str(finding["text"])) < int(finding["count"])
    ]
    status = "passed" if not insertions and not deletions and not repetitions else "failed"
    return {
        "status": status,
        "maxUnmatchedPhraseChars": 3,
        "minimumRepeatedPhraseChars": 4,
        "suspiciousInsertions": insertions,
        "suspiciousDeletions": deletions,
        "suspiciousConsecutiveRepetitions": repetitions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate sentence boundaries from final audio with timestamped ASR."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--model", default="small")
    parser.add_argument("--audio-file", default="voiceover/final_voice.mp3")
    parser.add_argument("--min-similarity", type=float, default=None)
    parser.add_argument("--boundary-file", default=None, help="Output boundary JSON relative to public/voiceover.")
    parser.add_argument("--analysis-file", default="data/audio_analysis.json", help="Audio analysis path relative to the episode.")
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    content_path = episode_dir / "script" / "content.py"
    namespace: dict[str, Any] = {"__file__": str(content_path)}
    exec(compile(content_path.read_text(encoding="utf-8"), str(content_path), "exec"), namespace)
    sentences = list(namespace.get("NARRATION_SENTENCES", []))
    if not sentences:
        raise SystemExit("NARRATION_SENTENCES is empty")
    reference = normalized("".join(sentences))
    minimum_similarity = float(
        args.min_similarity
        if args.min_similarity is not None
        else namespace.get("ALIGNMENT_MIN_SIMILARITY", 0.90)
    )
    audio_path = episode_dir / "public" / args.audio_file
    if not audio_path.exists():
        raise SystemExit(f"Missing final audio: {audio_path}")

    WhisperModel = load_faster_whisper(episode_dir)
    model_dir = find_reusable_model_dir(episode_dir)
    model = WhisperModel(
        whisper_model_argument(args.model),
        device="cpu",
        compute_type="int8",
        download_root=str(model_dir),
    )
    asr_text, words = transcribe(model, audio_path)
    asr_quality = assess_asr_quality(reference, asr_text)
    # Preserve the actual observation even when a boundary gate fails, so the
    # producer can diagnose one failed phrase without repeating blind ASR/TTS.
    observed=episode_dir/'data/alignment_observation.json'
    observed.parent.mkdir(parents=True,exist_ok=True)
    observed.write_text(json.dumps({'observedAt':datetime.now(timezone.utc).isoformat(),
        'audioFile':str(audio_path),'audioSha256':hashlib.sha256(audio_path.read_bytes()).hexdigest(),
        'model':args.model,'reference':reference,'asrText':asr_text,'words':words,'asrQuality':asr_quality,
        'status':'observed-not-boundary-approval'},ensure_ascii=False,indent=2),encoding='utf-8')
    if asr_quality["status"] != "passed":
        raise SystemExit(
            "ASR found a likely omitted, inserted, or repeated phrase; refusing alignment: "
            + json.dumps(asr_quality, ensure_ascii=False)
        )
    mapped, similarity = align_reference(
        reference,
        asr_text,
        words,
        minimum_similarity,
    )

    sentence_boundaries: list[dict[str, Any]] = []
    cursor = 0
    for index, sentence in enumerate(sentences):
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
        "audioSha256": hashlib.sha256(audio_path.read_bytes()).hexdigest(),
        "method": "faster-whisper timestamped ASR plus reference-text sequence alignment",
        "model": args.model,
        "language": "zh",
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
