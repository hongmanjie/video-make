// One bundle and browser for covers and MP4; established quality is unchanged.
const fs = require('node:fs');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {createRequire} = require('node:module');
const remotionRequire = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = remotionRequire('@remotion/bundler');
const {prepareBundle} = require('./render_public_bundle.cjs');
const {openBrowser, selectComposition, renderStill, renderMedia} = remotionRequire('@remotion/renderer');
const {landscapeCoverSize, bilibili43CoverSize} = require('../src/cover-layout.cjs');
const coverLayouts = require('../src/cover-layouts.json');
const sha = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex').toUpperCase();
const write = (file, data) => {
  const temporary = `${file}.tmp`;
  fs.writeFileSync(temporary, JSON.stringify(data, null, 2));
  fs.renameSync(temporary, file);
};

async function main() {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const root = path.resolve(__dirname, '..');
  const runtime = JSON.parse(fs.readFileSync(path.join(root, 'runtime.paths.json'), 'utf8').replace(/^\uFEFF/, ''));
  const started = performance.now();
  const results = [];
  let prepared, browser;
  const checkpoint = () => write(job.receipt, {jobId: job.jobId, seconds: (performance.now() - started) / 1000, artifacts: results, assetIO: prepared?.assetIO});
  checkpoint();
  try {
    const bundleStart = performance.now();
    prepared = await prepareBundle(bundle, {...job, entryPoint: path.join(root, 'src/index.ts')});
    const bundleSeconds = (performance.now() - bundleStart) / 1000;
    browser = await openBrowser('chrome', {browserExecutable: process.env.AI_CHROME || runtime.chromeExecutable,
      chromeMode: 'chrome-for-testing'});
    const common = {serveUrl: prepared.serveUrl, puppeteerInstance: browser, timeoutInMilliseconds: 300000,
      chromeMode: 'chrome-for-testing', logLevel: 'warn'};
    for (const target of job.artifacts) {
      const at = performance.now();
      const id = {landscape: 'AITopicCoverLandscape', bilibili43: 'AITopicCoverBilibili43', portrait: 'AITopicCoverPortrait',
        video: 'AITopicExplainer', preview: 'AITopicExplainer'}[target.kind];
      if (!id) throw new Error(`Unknown artifact ${target.kind}`);
      const composition = await selectComposition({...common, id});
      if (['landscape', 'portrait', 'bilibili43'].includes(target.kind)) {
        const data = JSON.parse(fs.readFileSync(path.join(job.publicDir, 'cover-data.json'), 'utf8').replace(/^\uFEFF/, ''));
        const expected = target.kind === 'landscape' ? landscapeCoverSize(data) : target.kind === 'bilibili43' ? bilibili43CoverSize() : coverLayouts.portrait;
        if (composition.width !== expected.width || composition.height !== expected.height) {
          throw new Error(`Cover composition is ${composition.width}x${composition.height}, expected ${expected.width}x${expected.height}.`);
        }
      }
      const extension = path.extname(target.output);
      const temporaryOutput = `${target.output.slice(0, -extension.length)}.rendering${extension}`;
      if (['landscape', 'portrait', 'bilibili43'].includes(target.kind)) {
        await renderStill({...common, composition, frame: 0, output: temporaryOutput,
          imageFormat: 'png', scale: 1, overwrite: true});
      } else {
        await renderMedia({...common, composition, outputLocation: temporaryOutput,
          codec: 'h264', audioCodec: 'aac', crf: target.kind === 'preview' ? 20 : 18,
          pixelFormat: 'yuv420p', imageFormat: 'png', scale: 1, concurrency: 1, overwrite: true,
          ...(job.frameRange ? {frameRange: job.frameRange} : {}),
          onProgress: ({progress}) => {
            if (performance.now() - lastProgress > 15000) {
              console.log(`RENDER ${target.kind} ${(progress * 100).toFixed(1)}%`);
              lastProgress = performance.now();
            }
          }});
      }
      if (['video', 'preview'].includes(target.kind)) {
        const sync = spawnSync(runtime.workflowPython,
          [path.join(root,'scripts/finalize_topic_audio.py'), '--video', temporaryOutput,
           '--episode', path.dirname(path.resolve(job.publicDir)), '--start-frame', String(job.frameRange?.[0] ?? 0),
           '--receipt', target.syncReceipt ?? target.output+'.audio-sync.json'],
          {cwd:root,stdio:'inherit',env:{...process.env,PYTHONUTF8:'1',PYTHONDONTWRITEBYTECODE:'1'}});
        if (sync.error || sync.status !== 0) throw new Error(`Programme audio synchronization failed: ${sync.error ?? sync.status}`);
      }
      fs.renameSync(temporaryOutput, target.output);
      results.push({...target, sha256: sha(target.output), bytes: fs.statSync(target.output).size,
        width: composition.width, height: composition.height,
        seconds: (performance.now() - at) / 1000, bundleSeconds, completedAt: new Date().toISOString()});
      checkpoint();
      console.log(JSON.stringify({completed: target.kind, seconds: results.at(-1).seconds}));
    }
  } catch (error) {
    console.error('RENDER_BATCH failed before completion:', error);
    throw error;
  } finally {
    try {
      await browser?.close({silent: true});
    } catch (closeError) {
      console.error('RENDER_BATCH browser close failed:', closeError);
    } finally {
      try { prepared?.dispose(); } finally { checkpoint(); }
    }
  }
}
let lastProgress = 0;
main().catch(error => {console.error(error); process.exitCode = 1;});
