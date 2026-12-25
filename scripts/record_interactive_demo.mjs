// Record a real, public web demo. Inputs operate the original DOM; no text,
// graphic or animation is recreated. Screencast timestamps preserve real time.
import {spawn} from 'node:child_process';
import {mkdir, readFile, writeFile, access} from 'node:fs/promises';
import path from 'node:path';
import {createHash, randomUUID} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dragPoints, pointerAss} from './interactive_demo_helpers.mjs';

const args = new Map();
for (let i = 2; i < process.argv.length; i += 2) {
  if (!process.argv[i]?.startsWith('--') || process.argv[i + 1] == null)
    throw new Error('Use --plan FILE --output FILE [--inspect true]');
  args.set(process.argv[i].slice(2), process.argv[i + 1]);
}
const plan = JSON.parse((await readFile(args.get('plan'), 'utf8')).replace(/^\uFEFF/, ''));
const source = new URL(plan.url);
if (!['https:', 'http:'].includes(source.protocol) && !(source.protocol==='file:' && plan.sourceArchiveReceipt))
  throw new Error('Use the observed public HTTP(S) demo URL, or a verified local answer archive.');
const output = path.resolve(args.get('output'));
try { await access(output); throw new Error(`Output exists: ${output}`); }
catch (e) { if (e.code !== 'ENOENT') throw e; }
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let runtime = {};
try { runtime = JSON.parse(await readFile(path.join(root, 'runtime.paths.json'), 'utf8')); } catch {}
const chromePath = args.get('browser') || runtime.chromeExecutable || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ffmpeg = args.get('ffmpeg') || runtime.ffmpegExecutable || 'C:/AIProgram/bin/ffmpeg.exe';
const ffprobe = args.get('ffprobe') || runtime.ffprobeExecutable || 'C:/AIProgram/bin/ffprobe.exe';
const inspect = args.get('inspect') === 'true';
const headful = args.get('headful') === 'true';
const width = plan.viewport?.width || 1400;
const height = plan.viewport?.height || 1000;
const dpr = plan.viewport?.dpr || 2;
const browserScale = plan.browserScale || 1;
const durationMs = plan.durationMs || 12000;
if (![width, height, dpr, durationMs].every(Number.isFinite) || width < 640 || height < 480 ||
    dpr < 1 || dpr > 3 || !Number.isFinite(browserScale) || browserScale < 1 || browserScale > 3 || durationMs < 2000 || durationMs > 60000)
  throw new Error('Invalid viewport/DPR/duration; use a 2–60 second coherent demonstration.');
const dir = output + '.capture';
await mkdir(dir, {recursive: true});
const receiptPath = output + '.receipt.json';
const receipt = {schemaVersion: 1, status: 'started', sourceUrl: plan.url,
  captureMethod: 'screen-recording', footageType: 'demo', plan,
  startedAt: new Date().toISOString(), actions: [], qualityReview: 'needs-review',
  note: 'Actual public web demo recording; not a publisher-uploaded original video. No page text, artwork or animation was replaced. Inspect motion and final phone-size presentation.'};
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
let socket, nextId = 0, stderr = '', recording = false, recorded = [], pendingWrites = [];
let screenshotCaptureEnabled=false,screenshotCapturePromise=null;
const waiters = new Map();
const readyTimeoutMs = plan.readyTimeoutMs ?? 45000;
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++nextId;
  const timer = setTimeout(() => { waiters.delete(id); reject(new Error(`${method} timed out`)); }, 20000);
  waiters.set(id, {resolve, reject, timer});
  socket.send(JSON.stringify({id, method, params}));
});
const evaluate = async expression => {
  const r = await send('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true});
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ': ' + (r.exceptionDetails.exception?.description || ''));
  return r.result?.value;
};
const run = (cmd, argv, cwd) => new Promise((resolve, reject) => {
  const p = spawn(cmd, argv, {windowsHide: true, cwd});
  let text = '';
  p.stdout.on('data', d => { text += d; });
  p.stderr.on('data', d => { text += d; });
  p.on('error', reject);
  p.on('exit', code => code === 0 ? resolve(text) : reject(new Error(`${path.basename(cmd)} failed: ${text.slice(-2000)}`)));
});
const sha = async p => createHash('sha256').update(await readFile(p)).digest('hex');
try {
if (!Number.isFinite(readyTimeoutMs) || readyTimeoutMs < 5000 || readyTimeoutMs > 90000)
  throw new Error('readyTimeoutMs must be 5000–90000. Retry only after a concrete route or plan change.');
if (plan.sourceArchiveReceipt) {
  const archive=JSON.parse(await readFile(path.resolve(plan.sourceArchiveReceipt),'utf8'));
  if (plan.footageType !== 'answer-scroll' || archive.status !== 'archived' || archive.allowedUse !== 'answer-scroll' ||
      archive.demonstratesFunction !== false || archive.sourceTextRewritten !== false || archive.sourceGraphicsRecreated !== false ||
      await sha(archive.archiveFile) !== archive.archiveSha256 || await sha(archive.sourceSnapshotFile) !== archive.sourceSnapshotSha256)
    throw new Error('An answer archive needs intact source DOM/CSS/media provenance; it cannot represent functional input.');
  if (source.protocol==='file:' && path.resolve(fileURLToPath(source)) !== path.resolve(archive.archiveFile))
    throw new Error('The actual local page differs from the source-bound answer archive.');
  if (archive.sourceModuleComplete !== true)
    throw new Error('The archived source must contain one complete observed answer module.');
  const archiveDir=path.dirname(path.resolve(archive.archiveFile));
  for (const resource of archive.resources || []) {
    const file=path.resolve(archiveDir,resource.file);
    if (!file.startsWith(archiveDir+path.sep) || await sha(file)!==resource.sha256)
      throw new Error('An original archive image/font changed. Repair only the source capture.');
  }
  receipt.sourceUrl=archive.sourceUrl;receipt.recordedFromUrl=plan.url;
  receipt.sourceArchive={receiptFile:path.resolve(plan.sourceArchiveReceipt),receiptSha256:await sha(path.resolve(plan.sourceArchiveReceipt)),
    sourceSnapshotFile:archive.sourceSnapshotFile,sourceSnapshotSha256:archive.sourceSnapshotSha256,
    archiveFile:archive.archiveFile,archiveSha256:archive.archiveSha256,demonstratesFunction:false};
}
} catch (e) {
  receipt.status='failed';receipt.stage='preflight';receipt.error=String(e.message || e);
  receipt.finishedAt=new Date().toISOString();
  await writeFile(receiptPath,JSON.stringify(receipt,null,2)+'\n');
  console.log(JSON.stringify({status:receipt.status,receipt:receiptPath,error:receipt.error}));
  process.exit(1);
}
const deadline = Date.now() + readyTimeoutMs;
const chrome = spawn(chromePath, [headful ? '--window-position=-32000,-32000' : '--headless=new', '--no-first-run', '--no-default-browser-check',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
  '--hide-scrollbars', '--remote-debugging-port=0', '--remote-debugging-address=127.0.0.1',
  `--user-data-dir=${args.get('profile') ? path.resolve(args.get('profile')) : path.join(dir, 'chrome-' + randomUUID())}`,
  `--window-size=${width},${height}`, '--lang=zh-CN', plan.url], {stdio: ['ignore','ignore','pipe'], windowsHide: true});
let browserSpawnError;
chrome.on('error',e=>{browserSpawnError=e;});
chrome.stderr.on('data', data => { stderr = (stderr + data.toString()).slice(-12000); });
let selector = plan.moduleSelector;
const rectFor = async sel => evaluate(`(() => {
  const matches = [...document.querySelectorAll(${JSON.stringify(sel)})].filter(e =>
    e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().height > 0 && !e.closest('[inert],[aria-hidden="true"]'));
  if (matches.length !== 1) throw new Error('Selector must match one visible, non-inert element: ' + matches.length +
    '; target=' + ${JSON.stringify(sel)} + '; observed=' + JSON.stringify([...document.querySelectorAll(${JSON.stringify(sel)})].map(e=>({
      width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height,hidden:!!e.closest('[inert],[aria-hidden="true"]')}))));
  const e = matches[0], r = e.getBoundingClientRect(), v=visualViewport;
  return {x:(r.x-v.offsetLeft)*v.scale, y:(r.y-v.offsetTop)*v.scale, width:r.width*v.scale, height:r.height*v.scale,
    cssRect:{x:r.x,y:r.y,width:r.width,height:r.height},pageScale:v.scale,
    pageRect:{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height},
    text:(e.innerText||'').slice(0,200),
    value:e.value ?? null, min:e.min ?? null, max:e.max ?? null,
    scrollTop:e.scrollTop,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight};
})()`);
// Scroll-timeline components can exist but remain inert until their final
// stage. Use the observed container geometry, not a guessed section heading.
const activateScrollDemo = async () => {
  if (!plan.scrollActivation) return;
  const activation = plan.scrollActivation;
  if (typeof activation.containerSelector !== 'string' || !Number.isFinite(activation.progress) ||
      activation.progress < 0 || activation.progress > 1 || typeof activation.stageSelector !== 'string')
    throw new Error('scrollActivation needs observed container/stage selectors and progress 0–1.');
  const mountedDeadline = Math.min(deadline, Date.now()+25000);
  while (Date.now()<mountedDeadline && !await evaluate(`Boolean(document.querySelector(${JSON.stringify(activation.containerSelector)}))`))
    await delay(250);
  const geometry = await evaluate(`(() => {
    const all = [...document.querySelectorAll(${JSON.stringify(activation.containerSelector)})]
      .filter(e => e.getBoundingClientRect().width > 0 && !e.closest('[inert]'));
    if (all.length !== 1) throw new Error('Observed scroll container must be unique: '+all.length);
    const r=all[0].getBoundingClientRect();
    const sticky=all[0].querySelector(${JSON.stringify(activation.stickySelector || '[class*="sticky"]')});
    if (!sticky) throw new Error('Observed sticky component is missing.');
    return {top:r.top+scrollY,height:r.height,stickyHeight:sticky.getBoundingClientRect().height,scrollY};
  })()`);
  const target = geometry.top + (geometry.height-geometry.stickyHeight)*activation.progress - (activation.topInset ?? 48);
  await send('Input.dispatchMouseEvent', {type:'mouseWheel',x:width*.8,y:height*.7,deltaX:0,deltaY:target-geometry.scrollY});
  const activeEnd=Math.min(deadline,Date.now()+8000);
  let active=false;
  while (Date.now()<activeEnd) {
    active = await evaluate(`(() => {
    const e=document.querySelector(${JSON.stringify(activation.stageSelector)});
    return Boolean(e && !e.closest('[inert],[aria-hidden="true"]') && e.getBoundingClientRect().width>0);
    })()`);
    if (active) break;
    await delay(250);
  }
  receipt.scrollActivation={...activation,targetScrollY:target,active,
    actual:await evaluate(`({scrollY,viewportHeight:innerHeight,stage:document.querySelector('[data-ui-timeline-chat-stage]')?.getAttribute('data-ui-timeline-chat-stage')})`)};
  if (!active) throw new Error('The real scroll-controlled demo did not enter its interactive stage. Inspect the actual stage and container before retrying.');
};
try {
  let endpoint;
  while (Date.now() < deadline) {
    if (browserSpawnError) throw browserSpawnError;
    endpoint = /DevTools listening on (ws:\/\/[^\s]+)/.exec(stderr)?.[1];
    if (endpoint) break;
    if (chrome.exitCode != null) throw new Error('Chrome exited before exposing its isolated debugger.');
    await delay(100);
  }
  if (!endpoint) { receipt.browserStartupDiagnostic=stderr; throw new Error('Chrome startup timed out. Inspect the isolated profile path/process and browserStartupDiagnostic before retrying.'); }
  const tabs = await (await fetch(`http://127.0.0.1:${new URL(endpoint).port}/json/list`)).json();
  const tab = tabs.find(t => t.type === 'page');
  if (!tab?.webSocketDebuggerUrl) throw new Error('No isolated capture tab.');
  socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, {once:true}); socket.addEventListener('error', reject, {once:true}); });
  socket.addEventListener('message', event => {
    const m = JSON.parse(event.data);
    if (m.method === 'Runtime.exceptionThrown' || (m.method === 'Log.entryAdded' && m.params.entry.level === 'error')) {
      receipt.pageErrors ||= [];
      receipt.pageErrors.push(m.params); receipt.pageErrors=receipt.pageErrors.slice(-12);
    }
    if (m.id && waiters.has(m.id)) {
      const p = waiters.get(m.id); waiters.delete(m.id); clearTimeout(p.timer);
      if (m.error) p.reject(new Error(m.error.message)); else p.resolve(m.result);
    }
    if (m.method === 'Page.screencastFrame') {
      // Always acknowledge promptly. Static holds use their true elapsed length.
      send('Page.screencastFrameAck', {sessionId:m.params.sessionId}).catch(() => {});
      if (!recording) return;
      const file = `frame-${String(recorded.length).padStart(5, '0')}.jpg`;
      recorded.push({file, timestamp:m.params.metadata.timestamp, metadata:m.params.metadata});
      pendingWrites.push(writeFile(path.join(dir, file), Buffer.from(m.params.data, 'base64')));
    }
  });
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Emulation.setDeviceMetricsOverride', {width,height,deviceScaleFactor:dpr,mobile:false});
  let loaded = false;
  while (Date.now() < deadline) {
    if (await evaluate(`location.hostname === ${JSON.stringify(source.hostname)} && document.readyState === 'complete' && Boolean(document.body) && document.title.length>0 && !location.search.includes('__cf_chl') && !document.title.includes('Just a moment') && !document.title.includes('请稍候')`)) { loaded=true; break; }
    await delay(250);
  }
  receipt.page = await evaluate("({url:location.href,title:document.title})");
  if (!loaded) throw new Error(`Page not available within the bounded attempt: ${receipt.page.title}. No challenge was solved or bypassed.`);
  if (plan.readyStyle) {
    const readyEnd=Math.min(deadline,Date.now()+25000);
    let styled=false;
    while (Date.now()<readyEnd) {
      styled=await evaluate(`(() => {const e=document.querySelector(${JSON.stringify(plan.readySelector)});
        return !!e && Object.entries(${JSON.stringify(plan.readyStyle)}).every(([k,v])=>getComputedStyle(e)[k]===v);})()`);
      if (styled) break;
      await delay(250);
    }
    receipt.stylesReady=styled;
    if (!styled) throw new Error('The original page styles did not load; an unstyled layout cannot be used as source footage.');
  }
  // Set the final browser layout before selecting a native tab. A later zoom
  // can remount responsive widgets and reset their selected example.
  if (browserScale !== 1) {
    await evaluate(`document.documentElement.style.zoom = ${JSON.stringify(browserScale)}`);
    await delay(plan.settleMs ?? 1500);
  }
  const dom = await evaluate(`({
    iframes:[...document.querySelectorAll('iframe')].map(e=>({title:e.title,src:e.src})),
    videos:[...document.querySelectorAll('video')].map(e=>({src:e.currentSrc||e.src,poster:e.poster})),
    modules:[...document.querySelectorAll('h1,h2,h3,input[type="range"]')].filter(e=>!e.closest('[inert],[aria-hidden="true"]')).map(e=>({text:(e.innerText||'').slice(0,90),aria:e.getAttribute('aria-label'),id:e.id,parents:[e.parentElement,e.parentElement?.parentElement].filter(Boolean).map(n=>({tag:n.tagName,id:n.id,class:n.className}))})).slice(0,70),
    controls:[...document.querySelectorAll('button,input,[role="tab"]')].filter(e=>!e.closest('[inert],[aria-hidden="true"]')).map(e=>({
      tag:e.tagName,id:e.id,role:e.getAttribute('role'),type:e.getAttribute('type'),aria:e.getAttribute('aria-label'),
      text:(e.innerText||e.textContent||'').trim().slice(0,90)})).slice(0,150)
  })`);
  receipt.discovery = dom;
  await writeFile(path.join(dir, 'discovery.json'), JSON.stringify({page:receipt.page,...dom},null,2)+'\n');
  // Preserve the observed DOM to discover native media and exact container
  // selectors without repeatedly opening the whole publication.
  await writeFile(path.join(dir, 'observed-page.html'), await evaluate('document.documentElement.outerHTML'));
  if (plan.scrollActivation) {
    await activateScrollDemo();
  } else if (plan.revealText) {
    // Some official demos are genuinely lazy-loaded. Scroll to the observed
    // neighbouring heading first; do not wait forever for an unmounted slider.
    const anchor = await send('Runtime.evaluate', {expression:`[...document.querySelectorAll('h1,h2,h3,p')].find(e => (e.innerText||'').replace(/\\s+/g,' ').includes(${JSON.stringify(plan.revealText)}))`});
    if (!anchor.result?.objectId) throw new Error('Observed demo reveal heading was not found.');
    await send('DOM.scrollIntoViewIfNeeded', {objectId:anchor.result.objectId});
    await delay(2000);
  }
  receipt.preparationActions=[];
  for (const preparation of plan.prepareClicks || []) {
    const sel=typeof preparation==='string'?preparation:preparation.selector;
    const object=await send('Runtime.evaluate',{expression:`document.querySelector(${JSON.stringify(sel)})`});
    if (!object.result?.objectId) throw new Error('Observed preparation control is missing: '+sel);
    await send('DOM.scrollIntoViewIfNeeded',{objectId:object.result.objectId});
    const r=await rectFor(sel), x=r.x+r.width/2,y=r.y+r.height/2;
    await send('Input.dispatchMouseEvent',{type:'mousePressed',x,y,button:'left',clickCount:1});
    await send('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button:'left',clickCount:1});
    receipt.preparationActions.push({type:'click',selector:sel,before:r,at:new Date().toISOString()});
    await delay(plan.settleMs ?? 1500);
    if (preparation.expectAttribute) {
      const expectedEnd=Math.min(deadline,Date.now()+10000);
      let confirmed=false;
      while (Date.now()<expectedEnd) {
        confirmed=await evaluate(`document.querySelector(${JSON.stringify(sel)})?.getAttribute(${JSON.stringify(preparation.expectAttribute)})===${JSON.stringify(preparation.expectValue)}`);
        if (confirmed) break;
        await delay(250);
      }
      if (!confirmed) throw new Error('The observed tab did not switch; wait for native hydration/style readiness and inspect the actual state.');
    }
  }
  if ((plan.prepareClicks || []).length || plan.scrollActivation)
    await writeFile(path.join(dir,'prepared-page.html'),await evaluate('document.documentElement.outerHTML'));
  if (selector) {
    while (Date.now() < deadline && !await evaluate(`Boolean(document.querySelector(${JSON.stringify(selector)}))`)) await delay(250);
    const object = await send('Runtime.evaluate', {expression:`document.querySelector(${JSON.stringify(selector)})`});
    if (!object.result?.objectId) throw new Error('Observed module selector was not found.');
    // Match the project's existing webpage capture zoom: reflow/render the
    // genuine DOM at a larger browser size, never enlarge a captured bitmap.
    // Unlike pinch zoom this keeps all controls inside the visual viewport.
    await send('DOM.scrollIntoViewIfNeeded', {objectId:object.result.objectId});
    // A real scroll-controlled official demo may settle after entering view.
    await delay(plan.settleMs ?? 2000);
  }
  const screenshot = await send('Page.captureScreenshot', {format:'png',fromSurface:true,captureBeyondViewport:false});
  const overview = path.join(dir, 'overview.png');
  await writeFile(overview, Buffer.from(screenshot.data,'base64'));
  receipt.overview = {file:overview,sha256:await sha(overview)};
  if (inspect) {
    receipt.status = 'inspected';
    receipt.moduleRect = selector ? await rectFor(selector) : null;
    if (receipt.moduleRect) {
      const r=receipt.moduleRect;
      if (r.x<0 || r.y<0 || r.x+r.width>width+1 || r.y+r.height>height+1)
        throw new Error('Complete inspected module is outside the viewport. Increase the viewport without clipping its controls.');
      const probe=JSON.parse(await run(ffprobe,['-v','error','-show_entries','stream=width,height','-of','json',overview]));
      const sx=probe.streams[0].width/width,sy=probe.streams[0].height/height;
      const crop={x:Math.floor(r.x*sx),y:Math.floor(r.y*sy),width:Math.floor(r.width*sx),height:Math.floor(r.height*sy)};
      const file=path.join(dir,'module.png');
      await run(ffmpeg,['-v','error','-i',overview,'-vf',`crop=${crop.width}:${crop.height}:${crop.x}:${crop.y}`,'-frames:v','1','-n',file]);
      receipt.moduleCapture={file,sha256:await sha(file),rect:r,cropPixels:crop,sourceViewportFile:overview};
    }
  } else {
    if (!selector) throw new Error('Recording needs an observed moduleSelector retaining the actual demonstration and controls.');
    for (const action of plan.actions || []) {
      if (!Number.isFinite(action.atMs) || action.atMs < 0 || action.atMs >= durationMs)
        throw new Error('Action timing must stay within the real recording.');
      if (!['click','drag','press','scroll'].includes(action.type)) throw new Error('Only real click, drag, press and scroll inputs are supported.');
      if (action.type === 'scroll' && (!Number.isFinite(action.deltaY) || !Number.isFinite(action.durationMs ?? 1500) ||
          (action.durationMs ?? 1500) < 100 || action.atMs+(action.durationMs ?? 1500) > durationMs))
        throw new Error('Scroll needs a finite deltaY and must fit inside the recording.');
      if (action.type === 'drag' && (!Number.isFinite(action.durationMs ?? 1500) || (action.durationMs ?? 1500) < 100 || action.atMs+(action.durationMs ?? 1500) > durationMs))
        throw new Error('A real drag must fit inside the planned recording, with time to show the result.');
    }
    let rect = await rectFor(selector);
    await writeFile(path.join(dir,'settled-page.html'),await evaluate('document.documentElement.outerHTML'));
    receipt.recordingTargets=await evaluate(`(() => {const e=document.querySelector(${JSON.stringify(selector)});
      return [...e.querySelectorAll('[role="region"],input,button')].map(n=>({tag:n.tagName,class:n.className,
        aria:n.getAttribute('aria-label'),text:(n.textContent||'').slice(0,80),width:n.getBoundingClientRect().width,height:n.getBoundingClientRect().height}));})()`);
    const pad = plan.padding ?? 12;
    const clip = {x:Math.max(0,Math.floor(rect.x-pad)),y:Math.max(0,Math.floor(rect.y-pad)),
      width:Math.ceil(rect.width+2*pad),height:Math.ceil(rect.height+2*pad)};
    receipt.moduleRect = rect; receipt.clipCss = clip;
    if (clip.x+clip.width > width+1 || clip.y+clip.height > height+1)
      throw new Error('Complete module is not inside the viewport. Increase viewport or select a complete relevant submodule; never crop off controls.');
    receipt.moduleRect = rect; receipt.clipCss = clip; receipt.deviceScaleFactor = dpr; receipt.browserScale=browserScale;
    const screenshotSequence=plan.captureMode==='screenshot-sequence';
    if (plan.captureMode && !['screencast','screenshot-sequence'].includes(plan.captureMode))
      throw new Error('captureMode must be screencast or screenshot-sequence.');
    recording = true;
    if (!screenshotSequence)
      await send('Page.startScreencast', {format:'jpeg',quality:98,maxWidth:Math.round(width*dpr),maxHeight:Math.round(height*dpr),everyNthFrame:1});
    const began = Date.now();
    screenshotCaptureEnabled=screenshotSequence;
    const capturePromise=screenshotSequence ? (async () => {
      while (screenshotCaptureEnabled) {
        const captureStartedAtMs=Date.now();
        const shot=await send('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});
        const captureCompletedAtMs=Date.now(),file=`frame-${String(recorded.length).padStart(5,'0')}.png`;
        recorded.push({file,timestamp:captureCompletedAtMs/1000,
          metadata:{captureStartedAtMs,captureCompletedAtMs,timingSource:'actual-native-screenshot-completion'}});
        pendingWrites.push(writeFile(path.join(dir,file),Buffer.from(shot.data,'base64')));
        await delay(Math.max(0,33-(Date.now()-captureStartedAtMs)));
      }
    })() : null;
    screenshotCapturePromise=capturePromise;
    if (capturePromise) capturePromise.catch(()=>{});
    const pointerTrace = [];
    const mouse = async event => {
      await send('Input.dispatchMouseEvent', event);
      pointerTrace.push({...event,atMs:Date.now()-began});
    };
    let snapshotIndex=0;
    const moduleSnapshot = async () => {
      const r=await rectFor(selector);
      // A clipped Page.captureScreenshot can resize the layout viewport in some
      // Chrome versions and unmount responsive panels. Capture the current
      // viewport, then crop its actual pixels without altering the source page.
      const shot=await send('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});
      const bytes=Buffer.from(shot.data,'base64'),sx=bytes.readUInt32BE(16)/width,sy=bytes.readUInt32BE(20)/height;
      const prefix=path.join(dir,`snapshot-${snapshotIndex++}`),raw=prefix+'-viewport.png',cropped=prefix+'-module.png';
      await writeFile(raw,bytes);
      await run(ffmpeg,['-v','error','-i',raw,'-vf',`crop=${Math.floor(r.width*sx)}:${Math.floor(r.height*sy)}:${Math.floor(r.x*sx)}:${Math.floor(r.y*sy)}`,
        '-frames:v','1','-n',cropped]);
      return sha(cropped);
    };
    for (const a of [...(plan.actions || [])].sort((a,b)=>a.atMs-b.atMs)) {
      await delay(Math.max(0,began+a.atMs-Date.now()));
      const r = await rectFor(a.selector);
      const x = r.x+r.width/2, y = r.y+r.height/2;
      if (x < 0 || y < 0 || x > width || y > height) throw new Error('Action target is outside the visible viewport.');
      const actual = {type:a.type,selector:a.selector,atMs:Date.now()-began,before:r};
      actual.moduleBeforeSha256=await moduleSnapshot();
      if (a.type === 'click') {
        await mouse({type:'mouseMoved',x,y});
        await mouse({type:'mousePressed',x,y,button:'left',clickCount:1});
        await mouse({type:'mouseReleased',x,y,button:'left',clickCount:1});
      } else if (a.type === 'drag') {
        const [start,end]=dragPoints(r,a);
        await mouse({type:'mouseMoved',...start});
        await mouse({type:'mousePressed',...start,button:'left',clickCount:1});
        const travelMs = a.durationMs || 1500, travelStart=Date.now(), steps=Math.max(2,Math.round(travelMs/33));
        for (let i=1;i<=steps;i++) {
          await delay(Math.max(0,travelStart+travelMs*i/steps-Date.now()));
          await mouse({type:'mouseMoved',x:start.x+(end.x-start.x)*i/steps,y:start.y+(end.y-start.y)*i/steps,button:'left',buttons:1});
        }
        await mouse({type:'mouseReleased',...end,button:'left',clickCount:1});
      } else if (a.type === 'scroll') {
        if (r.scrollHeight <= r.clientHeight) throw new Error('Observed target is not a scrollable answer container.');
        const travelMs=a.durationMs || 1500, travelStart=Date.now(), steps=Math.max(2,Math.round(travelMs/33));
        for (let i=1;i<=steps;i++) {
          await delay(Math.max(0,travelStart+travelMs*i/steps-Date.now()));
          await mouse({type:'mouseWheel',x,y,deltaX:0,deltaY:a.deltaY/steps});
        }
      } else {
        const keys={Home:36,End:35,ArrowRight:39,ArrowLeft:37,ArrowUp:38,ArrowDown:40,Enter:13};
        if (!keys[a.key]) throw new Error('Unsupported navigation key.');
        await mouse({type:'mouseMoved',x,y});
        await mouse({type:'mousePressed',x,y,button:'left',clickCount:1});
        await mouse({type:'mouseReleased',x,y,button:'left',clickCount:1});
        await send('Input.dispatchKeyEvent',{type:'keyDown',key:a.key,windowsVirtualKeyCode:keys[a.key]});
        await send('Input.dispatchKeyEvent',{type:'keyUp',key:a.key,windowsVirtualKeyCode:keys[a.key]});
      }
      actual.after = await rectFor(a.selector);
      if (a.type === 'scroll') {
        actual.scrollDelta=actual.after.scrollTop-actual.before.scrollTop;
        if (Math.abs(actual.scrollDelta)<2) throw new Error('Wheel inputs did not move the actual answer container.');
      }
      await delay(180);
      actual.moduleAfterSha256=await moduleSnapshot();
      actual.moduleChanged=actual.moduleBeforeSha256!==actual.moduleAfterSha256;
      actual.completedAtMs = Date.now()-began; receipt.actions.push(actual);
    }
    await delay(Math.max(0,began+durationMs-Date.now()));
    screenshotCaptureEnabled=false;
    if (capturePromise) await capturePromise;
    else await send('Page.stopScreencast');
    const elapsedMs=Date.now()-began;
    recording=false;
    await Promise.all(pendingWrites);
    await writeFile(path.join(dir,'raw-frames.json'),JSON.stringify(recorded,null,2)+'\n');
    if (recorded.length < 2 || !receipt.actions.length) throw new Error('No actual changing frames/interaction captured.');
    if (!receipt.actions.some(a=>a.moduleChanged)) throw new Error('Inputs did not change the real module; inspect activation/controls, do not approve a static recording.');
    if (!recorded.every(f=>Number.isFinite(f.timestamp))) throw new Error('Browser screencast omitted real timestamps.');
    // JPEG encoding/capture acknowledgements can deliver the same presentation
    // timestamp more than once or return frames out of arrival order. Use the
    // measured source timestamps, retaining the final raster for each instant.
    const uniqueFrames=new Map(recorded.map(f=>[f.timestamp,f]));
    receipt.frameTiming={rawFrameCount:recorded.length,duplicateTimestampCount:recorded.length-uniqueFrames.size,
      orderedBy:screenshotSequence?'actual-native-screenshot-completion':'actual-browser-presentation-timestamp',
      captureMode:screenshotSequence?'screenshot-sequence':'screencast',
      rawFramesFile:path.join(dir,'raw-frames.json')};
    recorded=[...uniqueFrames.values()].sort((a,b)=>a.timestamp-b.timestamp);
    if (recorded.length<2) throw new Error('No distinct source presentation timestamps captured.');
    const first = recorded[0].timestamp;
    let concat = '';
    for (let i=0;i<recorded.length;i++) {
      const dt = i+1 < recorded.length ? recorded[i+1].timestamp-recorded[i].timestamp :
        Math.max(0.001,elapsedMs/1000-(recorded[i].timestamp-first));
      if (!(dt > 0)) throw new Error('Non-increasing browser frame timestamps.');
      // Image demuxers otherwise quantize each duration to their default 25fps
      // timebase, losing real time across many short browser frames.
      concat += `file '${recorded[i].file}'\noption framerate 1000000\nduration ${dt.toFixed(6)}\n`;
    }
    concat += `file '${recorded.at(-1).file}'\noption framerate 1000000\n`;
    await writeFile(path.join(dir,'frames.ffconcat'),concat);
    await writeFile(path.join(dir,'frames.json'),JSON.stringify(recorded,null,2)+'\n');
    // Inspect actual raster dimensions; device metadata and DPI differ by browser.
    const frameProbe=JSON.parse(await run(ffprobe,['-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',path.join(dir,recorded[0].file)]));
    const pixels=frameProbe.streams[0], sx=pixels.width/width, sy=pixels.height/height;
    const crop={x:Math.floor(clip.x*sx/2)*2,y:Math.floor(clip.y*sy/2)*2,
      width:Math.floor(clip.width*sx/2)*2,height:Math.floor(clip.height*sy/2)*2};
    if (crop.x+crop.width>pixels.width || crop.y+crop.height>pixels.height) throw new Error('Captured viewport cannot preserve the module crop.');
    const pointerFile=path.join(dir,'pointer-trace.json');
    await writeFile(pointerFile,JSON.stringify(pointerTrace,null,2)+'\n');
    const cursorEnabled=plan.showCursor !== false;
    if (cursorEnabled) await writeFile(path.join(dir,'pointer.ass'),pointerAss(pointerTrace,crop,{x:sx,y:sy},elapsedMs,first*1000-began));
    await run(ffmpeg,['-v','error','-f','concat','-safe','0','-i',path.join(dir,'frames.ffconcat'),
      '-vf',`crop=${crop.width}:${crop.height}:${crop.x}:${crop.y},fps=30${cursorEnabled?',ass=pointer.ass':''}`,
      '-t',(elapsedMs/1000).toFixed(3),'-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-n',output],dir);
    const media=JSON.parse(await run(ffprobe,['-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate:format=duration','-of','json',output]));
    receipt.status='recorded';receipt.file=output;receipt.sha256=await sha(output);
    receipt.footageType=plan.footageType || 'demo';
    receipt.demonstratesFunction=(plan.footageType || 'demo')==='demo';
    if (receipt.actions.every(a=>a.type==='scroll') && receipt.footageType==='demo')
      throw new Error('Scroll-only recordings must use footageType=answer-scroll; they show answer layout, not functional interactivity.');
    receipt.measured={width:media.streams[0].width,height:media.streams[0].height,
      durationMs:Math.round(Number(media.format.duration)*1000),fps:30};
    receipt.frameTiming.imageTimebase='1/1000000';
    if (Math.abs(receipt.measured.durationMs-elapsedMs)>67)
      throw new Error('Encoded duration differs from measured source elapsed time. Inspect per-image timebase; do not stretch the recording.');
    receipt.realElapsedMs=elapsedMs;receipt.capturedFrameCount=recorded.length;receipt.cropPixels=crop;
    receipt.framesFile=path.join(dir,'frames.json');
    receipt.pointerTrace={file:pointerFile,sha256:await sha(pointerFile),eventCount:pointerTrace.length,
      overlay:cursorEnabled?'blue-pointer-from-actual-dispatched-input':'none',sourcePixelsReplaced:false};
    receipt.localRangeMs=[0,receipt.measured.durationMs];
  }
} catch (e) {
  screenshotCaptureEnabled=false;
  if (screenshotCapturePromise) { try { await screenshotCapturePromise; } catch {} }
  receipt.status='failed'; receipt.error=String(e.message || e); process.exitCode=1;
  if (socket?.readyState===WebSocket.OPEN) {
    try {
      receipt.failureState=await evaluate(`({url:location.href,title:document.title,zoom:document.documentElement.style.zoom,
        viewport:{width:innerWidth,height:innerHeight},text:(document.body?.innerText||'').slice(0,4000),
        tabs:[...document.querySelectorAll('[role="tab"]')].map(e=>({id:e.id,text:e.textContent,selected:e.getAttribute('aria-selected')})),
        regions:[...document.querySelectorAll('[role="region"]')].map(e=>({class:e.className,aria:e.getAttribute('aria-label')})),
        containers:[...document.querySelectorAll('[data-active]')].map(e=>({class:e.className,active:e.getAttribute('data-active')}))})`);
      await writeFile(path.join(dir,'failure-page.html'),await evaluate('document.documentElement.outerHTML'));
    } catch (diagnosticError) { receipt.diagnosticError=String(diagnosticError.message || diagnosticError); }
  }
} finally {
  receipt.finishedAt=new Date().toISOString();
  await writeFile(receiptPath,JSON.stringify(receipt,null,2)+'\n');
  if (socket?.readyState===WebSocket.OPEN) { try { await send('Browser.close'); } catch {} socket.close(); }
  for (const p of waiters.values()) { clearTimeout(p.timer); p.reject(new Error('Capture closed')); }
  waiters.clear(); if (chrome.exitCode==null) chrome.kill();
  console.log(JSON.stringify({status:receipt.status,file:receipt.file,receipt:receiptPath,overview:receipt.overview?.file,
    measured:receipt.measured,error:receipt.error}));
}
