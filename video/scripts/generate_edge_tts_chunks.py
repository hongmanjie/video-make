from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import edge_tts

from episode_paths import resolve_episode_dir


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("episode_content_for_edge_tts", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


async def synthesize(text: str, output: Path, *, voice: str, rate: str, pitch: str) -> list[dict[str, int | str]]:
    communicate = edge_tts.Communicate(
        text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="SentenceBoundary",
    )
    boundaries: list[dict[str, int | str]] = []
    with output.open("wb") as handle:
        async for item in communicate.stream():
            if item["type"] == "audio":
                handle.write(item["data"])
            elif item["type"] == "SentenceBoundary":
                boundaries.append(
                    {
                        "text": str(item.get("text", "")),
                        "offsetMs": round(int(item.get("offset", 0)) / 10_000),
                        "durationMs": round(int(item.get("duration", 0)) / 10_000),
                    }
                )
    return boundaries


async def main_async(args: argparse.Namespace) -> None:
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    content = load_content(episode_dir / "script" / "content.py")
    manifest_path = episode_dir / "input" / "tts_chunks.json"
    if not manifest_path.exists():
        raise SystemExit(f"Missing chunk manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    chunks = manifest.get("chunks", [])
    if not chunks:
        raise SystemExit("No TTS chunks found")

    voice = str(getattr(content, "VOICE_ID", "zh-CN-XiaoxiaoNeural"))
    rate = str(getattr(content, "VOICE_RATE", "+2%"))
    pitch = str(getattr(content, "VOICE_PITCH", "+0Hz"))
    raw_dir = episode_dir / "input" / "raw_voice_chunks"
    raw_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    for chunk in chunks:
        chunk_id = str(chunk["chunkId"])
        output = raw_dir / f"{chunk_id}.mp3"
        boundaries = await synthesize(str(chunk["text"]), output, voice=voice, rate=rate, pitch=pitch)
        records.append(
            {
                "chunkId": chunk_id,
                "file": str(output.relative_to(episode_dir)),
                "sentenceIndexes": chunk["sentenceIndexes"],
                "charCount": chunk["charCount"],
                "voice": voice,
                "rate": rate,
                "pitch": pitch,
                "sentenceBoundaries": boundaries,
            }
        )
        print(json.dumps({"chunkId": chunk_id, "chars": chunk["charCount"], "file": str(output)}, ensure_ascii=False))

    output_manifest = episode_dir / "data" / "edge_tts_generation.json"
    output_manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "method": "edge-tts sentence-boundary chunks",
                "voice": voice,
                "rate": rate,
                "pitch": pitch,
                "chunks": records,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"chunks": len(records), "manifest": str(output_manifest)}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
