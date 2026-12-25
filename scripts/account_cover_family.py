"""The shared cover data contract; legacy episodes keep their original rules."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from urllib.parse import urlparse

STYLE = "account-series-v2"


def title_units(value: str) -> float:
    return sum(1.0 if ord(char) > 255 else 0.92 if char in "MW@" else 0.65 for char in value)


def validate_account_cover(cover: dict, series_kind: str, episode_id: str | None = None) -> list[str]:
    if cover.get("coverStyle") != STYLE:
        return []
    from cover_layout import validate_cover_layout
    errors: list[str] = validate_cover_layout(cover, episode_id) if episode_id else []
    if cover.get("seriesKind") != series_kind:
        errors.append(f"Cover seriesKind must be {series_kind} for this project.")
    raw_date = str(cover.get("date", "")).strip()
    date_prefix = raw_date[:10].replace(".", "-")
    try:
        actual = date.fromisoformat(date_prefix)
    except ValueError:
        errors.append("Cover must record the actual episode date (YYYY.MM.DD).")
    else:
        if series_kind == "daily" and raw_date not in {actual.isoformat(), actual.isoformat().replace("-", ".")}:
            errors.append("Daily cover header must contain only the actual date.")
        if episode_id and actual.isoformat() != episode_id[:10]:
            errors.append("Cover date does not match the episode date.")
    for field in ("brand", "eyebrow", "subtitle", "bottomLine", "overview"):
        if str(cover.get(field, "")).strip():
            errors.append(f"New covers do not use {field}: keep one header, two headline lines and Logos only.")
    for field in ("titleLine1", "titleLine2"):
        value = str(cover.get(field, "")).strip()
        if not value or "\n" in value or title_units(value) > 7.9:
            errors.append(f"Cover {field} must be one short line fitting large type in both sizes (<=7.9 units).")
    icons = cover.get("icons", [])
    if not isinstance(icons, list) or not 1 <= len(icons) <= 2:
        errors.append("New covers require one or two related manufacturers' official Logos.")
        return errors
    for index, icon in enumerate(icons):
        if not isinstance(icon, dict):
            errors.append(f"Cover icon {index} must be an object.")
            continue
        if icon.get("assetKind") != "official-logo":
            errors.append(f"Cover icon {index} must be an original manufacturer Logo (assetKind=official-logo).")
        parsed = urlparse(str(icon.get("sourceUrl", "")))
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            errors.append(f"Cover icon {index} must record its original sourceUrl.")
    return errors


def validate_logo_resolution(path: Path, icon_count: int) -> list[str]:
    if path.suffix.lower() == ".svg":
        return []
    from PIL import Image
    try:
        with Image.open(path) as image:
            minimum = 480 if icon_count == 1 else 384
            if min(image.size) < minimum:
                return [f"Cover Logo {path.name} is too small: use an official SVG or an original >= {minimum}px on both axes."]
    except (OSError, ValueError) as error:
        return [f"Cover Logo {path.name} cannot be read: {error}"]
    return []
