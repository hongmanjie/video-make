// Render the production cover component without selecting or changing an episode.
const fs = require('fs');
const path = require('path');
const {createRequire} = require('module');
const root = path.resolve(__dirname, '..');
const remotionRequire = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = remotionRequire('@remotion/bundler');
const {openBrowser, selectComposition, renderStill} = remotionRequire('@remotion/renderer');
const runtime = JSON.parse(fs.readFileSync(path.resolve(root, '../video-v2/runtime.paths.json'), 'utf8'));
const output = process.argv[2] ? path.resolve(process.argv[2]) : path.resolve(root, 'output/cover-family-20261008-r3');

async function main() {
  const serveUrl = await bundle({entryPoint: path.join(root, 'src/cover-family-review.tsx'),
    publicDir: path.join(output, 'public'), outDir: path.join(output, 'bundle')});
  const browser = await openBrowser('chrome', {browserExecutable: runtime.chromeExecutable, chromeMode: 'chrome-for-testing'});
  try {
    const common = {serveUrl, puppeteerInstance: browser, timeoutInMilliseconds: 120000, chromeMode: 'chrome-for-testing', logLevel: 'warn'};
    for (const [id, filename] of [
      ['CoverFamilyPortrait', 'comparison-portrait.png'], ['CoverFamilyLandscape', 'comparison-landscape.png'],
      ['DailyFamilyPortrait', 'daily-portrait.png'], ['TopicFamilyPortrait', 'topic-portrait.png'],
      ['DailyFamilyLandscape', 'daily-landscape.png'], ['TopicFamilyLandscape', 'topic-landscape.png'],
    ]) {
      const composition = await selectComposition({...common, id});
      await renderStill({...common, composition, frame: 0, output: path.join(output, filename), imageFormat: 'png', scale: 1, overwrite: true});
      process.stdout.write(`${filename}: ${composition.width}x${composition.height}\n`);
    }
  } finally {await browser.close({silent: true});}
}
main().catch((error) => {process.stderr.write(`${error.stack || error}\n`); process.exitCode = 1;});
