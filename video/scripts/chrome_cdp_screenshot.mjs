import {writeFile} from "node:fs/promises";

const args = process.argv.slice(2);
const valueFor = (name, fallback = "") => {
  const index = args.indexOf(name);
  return index >= 0 && index + 1 < args.length ? args[index + 1] : fallback;
};

const port = Number(valueFor("--port", "9223"));
const output = valueFor("--output");
const urlContains = valueFor("--url-contains");
const scrollY = Number(valueFor("--scroll-y", "0"));
const closeBrowser = args.includes("--close");

if (!output) {
  throw new Error("Usage: node chrome_cdp_screenshot.mjs --output FILE [--scroll-y N] [--url-contains TEXT] [--port 9223] [--close]");
}

const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((response) => response.json());
const target = targets.find((item) => item.type === "page" && (!urlContains || item.url.includes(urlContains)));
if (!target?.webSocketDebuggerUrl) {
  throw new Error(`No matching Chrome page target found on port ${port}`);
}

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, {once: true});
  socket.addEventListener("error", reject, {once: true});
});

let nextId = 1;
const pending = new Map();
socket.addEventListener("message", (event) => {
  const message = JSON.parse(String(event.data));
  const handler = pending.get(message.id);
  if (!handler) return;
  pending.delete(message.id);
  if (message.error) handler.reject(new Error(message.error.message));
  else handler.resolve(message.result);
});

const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = nextId++;
  pending.set(id, {resolve, reject});
  socket.send(JSON.stringify({id, method, params}));
});

for (let attempt = 0; attempt < 24; attempt += 1) {
  const state = await send("Runtime.evaluate", {
    expression: `({ready: document.readyState, height: document.documentElement.scrollHeight, viewport: innerHeight, textLength: document.body?.innerText?.length || 0})`,
    returnByValue: true,
  });
  const value = state.result?.value ?? {};
  if (value.ready === "complete" && value.textLength > 500 && value.height > scrollY + value.viewport) break;
  await new Promise((resolve) => setTimeout(resolve, 750));
}
await send("Runtime.evaluate", {
  expression: `window.scrollTo({top: ${Math.max(0, scrollY)}, behavior: 'instant'}); document.fonts?.ready`,
  awaitPromise: true,
});
await new Promise((resolve) => setTimeout(resolve, 1200));
const captured = await send("Page.captureScreenshot", {
  format: "png",
  fromSurface: true,
  captureBeyondViewport: false,
});
await writeFile(output, Buffer.from(captured.data, "base64"));
process.stdout.write(`${output}\n`);
if (closeBrowser) await send("Browser.close");
socket.close();
