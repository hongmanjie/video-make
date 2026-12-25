from __future__ import annotations
from caption_layout import split_text, prepare as prepare_caption_layout, same_text

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

from caption_format import (
    CAPTION_NUMERIC_STYLES,
    default_caption_numeric_style,
    display_numeric_phrase_end,
    format_caption_text,
)
from episode_paths import resolve_episode_dir
from spoken_aliases import LEGACY, effective_spoken_alias_pairs, spoken_sentences, text_policy
# Shared with the aligner so referenceCharTimings positions, visual anchors and
# caption pieces always fold traditional characters and number spellings the
# same way. Do not reintroduce a local copy; positional indexing depends on it.
from align_voiceover import normalized


def display_char_timings(raw, sentences, aliases, *, policy=LEGACY):
    """Project registered alias spans onto actual audio times without shifting later text."""
    timings = raw.get('referenceCharTimings')
    if not timings:
        return timings
    display = normalized(''.join(sentences))
    reference = raw.get('referenceText', display)
    if reference == display:
        return timings
    spoken = spoken_sentences(sentences, aliases, policy=policy)
    if normalized(''.join(spoken)) != reference or len(timings) != len(reference):
        raise SystemExit('Aligned reference does not match the current registered spoken aliases; realign audio.')
    from align_voiceover import align_reference
    output = []
    offset = 0
    for surface, voice in zip(sentences, spoken, strict=True):
        voice = normalized(voice)
        asr_chars = [
            (char, int(timings[offset+i]['startMs']), int(timings[offset+i]['endMs']))
            for i, char in enumerate(voice)
        ]
        mapped, _ = align_reference(normalized(surface), voice, asr_chars, 0, validate_observed_coverage=False)
        output.extend({'startMs': start, 'endMs': end} for start, end in mapped)
        offset += len(voice)
    return output


def load_content_module(content_path: Path) -> ModuleType:
    if not content_path.exists():
        raise SystemExit(f"Missing episode content module: {content_path}")
    spec = importlib.util.spec_from_file_location("_video_v2_episode_script", content_path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load episode content module: {content_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, value: object, *mirrors: Path) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    for target in (path, *mirrors):
        if not target.is_file() or target.read_text(encoding='utf-8') != text:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding='utf-8')


def explicit_cut_progress(visual, previous_progress, start_ms, end_ms):
    """A deliberate visual hold is not an estimated speech timestamp."""
    hold = visual.get('afterPreviousMs')
    if isinstance(hold, bool) or not isinstance(hold, (int, float)) or not 0 < hold < end_ms-start_ms:
        raise SystemExit('afterPreviousMs must be positive and fit inside the aligned cue.')
    if not str(visual.get('editorialReason') or visual.get('userInstruction') or '').strip():
        raise SystemExit('Explicit visual duration needs an editorial reason or actual user instruction.')
    progress = previous_progress + hold/(end_ms-start_ms)
    if not 0 < progress < 1:
        raise SystemExit('Explicit visual cut extends beyond the aligned cue.')
    return progress


def media_with_measured_image_size(
    media_value: object,
    episode_dir: Path,
    context: str,
    presentation: int = 1,
) -> object:
    """Attach real image/video dimensions for contain geometry and its border.

    Remotion maps normalized annotations through object-fit: contain. Measuring
    the source here keeps old episode content compatible and makes that mapping
    deterministic in every newly built timeline.
    """
    if not isinstance(media_value, dict) or media_value.get("kind") not in {"image", "video"}:
        return media_value
    media = dict(media_value)
    asset = str(media.get("asset", "")).replace("\\", "/")
    if not asset or asset.startswith("/") or ".." in Path(asset).parts:
        raise SystemExit(f"Unsafe image asset in {context}: {asset!r}")
    asset_path = episode_dir / "public" / asset
    if not asset_path.is_file():
        raise SystemExit(f"Cannot measure missing cue image: {asset_path}")
    try:
        if media.get("kind") == "video":
            from probe_media_quality import measure_media
            measured = measure_media(asset_path)
            width, height = measured['width'], measured['height']
        else:
            from PIL import Image
            with Image.open(asset_path) as image:
                width, height = image.size
    except Exception as error:
        raise SystemExit(f"Cannot measure cue image {asset_path}: {error}") from error
    declared_width = media.get("imageWidth")
    declared_height = media.get("imageHeight")
    if declared_width is not None:
        try:
            width_matches = int(declared_width) == width
        except (TypeError, ValueError):
            width_matches = False
        if not width_matches:
            raise SystemExit(
                f"Cue imageWidth disagrees with {asset}: {declared_width} != {width}"
            )
    if declared_height is not None:
        try:
            height_matches = int(declared_height) == height
        except (TypeError, ValueError):
            height_matches = False
        if not height_matches:
            raise SystemExit(
                f"Cue imageHeight disagrees with {asset}: {declared_height} != {height}"
            )
    if media.get('kind')=='video':media['sourceDurationMs']=measured['durationMs']
    from media_stage import cover_error, measured_video, stage_scale
    error = cover_error(media, width, height, presentation)
    if error:
        raise SystemExit(f'{context}: {error}')
    if measured_video(media, presentation):
        media['stageSubjectScale'] = stage_scale(media, width, height, presentation)
    media["imageWidth"] = width
    media["imageHeight"] = height
    from scroll_reading import viewport_errors
    problems = viewport_errors(media, context, presentation)
    if problems:
        raise SystemExit('; '.join(problems))
    return media


def cue_with_measured_image_size(cue_def: dict, episode_dir: Path, presentation: int = 1) -> dict:
    cue = dict(cue_def)
    cue["media"] = media_with_measured_image_size(
        cue.get("media"), episode_dir, "cue", presentation
    )
    return cue


def find_single_file(directory: Path, pattern: str, label: str) -> Path:
    candidates = sorted(directory.glob(pattern))
    if len(candidates) != 1:
        raise SystemExit(
            f"Expected exactly one {label} in {directory}; found {len(candidates)}."
        )
    return candidates[0]


def visual_anchor_progress(sentence, anchor, reference_offset, timings, start_ms, end_ms):
    """Locate a cut in forced-aligned characters, never estimate from text length."""
    text, target = normalized(sentence), normalized(anchor)
    if not target or text.count(target) != 1:
        raise SystemExit(f"Visual anchor must occur exactly once in its cue: {anchor!r}")
    index = reference_offset + text.index(target)
    if not isinstance(timings, list) or index >= len(timings):
        raise SystemExit("Visual anchor requires final-audio referenceCharTimings.")
    actual = int(timings[index]['startMs'])
    if not start_ms <= actual < end_ms or end_ms <= start_ms:
        raise SystemExit("Visual anchor is outside its measured audio cue.")
    return (actual - start_ms) / (end_ms - start_ms)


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
        # from recognizing the complete amount. The same rule applies when
        # the coefficient is already Arabic: “1000 亿美元” must not become
        # two independently formatted fragments where the bare “亿” expands
        # to “100000000”.
        for match in re.finditer(r"[零〇一二三四五六七八九十百千万亿两点]+", text):
            if match.start() < cursor:
                continue
            phrase_end = display_numeric_phrase_end(text, match.start(), match.end())
            if match.start() < end < phrase_end:
                end = phrase_end
                break

        arabic_large_phrase = re.compile(
            r"\d+(?:\.\d+)?\s*"
            r"(?:(?:多|余|左右|以上|以下|来)\s*)?"
            r"(?:万亿|亿|万)\s*"
            r"(?:美元|人民币|亿元|万元|元|财年|吉瓦|兆瓦|千瓦|瓦|"
            r"KB|MB|GB|TB|PB|B|分钟|秒钟|秒|小时|天|周|季度|年|月|日|"
            r"毫秒|项|条|个|次|位|人|家|座|份|件|组|张|台|块|段|层|级|"
            r"版|档|代|款|种|类|页|岁|公里|米|倍|号|用户|模型|功能|版本|股)?"
        )
        for match in arabic_large_phrase.finditer(text, cursor):
            if match.start() < cursor:
                continue
            phrase_end = match.end()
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
) -> list[dict[str, int | str]]:
    sentence_norm = normalized(sentence)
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
    duration_args = parser.add_mutually_exclusive_group(required=True)
    duration_args.add_argument(
        "--audio-duration-ms",
        type=int,
        help="必须来自最终处理后音频的实际媒体时长",
    )
    duration_args.add_argument("--duration-from-analysis", action="store_true",
                               help="Read actual finalDurationMs from data/audio_analysis.json.")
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
    from workflow_integrity import require
    require(episode_dir)
    if args.duration_from_analysis:
        analysis = json.loads((episode_dir / "data/audio_analysis.json").read_text(encoding="utf-8"))
        args.audio_duration_ms = int(analysis["finalDurationMs"])
    if args.audio_duration_ms <= 0:
        raise SystemExit("Final audio duration must be positive.")
    public_dir = episode_dir / "public"
    data_dir = episode_dir / "data"
    content = load_content_module(episode_dir / "script" / "content.py")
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
    from alignment_integrity import boundary_errors
    integrity_errors = boundary_errors(raw)
    if integrity_errors:
        raise SystemExit("\n".join(integrity_errors))
    boundaries = raw.get("sentences", [])
    reference_char_timings = raw.get("referenceCharTimings")
    narration_sentences = list(
        getattr(content, "NARRATION_SENTENCES", [])
    )
    review_path = episode_dir / str(getattr(content, 'NARRATION_REVIEW_FILE', 'data/narration_review.json'))
    review = json.loads(review_path.read_text(encoding='utf-8')) if review_path.is_file() else {}
    reference_char_timings = display_char_timings(raw, narration_sentences, effective_spoken_alias_pairs(content, review),
                                                  policy=text_policy(content))
    custom_caption_parts = getattr(content, "CAPTION_PARTS", None)
    if custom_caption_parts is not None and len(custom_caption_parts) != len(
        narration_sentences
    ):
        raise SystemExit(
            "CAPTION_PARTS/NARRATION_SENTENCES mismatch: "
            f"{len(custom_caption_parts)} != {len(narration_sentences)}"
        )
    cue_defs = list(getattr(content, "CUE_DEFS", []))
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
    visual_shots = []
    presentation = getattr(content,"TOPIC",{}).get("visualPlan",{}).get("presentationVersion",1)
    from media_stage import EDITORIAL_PRESENTATION
    editorial = presentation >= EDITORIAL_PRESENTATION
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
        reference_offset += len(normalized(sentence))
        measured_cue = cue_with_measured_image_size(cue_def, episode_dir, presentation)
        raw_visuals = cue_def.get("visuals") if isinstance(cue_def, dict) else None
        measured_visuals: list[dict] = []
        if isinstance(raw_visuals, list) and raw_visuals:
            progresses: list[float] = []
            for visual_index, raw_visual in enumerate(raw_visuals):
                if not isinstance(raw_visual, dict):
                    raise SystemExit(
                        f"Cue {index} visual {visual_index} must be an object."
                    )
                try:
                    progress = float(raw_visual.get("startProgress", 0))
                except (TypeError, ValueError) as error:
                    raise SystemExit(
                        f"Cue {index} visual {visual_index} has invalid startProgress."
                    ) from error
                if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5 and visual_index > 0:
                    if 'afterPreviousMs' in raw_visual:
                        progress = explicit_cut_progress(raw_visual, progresses[-1], start_ms, end_ms)
                    else:
                        progress = visual_anchor_progress(
                            sentence, str(raw_visual.get("anchorText", "")),
                            reference_offset - len(normalized(sentence)), reference_char_timings,
                            start_ms, end_ms,
                        )
                        if getattr(content, 'READING_DIRECTOR_VERSION', None) == 1:
                            from reading_director import precut
                            progress = precut(raw_visual, progress, progresses[-1], end_ms-start_ms)
                if not 0 <= progress < 1:
                    raise SystemExit(
                        f"Cue {index} visual {visual_index} startProgress must be in 0..1."
                    )
                if progresses and progress <= progresses[-1]:
                    raise SystemExit(
                        f"Cue {index} visual startProgress values must be strictly increasing."
                    )
                progresses.append(progress)
                measured_visual = dict(raw_visual)
                measured_visual["startProgress"] = progress
                measured_visual["media"] = media_with_measured_image_size(
                    raw_visual.get("media"),
                    episode_dir,
                    f"cue {index} visual {visual_index}",
                    presentation,
                )
                measured_visuals.append(measured_visual)
            if abs(progresses[0]) > 1e-9:
                raise SystemExit(f"Cue {index} first visual must start at progress 0.")
        elif isinstance(measured_cue.get("media"), dict):
            measured_visuals = [
                {
                    "startProgress": 0.0,
                    "eyebrow": str(measured_cue.get("eyebrow", "")),
                    "media": measured_cue["media"],
                }
            ]

        for visual_index, measured_visual in enumerate(measured_visuals):
            progress = float(measured_visual["startProgress"])
            next_progress = (
                float(measured_visuals[visual_index + 1]["startProgress"])
                if visual_index + 1 < len(measured_visuals)
                else 1.0
            )
            shot_start_ms = start_ms + round((end_ms - start_ms) * progress)
            shot_end_ms = start_ms + round((end_ms - start_ms) * next_progress)
            if shot_end_ms <= shot_start_ms:
                raise SystemExit(
                    f"Cue {index} visual {visual_index} has no positive duration."
                )
            media=measured_visual.get('media')
            if isinstance(media,dict) and media.get('videoSync'):
                from video_sync import resolve
                anchor=media['videoSync']['anchorText']
                progress=visual_anchor_progress(sentence,anchor,reference_offset-len(normalized(sentence)),reference_char_timings,start_ms,end_ms)
                anchor_ms = start_ms+(end_ms-start_ms)*progress
                if editorial:
                    measured_visual['media'] = {**media,'videoSync':{**media['videoSync'],'resolvedNarrationMs':round(anchor_ms,3)}}
                else:
                    measured_visual['media']=resolve(media,shot_start_ms,shot_end_ms,anchor_ms)
            visual_shots.append(
                {
                    "index": len(visual_shots),
                    "id": str(
                        measured_visual.get("id")
                        or f"visual-{index + 1:02d}-{visual_index + 1:02d}"
                    ),
                    "cueIndex": index,
                    "startMs": shot_start_ms,
                    "endMs": shot_end_ms,
                    "durationMs": shot_end_ms - shot_start_ms,
                    "sectionKey": str(
                        measured_visual.get("sectionKey")
                        or measured_cue.get("sectionKey")
                        or measured_cue.get("chapter")
                        or "01"
                    ),
                    "eyebrow": str(
                        measured_visual.get("eyebrow")
                        or measured_cue.get("eyebrow")
                        or ""
                    ),
                    "media": measured_visual.get("media"),
                }
            )
        if measured_visuals:
            measured_cue["visuals"] = measured_visuals
            measured_cue["media"] = measured_visuals[0].get("media")
        measured_cue['visualExamples'] = [
            {**e, 'startMs': start_ms + round((end_ms-start_ms) * visual_anchor_progress(
                sentence, e['anchorText'], reference_offset-len(normalized(sentence)),
                reference_char_timings, start_ms, end_ms))}
            for e in cue_def.get('visualExamples') or []
        ]
        cues.append(
            {
                **measured_cue,
                "index": index,
                "startMs": start_ms,
                "endMs": end_ms,
                "durationMs": end_ms - start_ms,
            }
        )

    if not boundaries:
        raise SystemExit("No sentence boundaries found; refusing to create a timeline.")
    last_boundary_end = int(boundaries[-1]["endMs"])
    if args.audio_duration_ms < last_boundary_end:
        raise SystemExit(
            f"Audio duration {args.audio_duration_ms}ms is shorter than "
            f"the final boundary {last_boundary_end}ms."
        )

    timeline = {
        "version": 3,
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "episodeDate": episode_dir.name,
        "audioFile": audio_file.replace("\\", "/"),
        "audioDurationMs": args.audio_duration_ms,
        "durationMs": args.audio_duration_ms,
        "captionNumericStyle": caption_numeric_style,
        "cueCount": len(cues),
        "visualShotCount": len(visual_shots),
        "presentationVersion":presentation,
        "sectionCount": len(
            {
                str(cue.get("sectionKey") or cue.get("chapter") or "01")
                for cue in cues
            }
        ),
        "title": getattr(content, "TITLE", ""),
        "titleLines": list(getattr(content, "TITLE_LINES", [])),
        "accent": getattr(content, "ACCENT", "#FFD84D"),
        "cues": cues,
        "visualShots": visual_shots,
    }
    from source_inserts import apply_inserts, PLAN, RECEIPT, PROGRAM
    try:
        timeline, captions = apply_inserts(episode_dir, timeline, captions,
                                          public_dir / audio_file, boundary_path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit('Source insert preparation failed: '+str(error)) from error
    from scroll_reading import timing_errors
    if errors := timing_errors(timeline):
        raise SystemExit('Reading viewport: '+'; '.join(errors))
    from x_source_framing import errors as x_framing_errors
    if errors := x_framing_errors(episode_dir, timeline, vars(content)):
        raise SystemExit('X framing: '+'; '.join(errors))
    from topic_motion_search import ACTIVE_POLICY, check_choices, plan_data
    if getattr(content, 'MOTION_SEARCH_POLICY', None) == ACTIVE_POLICY:
        try:
            search_errors = check_choices(episode_dir, vars(content), plan_data(episode_dir, vars(content), None),
                                          cues=timeline['cues'])
        except (OSError, ValueError, TypeError, KeyError) as exc:
            search_errors = [str(exc)]
        if search_errors:
            raise SystemExit('Visual sourcing: '+'; '.join(search_errors))
    from media_timing import resume_source_video
    try:
        if not editorial:
            resume_source_video(timeline)
    except (KeyError, TypeError, ValueError) as error:
        raise SystemExit('Source video continuity: ' + str(error)) from error
    from follow_ending import attach
    attach(timeline, vars(content), episode_dir)
    from account_motion import apply as apply_account_motion
    from text_selection import prepare_lifts
    from x_source_framing import motion_errors as x_motion_errors, subject_push_required
    from webpage_recording import timeline_errors as webpage_recording_errors
    try:
        if getattr(content, 'READING_DIRECTOR_VERSION', None) == 1:
            from reading_director import compile_moves, prepare_opening
            timeline['readingDirectorVersion'] = 1
            prepare_opening(timeline)
            compile_moves(timeline, narration_sentences, reference_char_timings, public_dir)
        elif any((s.get('media') or {}).get('readFocus') for s in timeline['visualShots']):
            raise ValueError('readFocus needs READING_DIRECTOR_VERSION = 1.')
        apply_account_motion(timeline, vars(content), episode_dir)
        if editorial:
            from video_sync import resolve_program
            from topic_image_motion import reentry_errors
            resolve_program(timeline)
            resume_source_video(timeline)
            if problems := reentry_errors(timeline,public_dir,narration_sentences):
                raise ValueError('\n'.join(problems))
        prepare_lifts(timeline, public_dir)
        evidence_motion_errors = x_motion_errors(timeline, check_subject_push=subject_push_required(episode_dir)) + webpage_recording_errors(episode_dir, timeline)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit('Evidence motion: ' + str(error)) from error
    if evidence_motion_errors:
        raise SystemExit('Evidence motion:\n- ' + '\n- '.join(evidence_motion_errors))
    from glyph_measurement import timeline_errors as text_geometry_errors
    if errors := text_geometry_errors(episode_dir, timeline):
        raise SystemExit('Text emphasis geometry:\n- ' + '\n- '.join(errors))
    from story_beats import FIELD as BEATS, resolve as resolve_beats, input_files as beat_files
    from topic_soundtrack import attach as attach_soundtrack, enabled as soundtrack_enabled
    try:
        action_sounds = []
        beats = resolve_beats(episode_dir, timeline, narration_sentences, reference_char_timings,
                              sound_report=action_sounds,
                              reaction_policy=getattr(content, 'TOPIC_REACTION_SOURCE_POLICY', None),
                              reaction_review_policy=getattr(content, 'TOPIC_REACTION_REVIEW_POLICY', None))
        if beats:
            from story_sounds import sound_events
            if sound_events(beats) and not soundtrack_enabled(vars(content)):
                raise ValueError('Sound accents require the current topic soundtrack.')
            timeline[BEATS] = beats
        if getattr(content,'TOPIC',{}).get('visualPlan',{}).get('studioVersion') == 1 and presentation >= 12:
            from studio_design import build as studio_design
            timeline['studio'] = studio_design(timeline,public_dir,content.TOPIC['visualPlan'].get('controlSafeAssets',[]))
        attach_soundtrack(timeline, vars(content), episode_dir)
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise SystemExit('Editorial beats / soundtrack: ' + str(error)) from error
    if int(getattr(content, 'EVIDENCE_POLICY_VERSION', 0)) >= 5:
        from media_timing import validate_episode_clip_coverage
        timing_errors = validate_episode_clip_coverage(episode_dir, timeline)
        if timing_errors:
            raise SystemExit('Video clip coverage failed:\n- ' + '\n- '.join(timing_errors))
    source_manifest = {
        "version": 2,
        "episodeDate": episode_dir.name,
        "title": getattr(content, "TITLE", ""),
        "verification": {
            "checkedAt": getattr(content, "CHECKED_AT", episode_dir.name),
            "policy": "优先官方原始来源；未确认内容降低表述强度；无法确认则不使用。",
        },
        "sources": list(getattr(content, "SOURCES", [])),
    }
    topic_manifest = {
        "version": 1,
        "episodeDate": episode_dir.name,
        "title": getattr(content, "TITLE", ""),
        "titleLines": list(getattr(content, "TITLE_LINES", [])),
        "accent": getattr(content, "ACCENT", "#FFD84D"),
        "topic": dict(getattr(content, "TOPIC", {})),
    }

    for filename in (args.captions_file, args.cue_file, args.sources_file):
        path = Path(filename)
        if path.is_absolute() or ".." in path.parts or path.name != filename:
            raise SystemExit("Timeline output filenames must be plain filenames within public/data.")
    captions = prepare_caption_layout(captions, presentation=presentation)
    from mobile_framing import layout_errors
    if timeline.get('readingDirectorVersion') == 1:
        from reading_director import audit
        report = audit(timeline, public=episode_dir / 'public')
        if 'studio' in timeline:
            from studio_design import suggestions
            report['studio'] = {**timeline['studio'], 'suggestions':suggestions(narration_sentences), 'diagrams':[
                dict(id=b['id'],style=b['diagram']['style'],frames=[r['frame'] for r in b['labels']])
                for b in timeline.get(BEATS,[]) if b.get('diagram')]}
        report['actionSounds'] = sorted(action_sounds,key=lambda row:row.get('frame',0))
        report['warnings'].extend(f"{r['action']} 未播放 {r['sound']}，{r['reason']}" for r in action_sounds if r['status']=='skipped')
        write_json(episode_dir / 'qa/reading-director.json', report)
    if problems := layout_errors(episode_dir, vars(content), timeline, captions, topic_manifest):
        raise SystemExit('Phone-safe layout:\n- ' + '\n- '.join(problems))
    # Character timestamps are rounded independently to milliseconds. Snap a
    # one-millisecond seam overlap to the next observed start; larger overlaps
    # indicate a real alignment problem and must remain visible to the gate.
    for index in range(len(captions) - 1):
        next_start_ms = int(captions[index + 1]["startMs"])
        current_end_ms = int(captions[index]["endMs"])
        overlap_ms = current_end_ms - next_start_ms
        if overlap_ms > 1:
            raise SystemExit(
                f"Caption alignment overlap at {index}/{index + 1}: {overlap_ms}ms."
            )
        if overlap_ms == 1:
            captions[index]["endMs"] = next_start_ms
    expected_caption_text = "".join(format_caption_text(s, caption_numeric_style) for s in narration_sentences)
    if not same_text("".join(c["text"] for c in captions), expected_caption_text):
        raise SystemExit("Caption text differs from the approved script.")
    for filename, contents in ((args.captions_file, captions), (args.cue_file, timeline),
                               (args.sources_file, source_manifest), ('topic.json', topic_manifest)):
        write_json(public_dir/filename, contents, data_dir/filename)
    if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5:
        from visual_v5 import write_timeline_binding
        binding_files = [
            episode_dir / "script/content.py", boundary_path, public_dir / audio_file,
            public_dir / args.cue_file, public_dir / args.captions_file,
            public_dir / args.sources_file, public_dir / "topic.json",
        ]
        if (episode_dir/PLAN).is_file():
            binding_files += [episode_dir/PLAN, episode_dir/RECEIPT, public_dir/PROGRAM]
        binding_files += beat_files(episode_dir)
        from topic_soundtrack import outputs as soundtrack_outputs
        if soundtrack_enabled(vars(content)):
            binding_files += soundtrack_outputs(episode_dir)
        write_timeline_binding(episode_dir, binding_files)
        if args.cue_file == 'cue.json':
            from audit_visual_plan import audit
            visual_audit = audit(episode_dir, timeline)
            write_json(episode_dir / 'qa/visual-plan-audit.json', visual_audit)
            for suggestion in visual_audit.get('editorialSuggestions', []):
                print('EDITORIAL: ' + suggestion)
    print(
        json.dumps(
            {
                "episodeDate": episode_dir.name,
                "captions": len(captions),
                "cues": len(cues),
                "visualShots": len(timeline['visualShots']),
                "durationMs": timeline['durationMs'],
                "audioFile": audio_file,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
