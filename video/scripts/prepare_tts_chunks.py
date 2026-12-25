from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

from episode_paths import resolve_episode_dir
from narration_review import check_narration
from narration_approval import check_narration_approval
from voice_naturalness import check_reference_binding, seed_policy
from review_editorial_quality import (
    EDITORIAL_REVIEW_POLICY_START_DATE,
    check_editorial_quality,
)
from validate_topic_selection import (
    TOPIC_SELECTION_POLICY_START_DATE,
    check_topic_selection,
)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_content_module(content_path: Path) -> ModuleType:
    if not content_path.exists():
        raise SystemExit(f"Missing episode content module: {content_path}")
    spec = importlib.util.spec_from_file_location("episode_content_for_chunks", content_path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load episode content module: {content_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def pack_sentence_chunks(
    sentences: list[str],
    max_chars: int,
    target_chars: int,
    hard_break_before: set[int] | None = None,
) -> list[dict[str, object]]:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    if target_chars < 1 or target_chars > max_chars:
        raise ValueError("target_chars must be between 1 and max_chars")

    groups: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    current_length = 0

    def flush() -> None:
        nonlocal current, current_length
        if not current:
            return
        groups.append(current)
        current = []
        current_length = 0

    hard_breaks = hard_break_before or set()
    for index, sentence in enumerate(sentences):
        if not sentence or not sentence.strip():
            raise SystemExit(f"Narration sentence {index} is empty")
        if len(sentence) > max_chars:
            raise SystemExit(
                f"Narration sentence {index} has {len(sentence)} characters, "
                f"which exceeds the TTS limit of {max_chars}. Split it manually "
                "at a safe punctuation boundary before generating audio."
            )
        if current and (index in hard_breaks or current_length + len(sentence) > max_chars):
            flush()
        current.append((index, sentence))
        current_length += len(sentence)
    flush()

    # A greedy near-target pack can leave a tiny middle or final chunk. Move whole
    # sentences from the preceding chunk when that keeps both chunks healthy and
    # does not cross an explicitly protected story boundary.
    if len(groups) > 1:
        minimum_healthy = round(target_chars * 0.65)
        for group_index in range(1, len(groups)):
            previous = groups[group_index - 1]
            current = groups[group_index]
            if not current or current[0][0] in hard_breaks:
                continue
            while len(previous) > 1 and sum(len(text) for _, text in current) < minimum_healthy:
                candidate = previous[-1]
                previous_before = sum(len(text) for _, text in previous)
                current_before = sum(len(text) for _, text in current)
                previous_after = previous_before - len(candidate[1])
                current_after = current_before + len(candidate[1])
                if current_after > max_chars or previous_after < minimum_healthy:
                    break
                before_score = abs(previous_before - target_chars) + abs(current_before - target_chars)
                after_score = abs(previous_after - target_chars) + abs(current_after - target_chars)
                if after_score > before_score:
                    break
                current.insert(0, previous.pop())

    chunks: list[dict[str, object]] = []
    for group in groups:
        texts = [text for _, text in group]
        chunks.append(
            {
                "chunkId": f"tts-{len(chunks) + 1:02d}",
                "sentenceIndexes": [index for index, _ in group],
                "text": "".join(texts),
                "charCount": sum(len(text) for text in texts),
                "firstSentenceIndex": group[0][0],
                "lastSentenceIndex": group[-1][0],
            }
        )
    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pack final narration into engine-neutral semantic TTS chunks."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--max-chars", type=int, default=None)
    parser.add_argument("--target-chars", type=int, default=None)
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    content = load_content_module(episode_dir / "script" / "content.py")
    content_values = vars(content)
    reference_errors = check_reference_binding(content_values, episode_dir.name)
    if reference_errors:
        raise SystemExit("Voice reference gate failed:\n- " + "\n- ".join(reference_errors))
    approval_errors = check_narration_approval(content_values, episode_dir)
    if approval_errors:
        raise SystemExit("User script review gate failed:\n- " + "\n- ".join(approval_errors))

    narration_review_path = episode_dir / "data" / "narration_review.json"
    narration_review = None
    if narration_review_path.is_file():
        try:
            narration_review = json.loads(narration_review_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise SystemExit(f"Cannot parse {narration_review_path}: {error}") from error
    narration_errors = check_narration(content_values, narration_review)
    if narration_errors:
        raise SystemExit(
            "Narration gate failed; do not generate TTS:\n- " + "\n- ".join(narration_errors)
        )

    if episode_dir.name >= EDITORIAL_REVIEW_POLICY_START_DATE:
        editorial_path = episode_dir / "data" / "editorial_review.json"
        try:
            editorial_review = json.loads(editorial_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise SystemExit(f"Cannot load editorial review {editorial_path}: {error}") from error
        editorial_errors = check_editorial_quality(
            content_values, editorial_review, episode_date=episode_dir.name
        )
        if editorial_errors:
            raise SystemExit(
                "Editorial quality gate failed; do not generate TTS:\n- "
                + "\n- ".join(editorial_errors)
            )

    if episode_dir.name >= TOPIC_SELECTION_POLICY_START_DATE:
        selection_path = episode_dir / "data" / "topic_selection.json"
        try:
            selection_review = json.loads(selection_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise SystemExit(f"Cannot load topic selection {selection_path}: {error}") from error
        selection_errors = check_topic_selection(
            content_values, selection_review, episode_date=episode_dir.name
        )
        if selection_errors:
            raise SystemExit(
                "Topic selection/X watchlist gate failed; do not generate TTS:\n- "
                + "\n- ".join(selection_errors)
            )

    sentences = list(getattr(content, "NARRATION_SENTENCES", []))
    if not sentences:
        raise SystemExit("NARRATION_SENTENCES is empty; write and verify the final narration first.")

    fixed_intro = str(getattr(content, "FIXED_INTRO", "")).strip()
    if fixed_intro and sentences[0].strip() != fixed_intro:
        raise SystemExit(
            "The narration must begin with FIXED_INTRO exactly; refusing to create TTS chunks."
        )
    fixed_outro = str(getattr(content, "FIXED_OUTRO", "")).strip()
    if fixed_outro and sentences[-1].strip() != fixed_outro:
        raise SystemExit(
            "The narration must end with FIXED_OUTRO exactly; refusing to create TTS chunks."
        )

    from source_media_review import check_early
    from account_motion import early_errors
    media_errors = check_early(episode_dir, vars(content)) + early_errors(vars(content),episode_dir)
    if media_errors:
        raise SystemExit("\n".join(media_errors))

    from daily_minimax_tts import is_minimax, prepare_handoff
    if is_minimax(content_values):
        print(json.dumps(prepare_handoff(episode_dir, content_values), ensure_ascii=False, indent=2))
        return

    max_chars = args.max_chars or int(getattr(content, "TTS_MAX_CHARS", 280))
    target_chars = args.target_chars or int(getattr(content, "TTS_TARGET_CHARS", 220))
    cue_defs = list(getattr(content, "CUE_DEFS", []))
    hard_break_before: set[int] = set()
    seen_story_chapters: list[str] = []
    hard_break_at_story = bool(getattr(content, "TTS_HARD_BREAK_AT_STORY", True))
    if not hard_break_at_story:
        raise SystemExit(
            "Production TTS must keep news stories in separate generation chunks; "
            "set TTS_HARD_BREAK_AT_STORY=True."
        )
    if len(cue_defs) != len(sentences):
        raise SystemExit(
            "NARRATION_SENTENCES and CUE_DEFS must match before story-safe TTS chunking."
        )
    chapter_by_sentence: dict[int, str] = {}
    for index, cue_def in enumerate(cue_defs):
        kind = str(cue_def.get("kind", "")).lower()
        visual_type = str(cue_def.get("visualType", "")).lower()
        if kind == "fixedintro" or visual_type == "intro" or kind.startswith("outro"):
            continue
        chapter = str(cue_def.get("chapter", ""))
        chapter_by_sentence[index] = chapter
        if chapter not in seen_story_chapters:
            if seen_story_chapters:
                hard_break_before.add(index)
            seen_story_chapters.append(chapter)

    chunks = pack_sentence_chunks(
        sentences,
        max_chars,
        target_chars,
        hard_break_before=hard_break_before,
    )
    for chunk in chunks:
        chapters = sorted(
            {
                chapter_by_sentence[index]
                for index in chunk["sentenceIndexes"]
                if index in chapter_by_sentence and chapter_by_sentence[index]
            }
        )
        if len(chapters) > 1:
            raise SystemExit(
                f"Chunk {chunk['chunkId']} crosses news chapters {chapters}; refusing production TTS."
            )
        chunk["chapters"] = chapters
    from tts_repair import apply_repairs, load_plan
    chunks = apply_repairs(chunks, load_plan(episode_dir), sentences)
    seed_overrides_raw = getattr(content, "TTS_SEED_OVERRIDES", {})
    if not isinstance(seed_overrides_raw, dict):
        raise SystemExit("TTS_SEED_OVERRIDES must be a dict of chunkId -> integer seed.")
    chunk_ids = {str(chunk["chunkId"]) for chunk in chunks}
    unknown_seed_chunks = sorted(set(seed_overrides_raw) - chunk_ids)
    if unknown_seed_chunks:
        raise SystemExit(
            "TTS_SEED_OVERRIDES names unknown chunks: " + ", ".join(unknown_seed_chunks)
        )
    seed_overrides: dict[str, int] = {}
    for chunk_id, seed in seed_overrides_raw.items():
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise SystemExit(f"TTS seed override for {chunk_id} must be a non-negative integer.")
        seed_overrides[str(chunk_id)] = seed
    manifest = {
        "version": 2,
        "episodeDate": episode_dir.name,
        "voiceSource": getattr(content, "VOICE_SOURCE", "faster-qwen3-tts-local-icl"),
        "voiceLabel": getattr(content, "VOICE_LABEL", ""),
        "voiceId": getattr(content, "VOICE_ID", ""),
        "maxChars": max_chars,
        "targetChars": target_chars,
        "seedBase": int(getattr(content, "TTS_SEED_BASE", 380627)),
        "seedPolicy": seed_policy(vars(content), episode_dir.name),
        "seedOverrides": seed_overrides,
        "chunking": (
            "near-limit sentence-boundary pack with optional story-boundary breaks "
            "and final-chunk rebalance"
        ),
        "hardBreakAtStory": hard_break_at_story,
        "storyBoundarySafe": True,
        "narrationTextSha256": sha256_text("".join(str(sentence).strip() for sentence in sentences)),
        "narrationSentenceFileSha256": sha256_text(
            "\n\n".join(str(sentence).strip() for sentence in sentences) + "\n"
        ),
        "note": (
            "Chunks are only local TTS generation units. Captions and cues must be "
            "forced-aligned against the final edited audio after all chunks are joined."
        ),
        "chunks": chunks,
    }
    output_path = episode_dir / "input" / "tts_chunks.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output_path), "chunks": len(chunks), "charCounts": [c["charCount"] for c in chunks]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
