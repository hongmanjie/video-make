"""Search topic-related videos (X via local Chrome CDP + proxy, YouTube/Bilibili via yt-dlp + proxy).

Returns candidate URLs and metadata so the production AI can pick context/demo
footage and download the chosen clip with `pnpm media:acquire --role context --download`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from episode_paths import PROJECT_DIR
from media_network import proxy_route

VENDOR = PROJECT_DIR.parent / "tools/media-runtime"
DEFAULT_CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def load_yt_dlp():
    sys.path.insert(0, str(VENDOR))
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError(
            "Install tools/media-requirements.txt into tools/media-runtime with the workflow Python."
        ) from exc
    return yt_dlp


def search_ytdlp(query: str, *, source: str, limit: int, proxy: str | None) -> list[dict]:
    yt_dlp = load_yt_dlp()
    prefix = {"youtube": "ytsearch", "bilibili": "bilisearch"}[source]
    opts: dict = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "socket_timeout": 15,
    }
    if proxy and source != "bilibili":
        opts["proxy"] = proxy
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"{prefix}{limit}:{query}", download=False) or {}
    results = []
    for entry in info.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        url = entry.get("webpage_url") or entry.get("url") or ""
        if source == "youtube" and url and not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={url}"
        if not url:
            continue
        results.append(
            {
                "source": source,
                "url": url,
                "title": entry.get("title") or "",
                "uploader": entry.get("uploader") or entry.get("channel") or "",
                "durationSeconds": entry.get("duration"),
            }
        )
    return results


def _cdp_eval_x_search(
    query: str,
    *,
    limit: int,
    proxy: str | None,
    port: int,
    profile: Path,
    browser_path: Path,
    wait_seconds: float,
) -> list[dict]:
    """Open X video search in Chrome CDP using the persistent profile and proxy."""
    if not browser_path.is_file():
        raise RuntimeError(f"Chrome not found at {browser_path}; pass --browser or use --source youtube.")
    profile.mkdir(parents=True, exist_ok=True)
    search_url = f"https://x.com/search?q={urllib.parse.quote(query)}&src=typed_query&f=video"
    cmd = [
        str(browser_path),
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--window-size=1280,900",
    ]
    if proxy:
        cmd.append(f"--proxy-server={proxy}")
    cmd.append(search_url)
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    try:
        # Poll DevTools JSON endpoint for the X search tab
        deadline = time.monotonic() + 20.0
        ws_url = None
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2) as resp:
                    tabs = json.loads(resp.read().decode("utf-8"))
                for tab in tabs:
                    if tab.get("type") == "page" and "x.com" in (tab.get("url") or ""):
                        ws_url = tab.get("webSocketDebuggerUrl")
                        break
                if ws_url:
                    break
            except Exception:
                pass
            time.sleep(0.5)
        if not ws_url:
            raise RuntimeError("Could not attach to Chrome CDP tab for X search.")
        time.sleep(wait_seconds)
        # Use Node's built-in WebSocket (Node 22+) to evaluate DOM extraction cleanly
        js = f"""
const ws = new WebSocket({json.dumps(ws_url)});
ws.addEventListener('open', () => {{
  ws.send(JSON.stringify({{
    id: 1,
    method: 'Runtime.evaluate',
    params: {{
      returnByValue: true,
      expression: `(() => {{
        const articles = [...document.querySelectorAll('article')];
        const out = [];
        const seen = new Set();
        for (const a of articles) {{
          const link = [...a.querySelectorAll('a[href*="/status/"]')].find(x => /\\/[A-Za-z0-9_]+\\/status\\/\\d+$/.test(new URL(x.href).pathname));
          if (!link) continue;
          const url = new URL(link.href);
          const clean = 'https://x.com' + url.pathname;
          if (seen.has(clean)) continue;
          const hasVideo = !!a.querySelector('video, [data-testid="videoPlayer"], [data-testid="videoComponent"]');
          seen.add(clean);
          const text = (a.querySelector('[data-testid="tweetText"]')?.innerText || a.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 180);
          out.push({{ source: 'x', url: clean, hasVideo, title: text }});
        }}
        return {{
          pageUrl: location.href,
          loginWall: /login|flow\\/login/i.test(location.href),
          items: out.slice(0, {int(limit)})
        }};
      }})()`
    }}
  }}));
}});
ws.addEventListener('message', (ev) => {{
  const msg = JSON.parse(ev.data);
  if (msg.id === 1) {{
    console.log(JSON.stringify(msg.result?.result?.value || {{}}));
    ws.close();
    process.exit(0);
  }}
}});
setTimeout(() => process.exit(1), 15000);
"""
        node_run = subprocess.run(
            ["node", "-e", js],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            check=False,
        )
        if node_run.returncode != 0 or not node_run.stdout.strip():
            raise RuntimeError(f"X DOM extraction failed: {node_run.stderr.strip()}")
        payload = json.loads(node_run.stdout.strip().splitlines()[-1])
        if payload.get("loginWall"):
            raise RuntimeError(
                "X search redirected to login. Sign in once in tmp/cdp-x-profile or use --source youtube."
            )
        items = payload.get("items") or []
        return [item for item in items if item.get("hasVideo")] or items
    finally:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                check=False,
            )
        else:
            proc.terminate()


def verify_x_candidate(url: str, proxy: str | None) -> dict | None:
    yt_dlp = load_yt_dlp()
    opts: dict = {"quiet": True, "no_warnings": True, "socket_timeout": 15}
    if proxy:
        opts["proxy"] = proxy
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        if not isinstance(info, dict):
            return None
        return {
            "durationSeconds": info.get("duration"),
            "width": info.get("width"),
            "height": info.get("height"),
            "uploader": info.get("uploader") or info.get("uploader_id") or "",
        }
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True, help="Topic search keywords.")
    parser.add_argument(
        "--source",
        choices=["x", "youtube", "bilibili"],
        default="youtube",
        help="Search backend: x (Chrome CDP + proxy), youtube (yt-dlp + proxy), or bilibili.",
    )
    parser.add_argument("--limit", type=int, default=6, help="Maximum candidates to return (1-15).")
    parser.add_argument("--proxy", help="Explicit proxy URL; defaults to active Windows system proxy.")
    parser.add_argument("--verify", action="store_true", help="Probe X candidates with yt-dlp to confirm downloadable video.")
    parser.add_argument("--port", type=int, default=9388, help="Chrome CDP port for --source x.")
    parser.add_argument("--profile", type=Path, default=PROJECT_DIR / "tmp/cdp-x-profile")
    parser.add_argument("--browser", type=Path, default=DEFAULT_CHROME)
    parser.add_argument("--wait-seconds", type=float, default=6.0)
    parser.add_argument("--output", type=Path, help="Optional JSON file to save search results.")
    args = parser.parse_args()

    limit = max(1, min(15, args.limit))
    proxy, route = proxy_route(args.proxy)
    if args.source == "x":
        candidates = _cdp_eval_x_search(
            args.query,
            limit=limit,
            proxy=proxy,
            port=args.port,
            profile=args.profile,
            browser_path=args.browser,
            wait_seconds=args.wait_seconds,
        )
        if args.verify:
            verified = []
            for item in candidates:
                meta = verify_x_candidate(item["url"], proxy)
                if meta:
                    verified.append({**item, **meta, "verified": True})
            candidates = verified
    else:
        candidates = search_ytdlp(args.query, source=args.source, limit=limit, proxy=proxy)

    for idx, item in enumerate(candidates, start=1):
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", f"{args.source}-clip-{idx}").strip("-")
        item["acquireHint"] = (
            f'pnpm media:acquire --url "{item["url"]}" '
            f'--output-dir <完整期号>/input/media-acquisition --name {slug} '
            '--role context --reason "<与本期主题的相关性说明>" --download'
        )

    result = {
        "query": args.query,
        "source": args.source,
        "proxyRoute": route,
        "searchedAt": dt.datetime.now().astimezone().isoformat(),
        "candidates": candidates,
    }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
