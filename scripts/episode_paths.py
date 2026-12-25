from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(?:-[1-9][0-9]*)?$")


def validate_date(value: str) -> str:
    if not isinstance(value,str) or not DATE_PATTERN.fullmatch(value):
        raise ValueError(f"Episode date must use YYYY-MM-DD or YYYY-MM-DD-<slot>: {value}")
    date.fromisoformat(value[:10])
    return value


def episode_order(value: str):
    """Chronological date and numeric daily slot; -10 comes after -2."""
    value = validate_date(value)
    return (value[:10], int(value[11:]) if len(value)>10 else 1)


def episode_date_label(value: str):
    value = validate_date(value)
    label = value[:10].replace('-', '.')
    return label if len(value)==10 else label+' · 第'+value[11:]+'期'


def next_episode_id(root: Path, day: str):
    day = validate_date(day)
    if len(day) != 10:
        raise ValueError('--next takes the calendar date without a slot suffix.')
    slots = []
    for path in root.iterdir():
        if path.name[:10] != day:
            continue
        try: slots.append(episode_order(path.name)[1])
        except ValueError: continue
    return day if not slots else day+'-'+str(max(slots)+1)


def read_configured_date() -> str | None:
    config_path = PROJECT_DIR / "episode.config.json"
    if not config_path.exists():
        return None
    config = json.loads(config_path.read_text(encoding="utf-8"))
    value = config.get("activeDate")
    if value == "template":
        return None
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
        if path.name != "template":
            validate_date(path.name)
        return path

    selected_date = date_value or os.environ.get("AI_TOPIC_DATE") or read_configured_date()
    if not selected_date:
        raise ValueError(
            "No active episode. Pass --episode-dir or --date, "
            "or set episode.config.json.activeDate."
        )
    return PROJECT_DIR / validate_date(selected_date)
