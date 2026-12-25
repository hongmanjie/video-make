"""List and apply user-requested picture openings to a finished episode."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image, ImageOps

from episode_paths import PROJECT_DIR, resolve_episode_dir
from process_voiceover import find_binary
from render_workspace import shared_render_lock

LIBRARY = PROJECT_DIR / "references/editing-templates"
ID = "beat-photo-intro"
FPS = 30


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def contained_file(root, relative):
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root.resolve(strict=True)) or not path.is_file():
        raise ValueError(f"Use a real local file under {root}: {relative}")
    return path


def run(args):
    return subprocess.check_output([str(a) for a in args], text=True, encoding="utf-8")


def ffmpeg(*args):
    return run([find_binary("ffmpeg.exe"), "-nostdin", "-v", "error", "-xerror", *args])


def probe(path):
    return json.loads(run([find_binary("ffprobe.exe"), "-v", "error", "-show_streams", "-of", "json", path]))["streams"]


def frame_count(video):
    if (video["codec_name"], video["pix_fmt"], video["width"], video["height"]) != ("h264", "yuv420p", 1080, 1920):
        raise ValueError("Use the video-v2 1080×1920 H.264/yuv420p output.")
    if Fraction(video["avg_frame_rate"]) != FPS or Fraction(video["r_frame_rate"]) != FPS:
        raise ValueError("Use the video-v2 30 fps output.")
    count = int(video["nb_frames"])
    if int(video["start_pts"]) != 0 or (Fraction(video["time_base"]) * int(video["duration_ts"]) * FPS != count):
        raise ValueError("The MP4 video must start at frame zero with a frame-accurate duration.")
    return count


def decoded_frames(path):
    data = ffmpeg("-i", path, "-map", "0:v:0", "-an", "-fps_mode", "passthrough", "-f", "framemd5", "-")
    return [(int(row[2]), row[-1]) for row in
            ([x.strip() for x in line.split(",")] for line in data.splitlines() if not line.startswith("#"))]


def audio_packets(path):
    info = run([find_binary("ffprobe.exe"), "-v", "error", "-select_streams", "a:0",
                "-show_packets", "-show_entries", "packet=pts,duration,data_hash",
                "-show_data_hash", "sha256", "-of", "json", path])
    return [(int(p["pts"]), p["duration"], p["data_hash"]) for p in json.loads(info).get("packets", [])]


def check_result(main, result, intro, main_streams, intro_frames):
    head = probe(intro)
    actual = probe(result)
    main_frames = frame_count(main_streams[0])
    if len(head) != 1 or frame_count(head[0]) != intro_frames:
        raise ValueError("The photo opening is not a frame-accurate silent clip.")
    if len(actual) != len(main_streams) or frame_count(actual[0]) != main_frames + intro_frames:
        raise ValueError("The combined clip has missing, extra or mistimed frames.")
    with ThreadPoolExecutor(max_workers=2) as pool:
        body = pool.submit(decoded_frames, main)
        combined = pool.submit(decoded_frames, result)
        original = body.result()
        full = combined.result()
    for i, (pts, _) in enumerate(full):
        if pts != i:
            raise ValueError(f"Output frame {i} is not on the 30 fps grid.")
    if len(full) != main_frames + intro_frames or len(original) != main_frames:
        raise ValueError("Actual decoded frame counts do not match the edit.")
    if full[intro_frames:] != [(pts + intro_frames, sha) for (pts, sha) in original]:
        raise ValueError("The decoded main video differs after the opening.")
    if len(main_streams) == 2:
        rate = int(main_streams[1]["sample_rate"])
        delay = round(Fraction(intro_frames * rate, FPS))
        if (actual[1]["codec_name"] != main_streams[1]["codec_name"]
                or actual[1]["time_base"] != main_streams[1]["time_base"]
                or audio_packets(result) != [(t + delay, d, h) for t, d, h in audio_packets(main)]):
            raise ValueError("The original audio packets changed or are not aligned to the picture cut.")
    return {"bodyDecodedFramesIdentical": True, "bodyAudioPacketsIdentical": True if len(main_streams) == 2 else None,
            "introFrames": intro_frames, "durationFrames": len(full), "bodyFrames": main_frames}


def use(episode, plan_path, template):
    input_root = episode / "input"
    output_root = episode / "output"
    from cover_layout import episode_publish_only
    variants_root = episode / "qa" if episode_publish_only(episode) else output_root
    plan_path = plan_path.resolve(strict=True)
    if not plan_path.is_relative_to(input_root.resolve(strict=True)):
        raise ValueError("Save the episode template plan in its input folder.")
    plan = read(plan_path)
    instruction = plan.get("userInstruction")
    if plan.get("version") != 1 or plan.get("template") != ID or not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("Apply this opening only when requested by the user; record their actual instruction.")
    photos = plan.get("photos")
    if not isinstance(photos, list) or not 2 <= len(photos) <= 30 or len(set(photos)) != len(photos):
        raise ValueError("Give 2–30 different local images in the user-specified order.")
    main = contained_file(output_root, plan["mainVideo"])
    if main.parent != output_root.resolve() or main.suffix.lower() != ".mp4":
        raise ValueError("Use the original, finished MP4 directly under the episode output folder.")
    main_streams = probe(main)
    frame_count(main_streams[0])
    if len(main_streams) not in (1, 2) or (len(main_streams) == 2 and
            (main_streams[1]["codec_name"] != "aac" or main_streams[1]["time_base"] != f'1/{main_streams[1]["sample_rate"]}'
             or int(main_streams[1]["start_pts"]) != 0)):
        raise ValueError("Use a video-v2 main export with its AAC at start, or no audio.")
    quote = plan.get("quote") or {}
    exact_text = quote.get("text")
    rect = {k: quote.get(k) for k in ("x", "y", "width", "height")}
    if not isinstance(exact_text, str) or not exact_text.strip() or not all(type(v) is int for v in rect.values()):
        raise ValueError("Measure the full quoted line in the last original image in integer image pixels.")
    runtime = read(PROJECT_DIR / "runtime.paths.json")
    qa = episode / "qa/editing-templates"
    qa.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="beat-photo-", dir=qa) as temp:
        stage = Path(temp)
        public = stage / "public"
        public.mkdir()
        inputs, display = [], []
        for index, name in enumerate(photos, 1):
            photo = contained_file(input_root, name)
            with Image.open(photo) as img:
                if img.format not in {"JPEG", "PNG", "WEBP"} or getattr(img, "n_frames", 1) != 1:
                    raise ValueError(f"Photo {index} must be a still PNG, JPG or WebP.")
                # Standardize orientation/format in the staging copy. The episode keeps the uploaded bytes.
                img = ImageOps.exif_transpose(img)
                asset = f"photo-{index:02}.png"
                img.convert("RGB").save(public / asset)
                size = {"width": img.width, "height": img.height}
            inputs.append({"file": photo.relative_to(episode).as_posix(), "sha256": digest(photo), **size})
            display.append({"asset": asset, **size})
        if not (rect["x"] >= 0 and rect["y"] >= 0 and rect["width"] > 0 and rect["height"] > 0
                and rect["x"] + rect["width"] <= display[-1]["width"]
                and rect["y"] + rect["height"] <= display[-1]["height"]):
            raise ValueError("The quote rectangle extends beyond the last image.")
        timing = template["timing"]
        if set(timing) != {"entry", "photoHold", "focus", "quoteHold", "blur"} or not all(
                type(v) in (int, float) and math.isfinite(v) and round(v * FPS) >= 2 for v in timing.values()):
            raise ValueError("Invalid photo template timing.")
        frames = {k: round(s * FPS) for k, s in timing.items()}
        slot = frames["entry"] + frames["photoHold"]
        focus_start = len(photos) * slot
        focus_end = focus_start + frames["focus"]
        blur_start = focus_end + frames["quoteHold"]
        total_frames = blur_start + frames["blur"]
        props = stage / "props.json"
        write(props, {"photos": display, "quote": rect, "nextFrame": "main-start.png", "timing": timing})
        source_sha = digest(main)
        ffmpeg("-y", "-i", main, "-map", "0:v:0", "-frames:v", "1", public / "main-start.png")
        review_frames = [i * slot + frames["entry"] for i in range(len(photos))] + [
            focus_start + frames["focus"]//2, focus_end, blur_start + frames["blur"]//2, total_frames - 1,
        ]
        input_receipt = {"template": template, "planSha256": digest(plan_path),
                         "imagesInOrder": inputs, "quote": quote, "mainSha256": source_sha,
                         "main": main.relative_to(episode).as_posix(), "frames": frames, "fps": FPS,
                         "rendererSha256": {p.name: digest(p) for p in (
                             LIBRARY / ID / "OpeningMontage.tsx", LIBRARY / ID / "entry.tsx",
                             PROJECT_DIR / "scripts/render_stills_batch.cjs", Path(__file__))}}
        signature = hashlib.sha256(json.dumps(input_receipt, sort_keys=True).encode()).hexdigest()
        result_folder = variants_root / "editing-templates" / f"{ID}-{signature[:10]}"
        if result_folder.exists():
            receipt = read(result_folder / "receipt.json")
            if all(digest(result_folder / name) == sha for name, sha in receipt["outputSha256"].items()):
                print(json.dumps({"result": str(result_folder), "reused": True}, ensure_ascii=False))
                return
            raise ValueError(f"Existing revision has changed: {result_folder}")
        stage_receipt = stage / "render-receipt.json"
        intro, result = stage / "opening.mp4", stage / "with-opening.mp4"
        review = stage / "review"
        review.mkdir()
        job = stage / "job.json"
        write(job, {"entryPoint": str(LIBRARY / ID / "entry.tsx"), "composition": template["composition"],
                    "muted": True, "publicDir": str(public), "bundleDir": str(stage / "bundle"),
                    "props": str(props), "receipt": str(stage_receipt), "renderSignature": signature,
                    "frames": [{"frame": f, "output": str(review / f"{f:04}.png")} for f in review_frames],
                    "video": str(intro)})
        print(f"Render silent photo opening: {len(photos)} images, {total_frames/FPS:.3f}s", flush=True)
        with shared_render_lock(PROJECT_DIR):
            subprocess.run([runtime["nodeExecutable"], str(PROJECT_DIR / "scripts/render_stills_batch.cjs"), str(job)],
                           cwd=PROJECT_DIR, check=True)
        # Rebase both video tracks to the same clock; concat keeps H.264 packets and the main video unchanged.
        for path, name in [(intro, "intro-video.mp4"), (main, "main-video.mp4")]:
            ffmpeg("-y", "-i", path, "-map", "0:v:0", "-c", "copy", "-video_track_timescale", "90000", stage / name)
        playlist = stage / "video.ffconcat"
        playlist.write_text(f"ffconcat version 1.0\nfile intro-video.mp4\nduration {total_frames / FPS:.9f}\nfile main-video.mp4\n",
                            encoding="ascii")
        ffmpeg("-y", "-f", "concat", "-safe", "1", "-i", playlist,
               "-itsoffset", f"{total_frames / FPS:.9f}", "-i", main, "-map", "0:v:0", "-map", "1:a:0?",
               "-c", "copy", "-video_track_timescale", "90000", "-movie_timescale", "720000", "-movflags", "+faststart", result)
        print("Verify frame sequence and unmodified body audio.", flush=True)
        validation = check_result(main, result, intro, main_streams, total_frames)
        if digest(main) != source_sha:
            raise ValueError("The original main export changed during rendering; use the latest verified file.")
        tag = re.sub(r"[^a-zA-Z0-9_-]", "-", main.stem)
        result_name = f"{tag}-photo-opening.mp4"
        result_folder.mkdir(parents=True, exist_ok=False)
        shutil.move(intro, result_folder / "opening.mp4")
        shutil.move(result, result_folder / result_name)
        check_folder = qa / signature[:10]
        check_folder.mkdir(exist_ok=False)
        for path in review.iterdir():
            shutil.move(path, check_folder / path.name)
        write(result_folder / "receipt.json",
              {**input_receipt, **validation, "mainStartsAtSeconds": total_frames / FPS, "audioBeforeMain": "silent",
               "inspectionFrames": str(check_folder.relative_to(episode)), "visualReview": "inspection-frames-generated",
               "outputSha256": {name: digest(result_folder / name) for name in ("opening.mp4", result_name)}})
        print(json.dumps({"result": str(result_folder / result_name), "intro": str(result_folder / "opening.mp4"),
                          "receipt": str(result_folder / "receipt.json"), **validation}, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    apply = sub.add_parser("use")
    selector = apply.add_mutually_exclusive_group(required=True)
    selector.add_argument("--date")
    selector.add_argument("--episode-dir")
    apply.add_argument("--plan", required=True, type=Path)
    args = p.parse_args()
    catalog = read(LIBRARY / "catalog.json")["templates"]
    if args.action == "list":
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
        return
    try:
        template = next(t for t in catalog if t["id"] == ID and t["invocation"] == "user-request-only")
        use(resolve_episode_dir(args.episode_dir, args.date), args.plan, template)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        p.exit(2, f"editing_templates: {error}\n")


if __name__ == "__main__":
    main()