"""Inspect one selected publication's media before deciding on screenshots.

No account/feed scan, no downloading candidate media, no automatic perceptual approval.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

from episode_paths import resolve_episode_dir


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class MediaParser(HTMLParser):
    def __init__(self, url):
        super().__init__(); self.url = url; self.candidates = []; self.seen = set(); self.index_links = []

    def add(self, value, kind, origin):
        value = unescape(value.strip()).replace("\\/", "/")
        if not value or value.startswith(("data:", "blob:", "javascript:")):
            return
        url = urllib.parse.urljoin(self.url, value)
        if urllib.parse.urlsplit(url).scheme not in {"http", "https"} or (url, kind) in self.seen:
            return
        self.seen.add((url, kind))
        self.candidates.append({"url": url, "kind": kind, "observedFrom": origin,
                                "relevance": "unreviewed"})

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in {"video", "source"}:
            for key in ("src", "data-src"):
                if a.get(key): self.add(a[key], "video", tag + "@" + key)
            if a.get("poster"): self.add(a["poster"], "image", "video@poster")
        if tag == "iframe" and a.get("src"):
            self.add(a["src"], "player-or-interactive", "iframe@src")
        if tag == "img":
            for key in ("src", "data-src"):
                if a.get(key): self.add(a[key], "image", "img@" + key)
            for item in a.get("srcset", "").split(","):
                if item.strip(): self.add(item.strip().split()[0], "image", "img@srcset")
        if tag == "meta":
            key = a.get("property", a.get("name", ""))
            if key.startswith(("og:video", "twitter:player")) and a.get("content", "").startswith(("http", "/")):
                self.add(a["content"], "video" if key.startswith("og:video") else "player-or-interactive", "meta@" + key)
            if key in {"og:image", "twitter:image"} and a.get("content"):
                self.add(a["content"], "image", "meta@" + key)
        if tag == "link" and "alternate" in a.get("rel", "").split() and a.get("type") in {"text/markdown", "application/json"} and a.get("href"):
            url = urllib.parse.urljoin(self.url, a["href"])
            # Only the explicitly exposed representation of this same publication.
            if urllib.parse.urlsplit(url).hostname == urllib.parse.urlsplit(self.url).hostname:
                self.index_links.append(url)


def extract(html: str, url: str) -> list[dict]:
    parser = MediaParser(url); parser.feed(html)
    # Actual media URL strings in serialized CMS/Next data, not guessed endpoints.
    decoded = unescape(html).replace("\\/", "/").replace("\\u0026", "&")
    for match in re.finditer(r'https?://[^\s"<>\\]+?\.(?:mp4|webm|m3u8|mov|gif|apng)(?:\?[^\s"<>\\]*)?', decoded, re.I):
        value = match[0]
        parser.add(value, "animated-image" if re.search(r"\.(gif|apng)(\?|$)", value, re.I) else "video", "serialized-page-media-url")
    return parser.candidates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date", required=True)
    p.add_argument("--url", required=True, help="Actual selected official page/post/work URL.")
    p.add_argument("--name", required=True)
    p.add_argument("--timeout", type=int, default=25, choices=range(5, 61))
    p.add_argument("--browser-observation", type=Path, help="Saved real DOM/media observation: sourceUrl, candidates[], observationMethod, observedAt. For X requires seedFile.")
    p.add_argument("--seed-file", type=Path, help="Already supplied/saved original X post image; media-only targeted exception.")
    p.add_argument("--refresh", action="store_true", help="Use only after a concrete route/state change, not identical retries.")
    args = p.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", args.name): p.error("--name must be a short file-safe label.")
    host = (urllib.parse.urlsplit(args.url).hostname or "").lower()
    if urllib.parse.urlsplit(args.url).scheme not in {"http", "https"}: p.error("Use an actual HTTP(S) source URL.")
    is_x = host in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
    if is_x and (args.seed_file is None or not args.seed_file.is_file() or args.browser_observation is None):
        p.error("X media discovery requires an existing exact-post seed image and a saved real targeted media observation. Do not fetch a feed or revisit body/translation.")
    episode = resolve_episode_dir(None, args.date)
    folder = episode / "input/media-discovery" / args.name
    receipt_path = folder / "discovery.receipt.json"
    if receipt_path.exists() and not args.refresh:
        old = json.loads(receipt_path.read_text(encoding="utf-8"))
        if old.get("sourceUrl") != args.url: p.error("Cached name belongs to another source. Choose a new name.")
        raw = folder / old.get("snapshotFile", "missing")
        if not raw.is_file() or sha(raw) != old.get("snapshotSha256"): p.error("Cached discovery snapshot changed; preserve it and use a new name.")
        print(json.dumps({"cached": True, "receipt": str(receipt_path), "status": old["status"], "candidates": old.get("candidates", [])}, ensure_ascii=False)); return
    if receipt_path.exists():
        p.error("Discovery history is immutable. A corrected route/state uses a new --name.")
    folder.mkdir(parents=True, exist_ok=True)
    report = {"version": 1, "sourceUrl": args.url, "observedAt": datetime.now(timezone.utc).isoformat(),
              "candidateApproval": "unreviewed", "status": "inspected", "candidates": [],
              "scope": "Selected publication media only; no account/feed or fact rescan."}
    if args.seed_file:
        report["targetedX"] = {"seedFile": str(args.seed_file.resolve()), "seedSha256": sha(args.seed_file), "originalPostUrl": args.url}
    try:
        if args.browser_observation:
            raw = folder / "browser-observation.json"
            raw.write_bytes(args.browser_observation.read_bytes())
            value = json.loads(raw.read_text(encoding="utf-8"))
            if value.get("sourceUrl") != args.url or not value.get("observedAt") or not value.get("observationMethod"):
                raise ValueError("Browser observation must bind actual sourceUrl, observedAt and observationMethod.")
            if not isinstance(value.get("candidates"), list): raise ValueError("Browser observation needs actual candidates[].")
            parser = MediaParser(args.url)
            for candidate in value["candidates"]:
                if candidate.get("kind") not in {"video", "image", "animated-image", "player-or-interactive"} or not candidate.get("observedFrom"):
                    raise ValueError("Each observed attachment needs kind and actual DOM/player origin.")
                parser.add(candidate["url"], candidate["kind"], candidate["observedFrom"])
            report.update(method="saved-browser-observation", candidates=parser.candidates)
        else:
            raw = folder / "source-page.html"
            request = urllib.request.Request(args.url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
            with urllib.request.urlopen(request, timeout=args.timeout) as response:
                mime = response.headers.get_content_type()
                if mime not in {"text/html", "application/xhtml+xml"}: raise ValueError("Selected URL is not a publication page; use acquire_visual_media.py for an observed direct file.")
                payload = response.read(8 * 1024 * 1024 + 1)
                if len(payload) > 8 * 1024 * 1024: raise ValueError("Page snapshot exceeded 8 MiB; inspect the relevant module in the browser.")
                raw.write_bytes(payload)
                report["resolvedUrl"] = response.url
                html = payload.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
            report.update(method="selected-page-html", candidates=extract(html, report["resolvedUrl"]))
            parser = MediaParser(report["resolvedUrl"]); parser.feed(html)
            # Some publishers expose a real same-page markdown/JSON representation.
            # Read at most one observed link; never construct a feed/API endpoint.
            if parser.index_links:
                index_url = parser.index_links[0]
                try:
                    request = urllib.request.Request(index_url, headers={"User-Agent":"Mozilla/5.0"})
                    with urllib.request.urlopen(request, timeout=args.timeout) as response:
                        payload = response.read(8 * 1024 * 1024 + 1)
                        if len(payload) > 8 * 1024 * 1024: raise ValueError("Selected alternate representation exceeded 8 MiB")
                    index_file = folder / "source-alternate.txt"
                    index_file.write_bytes(payload)
                    report["additionalSnapshots"] = [{"sourceUrl":index_url,"observedFrom":"link@rel=alternate","snapshotFile":index_file.name,"snapshotSha256":sha(index_file)}]
                    extra = extract(payload.decode("utf-8",errors="replace"), index_url)
                    found = {c["url"] for c in report["candidates"]}
                    report["candidates"] += [dict(c,observedFrom="same-page-alternate:"+c["observedFrom"]) for c in extra if c["url"] not in found]
                except Exception as exc:
                    report["alternateWarning"] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:
        report.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        raw = folder / "failure.txt"
        raw.write_text(report["error"], encoding="utf-8")
    report.update(snapshotFile=raw.name, snapshotSha256=sha(raw))
    from media_selection_priority import hints
    report['selectionPriority']=hints(report['candidates'],args.url)
    report["next"] = "原版视频 → 官网动图 → X配图 → X原帖 → 官网真实交互录屏 → 官网纯文字；讲操作/拖拽/滚动时录屏提升到首选，讲精确数字时完整图表可优先。先看同页全部相关附件，标明实际相关性及选择理由，英文尽量翻译。复用一次发现和失败回执，1–3条有依据路径，无新用户卡点。"
    receipt_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(receipt_path), **report}, ensure_ascii=False, indent=2))
    # Access failure is a recorded fallback path, not a new user approval gate.


if __name__ == "__main__":
    main()
