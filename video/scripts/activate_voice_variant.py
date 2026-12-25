from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from episode_paths import PROJECT_DIR, validate_date


VARIANTS = {"upset-girl", "upset-girl-icl"}
# 自 2026-09-06 起新期次只用沮丧女孩（upset-girl-icl 本地完整 ICL 克隆）；
# mambo 已退役，仅保留给历史期次复核兼容，不再接受新激活。


def copy_required(source: Path, destination: Path) -> None:
    if not source.is_file() or source.stat().st_size == 0:
        raise SystemExit(f"Missing variant artifact: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Activate one independently aligned local-Qwen voice variant."
    )
    parser.add_argument("--date", required=True)
    parser.add_argument("--variant", required=True, choices=sorted(VARIANTS))
    args = parser.parse_args()

    episode_dir = PROJECT_DIR / validate_date(args.date)
    public_dir = episode_dir / "public"
    data_dir = episode_dir / "data"
    variant_dir = episode_dir / "variants" / args.variant
    voice_dir = public_dir / "voiceover" / args.variant

    copies = [
        (voice_dir / "final_voice.mp3", public_dir / "voiceover" / "final_voice.mp3"),
        (
            voice_dir / "final_voice-boundaries.json",
            public_dir / "voiceover" / "final_voice-boundaries.json",
        ),
        (public_dir / f"captions-{args.variant}.json", public_dir / "captions.json"),
        (public_dir / f"cue-{args.variant}.json", public_dir / "cue.json"),
        (public_dir / f"sources-{args.variant}.json", public_dir / "sources.json"),
        (public_dir / f"captions-{args.variant}.json", data_dir / "captions.json"),
        (public_dir / f"cue-{args.variant}.json", data_dir / "cue.json"),
        (public_dir / f"sources-{args.variant}.json", data_dir / "sources.json"),
        (variant_dir / "audio_analysis.json", data_dir / "audio_analysis.json"),
    ]
    variant_chunk_boundaries = voice_dir / "final_voice-chunk-boundaries.json"
    if variant_chunk_boundaries.is_file():
        copies.append(
            (
                variant_chunk_boundaries,
                public_dir / "voiceover" / "final_voice-chunk-boundaries.json",
            )
        )
    for source, destination in copies:
        copy_required(source, destination)

    # Keep the canonical QA copies tied to the activated audio. These files are
    # hash-checked by release_check.py, so a voice switch cannot silently reuse
    # another variant's identity, continuity, or perception record. The
    # objective-review writer updates BOTH copies after prosody measurement;
    # its hash-bound measured bundle is invalidated if activation changes audio.
    for qa_name in ("voice_identity.json", "voice_continuity.json", "voice_listen_review.json"):
        qa_source = variant_dir / qa_name
        if qa_source.is_file():
            copy_required(qa_source, data_dir / qa_name)

    # Preserve a self-contained archive for each variant as well as the
    # canonical paths consumed by the non-bypassable release gate.
    for name in ("captions", "cue", "sources"):
        copy_required(public_dir / f"{name}-{args.variant}.json", variant_dir / f"{name}.json")
    copy_required(voice_dir / "final_voice.mp3", variant_dir / "final_voice.mp3")
    copy_required(
        voice_dir / "final_voice-boundaries.json",
        variant_dir / "final_voice-boundaries.json",
    )
    if variant_chunk_boundaries.is_file():
        copy_required(
            variant_chunk_boundaries,
            variant_dir / "final_voice-chunk-boundaries.json",
        )

    marker = {
        "episodeDate": episode_dir.name,
        "activeVoiceVariant": args.variant,
        "canonicalAudioFile": "voiceover/final_voice.mp3",
        "variantAudioFile": f"voiceover/{args.variant}/final_voice.mp3",
    }
    (data_dir / "active-voice-variant.json").write_text(
        json.dumps(marker, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(marker, ensure_ascii=False))


if __name__ == "__main__":
    main()
