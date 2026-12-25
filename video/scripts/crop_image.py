from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Crop a raster image to an exact rectangle.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--left", type=int, required=True)
    parser.add_argument("--top", type=int, required=True)
    parser.add_argument("--right", type=int, required=True)
    parser.add_argument("--bottom", type=int, required=True)
    args = parser.parse_args()

    with Image.open(args.source) as image:
        width, height = image.size
        box = (args.left, args.top, args.right, args.bottom)
        if not (0 <= args.left < args.right <= width and 0 <= args.top < args.bottom <= height):
            raise SystemExit(f"Crop {box} is outside source bounds {(width, height)}")
        result = image.crop(box)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        result.save(args.output)
        source_bytes = args.source.read_bytes()
        crop_bytes = args.output.read_bytes()
        lineage = {
            "version": 1,
            "type": "crop-lineage",
            "sourcePath": str(args.source.resolve()),
            "sourceSha256": hashlib.sha256(source_bytes).hexdigest(),
            "sourceWidth": width,
            "sourceHeight": height,
            "cropPath": str(args.output.resolve()),
            "cropSha256": hashlib.sha256(crop_bytes).hexdigest(),
            "cropWidth": result.size[0],
            "cropHeight": result.size[1],
            "cropRect": {
                "left": args.left,
                "top": args.top,
                "right": args.right,
                "bottom": args.bottom,
            },
        }
        sidecar_path = Path(f"{args.output}.json")
        sidecar_path.write_text(json.dumps(lineage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{args.output} {result.size[0]}x{result.size[1]}")
        print(f"{sidecar_path} lineage")


if __name__ == "__main__":
    main()
