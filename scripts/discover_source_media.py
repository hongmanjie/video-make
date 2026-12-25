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


def is_video_player(value):
    """Classify an actually observed player URL; never derive an endpoint."""
    parts=urllib.parse.urlsplit(value)
    host=(parts.hostname or '').lower()
    return (host in {'youtube.com','www.youtube.com','youtube-nocookie.com','www.youtube-nocookie.com'}
            and re.fullmatch(r'/embed/[A-Za-z0-9_-]{6,}/?', parts.path) is not None) or (
            host=='player.vimeo.com' and re.fullmatch(r'/video/[0-9]+/?',parts.path) is not None)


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
            self.add(a["src"], "video" if is_video_player(a["src"]) else "player-or-interactive", "iframe@src")
        if tag == "img":
            for key in ("src", "data-src"):
                if a.get(key):
                    animated = urllib.parse.urlsplit(a[key]).path.lower().endswith((".gif", ".apng"))
                    self.add(a[key], "animated-image" if animated else "image", "img@" + key)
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
    # Hydrated CMS/RSC data can carry a real embedUrl before any iframe exists.
    # Extract only concrete known-player URLs, not guessed search/watch endpoints.
    for match in re.finditer(r'https?://(?:(?:www\.)?youtube(?:-nocookie)?\.com/embed/[A-Za-z0-9_-]{6,}|player\.vimeo\.com/video/[0-9]+)(?:\?[^\s"<>\\]*)?', decoded, re.I):
        if is_video_player(match[0]):
            parser.add(match[0], "video", "serialized-page-player-url")
    return parser.candidates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date", required=True)
    p.add_argument("--url", required=True, help="Actual selected official page/post/work URL.")
    p.add_argument("--name", required=True)
    p.add_argument("--timeout", type=int, default=25, choices=range(5, 61))
    p.add_argument("--proxy", help="Explicit proxy URL; otherwise use the active Windows proxy before inherited shell settings.")
    p.add_argument("--browser-observation", type=Path, help="Saved real DOM/media observation: sourceUrl, candidates[], observationMethod, observedAt.")
    p.add_argument('--match-reason',help='How this exact discovered X post fits the current topic; no user screenshot required.')
    p.add_argument("--seed-file", type=Path, help="Already supplied/saved original X post image; media-only targeted exception.")
    p.add_argument("--refresh", action="store_true", help="Use only after a concrete route/state change, not identical retries.")
    args = p.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", args.name): p.error("--name must be a short file-safe label.")
    host = (urllib.parse.urlsplit(args.url).hostname or "").lower()
    if urllib.parse.urlsplit(args.url).scheme not in {"http", "https"}: p.error("Use an actual HTTP(S) source URL.")
    is_x = host in {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
    if is_x:
        from targeted_x import post_id
        if not post_id(args.url):p.error('Inspect one actual X status URL, not a profile/feed/search page.')
        if args.seed_file is None and not str(args.match_reason or '').strip():p.error('Explain this exact post\'s relevance with --match-reason.')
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
    from media_network import proxy_route
    proxy, route = proxy_route(args.proxy)
    report["networkRoute"] = route
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy} if proxy else {}))
    if args.seed_file:
        report["targetedX"] = {"seedFile": str(args.seed_file.resolve()), "seedSha256": sha(args.seed_file), "originalPostUrl": args.url}
    elif is_x:report['targetedX']={'scope':'exact-topic-related-source','originalPostUrl':args.url,'matchReason':args.match_reason}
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
            with opener.open(request, timeout=args.timeout) as response:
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
                    with opener.open(request, timeout=args.timeout) as response:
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
    report["next"] = "先看同页相关附件，再按旁白选择原片、原图或真实录屏。查项目身份时优先官网、仓库首页或 README，访问失败可换同题来源。只原位覆盖需要读的大段英文正文。保留实际来源、选择理由和失败回执。"
    receipt_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(receipt_path), **report}, ensure_ascii=False, indent=2))
    # Access failure is a recorded fallback path, not a new user approval gate.


if __name__ == "__main__":
    main()
