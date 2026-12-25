const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {createRequire} = require('node:module');
const runtime = require('../runtime.paths.json');
const {videoColorOverride, verifyVideoColor} = require('./verify-video-color.cjs');

const root = path.resolve(__dirname, '..');
const out = path.join(root, 'archive/project-previews/output/ascii-seekbuddy-20261118');
const checks = path.join(root, '.cache/ascii-seekbuddy-work/stills');
const req = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = req('@remotion/bundler');
const {openBrowser, renderMedia, renderStill, selectComposition} = req('@remotion/renderer');
const lesson = require('../episodes/001-llm-generation/production.json');

function muxLessonVoice(picture, output, seconds) {
  execFileSync(runtime.ffmpegExecutable, [
    '-v', 'error', '-y', '-i', picture, '-i', path.join(root, 'public', lesson.audio.asset),
    '-map', '0:v:0', '-map', '1:a:0', '-t', String(seconds),
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', output,
  ], {stdio: 'inherit'});
}

async function main() {
  const stills = process.argv.includes('--stills-only');
  const serveUrl = await bundle({
    entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'public'),
    outDir: path.join(root, '.cache/ascii-seekbuddy-work/preview-bundle'),
  });
  const chromium = await openBrowser('chrome', {browserExecutable: runtime.chromeExecutable});
  try {
    const specifications = [
      {id: 'AsciiMotionPreview', title: 'ASCII-SeekBuddy-纯背景', inputProps: {}},
      {id: 'AsciiLessonPreview', title: 'ASCII-SeekBuddy-正片叠加预览', inputProps: {lesson, audioEnabled: false, asciiMotion: 'seekbuddy'}},
    ];
    if (stills) fs.mkdirSync(checks, {recursive: true});
    else fs.mkdirSync(out, {recursive: true});
    for (const {id, title, inputProps} of specifications) {
      const composition = await selectComposition({id, serveUrl, inputProps, puppeteerInstance: chromium});
      if (stills) {
        const expanded = {...composition, durationInFrames: composition.durationInFrames + 1};
        for (const frame of (id === 'AsciiMotionPreview' ? [0, 120, 330, 540, 750, 959, 960] : [120, 330, 750])) {
          await renderStill({
            composition: expanded, serveUrl, inputProps, frame, logLevel: 'error', imageFormat: 'png',
            output: path.join(checks, `${id}-${frame}.png`), puppeteerInstance: chromium,
          });
        }
      } else {
        const outputLocation = path.join(out, title + '.mp4');
        const voiced = id === 'AsciiLessonPreview';
        const renderedPicture = voiced ? path.join(path.dirname(checks), 'lesson-picture.mp4') : outputLocation;
        let lastReported = -1;
        await renderMedia({
          composition, serveUrl, inputProps, outputLocation: renderedPicture, logLevel: 'error', codec: 'h264',
          pixelFormat: 'yuv420p', muted: true, colorSpace: 'bt709', ffmpegOverride: videoColorOverride,
          concurrency: 4, crf: 16, x264Preset: 'veryfast', puppeteerInstance: chromium,
          onProgress: ({progress}) => {
            const step = Math.floor(progress * 4);
            if (step !== lastReported) {
              lastReported = step;
              console.log(`${id} ${step * 25}%`);
            }
          },
        });
        if (voiced) muxLessonVoice(renderedPicture, outputLocation, composition.durationInFrames / composition.fps);
        verifyVideoColor(outputLocation);
        console.log(outputLocation);
      }
    }
  } finally {
    await chromium.close({silent: true});
  }
}

main().catch(error => {console.error(error); process.exitCode = 1;});
