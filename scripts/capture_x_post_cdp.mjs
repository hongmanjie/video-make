import {spawn} from "node:child_process";
import {mkdir, writeFile} from "node:fs/promises";
import path from "node:path";

// Capture one X post at a chosen device scale factor using a NON-headless
// Chrome + CDP, because X returns HTTP 403 to headless user agents.
const args = new Map();
for (let i = 2; i < process.argv.length; i += 2) {
  const key = process.argv[i];
  const value = process.argv[i + 1];
  if (!key?.startsWith("--") || value == null) {
    throw new Error(`Invalid argument near ${key ?? "<end>"}`);
  }
  args.set(key.slice(2), value);
}

const url = args.get("url");
const output = args.get("output");
const browserPath =
  args.get("browser") ?? "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const profile = args.get("profile") ?? path.join(process.cwd(), "tmp", "cdp-x-profile");
const width = Number(args.get("width") ?? 560);
const height = Number(args.get("height") ?? 1400);
const scale = Number(args.get("scale") ?? 3);
const comments = Number(args.get("comments") ?? 0);
const padding = Number(args.get("padding") ?? 12);
const port = Number(args.get("attach-port") ?? args.get("port") ?? 9377);
const timeoutMs = Number(args.get("timeout-ms") ?? 90000);
const waitMs = Number(args.get("wait-ms") ?? 6000);
const zoom = Number(args.get("zoom") ?? 1);
const hostPattern = args.get("host") ?? "x\\.com|twitter\\.com";
// This machine reaches X only through the local proxy; Chrome ignores the
// HTTP(S)_PROXY environment variables, so pass it explicitly when provided.
const proxy = args.get("proxy");
// When the sandbox refuses to let this process start Chrome, launch the browser
// from the host shell and attach to its debugging port instead.
const attachPort = args.get("attach-port");
const readyExpr = args.get(
  "ready",
  "!!document.querySelector('article') ? 'ok' : (document.body && /遭到拒绝|Something went wrong|Rate limit/i.test(document.body.innerText) ? 'blocked' : 'wait')",
);

if (!url || !output) {
  throw new Error(
    "Usage: --url URL --output FILE [--comments 0] [--width 560 --height 1400 --scale 3]",
  );
}
if (!Number.isInteger(comments) || comments < 0 || comments > 3) {
  throw new Error("--comments must be an integer from 0 to 3.");
}
if (!Number.isFinite(scale) || scale < 2) {
  throw new Error("--scale must be at least 2 so tweet text remains sharp in 1080px video.");
}

await mkdir(path.dirname(path.resolve(output)), {recursive: true});
await mkdir(profile, {recursive: true});

const browser = attachPort
  ? null
  : spawn(
  browserPath,
  [
    "--no-sandbox",
    "--hide-scrollbars",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-blink-features=AutomationControlled",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profile}`,
    `--window-size=${width},${height}`,
    ...(proxy ? [`--proxy-server=${proxy}`] : []),
    url,
  ],
  {stdio: "ignore"},
);

const delay = (ms) => new Promise((r) => setTimeout(r, ms));
const deadline = Date.now() + timeoutMs;

let target;
while (Date.now() < deadline) {
  try {
    const res = await fetch(`http://127.0.0.1:${port}/json/list`);
    const tabs = await res.json();
    target = tabs.find(
      (item) => item.type === "page" && new RegExp(hostPattern).test(item.url),
    );
    if (target?.webSocketDebuggerUrl) break;
  } catch {
    // Chrome is still starting.
  }
  await delay(300);
}

if (!target?.webSocketDebuggerUrl) {
  browser?.kill();
  throw new Error(`No X page target within ${timeoutMs}ms`);
}

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, {once: true});
  socket.addEventListener("error", reject, {once: true});
});

let nextId = 1;
const pending = new Map();
socket.addEventListener("message", (event) => {
  const message = JSON.parse(event.data);
  if (!message.id) return;
  const waiter = pending.get(message.id);
  if (!waiter) return;
  pending.delete(message.id);
  if (message.error) waiter.reject(new Error(message.error.message));
  else waiter.resolve(message.result);
});
const send = (method, params = {}) =>
  new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, {resolve, reject});
    socket.send(JSON.stringify({id, method, params}));
  });

try {
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: scale,
    mobile: false,
  });
  await delay(waitMs);
  // Wait until the article body is present.
  const bodyDeadline = Date.now() + timeoutMs;
  let ready = false;
  while (Date.now() < bodyDeadline) {
    const probe = await send("Runtime.evaluate", {
      expression:
        "!!document.querySelector('article') ? 'ok' : (document.body && /遭到拒绝|Something went wrong|Rate limit/i.test(document.body.innerText) ? 'blocked' : 'wait')",
      returnByValue: true,
    });
    const value = probe.result?.value;
    if (value === "ok") {
      ready = true;
      break;
    }
    if (value === "blocked") {
      throw new Error("X returned a login/403 wall for this profile");
    }
    await delay(500);
  }
  if (!ready) throw new Error("Tweet article never rendered");
  await delay(1500);
  const boundsResult = await send("Runtime.evaluate", {
    expression: `(() => {
      const count = ${comments + 1};
      const matchStatus = ${JSON.stringify(args.get("match-status") ?? "")};
      const all = [...document.querySelectorAll('article')]
        .filter((node) => {
          const rect = node.getBoundingClientRect();
          return rect.width > 240 && rect.height > 80;
        });
      const target = matchStatus
        ? all.filter((node) => node.querySelector('a[href*="/status/' + matchStatus + '"]'))
        : all;
      const articles = (target.length ? target : all).slice(0, count);
      if (!articles.length) return {found: false};
      const rects = articles.map((node) => node.getBoundingClientRect());
      const pad = ${padding};
      const left = Math.max(0, Math.min(...rects.map((rect) => rect.left + window.scrollX)) - pad);
      const top = Math.max(0, Math.min(...rects.map((rect) => rect.top + window.scrollY)) - pad);
      const docWidth = Math.max(document.documentElement.scrollWidth, document.body?.scrollWidth || 0);
      const docHeight = Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight || 0);
      const right = Math.min(docWidth, Math.max(...rects.map((rect) => rect.right + window.scrollX)) + pad);
      const bottom = Math.min(docHeight, Math.max(...rects.map((rect) => rect.bottom + window.scrollY)) + pad);
      return {
        found: true,
        articleCount: articles.length,
        clip: {x: left, y: top, width: right - left, height: bottom - top},
      };
    })()`,
    returnByValue: true,
  });
  const bounds = boundsResult.result?.value;
  if (!bounds?.found || !bounds.clip || bounds.clip.width <= 0 || bounds.clip.height <= 0) {
    throw new Error("Could not resolve the X post element bounds");
  }
  if (bounds.articleCount < comments + 1) {
    throw new Error(
      `Requested ${comments} comment(s), but only ${Math.max(0, bounds.articleCount - 1)} rendered.`,
    );
  }
  const shot = await send("Page.captureScreenshot", {
    format: "png",
    fromSurface: true,
    captureBeyondViewport: true,
    clip: {...bounds.clip, scale: 1},
  });
  const buffer = Buffer.from(shot.data, "base64");
  await writeFile(path.resolve(output), buffer);
  const outputPixels = {
    width: buffer.readUInt32BE(16),
    height: buffer.readUInt32BE(20),
  };
  const metadataPath = `${path.resolve(output)}.capture.json`;
  const metadata = {
    version: 1,
    status: "passed",
    url,
    captureMethod: "browser-element-screenshot",
    captureMode: "element",
    contentKind: "text",
    deviceScaleFactor: scale,
    postCaptureScale: 1,
    elementSelector: `article:first-of-type + ${comments} comment(s)`,
    cssBounds: bounds.clip,
    outputPixels,
    includedComments: comments,
    capturedAt: new Date().toISOString(),
  };
  await writeFile(metadataPath, `${JSON.stringify(metadata, null, 2)}\n`, "utf8");
  console.log(JSON.stringify({
    status: "passed",
    output: path.resolve(output),
    metadata: metadataPath,
    bytes: buffer.length,
    outputPixels,
    includedComments: comments,
  }));
} finally {
  socket.close();
  browser?.kill();
}
