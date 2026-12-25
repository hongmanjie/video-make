from __future__ import annotations

import json
import os
import re
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_date(value: str) -> str:
    if not DATE_PATTERN.fullmatch(value):
        raise ValueError(f"Episode date must use YYYY-MM-DD: {value}")
    return value


def read_configured_date() -> str | None:
    config_path = PROJECT_DIR / "episode.config.json"
    if not config_path.exists():
        return None
    config = json.loads(config_path.read_text(encoding="utf-8"))
    value = config.get("activeDate")
    return validate_date(value) if value else None


def resolve_episode_dir(
    episode_dir: str | None = None,
    date_value: str | None = None,
) -> Path:
    if episode_dir:
        path = Path(episode_dir)
        if not path.is_absolute():
            path = PROJECT_DIR / path
        path = path.resolve()
        validate_date(path.name)
        return path

    selected_date = (
        date_value
        or os.environ.get("AI_EPISODE_DATE")
        or read_configured_date()
    )
    if not selected_date:
        raise ValueError(
            "No active episode. Pass --episode-dir or --date, "
            "or set episode.config.json.activeDate."
        )
    return PROJECT_DIR / validate_date(selected_date)
