"""Acquire observed original media or record a real web demo, with bounded routes.

Uses shared tools and standard Python only. Does not search accounts, recreate
websites, upscale pixels, loop animations, certify facts, or approve visual QA.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"direct-file", "public-player", "browser-download", "recorded-file", "web-interaction"}


def sha(file: Path) -> str:
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def public_url(value: object) -> str:
    p = urlparse(str(value))
    if p.scheme not in {"http", "https"} or not p.hostname or p.username or p.password:
        raise ValueError("Use the observed HTTP(S) source URL without credentials.")
    return str(value)


def is_x(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ("x.com", "twitter.com", "t.co", "twimg.com"))


def validate_plan(plan: dict) -> dict | None:
    if not isinstance(plan, dict) or plan.get("version") != 1:
        raise ValueError("Media acquisition plan needs version=1.")
    public_url(plan.get("sourceUrl"))
    if not str(plan.get("viewerGoal", "")).strip():
        raise ValueError("State what the viewer must actually see in this source.")
    routes = plan.get("routes")
    if not isinstance(routes, list) or not 1 <= len(routes) <= 3:
        raise ValueError("Use 1–3 observed routes; no guessed URL grids or endless retries.")
    for route in routes:
        if not isinstance(route, dict) or route.get("method") not in METHODS:
            raise ValueError("Unsupported acquisition route.")
        public_url(route.get("url", plan["sourceUrl"]))
        if not str(route.get("observedFrom", "")).strip():
            raise ValueError("Each route needs the actual page/attachment where it was observed.")
    if not (is_x(plan["sourceUrl"]) or any(is_x(r.get("url", plan["sourceUrl"])) for r in routes)):
        return None
    seed = plan.get("targetedX") or {}
    post = public_url(seed.get("originalPostUrl", plan["sourceUrl"]))
    p = urlparse(post)
    if (p.hostname or "").lower() not in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"} or not re.fullmatch(r"/[A-Za-z0-9_]+/status/\d+(?:/video/\d+)?/?", p.path):
        raise ValueError("X media must bind one actual post; profiles/search/reply scans are forbidden.")
    source=urlparse(plan['sourceUrl'])
    if source.hostname in {'x.com','www.x.com','twitter.com','www.twitter.com'} and source.path!=p.path:
        raise ValueError('The acquisition and original post must identify the same actual post.')
    if not seed.get('seedFile'):
        reason=str(seed.get('matchReason') or plan.get('matchReason') or plan.get('viewerGoal','')).strip()
        if not reason:raise ValueError('Explain how this exact X post fits the episode.')
        if plan.get('mediaRole','evidence') not in {'evidence','context'}:raise ValueError('Use mediaRole=evidence or context.')
        return {'originalPostUrl':post,'matchReason':reason,'scope':'exact-topic-related-source','mediaRole':plan.get('mediaRole','evidence')}
    file = Path(str(seed.get("seedFile", ""))).resolve()
    if not file.is_file() or file.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise ValueError("X needs the retained real user/research/selected-post screenshot.")
    origin=seed.get('seedOrigin','user')
    if not str(seed.get("matchReason", "")).strip() or origin not in {"user", "research", "selected"}:
        raise ValueError("Bind this exact post to the supplied screenshot and retain its real origin.")
    if origin=='selected':
        from selected_x_materials import validate_receipt,ORIGIN,BASIS
        public=next((parent for parent in file.parents if parent.name=='public'),None)
        receipt=Path(str(seed.get('seedReceiptFile',''))).resolve()
        if public is None or not receipt.is_file() or not receipt.is_relative_to(public):
            raise ValueError('Selected-post media needs the real registered capture receipt inside the same episode public directory.')
        errors=[]
        validate_receipt({'captureUrl':post,'assetRole':'full','selectedXCapture':{'receiptFile':str(receipt.relative_to(public))}},
            {'url':post,'sourceOrigin':ORIGIN,'verificationBasis':BASIS},file,public,'selected-media',errors)
        if errors:raise ValueError('; '.join(errors))
    if is_x(plan["sourceUrl"]) and urlparse(plan["sourceUrl"]).hostname in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"} and urlparse(plan["sourceUrl"]).path != p.path:
        raise ValueError("The source URL and screenshot must identify the same original post.")
    return {**seed, "seedFile": str(file), "seedSha256": sha(file).upper(), "originalPostUrl": post,
            "scope": {'user':'user-seeded-original-video','research':'research-seeded-original-video',
                      'selected':'selected-source-seeded-original-video'}[origin]}


def run(argv: list[str], timeout: int = 90) -> str:
    p = subprocess.Popen([str(x) for x in argv], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                         start_new_session=os.name != "nt")
    try:
        stdout, stderr = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=False)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise TimeoutError(f"{Path(argv[0]).name} exceeded its {timeout}s bounded attempt.")
    if p.returncode:
        raise RuntimeError(stderr.decode("utf8", errors="replace")[-2000:] or f"Process exit {p.returncode}")
    return stdout.decode("utf8", errors="replace")


def tools() -> dict:
    config = json.loads((ROOT / "runtime.paths.json").read_text(encoding="utf-8-sig"))
    return {"ffmpeg": config["ffmpegExecutable"], "ffprobe": config["ffprobeExecutable"],
            "node": config["nodeExecutable"], "ytdlp": shutil.which("yt-dlp") or "C:/AIProgram/bin/yt-dlp.exe"}


def probe(file: Path, runtime: dict) -> dict:
    data = json.loads(run([runtime["ffprobe"], "-v", "error", "-show_streams", "-show_format", "-of", "json", str(file)], 30))
    stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not stream or stream.get("width", 0) < 2 or stream.get("height", 0) < 2:
        raise ValueError("The source is not a decodable video/animation; HTML/posters are not media.")
    duration = float(data.get("format", {}).get("duration") or stream.get("duration") or 0)
    if duration <= 0 and stream.get("codec_name") in {"gif", "apng"}:
        # These demuxers often omit container duration. Packet delays measure one
        # original animation cycle; no default duration or infinite GIF looping.
        packets = json.loads(run([runtime["ffprobe"], "-v", "error", "-select_streams", "v:0",
                                  "-show_packets", "-show_entries", "packet=pts_time,duration_time",
                                  "-of", "json", str(file)], 30)).get("packets", [])
        if packets and all(float(p.get("duration_time", 0)) > 0 for p in packets):
            duration = sum(float(p["duration_time"]) for p in packets)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("The actual animation/video has no measurable duration.")
    rate = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    numerator, denominator = rate.split("/")
    return {"width": stream["width"], "height": stream["height"], "durationMs": round(duration * 1000),
            "fps": float(numerator) / float(denominator) if float(denominator) else None,
            "codec": stream.get("codec_name"), "format": data.get("format", {}).get("format_name")}


def classify(error: Exception) -> str:
    msg = str(error).lower()
    if isinstance(error, HTTPError):
        return "http-" + str(error.code)
    if isinstance(error, TimeoutError):
        return "timeout"
    if any(x in msg for x in ("captcha", "just a moment", "challenge", "403", "login", "sign in")):
        return "access-blocked"
    if "html" in msg or "content-type" in msg:
        return "non-media-response"
    if "interactive stage" in msg or "selector" in msg or "container" in msg:
        return "demo-not-activated"
    return "acquisition-or-decode-failed"


def direct(url: str, target: Path, timeout: int) -> dict:
    began = time.monotonic()
    with urlopen(Request(url, headers={"User-Agent": "AI-video-media-acquisition/1.0"}), timeout=min(timeout, 15)) as response:
        mime = response.headers.get("Content-Type", "").lower()
        if any(kind in mime for kind in ("text/", "html", "json", "xml")):
            raise ValueError(f"Non-media Content-Type: {mime}. Inspect the real player, not its HTML URL.")
        count = 0
        with target.open("xb") as stream:
            while block := response.read(1024 * 1024):
                count += len(block)
                if count > 1024 ** 3 or time.monotonic() - began > timeout:
                    raise TimeoutError("Direct media route exceeded its bounded time/1GB budget; select a real interval.")
                stream.write(block)
        return {"httpStatus": response.status, "contentType": mime, "finalUrl": response.url, "byteCount": count}


def acquired_route(route: dict, plan: dict, folder: Path, runtime: dict, timeout: int) -> tuple[Path, dict]:
    method = route["method"]
    url = route.get("url", plan["sourceUrl"])
    detail = {"method": method, "sourceUrl": url, "observedFrom": route["observedFrom"], "startedAt": utc()}
    if method == "direct-file":
        suffix = Path(urlparse(url).path).suffix.lower()
        original = folder / ("original" + (suffix if suffix in {".gif", ".apng", ".png", ".mp4", ".webm", ".mov", ".m4v"} else ".media"))
        detail.update(direct(url, original, timeout))
    elif method == "public-player":
        # Public players expose actual MP4/HLS/DASH. No account discovery,
        # cookies, browser credential export or playlist acquisition.
        argv = [runtime["ytdlp"], "--no-playlist", "--no-overwrites", "--socket-timeout", "12",
                "--retries", "0", "--fragment-retries", "0", "--extractor-retries", "0",
                "--abort-on-unavailable-fragments", "--no-progress", "--write-info-json",
                "--ffmpeg-location", str(Path(runtime["ffmpeg"]).parent), "--format", "bestvideo/best",
                "-o", str(folder / "original.%(ext)s"), url]
        run(argv, timeout)
        files = [f for f in folder.glob("original.*") if f.suffix.lower() in {".mp4", ".webm", ".mkv", ".mov"}]
        if len(files) != 1:
            raise ValueError("Expected one completed media file; partials/posters/metadata are not success.")
        original = files[0]
    elif method in {"browser-download", "recorded-file"}:
        original_source = Path(route["file"]).resolve(strict=True)
        original = folder / ("original" + original_source.suffix.lower())
        if method == "recorded-file":
            record = json.loads(Path(route["receiptFile"]).read_text(encoding="utf-8-sig"))
            if record.get("status") != "recorded" or record.get("sourceUrl") != url or record.get("sha256", "").lower() != sha(original_source):
                raise ValueError("Imported recording must bind its actual source URL and current file hash.")
            detail["recording"] = record
        shutil.copyfile(original_source, original)
        detail["importedFile"] = str(original_source)
    else:
        recording_plan = Path(route["planFile"]).resolve(strict=True)
        spec = json.loads(recording_plan.read_text(encoding="utf-8-sig"))
        if spec.get("url") != url:
            raise ValueError("The recording plan differs from this observed route URL.")
        original = folder / "original.mp4"
        argv = [runtime["node"], str(ROOT / "scripts/record_interactive_demo.mjs"),
                "--plan", str(recording_plan), "--output", str(original)]
        if route.get("headful"):
            argv += ["--headful", "true"]
        if route.get("profile"):
            profile = Path(route["profile"]).resolve()
            if not profile.is_relative_to(ROOT):
                raise ValueError("Use a dedicated project recording profile, never the personal browser profile.")
            argv += ["--profile", str(profile)]
        run(argv, timeout)
        record = json.loads(Path(str(original) + ".receipt.json").read_text(encoding="utf-8-sig"))
        if record.get("status") != "recorded" or not original.is_file():
            raise RuntimeError(record.get("error") or "Real demo recording failed.")
        detail["recording"] = record
    detail["finishedAt"] = utc()
    return original, detail


def normalize(original: Path, target: Path, runtime: dict) -> dict:
    source = probe(original, runtime)
    # GIF/APNG frame delays are kept. A GIF is converted once, never repeated
    # to fill narration. Odd dimensions get at most one padding pixel.
    gif = source["codec"] in {"gif", "apng"}
    copy = source["codec"] == "h264" and source["width"] % 2 == 0 and source["height"] % 2 == 0
    argv = [runtime["ffmpeg"], "-v", "error"]
    if gif and source["codec"] == "gif":
        argv += ["-ignore_loop", "1"]
    argv += ["-i", str(original), "-map", "0:v:0", "-an"]
    argv += ["-c:v", "copy"] if copy else ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-fps_mode", "vfr"]
    argv += ["-movflags", "+faststart", "-n", str(target)]
    run(argv, 120)
    measured = probe(target, runtime)
    if abs(measured["durationMs"] - source["durationMs"]) > max(150, 1000 / (source["fps"] or 10)):
        raise ValueError("Normalization changed the real duration; inspect original frame delays.")
    run([runtime["ffmpeg"], "-v", "error", "-i", str(target), "-map", "0:v:0", "-f", "null", "-"], 120)
    return {"originalMeasured": source, "measured": measured, "codecCopy": copy,
            "nativePixelsPreserved": True, "audioMutedForNarration": True, "looped": False, "fullDecodeCompleted": True}


def cached(plan: dict, receipt: dict, target: Path) -> bool:
    return (receipt.get("planSha256") == hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            and receipt.get("status") in {"recorded", "downloaded"} and target.is_file()
            and receipt.get("sha256") == sha(target))


def acquire(plan: dict, folder: Path, timeout: int = 120, runtime: dict | None = None) -> dict:
    seed = validate_plan(plan)
    runtime = runtime or tools()
    target = folder / "demo.mp4"
    receipt_file = folder / "acquisition.receipt.json"
    if receipt_file.is_file():
        old = json.loads(receipt_file.read_text(encoding="utf-8-sig"))
        if cached(plan, old, target):
            return {**old, "cacheReused": True}
        raise ValueError("This acquisition name has changed/failed inputs. Use a new name to retain actual attempts.")
    folder.mkdir(parents=True, exist_ok=True)
    receipt = {"schemaVersion": 2, "status": "started", "sourceUrl": plan["sourceUrl"],
               "mediaRole":plan.get('mediaRole','evidence'),"purpose":'illustration' if plan.get('mediaRole')=='context' else 'evidence',
               "viewerGoal": plan["viewerGoal"], "startedAt": utc(), "attempts": [], "qualityReview": "needs-review",
               "planSha256": hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
               "note": "Acquisition/decoding only. Inspect actual actions, source match, final slot and phone preview before approving visuals."}
    if seed:
        receipt["targetedX"] = seed
    for i, route in enumerate(plan["routes"]):
        route_folder = folder / f"route-{i+1}"
        route_folder.mkdir()
        attempt = {"method": route["method"], "sourceUrl": route.get("url", plan["sourceUrl"]),
                   "observedFrom": route["observedFrom"], "startedAt": utc()}
        try:
            original, detail = acquired_route(route, plan, route_folder, runtime, timeout)
            normalized = normalize(original, target, runtime)
            record = detail.get("recording")
            attempt.update(status="acquired", finishedAt=utc())
            receipt["attempts"].append(attempt)
            receipt.update(status="recorded" if record else "downloaded", captureMethod="screen-recording" if record else "source-download",
                           sourceUrl=attempt["sourceUrl"], parentPublicationUrl=plan["sourceUrl"], file=str(target),
                           sha256=sha(target), originalFile=str(original), originalSha256=sha(original),
                           acquisition=detail, footageType="demo", **normalized)
            if record:
                receipt.update(actions=record.get("actions", []), capturedFrameCount=record.get("capturedFrameCount", 0),
                               framesFile=record.get("framesFile"), recordingReceipt=str(original) + ".receipt.json")
            break
        except Exception as error:
            attempt.update(status="failed", error=str(error), failureKind=classify(error), finishedAt=utc())
            receipt["attempts"].append(attempt)
            if target.exists():
                # Preserve a rejected output for diagnosis, never count it as a
                # completed file or silently reuse it on the next route.
                target.rename(route_folder / "rejected-output.mp4")
    if receipt["status"] == "started":
        receipt.update(status="failed", error="All observed acquisition routes failed. Inspect the recorded causes; choose a coherent real result/diagram internally.")
    receipt["finishedAt"] = utc()
    receipt_file.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return receipt


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--timeout", type=int, default=120)
    a = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", a.name) or not 10 <= a.timeout <= 180:
        p.error("Use an ASCII name and a 10–180 second bounded route timeout.")
    report = acquire(json.loads(a.plan.read_text(encoding="utf-8-sig")), a.output_dir.resolve() / a.name, a.timeout)
    print(json.dumps({k: report.get(k) for k in ("status", "file", "sha256", "sourceUrl", "cacheReused", "measured", "error")}, ensure_ascii=False))
    raise SystemExit(0 if report["status"] in {"recorded", "downloaded"} else 1)


if __name__ == "__main__":
    main()
