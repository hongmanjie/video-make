from __future__ import annotations
from caption_layout import split_text, prepare as prepare_caption_layout, same_text, caption_profile
from daily_layout import profile_name, geometry, LANDSCAPE, validate_timeline_layout

import argparse
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path
from types import ModuleType

from caption_format import (
    CAPTION_NUMERIC_STYLES,
    default_caption_numeric_style,
    display_numeric_phrase_end,
    format_caption_text,
)
from episode_paths import resolve_episode_dir


def load_content_module(content_path: Path) -> ModuleType:
    if not content_path.exists():
        raise SystemExit(f"Missing episode content module: {content_path}")
    spec = importlib.util.spec_from_file_location("episode_content", content_path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load episode content module: {content_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def find_single_file(directory: Path, pattern: str, label: str) -> Path:
    candidates = sorted(directory.glob(pattern))
    if len(candidates) != 1:
        raise SystemExit(
            f"Expected exactly one {label} in {directory}; found {len(candidates)}."
        )
    return candidates[0]


def normalized(value: str) -> str:
    result: list[str] = []
    for char in value.lower():
        category = unicodedata.category(char)
        if char.isalnum() or "CJK" in unicodedata.name(char, ""):
            result.append(char)
        elif category.startswith("L") or category.startswith("N"):
            result.append(char)
    return "".join(result)


def visual_anchor_ms(sentence, anchor, reference_offset, timings, start_ms, end_ms):
    """Find the spoken cut in actual aligned characters, without text estimates."""
    text, target = normalized(sentence), normalized(anchor)
    if not target or text.count(target) != 1:
        raise SystemExit(f"Visual anchor must occur exactly once in its cue: {anchor!r}")
    index = reference_offset + text.index(target)
    if not isinstance(timings, list) or index >= len(timings):
        raise SystemExit("Visual anchor requires final-audio referenceCharTimings.")
    actual = int(timings[index]['startMs'])
    if not start_ms <= actual < end_ms:
        raise SystemExit("Visual anchor is outside its measured audio cue.")
    return actual


def split_long_piece(text: str, max_chars: int) -> list[str]:
    """Split a long punctuation unit without cutting an ASCII word/token."""
    ascii_phrase_pattern = re.compile(
        r"[A-Za-z0-9][A-Za-z0-9._+/%#\-]*"
        r"(?:\s+[A-Za-z0-9][A-Za-z0-9._+/%#\-]*)*"
    )
    trailing_punctuation = "，。！？；：、,.!?;:"
    pieces: list[str] = []
    cursor = 0
    while cursor < len(text):
        remaining = text[cursor:]
        if len(remaining) <= max_chars:
            pieces.append(remaining.strip())
            break

        end = cursor + max_chars
        # Avoid leaving a one- or two-character orphan on the next card.
        # A six-character tail is usually enough for a complete Chinese phrase.
        tail_length = len(text) - end
        if 0 < tail_length < 6 and len(text) - cursor > max_chars:
            end = max(cursor + 8, len(text) - 6)
        # Prefer a nearby natural break before the hard limit.
        preferred: list[int] = []
        for index in range(cursor + 8, min(end + 1, len(text))):
            previous = text[index - 1]
            is_ascii_phrase_space = (
                previous == " "
                and index >= 2
                and index < len(text)
                and text[index - 2].isascii()
                and text[index - 2].isalnum()
                and text[index].isascii()
                and text[index].isalnum()
            )
            if previous in "，、：；" or (previous == " " and not is_ascii_phrase_space):
                preferred.append(index)
        if preferred:
            end = preferred[-1]

        # Keep a numeric quantity and its classifier/unit in one visible
        # caption. Otherwise a 20-character split can leave “一千二百亿美”
        # on one card and “元” on the next, preventing the display formatter
        # from recognizing the complete amount.
        for match in re.finditer(r"[零〇一二三四五六七八九十百千万亿两点]+", text):
            if match.start() < cursor:
                continue
            phrase_end = display_numeric_phrase_end(text, match.start(), match.end())
            if match.start() < end < phrase_end:
                end = phrase_end
                break

        # Keep short multi-word names and version strings such as "Hugging Face"
        # and "OpenCode 1.18.16" intact. If a long English metric or title
        # crosses the soft limit, split it at a word boundary instead of
        # allowing one over-wide subtitle card.
        for match in ascii_phrase_pattern.finditer(text, cursor):
            if match.start() < end < match.end():
                if match.start() > cursor:
                    end = match.start()
                else:
                    phrase = match.group(0)
                    phrase_limit = cursor + max_chars
                    split_at = max(
                        (index for index in range(cursor + 1, min(phrase_limit + 1, match.end())) if text[index - 1].isspace()),
                        default=-1,
                    )
                    end = split_at if split_at > cursor else match.end()
                break
        if end <= cursor:
            end = cursor + max_chars

        # A punctuation mark belongs to the words before it; never start the
        # next subtitle card with a dangling comma or full stop.
        while end < len(text) and text[end] in trailing_punctuation:
            end += 1
        pieces.append(text[cursor:end].strip())
        cursor = end
    return [piece for piece in pieces if piece]


def split_caption_text(text: str, max_chars: int = 20) -> list[str]:
    return split_text(text, max_chars)


def make_caption_parts(
    sentence: str,
    sentence_start_ms: int,
    sentence_end_ms: int,
    reference_offset: int,
    reference_char_timings: list[dict[str, int]],
    requested_parts: list[str] | None = None,
    layout_profile: str = "portrait-legacy",
) -> list[dict[str, int | str]]:
    sentence_norm = normalized(sentence)
    with caption_profile(layout_profile):
        parts = split_caption_text(sentence)
    if requested_parts is not None and not same_text("".join(requested_parts), sentence):
        raise SystemExit("Custom caption parts changed the approved script (including punctuation).")
    if normalized("".join(parts)) != sentence_norm:
        raise SystemExit(
            "Custom caption fragments must preserve the complete narration text: "
            f"{sentence!r}"
        )
    located: list[dict[str, int | str]] = []
    local_cursor = 0
    for part in parts:
        part_norm = normalized(part)
        if not part_norm:
            continue
        local_start = sentence_norm.find(part_norm, local_cursor)
        if local_start < 0:
            raise SystemExit(
                f"Caption fragment cannot be mapped to reference text: {part!r}"
            )
        local_end = local_start + len(part_norm)
        global_start = reference_offset + local_start
        global_end = reference_offset + local_end - 1
        if global_end >= len(reference_char_timings):
            raise SystemExit(f"Caption fragment exceeds aligned reference range: {part!r}")
        start_ms = int(reference_char_timings[global_start]["startMs"])
        end_ms = int(reference_char_timings[global_end]["endMs"])
        located.append(
            {
                "text": part,
                "startMs": max(sentence_start_ms, start_ms),
                "endMs": min(sentence_end_ms, max(start_ms + 1, end_ms)),
            }
        )
        local_cursor = local_end

    if not located:
        raise SystemExit(f"No caption fragments could be mapped for sentence {sentence!r}")

    # Keep each caption visible until the next real fragment starts. This lets
    # punctuation pauses read naturally without inventing a new timeline.
    for index, fragment in enumerate(located):
        next_start = (
            int(located[index + 1]["startMs"])
            if index + 1 < len(located)
            else sentence_end_ms
        )
        fragment["endMs"] = max(int(fragment["startMs"]) + 1, next_start)
    return located


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument(
        "--audio-duration-ms",
        type=int,
        required=True,
        help="必须来自最终处理后音频的实际媒体时长",
    )
    parser.add_argument(
        "--audio-file",
        help="相对于本期 public 的音频路径；也可以在 content.py 中设置 AUDIO_FILE",
    )
    parser.add_argument(
        "--boundary-file",
        help="相对于本期 public 的真实句子边界 JSON",
    )
    parser.add_argument(
        "--captions-file",
        default="captions.json",
        help="Output captions filename within public and data.",
    )
    parser.add_argument(
        "--cue-file",
        default="cue.json",
        help="Output cue filename within public and data.",
    )
    parser.add_argument(
        "--sources-file",
        default="sources.json",
        help="Output sources filename within public and data.",
    )
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    public_dir = episode_dir / "public"
    data_dir = episode_dir / "data"
    content = load_content_module(episode_dir / "script" / "content.py")
    layout_profile = profile_name(content)
    layout = geometry(layout_profile)
    configured_caption_style = getattr(content, "CAPTION_NUMERIC_STYLE", None)
    caption_numeric_style = str(
        configured_caption_style
        if configured_caption_style is not None
        else default_caption_numeric_style(episode_dir.name)
    ).strip().lower()
    if caption_numeric_style not in CAPTION_NUMERIC_STYLES:
        raise SystemExit(
            "CAPTION_NUMERIC_STYLE must be one of: "
            + ", ".join(sorted(CAPTION_NUMERIC_STYLES))
        )

    boundaries_path_value = args.boundary_file or getattr(
        content,
        "BOUNDARY_FILE",
        None,
    )
    if boundaries_path_value:
        boundary_path = public_dir / boundaries_path_value
    else:
        boundary_path = find_single_file(
            public_dir / "voiceover",
            "*boundaries*.json",
            "sentence boundary file",
        )
    if not boundary_path.exists():
        raise SystemExit(f"Missing boundary file: {boundary_path}")

    audio_file = args.audio_file or getattr(content, "AUDIO_FILE", None)
    if not audio_file:
        final_audio = sorted((public_dir / "voiceover").glob("final_voice.*"))
        if len(final_audio) != 1:
            raise SystemExit(
                "Set AUDIO_FILE in the episode content module or pass --audio-file."
            )
        audio_file = f"voiceover/{final_audio[0].name}"
    if not (public_dir / audio_file).exists():
        raise SystemExit(f"Missing audio file: {public_dir / audio_file}")

    raw = json.loads(boundary_path.read_text(encoding="utf-8"))
    boundaries = raw.get("sentences", [])
    reference_char_timings = raw.get("referenceCharTimings")
    narration_sentences = list(
        getattr(content, "NARRATION_SENTENCES", [])
    )
    custom_caption_parts = getattr(content, "CAPTION_PARTS", None)
    if custom_caption_parts is not None and len(custom_caption_parts) != len(
        narration_sentences
    ):
        raise SystemExit(
            "CAPTION_PARTS/NARRATION_SENTENCES mismatch: "
            f"{len(custom_caption_parts)} != {len(narration_sentences)}"
        )
    from daily_presentation import normalize_cues, policy_record
    authored_cue_defs = list(getattr(content, "CUE_DEFS", []))
    cue_defs = normalize_cues(authored_cue_defs, vars(content))
    if len(boundaries) != len(narration_sentences) or len(cue_defs) != len(
        narration_sentences
    ):
        raise SystemExit(
            "Sentence boundary count mismatch: "
            f"boundaries={len(boundaries)}, "
            f"narration={len(narration_sentences)}, "
            f"cues={len(cue_defs)}. Refusing to estimate a timeline."
        )

    captions = []
    cues = []
    reference_offset = 0
    for index, (sentence, boundary, cue_def) in enumerate(
        zip(narration_sentences, boundaries, cue_defs)
    ):
        start_ms = int(boundary["startMs"])
        next_start_ms = (
            int(boundaries[index + 1]["startMs"])
            if index + 1 < len(boundaries)
            else args.audio_duration_ms
        )
        end_ms = next_start_ms
        if end_ms <= start_ms:
            raise SystemExit(
                f"Invalid timing at sentence {index}: {start_ms}..{end_ms}"
            )

        if reference_char_timings:
            for fragment in make_caption_parts(
                sentence,
                start_ms,
                end_ms,
                reference_offset,
                reference_char_timings,
                list(custom_caption_parts[index]) if custom_caption_parts else None,
                layout_profile,
            ):
                captions.append(
                    {
                        "text": format_caption_text(
                            str(fragment["text"]), caption_numeric_style
                        ),
                        "startMs": int(fragment["startMs"]),
                        "endMs": int(fragment["endMs"]),
                        "timestampMs": int(fragment["startMs"]),
                        "confidence": float(raw.get("referenceAsrSimilarity", 1)),
                    }
                )
        else:
            captions.append(
                {
                    "text": format_caption_text(sentence, caption_numeric_style),
                    "startMs": start_ms,
                    "endMs": end_ms,
                    "timestampMs": start_ms,
                    "confidence": 1,
                }
            )
        measured_cue = dict(cue_def)
        if cue_def.get('visualExamples'):
            measured_cue['visualExamples'] = [
                {**e, 'startMs': visual_anchor_ms(sentence, e.get('anchorText', ''),
                    reference_offset, reference_char_timings, start_ms, end_ms)}
                for e in cue_def['visualExamples']
            ]
        if cue_def.get('visuals'):
            visuals = [dict(v) for v in cue_def['visuals']]
            for v in visuals:
                if v.get('anchorText'):
                    v['startMs'] = visual_anchor_ms(sentence, v['anchorText'], reference_offset,
                        reference_char_timings, start_ms, end_ms)
            for i, v in enumerate(visuals):
                v.setdefault('startMs', start_ms if i == 0 else None)
                v.setdefault('endMs', visuals[i+1].get('startMs') if i+1 < len(visuals) else end_ms)
                if not isinstance(v['startMs'], (int, float)) or not isinstance(v['endMs'], (int, float)):
                    raise SystemExit(f"{cue_def['id']}: every visual needs an aligned anchorText or explicit measured times.")
                if not start_ms <= v['startMs'] < v['endMs'] <= end_ms:
                    raise SystemExit(f"{cue_def['id']}: visual times must remain within its aligned cue.")
            measured_cue['visuals'] = visuals
        reference_offset += len(normalized(sentence))
        cues.append(
            {
                **measured_cue,
                "index": index,
                "startMs": start_ms,
                "endMs": end_ms,
                "durationMs": end_ms - start_ms,
            }
        )
        if layout_profile == LANDSCAPE and isinstance(cues[-1].get("evidence"), dict):
            # The QA proof and renderer must use the very same slot, including wide mode.
            cues[-1]["evidence"] = {**cues[-1]["evidence"], "layoutProfile": layout_profile,
                                    "visualLayout": cue_def.get("visualLayout", "split")}

    if not boundaries:
        raise SystemExit("No sentence boundaries found; refusing to create a timeline.")
    last_boundary_end = int(boundaries[-1]["endMs"])
    if args.audio_duration_ms < last_boundary_end:
        raise SystemExit(
            f"Audio duration {args.audio_duration_ms}ms is shorter than "
            f"the final boundary {last_boundary_end}ms."
        )

    timeline = {
        "version": 2,
        "evidencePolicyVersion": int(getattr(content, "EVIDENCE_POLICY_VERSION", 1)),
        "visualStoryPolicyVersion": getattr(content, "VISUAL_STORY_POLICY_VERSION", None),
        "visualStoryPlanFile": getattr(content, "VISUAL_STORY_PLAN_FILE", "data/visual_story_plan.json"),
        "fps": 30,
        "width": layout["width"],
        "height": layout["height"],
        "episodeDate": episode_dir.name,
        "audioFile": audio_file.replace("\\", "/"),
        "audioDurationMs": args.audio_duration_ms,
        "durationMs": args.audio_duration_ms,
        "captionNumericStyle": caption_numeric_style,
        "cueCount": len(cues),
        "chapterCount": len({cue["chapter"] for cue in cues}),
        "cues": cues,
    }
    presentation = policy_record(authored_cue_defs, cue_defs, vars(content))
    if presentation:
        timeline["dailyPresentationPolicy"] = presentation
    from follow_ending import attach
    attach(timeline, vars(content), episode_dir)
    if layout_profile == LANDSCAPE:
        timeline["layoutProfile"] = layout_profile
    from visual_story_policy import check_story
    story_errors, _ = check_story(episode_dir, cues, timeline["visualStoryPolicyVersion"], timeline["visualStoryPlanFile"], timeline=timeline)
    if story_errors:
        raise SystemExit("\n".join(story_errors))
    if int(getattr(content, "DAILY_MOTION_POLICY_VERSION", 0)) >= 1:
        from daily_motion import apply_motion
        apply_motion(timeline)
    from account_motion import apply as apply_account_motion
    apply_account_motion(timeline, vars(content), episode_dir)
    layout_errors = validate_timeline_layout(vars(content), timeline)
    if layout_errors:
        raise SystemExit("; ".join(layout_errors))
    source_manifest = {
        "version": 2,
        "evidencePolicyVersion": int(getattr(content, "EVIDENCE_POLICY_VERSION", 1)),
        "episodeDate": episode_dir.name,
        "title": getattr(content, "TITLE", ""),
        "verification": {
            "checkedAt": getattr(content, "CHECKED_AT", episode_dir.name),
            "policy": "官方事实用原始来源；可追溯非官方说法按来源归因，不将报道或预测写成已确认事实。",
        },
        "sources": list(getattr(content, "SOURCES", [])),
    }

    for filename in (args.captions_file, args.cue_file, args.sources_file):
        path = Path(filename)
        if path.is_absolute() or ".." in path.parts or path.name != filename:
            raise SystemExit("Timeline output filenames must be plain filenames within public/data.")
    with caption_profile(layout_profile):
        captions = prepare_caption_layout(captions)
    expected_caption_text = "".join(format_caption_text(s, caption_numeric_style) for s in narration_sentences)
    if not same_text("".join(c["text"] for c in captions), expected_caption_text):
        raise SystemExit("Caption text differs from the approved script.")
    write_json(public_dir / args.captions_file, captions)
    write_json(public_dir / args.cue_file, timeline)
    write_json(public_dir / args.sources_file, source_manifest)
    write_json(data_dir / args.captions_file, captions)
    write_json(data_dir / args.cue_file, timeline)
    write_json(data_dir / args.sources_file, source_manifest)
    print(
        json.dumps(
            {
                "episodeDate": episode_dir.name,
                "captions": len(captions),
                "cues": len(cues),
                "durationMs": timeline["durationMs"],
                "audioFile": audio_file,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
