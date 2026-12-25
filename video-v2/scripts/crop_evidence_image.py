from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from episode_paths import resolve_episode_dir


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def safe_asset(value: str, label: str) -> Path:
    relative = Path(value.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "assets":
        raise SystemExit(f"{label} must stay under public/assets.")
    return relative


def detect_x_post_crop(image: object, padding: int = 18) -> tuple[int, int, int, int]:
    """Detect the non-blank X post region without reading or rewriting its text."""

    from PIL import Image

    if not isinstance(image, Image.Image):
        raise ValueError("detect_x_post_crop expects a PIL image")
    source = image.convert("RGB")
    source_width, source_height = source.size
    analysis = source
    if source_width > 600:
        analysis = source.resize(
            (600, max(1, round(source_height * 600 / source_width)))
        )
    width, height = analysis.size
    pixels = analysis.load()
    histogram = analysis.histogram()
    background = []
    for channel in range(3):
        channel_histogram = histogram[channel * 256 : (channel + 1) * 256]
        background.append(max(range(256), key=channel_histogram.__getitem__))
    edge_guard_x = max(2, round(width * 0.02))
    edge_guard_y = max(2, round(height * 0.01))

    def changed(x: int, y: int) -> bool:
        pixel = pixels[x, y]
        return max(
            abs(pixel[channel] - background[channel]) for channel in range(3)
        ) >= 28

    active_columns = [
        x
        for x in range(edge_guard_x, width - edge_guard_x)
        if sum(changed(x, y) for y in range(height)) >= max(3, round(height * 0.025))
    ]
    active_rows = [
        y
        for y in range(edge_guard_y, height - edge_guard_y)
        if sum(changed(x, y) for x in range(edge_guard_x, width - edge_guard_x))
        >= max(3, round(width * 0.02))
    ]
    if not active_columns or not active_rows:
        raise ValueError("could not detect a non-blank X post region")
    scale_x = source_width / width
    scale_y = source_height / height
    x0 = max(0, math.floor(min(active_columns) * scale_x) - padding)
    y0 = max(0, math.floor(min(active_rows) * scale_y) - padding)
    x1 = min(source_width, math.ceil((max(active_columns) + 1) * scale_x) + padding)
    y1 = min(source_height, math.ceil((max(active_rows) + 1) * scale_y) + padding)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("detected X post crop is empty")
    return x0, y0, x1 - x0, y1 - y0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crop a verified full evidence image and emit auditable cropLineage JSON."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--source", required=True, help="Parent path relative to public, under assets/")
    parser.add_argument("--output", required=True, help="Crop path relative to public, under assets/")
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument(
        "--auto-x-post",
        action="store_true",
        help="Trim unused browser canvas around a real X post using pixel occupancy.",
    )
    parser.add_argument("--blank-margins-only", action="store_true", help="Verify that only uniform blank margins are removed; use for blank-margin-only crops; semantic details use the presentation policy.")
    parser.add_argument("--auto-blank-margins", action="store_true", help="Trim uniform blank margins, preserving every non-background pixel.")
    parser.add_argument("--detail", action="store_true", help="Exact-pixel semantic detail; requires evidenceView/context review before release, never auto-approves the crop.")
    parser.add_argument("--padding", type=int, default=18)
    parser.add_argument("--text-module", action="store_true", help="Explicit bounds describe a complete text module, including avatar/identity/context; add real-source padding and reject ribbon-like results. Inspect boundaries before choosing them.")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.text_module and (args.auto_x_post or args.auto_blank_margins or args.blank_margins_only):
        raise SystemExit('--text-module uses explicit complete-module bounds; do not combine with auto/blank-only crops.')

    if args.detail and (args.blank_margins_only or args.auto_blank_margins or args.auto_x_post):
        raise SystemExit("--detail requires explicit geometry and cannot claim blank-margin-only.")
    if args.detail and Path(args.output).suffix.lower() != ".png":
        raise SystemExit("Detail crops require lossless PNG output.")
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    source_relative = safe_asset(args.source, "--source")
    output_relative = safe_asset(args.output, "--output")
    if source_relative == output_relative:
        raise SystemExit("--source and --output must be different files.")
    source_path = episode_dir / "public" / source_relative
    output_path = episode_dir / "public" / output_relative
    if not source_path.is_file():
        raise SystemExit(f"Missing parent evidence image: {source_path}")
    if output_path.exists() and not args.force:
        raise SystemExit(f"Refusing to overwrite {output_path}; pass --force intentionally.")

    try:
        from PIL import Image

        with Image.open(source_path) as image:
            source_width, source_height = image.size
            if args.auto_blank_margins:
                if args.auto_x_post or any(v is not None for v in (args.x, args.y, args.width, args.height)):
                    raise SystemExit("Automatic blank crop cannot be combined with other geometry.")
                from chart_whitespace import content_bounds
                l, t, r, b = content_bounds(image)
                crop_x, crop_y = max(0, l - args.padding), max(0, t - args.padding)
                crop_width = min(source_width, r + args.padding) - crop_x
                crop_height = min(source_height, b + args.padding) - crop_y
            elif args.auto_x_post:
                if any(value is not None for value in (args.x, args.y, args.width, args.height)):
                    raise SystemExit(
                        "--auto-x-post cannot be combined with --x/--y/--width/--height."
                    )
                try:
                    crop_x, crop_y, crop_width, crop_height = detect_x_post_crop(
                        image, padding=max(0, args.padding)
                    )
                except ValueError as error:
                    raise SystemExit(f"Automatic X-post crop failed: {error}") from error
            else:
                if any(value is None for value in (args.x, args.y, args.width, args.height)):
                    raise SystemExit(
                        "Provide --x/--y/--width/--height, or use --auto-x-post."
                    )
                crop_x = int(args.x)
                crop_y = int(args.y)
                crop_width = int(args.width)
                crop_height = int(args.height)
            if (
                crop_x < 0 or crop_y < 0 or crop_width <= 0 or crop_height <= 0
                or crop_x + crop_width > source_width
                or crop_y + crop_height > source_height
            ):
                raise SystemExit(
                    f"Crop {crop_x},{crop_y},{crop_width},{crop_height} is outside "
                    f"the {source_width}x{source_height} parent."
                )
            if args.text_module:
                pad = max(0, args.padding)
                right = min(source_width, crop_x + crop_width + pad)
                bottom = min(source_height, crop_y + crop_height + pad)
                crop_x, crop_y = max(0, crop_x-pad), max(0, crop_y-pad)
                crop_width, crop_height = right-crop_x, bottom-crop_y
                if crop_height / crop_width < .20:
                    raise SystemExit('Text module is still a thin ribbon. Keep the complete relevant post/module or use another coherent source; do not add unrelated fragments or synthetic padding.')
            crop = image.crop(
                (crop_x, crop_y, crop_x + crop_width, crop_y + crop_height)
            )
            if args.blank_margins_only or args.auto_blank_margins:
                from chart_whitespace import content_bounds
                l, t, r, b = content_bounds(image)
                if crop_x > l or crop_y > t or crop_x + crop_width < r or crop_y + crop_height < b:
                    raise SystemExit("Crop removes chart/table elements, not just blank margins.")
                if output_path.suffix.lower() != ".png":
                    raise SystemExit("Blank-margin crops require lossless PNG output.")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            crop.save(output_path)
    except SystemExit:
        raise
    except Exception as error:
        raise SystemExit(f"Could not crop {source_path}: {error}") from error

    lineage = {
        "cropPolicy": "blank-margins-only" if args.blank_margins_only or args.auto_blank_margins else ("semantic-detail" if args.detail else "context-crop"),
        "derivedFromAsset": source_relative.as_posix(),
        "sourceWidth": source_width,
        "sourceHeight": source_height,
        "sourceSha256": sha256(source_path),
        "crop": {
            "x": crop_x,
            "y": crop_y,
            "width": crop_width,
            "height": crop_height,
        },
        "cropSha256": sha256(output_path),
    }
    sidecar = output_path.with_suffix(output_path.suffix + ".crop.json")
    sidecar.write_text(
        json.dumps(lineage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(lineage, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
