const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const runtime = require('../runtime.paths.json');
const {verifyVideoColor, videoColorOverride} = require('./verify-video-color.cjs');

const root = path.resolve(__dirname, '..');
const lesson = require('../episodes/002-tokenization/lesson.json');
const output = path.join(root, 'episodes/002-tokenization/output/visual-preview');
const evidence = path.join(root, 'episodes/002-tokenization/qa/visual-preview');
const remotion = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = remotion('@remotion/bundler');
const {openBrowser, selectComposition, renderMedia, renderStill} = remotion('@remotion/renderer');

async function main() {
  const serveUrl = await bundle({
    entryPoint: path.join(root, 'src/index.ts'),
    outDir: path.join(root, '.cache', 'tokenizer-preview-bundle'),
  });
  const browser = await openBrowser('chrome', {browserExecutable: runtime.chromeExecutable});
  try {
    fs.mkdirSync(output, {recursive: true});
    fs.mkdirSync(evidence, {recursive: true});
    const shared = {serveUrl, puppeteerInstance: browser, logLevel: 'error'};
    const composition = await selectComposition({...shared, id: 'TokenizerMechanismPreview'});
    const sample = {composition, ...shared};

    for (const [name, seconds] of [['comparison', 7.7], ['bytes-joined', 12.7], ['decoded', 15.8], ['spaces', 23.7]]) {
      await renderStill({...sample, frame: Math.round(seconds * composition.fps), output: path.join(evidence, name + '.png')});
    }
    const draft = await selectComposition({...shared, id: 'TokenizationLessonDraft'});
    for (const [name, beatId] of [['opening', 'compare-03'], ['lookup', 'decode-04'], ['practice', 'test-05']]) {
      const beat = lesson.narration.find(cue => cue.id === beatId);
      await renderStill({...shared, composition: draft, frame: Math.round((beat.start + 1.2) * draft.fps),
        output: path.join(evidence, 'draft-' + name + '.png')});
    }

    const file = path.join(output, 'tokenizer-motion-preview.mp4');
    const options = {
      ...sample, codec: 'h264', muted: true, pixelFormat: 'yuv420p', colorSpace: 'bt709',
      ffmpegOverride: videoColorOverride, crf: 18, concurrency: 4, x264Preset: 'veryfast',
    };
    if (process.argv.includes('--stills-only')) return;
    await renderMedia({
      ...options, outputLocation: file, onProgress: ({renderedFrames, encodedFrames}) => {
        if ((renderedFrames + encodedFrames) % 150 === 1) console.log({renderedFrames, encodedFrames});
      },
    });
    verifyVideoColor(file);
    await renderMedia({...options, everyNthFrame: composition.fps / 5, scale: .5,
      outputLocation: path.join(evidence, 'continuous-5fps.mp4')});
    if (process.argv.includes('--draft-check')) {
      await renderMedia({...options, composition: draft, everyNthFrame: draft.fps / 5, scale: .5,
        outputLocation: path.join(evidence, 'draft-continuous-5fps.mp4')});
    }
    console.log(file);
  } finally {
    await browser.close({silent: true});
  }
}

main().catch(error => {console.error(error); process.exitCode = 1;});
