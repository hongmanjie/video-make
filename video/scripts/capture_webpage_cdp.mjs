import {spawn} from 'node:child_process';
import {mkdir, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {completeModuleClip, checkRasterBudget} from './capture_geometry.mjs';

const args = new Map();
for (let index = 2; index < process.argv.length; index += 2) {
  const key = process.argv[index];
  const value = process.argv[index + 1];
  if (!key?.startsWith('--') || value == null) {
    throw new Error(`Invalid argument near ${key ?? '<end>'}`);
  }
  args.set(key.slice(2), value);
}

const url = args.get('url');
const output = args.get('output');
const targetText = args.get('target-text') ?? '';
const filterText = args.get('filter-text') ?? '';
const fullPage = args.get('full-page') === 'true';
const headful = args.get('headful') === 'true';
const targetViewport = args.get('target-viewport') === 'true';
const targetOffset = Number(args.get('target-offset') ?? 70);
const browserPath =
  args.get('browser') ??
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const profile = args.get('profile') ?? path.join(process.cwd(), 'tmp', 'cdp-capture-profile');
const width = Number(args.get('width') ?? 1600);
const height = Number(args.get('height') ?? 1200);
const port = Number(args.get('port') ?? 9333);
const timeoutMs = Number(args.get('timeout-ms') ?? 60000);
let selector = args.get('selector') ?? '';
const contentKind = args.get('content-kind') ?? 'text';
const dpr = Number(args.get('scale') ?? 2);
const pageZoom = Number(args.get('page-zoom') ?? 1);
if (!Number.isFinite(pageZoom) || pageZoom <= 0 || pageZoom > 3) throw new Error('Page zoom must be between 0 and 3');
const pageScale = Number(args.get('page-scale') ?? 1);
if (!Number.isFinite(pageScale) || pageScale <= 0 || pageScale > 3) throw new Error('Page scale must be between 0 and 3');
if (['chart', 'table'].includes(contentKind) && !selector) throw new Error('Chart/table capture requires --selector for the complete module, including heading, axes/legend or header/final row');
if (!['text', 'chart', 'table', 'image', 'mixed'].includes(contentKind)) throw new Error('Invalid --content-kind');
if (selector && fullPage) throw new Error('Choose --selector or --full-page, not both');
checkRasterBudget({width, height}, dpr);

if (!url || !output) {
  throw new Error('Usage: --url URL --output FILE [--target-text TEXT]');
}

await mkdir(path.dirname(output), {recursive: true});
await mkdir(profile, {recursive: true});

const browser = spawn(
  browserPath,
  [
    ...(headful ? ['--window-position=-32000,-32000'] : ['--headless=new']),
    '--no-sandbox',
    '--disable-gpu',
    '--disable-software-rasterizer',
    '--hide-scrollbars',
    '--no-first-run',
    '--no-default-browser-check',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profile}`,
    `--window-size=${width},${height}`,
    '--lang=zh-CN',
    url,
  ],
  {stdio: 'ignore', windowsHide: true},
);

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const deadline = Date.now() + timeoutMs;

let target;
while (Date.now() < deadline) {
  try {
    const response = await fetch(`http://127.0.0.1:${port}/json/list`);
    const tabs = await response.json();
    target = tabs.find((item) => item.type === 'page' && item.url !== 'about:blank');
    if (target?.webSocketDebuggerUrl) break;
  } catch {
    // Browser is still starting.
  }
  await delay(250);
}

if (!target?.webSocketDebuggerUrl) {
  browser.kill();
  throw new Error(`Browser did not expose a page within ${timeoutMs}ms`);
}

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener('open', resolve, {once: true});
  socket.addEventListener('error', reject, {once: true});
});

let nextId = 1;
const pending = new Map();
socket.addEventListener('message', (event) => {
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
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', {
    width,
    height,
    deviceScaleFactor: dpr,
    mobile: false,
  });
  if (pageScale !== 1) {
    await send('Emulation.setPageScaleFactor', {pageScaleFactor: pageScale});
  }

  let ready = false;
  while (Date.now() < deadline) {
    const state = await send('Runtime.evaluate', {
      expression: 'document.readyState',
      returnByValue: true,
    });
    ready = state.result?.value === 'complete';
    if (ready) break;
    await delay(250);
  }
  if (!ready) throw new Error('Page did not finish loading');
  if (pageZoom !== 1) {
    await send('Runtime.evaluate', {
      expression: `document.documentElement.style.zoom = ${JSON.stringify(pageZoom)}`,
      returnByValue: true,
    });
  }
  await delay(1800);
  await send('Runtime.evaluate', {
    expression: `(async () => {
      const images = [...document.images];
      for (const image of images) image.loading = 'eager';
      await Promise.race([
        Promise.all(images.map((image) => image.complete
          ? Promise.resolve()
          : new Promise((resolve) => {
              image.addEventListener('load', resolve, {once: true});
              image.addEventListener('error', resolve, {once: true});
            }))),
        new Promise((resolve) => setTimeout(resolve, 12000)),
      ]);
      return {images: images.length, scrollHeight: document.documentElement.scrollHeight};
    })()`,
    awaitPromise: true,
    returnByValue: true,
  });
  await delay(500);

  if (filterText) {
    const filterExpression = `(() => {
      const needle = ${JSON.stringify(filterText)};
      const input = [...document.querySelectorAll('input')].find((element) =>
        /filter|openai|gpt|meta/i.test(element.placeholder || '')
      );
      if (!input) return {found: false, reason: 'filter input not found'};
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
      setter?.call(input, needle);
      input.dispatchEvent(new Event('input', {bubbles: true}));
      input.dispatchEvent(new Event('change', {bubbles: true}));
      return {found: true, placeholder: input.placeholder};
    })()`;
    await send('Runtime.evaluate', {expression: filterExpression, returnByValue: true});
    await delay(1200);
  }

  const scrollExpression = `(() => {
      const needle = ${JSON.stringify(targetText)};
      if (!needle) return {found: true, scrollY: window.scrollY};
      const headings = [...document.querySelectorAll('h1,h2,h3,h4')];
      // Tables and ARIA grids often contain the most useful evidence (model,
      // score, price), but they were previously invisible to target-text
      // matching. Include cells/rows so a targeted capture can land on a
      // readable leaderboard row instead of falling back to a tiny full-page
      // screenshot.
      const blocks = [...document.querySelectorAll('p,li,td,th,[role="cell"],[role="row"]')];
      const exactHeading = headings.find(
        (element) => (element.innerText || element.textContent || '').trim() === needle,
      );
      const node = exactHeading || [...headings, ...blocks].find((element) =>
        (element.innerText || element.textContent || '').trim().includes(needle)
      );
      if (!node) return {found: false, scrollY: window.scrollY};
      document.documentElement.style.scrollBehavior = 'auto';
      const absoluteTop = node.getBoundingClientRect().top + window.scrollY;
      const targetTop = Math.max(0, absoluteTop - ${targetOffset});
      window.scrollTo(0, targetTop);
      return {
        found: true,
        scrollY: window.scrollY,
        absoluteTop,
        targetTop,
        tag: node.tagName,
        text: (node.innerText || '').slice(0, 500),
      };
    })()`;
  let scrollResult;
  const targetDeadline = Math.min(deadline, Date.now() + 15000);
  do {
    scrollResult = await send('Runtime.evaluate', {
      expression: scrollExpression,
      returnByValue: true,
    });
    if (scrollResult.result?.value?.found) break;
    await delay(500);
  } while (Date.now() < targetDeadline);
  if (targetText && !scrollResult.result?.value?.found) {
    throw new Error(`Target text not found: ${targetText}`);
  }
  await delay(1000);
  if (targetText) {
    scrollResult = await send('Runtime.evaluate', {
      expression: scrollExpression,
      returnByValue: true,
    });
    if (targetViewport) {
      const centerTargetExpression = `(() => {
        const needle = ${JSON.stringify(targetText)};
        const candidates = [...document.querySelectorAll('h1,h2,h3,h4,p,li,td,th,[role="cell"],[role="row"]')];
        const node = candidates.find((element) =>
          (element.innerText || element.textContent || '').trim().includes(needle)
        );
        if (!node) return {found: false};
        node.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
        const rect = node.getBoundingClientRect();
        return {found: true, top: rect.top, bottom: rect.bottom, text: (node.innerText || '').slice(0, 500)};
      })()`;
      for (let attempt = 0; attempt < 3; attempt += 1) {
        scrollResult = await send('Runtime.evaluate', {
          expression: centerTargetExpression,
          returnByValue: true,
        });
        await delay(500);
      }
    }
    await delay(200);
    if (!targetViewport) {
      await send('Runtime.evaluate', {
        expression: 'window.scrollTo(0, 0)',
        returnByValue: true,
      });
      await delay(200);
    }
  }

  if (!selector && args.get('target-module') === 'true' && targetText) {
    const found = await send('Runtime.evaluate', {expression: `(() => {
      const node = [...document.querySelectorAll('p,li,h1,h2,h3')].find(e => (e.innerText||'').includes(${JSON.stringify(targetText)}));
      if (!node) throw new Error('Target semantic module not found');
      const parts=[]; for(let e=node;e && e.nodeType===1;e=e.parentElement) {
        parts.unshift(e.tagName.toLowerCase()+(e.parentElement ? ':nth-child('+(1+[...e.parentElement.children].indexOf(e))+')' : ''));
      } return parts.join(' > ');
    })()`,returnByValue:true});
    selector = found.result.value;
  }
  // Reveal lazy/content-visibility modules before measuring their real box.
  // Off-screen placeholders can otherwise produce a blank or preceding region.
  if (selector) {
    await send('Runtime.evaluate', {
      expression: `(async () => {
        document.documentElement.style.zoom = ${JSON.stringify(pageZoom)};
        const node = document.querySelector(${JSON.stringify(selector)});
        if (!node) throw new Error('Evidence selector not found');
        node.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
        await document.fonts.ready;
      })()`, awaitPromise: true, returnByValue: true,
    });
    await delay(6000);
  }
  let moduleMeasurement = null;
  const metrics = await send('Page.getLayoutMetrics');
  if (selector) {
    const measured = await send('Runtime.evaluate', {
      expression: `(() => {
        const nodes = [...document.querySelectorAll(${JSON.stringify(selector)})];
        if (nodes.length !== 1) return {count: nodes.length};
        const node = nodes[0];
        const r = node.getBoundingClientRect();
        const clipped = [];
        const elements = [node, ...node.querySelectorAll('*')];
        for (const el of elements) {
          const style = getComputedStyle(el);
          if (style.display === 'none' || style.visibility === 'hidden') continue;
          if (/hidden|auto|scroll|clip/.test(style.overflowX) && el.scrollWidth > el.clientWidth + 2) clipped.push(el.tagName + ': horizontal overflow');
          if (/hidden|auto|scroll|clip/.test(style.overflowY) && el.scrollHeight > el.clientHeight + 2) clipped.push(el.tagName + ': vertical overflow');
        }
        for (let parent = node.parentElement; parent && parent !== document.body && parent !== document.documentElement; parent = parent.parentElement) {
          const a = parent.getBoundingClientRect();
          const style = getComputedStyle(parent);
          if (/hidden|auto|scroll|clip/.test(style.overflowX) && (r.left < a.left - 1 || r.right > a.right + 1)) clipped.push('ancestor clips module horizontally');
          if (/hidden|auto|scroll|clip/.test(style.overflowY) && (r.top < a.top - 1 || r.bottom > a.bottom + 1)) clipped.push('ancestor clips module vertically');
        }
        const rasterImages = elements.filter(el => el.tagName === 'IMG').map(el => ({
          url: el.currentSrc, nativeWidth: el.naturalWidth, nativeHeight: el.naturalHeight,
          cssWidth: el.getBoundingClientRect().width, cssHeight: el.getBoundingClientRect().height,
          loaded: el.complete && el.naturalWidth > 0,
        }));
        if (rasterImages.some(el => !el.loaded)) clipped.push('unloaded image');
        return {count: 1, visible: !!node.getClientRects().length && getComputedStyle(node).visibility !== 'hidden',
          x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height,
          clipped, rasterImages, text: (node.innerText || '').slice(0, 30000)};
      })()`, returnByValue: true,
    });
    if (measured.exceptionDetails) throw new Error('Invalid selector or failed module measurement');
    moduleMeasurement = measured.result.value;
  }
  const captureParams = {
    format: 'png',
    fromSurface: true,
    captureBeyondViewport: Boolean(selector || (targetText && !targetViewport) || fullPage),
  };
  if (selector) {
    captureParams.clip = completeModuleClip(moduleMeasurement, metrics.cssContentSize);
  } else if (fullPage) {
    captureParams.clip = {
      x: 0,
      y: 0,
      width: metrics.cssContentSize.width,
      height: metrics.cssContentSize.height,
      scale: 1,
    };
  } else if (targetText && !targetViewport && Number.isFinite(scrollResult.result?.value?.absoluteTop)) {
    captureParams.clip = {
      x: 0,
      y: Math.max(0, scrollResult.result.value.absoluteTop - 70),
      width,
      height,
      scale: 1,
    };
  }
  const captureClip = captureParams.clip ?? {x: 0, y: scrollResult.result.value.scrollY ?? 0, width, height, scale: 1};
  checkRasterBudget(captureClip, dpr);
  const capture = await send('Page.captureScreenshot', captureParams);
  const pageInfo = await send('Runtime.evaluate', {
    expression: `({
      title: document.title,
      url: location.href,
      scrollY: window.scrollY,
      scrollHeight: document.documentElement.scrollHeight,
      bodyText: (document.body?.innerText || '').slice(0, 200000)
    })`,
    returnByValue: true,
  });
  const png = Buffer.from(capture.data, 'base64');
  const pixelWidth = png.readUInt32BE(16);
  const pixelHeight = png.readUInt32BE(20);
  if (Math.abs(pixelWidth - captureClip.width * dpr) > 2 || Math.abs(pixelHeight - captureClip.height * dpr) > 2) throw new Error('Browser screenshot dimensions do not match native DPR capture');
  await writeFile(output, png);
  await writeFile(
    `${output}.json`,
    JSON.stringify(
      {
        ...pageInfo.result.value,
        targetText,
        targetMatch: scrollResult.result.value,
        capturedAt: new Date().toISOString(),
        schemaVersion: 1,
        captureTool: 'capture_webpage_cdp.mjs',
        deviceScaleFactor: dpr,
        pageZoom,
        pageScale,
        postCaptureScale: 1,
        pixelWidth,
        pixelHeight,
        assetSha256: createHash('sha256').update(png).digest('hex'),
        selector,
        contentKind,
        captureClipCss: captureClip,
        moduleMeasurement,
      },
      null,
      2,
    ),
  );
  console.log(JSON.stringify({output, bytes: Buffer.byteLength(capture.data, 'base64'), ...scrollResult.result.value}));
  await send('Browser.close');
} finally {
  socket.close();
  await delay(500);
  if (browser.exitCode == null) browser.kill();
}
