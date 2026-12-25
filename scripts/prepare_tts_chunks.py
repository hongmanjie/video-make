from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

from episode_paths import resolve_episode_dir
from spoken_aliases import SpokenAliasError, effective_spoken_alias_pairs, spoken_sentences, text_policy, ORIGINAL_TERM_POLICIES

MAX_GROUP_SYLLABLES = 220


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("ai_topic_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def pack(
    display_sentences: list[str],
    tts_sentences: list[str],
    target: int,
    maximum: int,
    breaks: set[int],
    keep_with_previous: frozenset[int] = frozenset(),
    *, continuous=False, syllable_limit=MAX_GROUP_SYLLABLES, balance_speech=False,
) -> list[dict[str, object]]:
    from narration_pace import spoken_syllables
    if len(display_sentences) != len(tts_sentences):
        raise SystemExit("Display and TTS sentence counts differ.")
    if not 0 < target <= maximum:
        raise ValueError("TTS target must be positive and no greater than maximum.")
    if any(type(index) is not int or not 0 < index < len(display_sentences) for index in keep_with_previous):
        raise ValueError("TTS_KEEP_WITH_PREVIOUS uses zero-based indexes of existing sentences after the first.")
    if keep_with_previous.intersection(breaks):
        raise ValueError("A sentence cannot both start a TTS segment and stay with its predecessor.")
    # Optimize within hard sections only. Never split a confirmed sentence or
    # move a sentence across a section boundary just to fill a short tail.
    items = [(i, d.strip(), t.strip()) for i, (d, t) in
             enumerate(zip(display_sentences, tts_sentences, strict=True))]
    if any(not d or not t for _, d, t in items):
        raise SystemExit("Narration contains an empty display/TTS sentence.")
    sections, section = [], []
    for item in items:
        if section and item[0] in breaks:
            sections.append(section)
            section = []
        section.append(item)
    if section:
        sections.append(section)
    groups = []
    for section in sections:
        # Minimum number of chunks first, then balanced lengths close to target.
        n = len(section)
        weights = [spoken_syllables(t) for _, _, t in section] if continuous else []
        best = [(float('inf'), float('inf'))] * (n + 1)
        previous = [None] * (n + 1)
        best[0] = (0, 0)
        for end in range(1, n + 1):
            size = units = 0
            for begin in range(end - 1, -1, -1):
                size += len(section[begin][2])
                if continuous:
                    units += weights[begin]
                if end - begin > 1:
                    # Explicit links may exceed the soft duration target within the old hard budget.
                    if size > maximum or units > (305 if balance_speech else syllable_limit):
                        break
                    if units > syllable_limit and not all(
                            section[k][0] in keep_with_previous for k in range(begin + 1, end)):
                        break
                if section[begin][0] in keep_with_previous:
                    continue
                penalty = 0
                if continuous and end < n:
                    # Prefer a long uninterrupted opening over equal written lengths.
                    # Latin model names can take many characters but few spoken syllables.
                    if not balance_speech:
                        penalty = (1.5 * (syllable_limit - units)) ** 2
                    # Keep a brief lead-in with its answer, and a comparison with its second half.
                    if weights[end-1] <= 10 or section[end-1][1].endswith(("；", "，", "：", ";", ",", ":")):
                        penalty += maximum ** 2
                elif continuous and begin and units < 45:
                    penalty = maximum ** 2
                # Balance spoken lengths instead of filling an opening with every available clause.
                error = units - 100 if continuous and balance_speech else size - target
                candidate = (best[begin][0] + 1, best[begin][1] + error ** 2 + penalty)
                if candidate < best[end]:
                    best[end], previous[end] = candidate, begin
        packed, end = [], n
        while end:
            begin = previous[end]
            if begin is None:
                raise ValueError("The linked TTS sentences exceed the planned maximum; keep a shorter lead-in group within the same section.")
            packed.append(section[begin:end])
            end = begin
        groups.extend(reversed(packed))

    return [
        {
            "chunkId": f"tts-{index + 1:02d}",
            "sentenceIndexes": [item[0] for item in group],
            "displayText": "".join(item[1] for item in group),
            "text": "".join(item[2] for item in group),
            "charCount": sum(len(item[2]) for item in group),
            "spokenAliasesApplied": any(item[1] != item[2] for item in group),
            "sections": sorted({"01"}),
            "chapters": ["01"],
        }
        for index, group in enumerate(groups)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare complete groups of locked narration for local TTS.")
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    from workflow_integrity import require
    require(episode_dir)
    content = load_content(episode_dir / "script" / "content.py")
    from audio_parameter_lock import validate_parameters
    validate_parameters(vars(content), episode_date=episode_dir.name)
    sentences = list(getattr(content, "NARRATION_SENTENCES", []))
    cues = list(getattr(content, "CUE_DEFS", []))
    if not sentences or len(sentences) != len(cues):
        raise SystemExit("NARRATION_SENTENCES and CUE_DEFS must be non-empty and equal in count.")
    review_path = episode_dir / str(getattr(content, "NARRATION_REVIEW_FILE", "data/narration_review.json"))
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else {}
    if review.get("status") != "passed":
        raise SystemExit("Narration review has not passed; refusing TTS chunk creation.")
    try:
        aliases = effective_spoken_alias_pairs(content, review)
        policy = text_policy(content)
        tts_sentences = spoken_sentences(sentences, aliases, policy=policy,
                                         sentence_pauses=getattr(content, "TTS_SENTENCE_PAUSES", None))
    except SpokenAliasError as error:
        raise SystemExit(str(error)) from error

    from source_media_review import check_early
    from account_motion import early_errors
    media_errors = check_early(episode_dir, vars(content)) + early_errors(vars(content),episode_dir)
    if media_errors:
        raise SystemExit("\n".join(media_errors))

    maximum = int(getattr(content, "TTS_MAX_CHARS", 130))
    target = int(getattr(content, "TTS_TARGET_CHARS", 110))
    hard_break = bool(getattr(content, "TTS_HARD_BREAK_AT_SECTION", False))
    breaks: set[int] = set()
    # Explicit sentence-index boundaries let one short opening sentence group
    # borrow the next sentences so it is synthesized with real context, while
    # leaving every later chunk's text byte-identical for audio reuse.
    explicit = getattr(content, "TTS_CHUNK_BOUNDARIES", None)
    if explicit:
        breaks = {int(index) for index in explicit}
    elif hard_break:
        last_section = None
        for index, cue in enumerate(cues):
            section = str(cue.get("sectionKey", ""))
            if index and last_section is not None and section != last_section:
                breaks.add(index)
            last_section = section
    keep_with_previous = getattr(content, "TTS_KEEP_WITH_PREVIOUS", ())
    if not isinstance(keep_with_previous, (list, tuple)) or any(type(index) is not int for index in keep_with_previous):
        raise SystemExit("TTS_KEEP_WITH_PREVIOUS must list zero-based sentence indexes.")
    from tts_direction import ROUTE, MAGIC_A, MAGIC_B
    magic_a = getattr(content, "TTS_ROUTING_POLICY", None) == MAGIC_A
    podcast = getattr(content, "TTS_ROUTING_POLICY", None) == MAGIC_B
    if podcast and not explicit:
        from podcast_reading import paragraph_breaks
        breaks.update(paragraph_breaks(sentences) - set(keep_with_previous))
    continuous = (getattr(content, "TTS_CONTINUOUS_FISH", False)
                  and getattr(content, "TTS_ROUTING_POLICY", None) == ROUTE)
    selection = getattr(content, "TTS_FISH_SELECTION", None) if continuous else None
    import fish_delivery
    if selection not in (None, "fish-seams-1", fish_delivery.POLICY):
        raise ValueError("Unsupported Fish selection policy")
    match_delivery = continuous and fish_delivery.applies(vars(content))
    limit = fish_delivery.SYLLABLE_LIMIT if match_delivery else (305 if selection else MAX_GROUP_SYLLABLES)
    chunks = pack(sentences, tts_sentences, target, maximum, breaks, frozenset(keep_with_previous),
                  continuous=continuous or magic_a or podcast, syllable_limit=130 if podcast else 360 if magic_a else limit, balance_speech=match_delivery)
    if policy in ORIGINAL_TERM_POLICIES:
        for chunk in chunks:
            chunk["ttsTextNormalized"] = chunk["text"] != chunk["displayText"]
            chunk["spokenAliasesApplied"] = False
    from tts_repair import apply_repairs, load_plan
    from narration_pace import keeps_raw_chunks
    plan = load_plan(episode_dir)
    if keeps_raw_chunks(vars(content)) and plan.get('repairs'):
        raise SystemExit('Current narration uses a single planned pass; do not apply an old per-chunk repair plan.')
    chunks = apply_repairs(chunks, plan, tts_sentences)
    overrides = getattr(content, "TTS_SEED_OVERRIDES", {})
    if not isinstance(overrides, dict):
        raise SystemExit("TTS_SEED_OVERRIDES must be a dict.")
    unknown = sorted(set(overrides) - {str(item["chunkId"]) for item in chunks})
    if unknown:
        raise SystemExit("Unknown seed override chunks: " + ", ".join(unknown))
    payload = {
        "version": 1,
        "episodeDate": episode_dir.name,
        "voiceSource": getattr(content, "VOICE_SOURCE", ""),
        "voiceId": getattr(content, "VOICE_ID", ""),
        "automaticEmotion": getattr(content, "TTS_AUTOMATIC_EMOTION", True),
        "prosodyPolicy": getattr(content, "TTS_PROSODY_POLICY", None),
        "ttsPreset": getattr(content,"TTS_PRESET",None),
        "inferenceSpeed": float(getattr(content,"TTS_INFERENCE_SPEED",1.0)),
        "speedMode": getattr(content,"TTS_SPEED_MODE",None),
        "speedTarget": getattr(content,"TTS_SPEED_TARGET",None),
        "controlInstruction": getattr(content,"TTS_CONTROL_INSTRUCTION",None),
        "maxChars": maximum,
        "targetChars": target,
        "seedBase": int(getattr(content, "TTS_SEED_BASE", 451830)),
        "seedStrategy": getattr(content, "TTS_SEED_STRATEGY", "fixed"),
        "seedOverrides": overrides,
        "seedLock": getattr(content, "TTS_SEED_LOCK", None),
        "oneTopic": True,
        "hardBreakAtSection": hard_break,
        "spokenAliasPairs": aliases,
        "note": "Generation chunks are not timestamps; final audio must be force-aligned.",
        "chunks": chunks,
    }
    if policy in ORIGINAL_TERM_POLICIES:
        payload["ttsTextPolicy"] = policy
        payload.pop("spokenAliasPairs")
    if keep_with_previous:
        payload["keepWithPrevious"] = sorted(set(keep_with_previous))
    if selection:
        payload["fishSelection"] = selection
    if continuous:
        payload["continuousFish"] = True
    from tts_direction import compile_plan, enabled
    if enabled(vars(content)):
        oversized = [
            (index, len(text.strip()))
            for index, text in enumerate(tts_sentences)
            if len(text.strip()) > maximum
        ]
        if oversized:
            details = ", ".join(f"sentence[{index}]={length} chars" for index, length in oversized)
            raise SystemExit(
                f"Single narration sentence exceeds TTS_MAX_CHARS ({maximum}): {details}. "
                "Split the sentence at a clause boundary while keeping every word verbatim to avoid TTS degeneration loops."
            )
        for chunk, directions in zip(chunks, compile_plan(episode_dir, vars(content), chunks, tts_sentences)):
            chunk.update(directions)
        from narration_pace import target as pace_target
        payload.update(routingPolicy=content.TTS_ROUTING_POLICY, paceTarget=pace_target(vars(content)))
    output = episode_dir / "input" / "tts_chunks.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "chunks": len(chunks), "chars": [c["charCount"] for c in chunks]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
