"""Generic CDP capture helper: open a URL in Chrome (dedicated profile), optionally
run JS / wait for text, then save a PNG screenshot and print page text.

Usage:
  python scripts/cdp_capture.py --url https://... --out out.png [--width 720]
      [--height 900] [--full] [--wait-ms 6000] [--text-wait SOME_TEXT]
      [--js "document.querySelector('x').click()"] [--after-js-ms 3000]
      [--close] [--print-text 3000]
"""
from __future__ import annotations

import argparse
import base64
import json
import pathlib
import subprocess
import time
import urllib.request

import websocket

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


def http_json(path: str, method: str = "GET") -> dict:
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", method=method)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


PORT = 9223


def ensure_browser(args: argparse.Namespace) -> None:
    global PORT
    PORT = args.port
    try:
        http_json("/json/version")
        return
    except Exception:
        pass
    chrome = next((c for c in CHROME_CANDIDATES if pathlib.Path(c).exists()), None)
    if not chrome:
        raise SystemExit("chrome.exe not found")
    profile = PROJECT_ROOT / "tmp" / f"cdp-{args.profile}"
    profile.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(
        [
            chrome,
            f"--remote-debugging-port={args.port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--window-size=520,900",
            "--window-position=40,40",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(60):
        try:
            http_json("/json/version")
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("Chrome debug endpoint did not come up")


class Tab:
    def __init__(self, ws_url: str):
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.next_id = 1

    def send(self, method: str, params: dict | None = None) -> dict:
        mid = self.next_id
        self.next_id += 1
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.ws.close()
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--port", type=int, default=9223)
    parser.add_argument("--profile", default="0831")
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--full", action="store_true", help="capture full page height")
    parser.add_argument("--wait-ms", type=int, default=6000)
    parser.add_argument("--text-wait", default=None, help="wait until this text appears in body")
    parser.add_argument("--text-timeout-ms", type=int, default=20000)
    parser.add_argument("--js", default=None, help="JS to evaluate before screenshot")
    parser.add_argument("--after-js-ms", type=int, default=3000)
    parser.add_argument("--close", action="store_true")
    parser.add_argument("--print-text", type=int, default=0, help="print first N chars of body text")
    parser.add_argument("--new-tab", action="store_true")
    args = parser.parse_args()

    ensure_browser(args)
    if args.new_tab:
        http_json(f"/json/new?{args.url}", method="PUT")
        time.sleep(2.0)
    targets = http_json("/json/list")
    target = None
    for item in targets:
        if item.get("type") == "page" and (args.url.split("#")[0] in item.get("url", "")):
            target = item
            break
    if target is None:
        # fall back: open url in first blank tab via Page.navigate
        page = next((t for t in targets if t.get("type") == "page"), None)
        if page is None:
            raise SystemExit("no page target")
        tab = Tab(page["webSocketDebuggerUrl"])
        tab.send("Page.navigate", {"url": args.url})
    else:
        tab = Tab(target["webSocketDebuggerUrl"])

    tab.send("Emulation.setDeviceMetricsOverride", {
        "width": args.width,
        "height": args.height,
        "deviceScaleFactor": 2.0,
        "mobile": True,
    })
    time.sleep(args.wait_ms / 1000.0)

    if args.text_wait:
        deadline = time.time() + args.text_timeout_ms / 1000.0
        while time.time() < deadline:
            res = tab.send("Runtime.evaluate", {
                "expression": "document.body ? document.body.innerText.includes(" + json.dumps(args.text_wait) + ") : false",
                "returnByValue": True,
            })
            if res.get("result", {}).get("value"):
                break
            time.sleep(0.8)

    if args.js:
        tab.send("Runtime.evaluate", {"expression": args.js, "returnByValue": True})
        time.sleep(args.after_js_ms / 1000.0)

    if args.print_text:
        res = tab.send("Runtime.evaluate", {
            "expression": "(document.body ? document.body.innerText : '').slice(0, %d)" % args.print_text,
            "returnByValue": True,
        })
        print("=== PAGE TEXT ===")
        print(res.get("result", {}).get("value", ""))

    capture_params: dict = {"format": "png"}
    if args.full:
        res = tab.send("Runtime.evaluate", {
            "expression": "JSON.stringify({w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight})",
            "returnByValue": True,
        })
        dims = json.loads(res["result"]["value"])
        tab.send("Emulation.setDeviceMetricsOverride", {
            "width": max(args.width, int(dims["w"])),
            "height": min(int(dims["h"]), 30000),
            "deviceScaleFactor": 2.0,
            "mobile": True,
        })
        time.sleep(1.5)
    shot = tab.send("Page.captureScreenshot", capture_params)
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(shot["data"]))
    print(f"saved: {out_path}")

    if args.close:
        try:
            tab.send("Browser.close")
        except Exception:
            pass
    tab.close()


if __name__ == "__main__":
    main()
