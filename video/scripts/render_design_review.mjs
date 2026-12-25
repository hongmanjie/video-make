import path from 'node:path';
import {mkdir, cp} from 'node:fs/promises';
import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const remotionRequire = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = remotionRequire('@remotion/bundler');
const {getCompositions, renderStill, renderMedia} = remotionRequire('@remotion/renderer');

const root = path.resolve(process.argv[2] ?? '2026-09-05/qa/pipeline-review');
await mkdir(root, {recursive: true});
await cp(path.resolve('references/fonts'), path.join(root, 'public/fonts'), {recursive: true});
const serveUrl = await bundle({entryPoint: path.resolve('src/design-review.tsx'), publicDir: path.join(root, 'public'), outDir: path.join(root, 'bundle')});
const compositions = await getCompositions(serveUrl);
for (const composition of compositions) {
  const motion = composition.id === 'DailyDesignMotion';
  for (const frame of motion ? [0, 60, 70, 74, 83, 89, 90, 98, 145, 179] : [0]) {
    await renderStill({serveUrl, composition, frame, output: path.join(root, `${composition.id}-${frame}.png`), imageFormat: 'png'});
  }
  if (motion) await renderMedia({serveUrl, composition, outputLocation: path.join(root, 'daily-design-demo.mp4'), codec: 'h264', imageFormat: 'png', crf: 18, concurrency: 2});
  console.log(`Rendered ${composition.id}`);
}
