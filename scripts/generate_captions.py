from __future__ import annotations
from caption_layout import validate as validate_layout, same_text
from caption_format import format_caption_text

import argparse
import json
from pathlib import Path

from caption_format import (
    CAPTION_NUMERIC_STYLES,
    default_caption_numeric_style,
    caption_numeric_mismatch,
)
from episode_paths import resolve_episode_dir


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate captions generated from real final-audio timestamps."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--captions", default=None)
    parser.add_argument("--audio-duration-ms", type=int, default=None)
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    captions_path = Path(args.captions) if args.captions else (
        episode_dir / "public" / "captions.json"
    )
    if not captions_path.is_absolute():
        captions_path = episode_dir / captions_path
    if not captions_path.exists():
        raise SystemExit(f"Missing captions file: {captions_path}")

    captions = json.loads(captions_path.read_text(encoding="utf-8"))
    if not isinstance(captions, list) or not captions:
        raise SystemExit("Captions must be a non-empty JSON array.")
    audio_duration_ms = args.audio_duration_ms
    if audio_duration_ms is None:
        cue_path = episode_dir / "public" / "cue.json"
        if not cue_path.is_file():
            raise SystemExit("Pass --audio-duration-ms or create public/cue.json first.")
        audio_duration_ms = int(
            json.loads(cue_path.read_text(encoding="utf-8"))["audioDurationMs"]
        )

    content_path = episode_dir / "script" / "content.py"
    from episode_content import load_namespace
    namespace = load_namespace(content_path)
    presentation = namespace.get('TOPIC', {}).get('visualPlan', {}).get('presentationVersion', 1)
    minimum_confidence = float(namespace.get("CAPTION_MIN_CONFIDENCE", 0.90))
    maximum_chars = int(namespace.get("CAPTION_MAX_CHARS", 32))
    configured_caption_style = namespace.get("CAPTION_NUMERIC_STYLE")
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

    expected = "".join(format_caption_text(s, caption_numeric_style) for s in namespace["NARRATION_SENTENCES"])
    if not same_text("".join(c["text"] for c in captions), expected):
        raise SystemExit("Caption text/punctuation differs from approved SENTENCES.")
    previous_end = -1
    for index, caption in enumerate(captions):
        for field in ("text", "startMs", "endMs", "timestampMs", "confidence"):
            if field not in caption:
                raise SystemExit(f"Caption {index} is missing {field}.")
        start_ms = int(caption["startMs"])
        end_ms = int(caption["endMs"])
        timestamp_ms = int(caption["timestampMs"])
        confidence = float(caption["confidence"])
        text = str(caption["text"]).strip()
        if not text:
            raise SystemExit(f"Caption {index} has empty text.")
        expected_text = caption_numeric_mismatch(text, caption_numeric_style)
        if expected_text is not None:
            raise SystemExit(
                f"Caption {index} uses Chinese numerals; use Arabic display text: "
                f"{expected_text!r}."
            )
        layout_errors = validate_layout(caption, presentation=presentation)
        if layout_errors:
            raise SystemExit(f"Caption {index}: {layout_errors}")
        if caption.get("layoutVersion") != 2 and len(text) > maximum_chars:
            raise SystemExit(
                f"Caption {index} has {len(text)} characters; maximum is {maximum_chars}."
            )
        if start_ms < previous_end or end_ms <= start_ms:
            raise SystemExit(f"Invalid caption timing at index {index}.")
        if timestamp_ms != start_ms:
            raise SystemExit(f"Caption {index} timestampMs must equal startMs.")
        if confidence < minimum_confidence:
            raise SystemExit(
                f"Caption {index} confidence {confidence:.3f} is below "
                f"the required {minimum_confidence:.3f}."
            )
        if end_ms > audio_duration_ms:
            raise SystemExit(
                f"Caption {index} ends after the final audio duration."
            )
        previous_end = end_ms

    if int(captions[0]["startMs"]) > 2000:
        raise SystemExit("The first caption starts more than 2 seconds after the audio.")
    from source_inserts import validate_program
    cue_path = episode_dir/'public/cue.json'
    timeline = json.loads(cue_path.read_text(encoding='utf-8')) if cue_path.is_file() else {}
    insert_errors = validate_program(episode_dir, timeline, captions)
    if insert_errors:
        raise SystemExit('\n'.join(insert_errors))
    from audio_regions import subtract_windows
    tail = subtract_windows(int(captions[-1]['endMs']), audio_duration_ms,
                            [(r['startMs'],r['endMs']) for r in timeline.get('sourceInserts',[])])
    if any(end-start>2000 for start,end in tail):
        raise SystemExit("The final narration caption ends more than 2 seconds before narration ends.")

    print(
        json.dumps(
            {
                "episodeDate": episode_dir.name,
                "captions": len(captions),
                "audioDurationMs": audio_duration_ms,
                "source": "existing real-audio timestamps",
                "minimumConfidence": minimum_confidence,
                "maximumChars": maximum_chars,
                "captionNumericStyle": caption_numeric_style,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
