from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from episode_paths import resolve_episode_dir
from account_cover_family import STYLE, validate_account_cover, validate_logo_resolution


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def safe_public_asset(episode_dir: Path, value: str, label: str) -> tuple[str, Path]:
    relative = Path(value.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "assets":
        raise SystemExit(f"{label} must be a relative path under public/assets.")
    path = episode_dir / "public" / relative
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"Missing or empty {label}: {path}")
    return relative.as_posix(), path


def read_prompt(path_value: str, label: str) -> str:
    path = Path(path_value)
    if not path.is_file():
        raise SystemExit(f"Missing {label}: {path}")
    prompt = path.read_text(encoding="utf-8").strip()
    if len(prompt) < 40:
        raise SystemExit(f"{label} is too short to document an image-generation request.")
    return prompt


def valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def option_at(values: list[str], index: int, fallback: str = "") -> str:
    return values[index].strip() if index < len(values) else fallback


def register_daily_cover(args: argparse.Namespace, episode_dir: Path, cover: dict) -> dict:
    existing_icons = cover.get("icons", [])
    if not isinstance(existing_icons, list):
        existing_icons = []
    supplied_assets = [value.strip() for value in args.icon_asset if value.strip()]
    if supplied_assets:
        existing_by_asset = {str(item.get("asset", "")): item for item in existing_icons if isinstance(item, dict)}
        source_icons = [dict(existing_by_asset.get(value, {}), asset=value) for value in supplied_assets]
    else:
        source_icons = [item for item in existing_icons if isinstance(item, dict)]

    if not 1 <= len(source_icons) <= 2:
        raise SystemExit("A daily-shared cover must register one or two real topic images/icons.")

    now = datetime.now().astimezone().isoformat()
    icons: list[dict[str, str]] = []
    manifest_icons: list[dict[str, str]] = []
    for index, item in enumerate(source_icons):
        asset_value = str(item.get("asset", "")).strip()
        asset, asset_path = safe_public_asset(episode_dir, asset_value, f"icon {index}")
        source_url = option_at(
            args.icon_source_url,
            index,
            str(item.get("sourceUrl", "")).strip(),
        )
        if not valid_http_url(source_url):
            raise SystemExit(f"icon {index} must include a valid http(s) sourceUrl.")
        source_id = option_at(
            args.icon_source_id,
            index,
            str(item.get("sourceId", "")).strip(),
        )
        label = option_at(args.icon_alt, index, str(item.get("label", "")).strip())
        provenance = option_at(
            args.icon_provenance,
            index,
            str(item.get("provenance", "")).strip(),
        )
        asset_kind = option_at(getattr(args, "icon_asset_kind", []), index, str(item.get("assetKind", "")))
        if cover.get("coverStyle") == STYLE:
            if asset_kind != "official-logo":
                raise SystemExit(f"icon {index} must be a related manufacturer's official Logo; record assetKind=official-logo.")
            resolution_errors = validate_logo_resolution(asset_path, len(source_icons))
            if resolution_errors:
                raise SystemExit("\n".join(resolution_errors))
        record = {
            "asset": asset,
            "label": label,
            "sourceId": source_id,
            "sourceUrl": source_url,
            "provenance": provenance,
            "sha256": sha256(asset_path),
            "provenanceStatus": "verified",
        }
        if asset_kind:
            record["assetKind"] = asset_kind
        icons.append({key: value for key, value in record.items() if key not in {"sha256", "provenanceStatus"}})
        manifest_icons.append(record)

    candidate = dict(cover, icons=icons)
    contract_errors = validate_account_cover(candidate, "topic", episode_dir.name)
    if contract_errors:
        raise SystemExit("\n".join(contract_errors))
    cover["icons"] = icons
    # Do not leave the old one-icon fields active in a new episode. The
    # renderer still supports them for historical episodes.
    for key in ("iconAsset", "iconAlt", "iconSourceId", "iconSourceUrl"):
        cover.pop(key, None)

    manifest = {
        "version": 2,
        "status": "passed",
        "mode": "daily-shared-base",
        "generator": "Remotion",
        "execution": "native-cover-layout",
        "noText": True,
        "baseStyle": "single-topic-indigo",
        "baseColor": "#0d1631",
        "registeredAt": now,
        "icons": manifest_icons,
    }
    if cover.get("coverStyle") == STYLE:
        manifest["coverStyle"] = STYLE
    return manifest


def register_legacy_imagegen(args: argparse.Namespace, episode_dir: Path, cover: dict) -> dict:
    if not args.landscape or not args.portrait:
        raise SystemExit("Legacy GPT Image registration requires --landscape and --portrait.")
    if not args.landscape_prompt_file or not args.portrait_prompt_file:
        raise SystemExit("Legacy GPT Image registration requires both prompt files.")
    if len(args.icon_asset) != 1:
        raise SystemExit("Legacy GPT Image registration requires exactly one --icon-asset.")
    if len(args.icon_source_id) != 1 or len(args.icon_source_url) != 1:
        raise SystemExit("Legacy GPT Image registration requires one icon source id and URL.")

    parsed_url = urlparse(args.icon_source_url[0])
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise SystemExit("--icon-source-url must be a valid http(s) URL.")

    landscape, landscape_path = safe_public_asset(episode_dir, args.landscape, "--landscape")
    portrait, portrait_path = safe_public_asset(episode_dir, args.portrait, "--portrait")
    icon, icon_path = safe_public_asset(episode_dir, args.icon_asset[0], "--icon-asset")
    now = datetime.now().astimezone().isoformat()
    icon_alt = option_at(args.icon_alt, 0, "热点图标")
    manifest = {
        "version": 1,
        "status": "passed",
        "generator": "GPT Image",
        "execution": "built-in-imagegen",
        "noText": True,
        "landscape": {
            "asset": landscape,
            "prompt": read_prompt(args.landscape_prompt_file, "landscape prompt"),
            "sha256": sha256(landscape_path),
            "generatedAt": now,
        },
        "portrait": {
            "asset": portrait,
            "prompt": read_prompt(args.portrait_prompt_file, "portrait prompt"),
            "sha256": sha256(portrait_path),
            "generatedAt": now,
        },
        "icon": {
            "asset": icon,
            "sourceId": args.icon_source_id[0],
            "sourceUrl": args.icon_source_url[0],
            "alt": icon_alt,
            "sha256": sha256(icon_path),
            "provenanceStatus": "verified",
        },
    }
    cover.update(
        {
            "landscapeAsset": landscape,
            "portraitAsset": portrait,
            "iconAsset": icon,
            "iconAlt": icon_alt,
            "iconSourceId": args.icon_source_id[0],
            "iconSourceUrl": args.icon_source_url[0],
        }
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Register daily-shared cover icons, or preserve the legacy GPT Image manifest."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--landscape")
    parser.add_argument("--portrait")
    parser.add_argument("--landscape-prompt-file")
    parser.add_argument("--portrait-prompt-file")
    parser.add_argument("--icon-asset", action="append", default=[])
    parser.add_argument("--icon-source-id", action="append", default=[])
    parser.add_argument("--icon-source-url", action="append", default=[])
    parser.add_argument("--icon-alt", action="append", default=[])
    parser.add_argument("--icon-provenance", action="append", default=[])
    parser.add_argument("--icon-asset-kind", action="append", choices=["official-logo"], default=[])
    args = parser.parse_args()

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    cover_path = episode_dir / "public" / "cover-data.json"
    cover = json.loads(cover_path.read_text(encoding="utf-8")) if cover_path.is_file() else {}
    if not isinstance(cover, dict):
        raise SystemExit("cover-data.json must be a JSON object.")

    if cover.get("coverStyle") in {"daily-shared-v1", STYLE}:
        manifest = register_daily_cover(args, episode_dir, cover)
    else:
        manifest = register_legacy_imagegen(args, episode_dir, cover)

    if len(str(cover.get("overview", "")).strip()) > 10:
        raise SystemExit("cover-data.json overview must be 10 characters or fewer.")
    (episode_dir / "public" / "cover-imagegen.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    cover_path.write_text(json.dumps(cover, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"status": "passed", "coverManifest": str(episode_dir / "public" / "cover-imagegen.json")},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
