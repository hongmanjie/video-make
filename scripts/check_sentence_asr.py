"""Per-sentence strict ASR verification for an episode voiceover.

The global alignment check compares one long reference string against one long
transcript, so a swallowed digit or a two-character stutter barely moves the
ratio. This tool transcribes each sentence inside its own aligned time window and
reports every insertion, deletion and adjacent repeat, however small.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from episode_paths import resolve_episode_dir
from align_voiceover import normalized as _align_normalized
from spoken_aliases import effective_spoken_alias_pairs, spoken_sentences, text_policy

MIN_REPEAT_CHARS = 2

# The aligner ships a hand-written traditional->simplified table that is missing
# the characters Whisper actually produced on this narration, so each gap turned
# into a fake "missing word". Extend it here rather than editing the aligner,
# whose behaviour other episodes already depend on.
EXTRA_TRADITIONAL = str.maketrans(
    "殺瘋發預測單頭戲僅還體麼內網極實從個話們組圖說為東車馬鳥雞劉劉葉萬與醜蓋蘇範業叢書",
    "杀疯发预测单头戏仅还体么内网极实从个话们组图说为东车马鸟鸡刘刘叶万与丑盖苏范业丛书",
)


LATIN_RUN = re.compile(r"[a-z]+")


def normalize(text: str) -> str:
    # Reuse the aligner's traditional->simplified + alnum/CJK folding so a
    # Whisper variant never masquerades as a missing word.
    folded = _align_normalized((text or "").translate(EXTRA_TRADITIONAL))
    # Whisper cannot reliably spell short English words inside Chinese speech
    # ("Sol" came back as "u"). Collapse each Latin run to one token so the
    # check verifies an English word was spoken there, not how it was spelled.
    return LATIN_RUN.sub("\u00a7", folded)


def longest_adjacent_repeat(text: str) -> str:
    """Return the longest substring that repeats back-to-back (e.g. 9月9月 -> 9月)."""
    best = ""
    for size in range(MIN_REPEAT_CHARS, max(MIN_REPEAT_CHARS, len(text) // 2) + 1):
        for start in range(0, len(text) - size * 2 + 1):
            chunk = text[start:start + size]
            if chunk == text[start + size:start + size * 2] and len(chunk) > len(best):
                best = chunk
    return best


def classify(reference: str, heard: str) -> tuple[list[str], list[str], list[str]]:
    """Split differences into hard defects and tolerable transcription noise.

    Without a pinyin library a homophone (他/它, 王炸/网榨) and a swallowed
    phrase look the same at character level. Length is what separates them:
    transcription noise swaps characters one for one, while the real defects
    seen in this project changed how much was spoken -- "29 号" disappeared and
    "9 月" was said twice. So equal-length swaps are warnings and anything that
    changes the spoken length is a failure.
    """
    deletions: list[str] = []
    insertions: list[str] = []
    substitutions: list[str] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, reference, heard).get_opcodes():
        if tag == "delete":
            deletions.append(reference[i1:i2])
        elif tag == "insert":
            insertions.append(heard[j1:j2])
        elif tag == "replace":
            missing, extra = reference[i1:i2], heard[j1:j2]
            if len(missing) == len(extra):
                substitutions.append(f"{missing}->{extra}")
            else:
                deletions.append(missing)
                insertions.append(extra)
    return [d for d in deletions if d], [i for i in insertions if i], substitutions


def load_faster_whisper(episode_dir: Path):
    runtime_config = episode_dir.parent / "runtime.paths.json"
    candidates = []
    if runtime_config.is_file():
        value = json.loads(runtime_config.read_text(encoding="utf-8")).get("alignmentRuntime")
        if value:
            candidates.append(Path(value))
    for candidate in candidates:
        if candidate.is_dir() and (candidate / "faster_whisper").is_dir():
            sys.path.insert(0, str(candidate))
    from faster_whisper import WhisperModel  # noqa: WPS433
    return WhisperModel


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    parser.add_argument("--model", default="small")
    parser.add_argument("--audio-file", default="voiceover/final_voice.mp3")
    parser.add_argument("--output", default="data/sentence_asr.json")
    args = parser.parse_args()

    episode = resolve_episode_dir(None, args.date)
    spec_path = episode / "script" / "content.py"
    import importlib.util

    spec = importlib.util.spec_from_file_location("sentence_asr_content", spec_path)
    content = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = content
    spec.loader.exec_module(content)

    boundaries_path = episode / "public" / str(content.BOUNDARY_FILE)
    if not boundaries_path.is_file():
        raise SystemExit(f"Missing alignment boundaries: {boundaries_path}")
    boundaries = json.loads(boundaries_path.read_text(encoding="utf-8"))
    windows = boundaries.get("sentences") or []
    if not windows:
        raise SystemExit("Alignment file has no per-sentence windows.")

    review = json.loads((episode / str(content.NARRATION_REVIEW_FILE)).read_text(encoding="utf-8"))
    spoken = spoken_sentences(content.NARRATION_SENTENCES, effective_spoken_alias_pairs(content, review),
                              policy=text_policy(content))

    audio = episode / "public" / args.audio_file
    if not audio.is_file():
        raise SystemExit(f"Missing audio: {audio}")

    work = Path(tempfile.mkdtemp(prefix="sentence-asr-"))
    ffmpeg = Path(__file__).resolve().parent.parent / (
        "node_modules/.pnpm/@remotion+compositor-win32-x64-msvc@4.0.499/node_modules/"
        "@remotion/compositor-win32-x64-msvc/ffmpeg.exe"
    )
    if not ffmpeg.is_file():
        raise SystemExit("Remotion ffmpeg not found; run from the project runtime.")

    WhisperModel = load_faster_whisper(episode)
    model = WhisperModel(
        args.model,
        device="cpu",
        compute_type="int8",
        download_root=str(Path(json.loads(
            (Path(__file__).resolve().parent.parent / "runtime.paths.json").read_text(encoding="utf-8")
        )["whisperModelRoot"])),
    )

    results = []
    failures = []
    for window in windows:
        index = int(window["index"])
        # Compare against the surface (what the subtitle reads, digits included);
        # the spoken alias only tells the TTS how to say it.
        reference = normalize(content.NARRATION_SENTENCES[index])
        start_ms = int(window["startMs"])
        end_ms = int(window["endMs"])
        wav = work / f"s{index}.wav"
        subprocess.run(
            [str(ffmpeg), "-v", "error", "-y", "-ss", f"{start_ms / 1000:.3f}",
             "-t", f"{max(0.2, (end_ms - start_ms) / 1000 + 0.25):.3f}",
             "-i", str(audio), "-ar", "16000", "-ac", "1", str(wav)],
            check=True,
        )
        segments, _ = model.transcribe(
            str(wav), language="zh", beam_size=5, condition_on_previous_text=False,
        )
        heard = normalize("".join(segment.text for segment in segments))
        deletions, insertions, substitutions = classify(reference, heard)
        repeat = longest_adjacent_repeat(heard)
        record = {
            "index": index,
            "startMs": start_ms,
            "endMs": end_ms,
            "surface": content.NARRATION_SENTENCES[index],
            "referenceChars": len(reference),
            "heardChars": len(heard),
            "similarity": round(difflib.SequenceMatcher(None, reference, heard).ratio(), 4),
            "deletions": deletions,
            "insertions": insertions,
            "equalLengthSubstitutions": substitutions,
            "adjacentRepeat": repeat,
        }
        problems = []
        if deletions:
            problems.append(f"spoken content missing: {deletions}")
        if insertions:
            problems.append(f"spoken content added: {insertions}")
        if repeat:
            problems.append(f"repeated back-to-back: {repeat!r}")
        record["problems"] = problems
        results.append(record)
        if problems:
            failures.append(f"sentence {index + 1}: " + "; ".join(problems))

    report = {
        "version": 1,
        "episodeDate": args.date,
        "audioFile": f"public/{args.audio_file}",
        "model": args.model,
        "status": "failed" if failures else "passed",
        "sentences": results,
        "errors": failures,
        "note": (
            "Per-sentence windows from the real forced alignment. Any non-empty deletion, "
            "insertion, or adjacent repeat of >=2 characters fails the sentence, so short "
            "stutters and swallowed digits cannot hide inside a whole-file ratio."
        ),
    }
    out = episode / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "failures": failures, "report": str(out)},
                     ensure_ascii=False, indent=1))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
