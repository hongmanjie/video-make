const args = process.argv.slice(2);

const valueFor = (name, fallback = "") => {
  const index = args.indexOf(name);
  return index >= 0 && index + 1 < args.length ? args[index + 1] : fallback;
};

const port = Number(valueFor("--port", "9223"));
const contains = valueFor("--contains");
const urlContains = valueFor("--url-contains");
const closeBrowser = args.includes("--close");

if (!contains) {
  throw new Error("Usage: node chrome_cdp_links.mjs --contains TEXT [--url-contains TEXT] [--port 9223]");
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

const needle = JSON.stringify(contains.toLowerCase());
const expression = `Array.from(document.querySelectorAll('a')).map((a) => ({text: (a.innerText || a.textContent || '').trim(), href: a.href})).filter((item) => item.text.toLowerCase().includes(${needle}) || item.href.toLowerCase().includes(${needle}))`;
let evaluated;
for (let attempt = 0; attempt < 20; attempt += 1) {
  evaluated = await send("Runtime.evaluate", {
    expression,
    returnByValue: true,
    awaitPromise: true,
  });
  if ((evaluated.result?.value ?? []).length > 0) break;
  await new Promise((resolve) => setTimeout(resolve, 750));
}

process.stdout.write(`${JSON.stringify(evaluated?.result?.value ?? [], null, 2)}\n`);
if (closeBrowser) await send("Browser.close");
socket.close();
