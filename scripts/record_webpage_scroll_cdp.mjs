import {measureTarget,planScroll} from './reading_scroll.mjs';
import {pointerAss} from './interactive_demo_helpers.mjs';
import {spawn} from "node:child_process";
import {mkdir, writeFile, readFile} from "node:fs/promises";
import {createHash} from 'node:crypto';
import path from "node:path";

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
const outputDir = args.get("output-dir");
const targetText = args.get("target-text") ?? "";
const clickSelector=args.get("click-selector");
const trace = [];
let clicked = null;
let clickFrame = null;
const browserPath =
  args.get("browser") ??
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const profile =
  args.get("profile") ?? path.join(process.cwd(), "tmp", "cdp-record-profile");
const desktop = args.has("clip-width") || args.has("clip-x");
const width = Number(args.get("width") ?? (desktop ? 1600 : 360));
const height = Number(args.get("height") ?? (desktop || args.has("width") ? Math.round(width*3/8)*2 : 300));
const frameRate = Number(args.get("frame-rate") ?? 30);
const durationSeconds = Number(args.get("duration-seconds") ?? 7);
const requestedStart = args.has("start-y") ? Number(args.get("start-y")) : undefined;
const targetOffset = Number(args.get("target-offset") ?? Math.round(height*.32));
const port = Number(args.get("port") ?? 9360);
const timeoutMs = Number(args.get("timeout-ms") ?? 90000);
// Optional, backward-compatible: some publishers reject headless Chrome or need
// the machine's explicit proxy. Defaults keep the original headless/direct route.
const proxy = args.get("proxy");
const headed = args.get("headed") === "1";
const deviceScale = Number(args.get("device-scale") ?? (width<540 ? 3 : 1));
const hasColumnCrop = args.has("clip-x") || args.has("clip-width");
const clipX = hasColumnCrop ? Number(args.get("clip-x")) : 0;
const clipWidth = hasColumnCrop ? Number(args.get("clip-width")) : width;
const sourcePixelWidth = Math.round(width * deviceScale);
const sourcePixelHeight = Math.round(height * deviceScale);
const clipPixelX = Math.round(clipX * deviceScale);
const clipPixelWidth = Math.round((clipX + clipWidth) * deviceScale) - clipPixelX;
if (![width,height].every(n=>Number.isInteger(n)&&n>0) || !(deviceScale>=1 && deviceScale<=4)
    || !Number.isFinite(targetOffset) || clipPixelWidth%2 || sourcePixelHeight%2) {
  throw Error("视窗需正整数宽高、1–4 倍 DPR，输出视频宽高均为偶数。");
}
if (hasColumnCrop && (!Number.isInteger(clipX) || !Number.isInteger(clipWidth)
    || clipX < 0 || clipWidth < 2 || clipX + clipWidth > width
    || !Number.isInteger(clipPixelWidth) || clipPixelWidth < 2
    || clipPixelWidth % 2 || sourcePixelHeight % 2)) {
  throw new Error("Use --clip-x and --clip-width in CSS pixels within the real viewport. Encoded width and height must be even.");
}

if (!url || !outputDir || !targetText) {
  throw new Error(
    "Usage: --url URL --output-dir DIR --target-text TEXT [--duration-seconds 7] [--clip-x X --clip-width WIDTH]",
  );
}
const frameCount = Math.round(frameRate * durationSeconds);
if (!Number.isInteger(frameRate) || frameRate <= 0 || !Number.isFinite(frameCount) || frameCount < 2) {
  throw new Error("Provide a positive integer frame rate and a duration of at least two frames.");
}

await mkdir(outputDir, {recursive: true});
await mkdir(profile, {recursive: true});

const browser = spawn(
  browserPath,
  [
    ...(headed ? [] : ["--headless=new"]),
    "--no-sandbox",
    "--hide-scrollbars",
    "--no-first-run",
    "--no-default-browser-check",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${path.resolve(profile)}`,
    `--window-size=${width},${height}`,
    "--lang=en-US",
    ...(proxy ? [`--proxy-server=${proxy}`] : []),
    url,
  ],
  {stdio: "ignore",windowsHide:true},
);

const delay = (milliseconds) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds));
const deadline = Date.now() + timeoutMs;

let target;
while (Date.now() < deadline) {
  if (browser.exitCode != null) throw Error("Chrome 提前退出，请检查浏览器和录制专用 profile。");
  try {
    const response = await fetch(`http://127.0.0.1:${port}/json/list`);
    const tabs = await response.json();
    target = tabs.find(
      (item) => item.type === "page" && item.url !== "about:blank",
    );
    if (target?.webSocketDebuggerUrl) break;
  } catch {
    // Chrome is still starting.
  }
  await delay(250);
}

if (!target?.webSocketDebuggerUrl) {
  browser.kill();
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

const send = (method, params = {}) =>
  new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, {resolve, reject});
    socket.send(JSON.stringify({id, method, params}));
  });

const easeInOut = (value) => value * value * (3 - 2 * value);

try {
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: deviceScale,
    mobile: false,
  });

  let ready = false;
  while (Date.now() < deadline) {
    const state = await send("Runtime.evaluate", {
      expression: "document.readyState",
      returnByValue: true,
    });
    ready = state.result?.value === "complete";
    if (ready) break;
    await delay(250);
  }
  if (!ready) throw new Error("Page did not finish loading");
  await delay(1800);

  await send("Runtime.evaluate", {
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
      document.documentElement.style.scrollBehavior = 'auto';
      return true;
    })()`,
    awaitPromise: true,
    returnByValue: true,
  });

  await send("Runtime.evaluate", {expression:"Promise.race([document.fonts.ready.then(()=>true),new Promise(resolve=>setTimeout(()=>resolve(false),8000))])",awaitPromise:true});
  const targetExpression = `(${measureTarget.toString()})(${JSON.stringify(targetText)},${targetOffset},${JSON.stringify(args.get("target-selector")||"")})`;
  let targetInfo;
  const targetDeadline = Math.min(deadline, Date.now() + 15000);
  do {
    const targetResult = await send("Runtime.evaluate", {
      expression: targetExpression,
      returnByValue: true,
    });
    targetInfo = targetResult.result?.value;
    if (targetInfo?.found) break;
    await delay(500);
  } while (Date.now() < targetDeadline);
  if (!targetInfo?.found) {
    throw new Error(`Target text not found: ${targetText}`);
  }

  // Capture each intended scroll position after layout and paint. Browser or
  // network latency can slow capture without stretching frames in the video.
  const readingWindow = planScroll(targetInfo, {width,height,clipX,clipWidth,frameCount,
    frameRate,start:requestedStart,click:!!clickSelector});
  const {startY,beginFrame,settledFrame} = readingWindow;
  const recorded = [];
  for (let frame = 0; frame < frameCount; frame += 1) {
    const rawProgress = frame / (frameCount - 1);
    const atMs = frame * 1000 / frameRate;
    const travelProgress = Math.min(
      1,
      Math.max(0, (frame-beginFrame)/(settledFrame-beginFrame)),
    );
    const y = Math.round((startY + (targetInfo.targetY - startY) * easeInOut(travelProgress))*deviceScale)/deviceScale;
    if (frame === 0) {
      const x = clipX + Math.round(clipWidth * .96), y = Math.round(height * .67);
      await send('Input.dispatchMouseEvent', {type:'mouseMoved', x, y});
      trace.push({type:'mouseMoved', x, y, atMs});
    }
    if (!clicked) {
      await send('Runtime.evaluate', {expression:`window.scrollTo({top:${y},behavior:'instant'})`,returnByValue:true});
    }
    if (clickSelector && !clicked && rawProgress >= .88) {
      const located=await send('Runtime.evaluate',{expression:`(()=>{const n=document.querySelector(${JSON.stringify(clickSelector)});if(!n)return null;const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,text:n.innerText,href:n.href};})()`,returnByValue:true});
      const point=located.result?.value;
      if (!point || point.x<clipX || point.y<0 || point.x>=clipX+clipWidth || point.y>=height) {
        throw new Error('Choose a target text/offset with the requested control already visible at the end of the smooth scroll.');
      }
      await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:point.x,y:point.y});
      await send('Input.dispatchMouseEvent',{type:'mousePressed',x:point.x,y:point.y,button:'left',clickCount:1});
      trace.push({type:'mousePressed',x:point.x,y:point.y,atMs});
      await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:point.x,y:point.y,button:'left',clickCount:1});
      clicked=point;
      clickFrame=frame;
      await delay(1200);
    }
    const painted = await send('Runtime.evaluate', {
      expression:'new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(window.scrollY))))',
      awaitPromise:true, returnByValue:true,
    });
    const actualY = painted.result?.value;
    if (!Number.isFinite(actualY) || (!clicked && Math.abs(actualY - y) > 1)) {
      throw new Error(`The page did not reach the requested scroll position on frame ${frame} (${actualY} / ${y}).`);
    }
    if (!clicked && (frame===settledFrame || frame===frameCount-1 ||
        (clickSelector && (frame+1)/(frameCount-1)>=.88))) {
      const checked = (await send("Runtime.evaluate",{expression:targetExpression,returnByValue:true})).result?.value;
      if (!checked?.visible || Math.abs(checked.absoluteTop-targetInfo.absoluteTop)>1 ||
          ["x","width","height","glyphCss"].some(k=>Math.abs(checked[k]-targetInfo[k])>.5)) {
        throw Error("停稳时原文被遮挡或页面布局漂移。检查弹窗、吸顶栏和懒加载，调整 --target-offset。");
      }
      readingWindow.visibleThroughFrame = frame;
    }
    const shot = await send('Page.captureScreenshot', {format:'png',fromSurface:true});
    const file = `frame-${String(frame).padStart(5,'0')}.png`;
    await writeFile(path.join(outputDir,file), Buffer.from(shot.data,'base64'));
    recorded.push({file, atMs, scrollY:actualY});
  }
  const elapsedMs = frameCount * 1000 / frameRate;
  await writeFile(path.join(outputDir,'captured-frames.json'),JSON.stringify(recorded,null,2)+'\n');
  const ass=pointerAss(trace,{x:0,y:0,width:Math.round(width*deviceScale),height:Math.round(height*deviceScale)},{x:deviceScale,y:deviceScale},elapsedMs,0);
  await writeFile(path.join(outputDir,'pointer.ass'),ass.replaceAll('\\an7\\pos','\\fscx230\\fscy230\\an7\\pos'));
  const output=path.resolve(outputDir,'source-page.mp4');
  const filter = hasColumnCrop
    ? `ass=pointer.ass,crop=${clipPixelWidth}:${sourcePixelHeight}:${clipPixelX}:0:exact=1`
    : 'ass=pointer.ass';
  await new Promise((resolve, reject) => {
    const encoder = spawn('C:/AIProgram/bin/ffmpeg.exe', [
      '-v', 'error', '-y', '-framerate', String(frameRate), '-i', 'frame-%05d.png',
      '-frames:v', String(frameCount), '-vf', filter, '-c:v', 'libx264', '-crf', '18',
      '-pix_fmt', 'yuv420p', '-movflags', '+faststart', output,
    ], {cwd: outputDir, windowsHide: true, stdio: ['ignore', 'ignore', 'pipe']});
    let stderr = '';
    encoder.stderr.on('data', data => { stderr += data; });
    encoder.on('error', reject);
    encoder.on('exit', code => code === 0 ? resolve() : reject(new Error(stderr)));
  });
  const finalUrl=(await send('Runtime.evaluate',{expression:'location.href',returnByValue:true})).result.value;
  const metadata = {status:'recorded',sourceUrl:url,finalUrl,sha256:createHash('sha256').update(await readFile(output)).digest('hex'),
    captureMethod:'screen-recording',recordingMethod:'browser-scroll-fixed-frame-capture',footageType:'webpage-scroll',
    capturedFrameCount:frameCount,actions:[{type:'scroll',fromY:startY,toY:targetInfo.targetY},...(clicked?[{type:'click',...clicked}]:[])],
    sourceTextRewritten:false,sourceGraphicsRecreated:false,actualDurationMs:elapsedMs,output,click:clicked,pointerTrace:trace,
    frameTimesMs:recorded.map(frame=>frame.atMs),scrollPositions:recorded.map(frame=>frame.scrollY),clickFrame,
    url,
    targetText, readingWindow, deviceScale,
    width,
    height,
    ...(hasColumnCrop ? {viewportCrop: {x: clipPixelX, y: 0, width: clipPixelWidth, height: sourcePixelHeight,
                                       sourceWidth: sourcePixelWidth, sourceHeight: sourcePixelHeight}} : {}),
    frameRate,
    durationSeconds,
    frameCount,
    startY,
    endY: targetInfo.targetY,
    targetMatch: targetInfo.text,
    capturedAt: new Date().toISOString(),
  };
  await writeFile(
    path.join(outputDir, "recording.json"),
    `${JSON.stringify(metadata, null, 2)}\n`,
  );
  console.log(JSON.stringify({status:metadata.status,output,receipt:path.join(outputDir,'recording.json'),sha256:metadata.sha256,actualDurationMs:elapsedMs,clicked:!!clicked,finalUrl}));
  await send("Browser.close");
} finally {
  socket.close();
  await delay(500);
  if (browser.exitCode == null) browser.kill();
}
