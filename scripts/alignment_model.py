"""Resolve a complete local Whisper model before considering network access."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from resource_paths import resolve_legacy_path


def complete_model(path):
    path = Path(path)
    return (all((path / name).is_file() and (path / name).stat().st_size > 0
                for name in ("model.bin", "config.json", "tokenizer.json"))
            and any(p.is_file() and p.stat().st_size > 0 for p in path.glob("vocabulary.*")))


def resolve_model(name, cache, downloader, allow_download=False):
    direct = resolve_legacy_path(name)
    if direct.is_dir():
        if complete_model(direct):
            return direct
        raise RuntimeError(f"Incomplete local Whisper model: {direct}; config, model, tokenizer and vocabulary are required.")
    local_error = None
    try:
        local = Path(downloader(name, cache_dir=str(cache), local_files_only=True))
        if complete_model(local):
            return local
        local_error = f"Incomplete cache at {local}"
    except (OSError, ValueError) as exc:
        local_error = str(exc)
    if not allow_download:
        raise RuntimeError(f"Whisper local cache unavailable: {local_error}. Restore the model in {cache}, "
                           "or rerun align_voiceover.py with --allow-model-download once. "
                           "Do not regenerate TTS or weaken alignment checks.")
    downloaded = Path(downloader(name, cache_dir=str(cache), local_files_only=False))
    if not complete_model(downloaded):
        raise RuntimeError(f"Downloaded Whisper model is incomplete: {downloaded}")
    return downloaded
