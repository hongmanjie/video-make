import {spawn} from "node:child_process";
import {mkdir, writeFile} from "node:fs/promises";
import path from "node:path";

// Capture a static, visible content-region screenshot from an official page using
// a non-headless Chrome profile. This is a fallback for pages whose in-app tab can
// expose DOM text but cannot return a screenshot reliably.
const args = new Map();
for (let index = 2; index < process.argv.length; index += 2) {
  const key = process.argv[index];
  const value = process.argv[index + 1];
  if (!key?.startsWith("--") || value == null) {
    throw new Error(`Invalid argument near ${key ?? "<end>"}`);
  }
  args.set(key.slice(2), value);
}

const url = args.get("url");
const output = args.get("output");
const targetText = args.get("target-text") ?? "";
const selector = args.get("selector") ?? "";
const clickText = args.get("click-text") ?? "";
const contentKind = args.get("content-kind") ?? "text";
const browserPath =
  args.get("browser") ?? "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const profile = args.get("profile") ?? path.join(process.cwd(), "tmp", "cdp-official-profile");
const width = Number(args.get("width") ?? 1600);
const height = Number(args.get("height") ?? 1000);
const scale = Number(args.get("scale") ?? 2);
const padding = Number(args.get("padding") ?? 16);
const port = Number(args.get("port") ?? 9381);
const timeoutMs = Number(args.get("timeout-ms") ?? 90000);
// Optional, backward-compatible: some publishers need the machine's explicit proxy.
const proxy = args.get("proxy");
const waitMs = Number(args.get("wait-ms") ?? 1800);

if (!url || !output || (!targetText && !selector)) {
  throw new Error(
    "Usage: --url URL --output FILE (--selector CSS | --target-text TEXT) " +
    "[--content-kind text|chart|table|visual] [--click-text TEXT]",
  );
}
if (!["text", "chart", "table", "visual"].includes(contentKind)) {
  throw new Error("--content-kind must be text, chart, table, or visual");
}
if ((contentKind === "chart" || contentKind === "table") && !selector) {
  throw new Error(
    "Chart/table capture requires --selector for the complete content module; " +
    "do not target a line of text; preserve this full capture before making reviewed semantic details.",
  );
}
if (!Number.isFinite(scale) || scale < 2) {
  throw new Error("--scale must be at least 2 so text evidence is captured sharply.");
}

await mkdir(path.dirname(path.resolve(output)), {recursive: true});
await mkdir(profile, {recursive: true});

const chrome = spawn(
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
    "--lang=en-US",
    ...(proxy ? [`--proxy-server=${proxy}`] : []),
    url,
  ],
  {stdio: "ignore"},
);

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const deadline = Date.now() + timeoutMs;
let target;
while (Date.now() < deadline) {
  try {
    const response = await fetch(`http://127.0.0.1:${port}/json/list`);
    const tabs = await response.json();
    target = tabs.find((item) => item.type === "page" && item.url !== "about:blank");
    if (target?.webSocketDebuggerUrl) break;
  } catch {
    // Chrome is still starting.
  }
  await delay(250);
}
if (!target?.webSocketDebuggerUrl) {
  chrome.kill();
  throw new Error(`Browser did not expose a page within ${timeoutMs}ms`);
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
const send = (method, params = {}) => new Promise((resolve, reject) => {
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
  let loaded = false;
  while (Date.now() < deadline) {
    const state = await send("Runtime.evaluate", {
      expression: "document.readyState",
      returnByValue: true,
    });
    if (state.result?.value === "complete") {
      loaded = true;
      break;
    }
    await delay(250);
  }
  if (!loaded) throw new Error("Official page did not finish loading");
  await delay(waitMs);
  await send("Runtime.evaluate", {
    expression: `(async () => {
      for (const image of [...document.images]) image.loading = 'eager';
      document.documentElement.style.scrollBehavior = 'auto';
      return true;
    })()`,
    awaitPromise: true,
    returnByValue: true,
  });
  if (clickText) {
    const clickResult = await send("Runtime.evaluate", {
      expression: `(() => {
        const needle = ${JSON.stringify(clickText)};
        const elements = [...document.querySelectorAll('[role="tab"],button,a')];
        const element = elements.find((item) => (item.innerText || item.textContent || '').trim().includes(needle));
        if (!element) return {clicked: false};
        element.click();
        return {clicked: true, text: (element.innerText || element.textContent || '').trim()};
      })()`,
      returnByValue: true,
    });
    if (!clickResult.result?.value?.clicked) throw new Error(`Click target not found: ${clickText}`);
    await delay(900);
  }
  const targetResult = await send("Runtime.evaluate", {
    expression: `(() => {
      const selector = ${JSON.stringify(selector)};
      const needle = ${JSON.stringify(targetText)};
      const candidates = [...document.querySelectorAll('h1,h2,h3,h4,p,li,td,th,div,[role="cell"],[role="row"]')];
      const node = selector
        ? document.querySelector(selector)
        : candidates
            .filter((element) => (element.innerText || element.textContent || '').trim().includes(needle))
            .sort((left, right) =>
              (left.innerText || left.textContent || '').trim().length -
              (right.innerText || right.textContent || '').trim().length,
            )[0];
      if (!node) return {found: false};
      node.scrollIntoView({block: 'center', inline: 'center'});
      const rect = node.getBoundingClientRect();
      const pad = ${padding};
      const docWidth = Math.max(document.documentElement.scrollWidth, document.body?.scrollWidth || 0);
      const docHeight = Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight || 0);
      const x = Math.max(0, rect.left + window.scrollX - pad);
      const y = Math.max(0, rect.top + window.scrollY - pad);
      const right = Math.min(docWidth, rect.right + window.scrollX + pad);
      const bottom = Math.min(docHeight, rect.bottom + window.scrollY + pad);
      return {
        found: true,
        clip: {x, y, width: right - x, height: bottom - y},
        selector: selector || 'target-text',
        text: (node.innerText || '').slice(0, 800),
      };
    })()`,
    returnByValue: true,
  });
  const info = targetResult.result?.value;
  if (!info?.found) {
    throw new Error(selector ? `Selector not found: ${selector}` : `Target text not found: ${targetText}`);
  }
  if (!info.clip || info.clip.width <= 0 || info.clip.height <= 0) {
    throw new Error("Selected content module has an invalid bounding box");
  }
  await delay(850);
  const capture = await send("Page.captureScreenshot", {
    format: "png",
    fromSurface: true,
    captureBeyondViewport: true,
    clip: {...info.clip, scale: 1},
  });
  const buffer = Buffer.from(capture.data, "base64");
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
    contentKind,
    deviceScaleFactor: scale,
    postCaptureScale: 1,
    elementSelector: info.selector,
    cssBounds: info.clip,
    outputPixels,
    capturedAt: new Date().toISOString(),
  };
  await writeFile(metadataPath, `${JSON.stringify(metadata, null, 2)}\n`, "utf8");
  console.log(JSON.stringify({
    status: "passed",
    output: path.resolve(output),
    metadata: metadataPath,
    bytes: buffer.length,
    target: info,
    outputPixels,
  }));
} finally {
  socket.close();
  await delay(300);
  if (chrome.exitCode == null) chrome.kill();
}
