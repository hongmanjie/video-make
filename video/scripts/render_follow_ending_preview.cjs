// Isolated 3.6s previews; preserves active episode selection, voice and outputs.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {createRequire} = require('node:module');
const req = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = req('@remotion/bundler');
const {openBrowser, selectComposition, renderMedia, renderStill} = req('@remotion/renderer');
async function main() {
  const root = path.resolve(__dirname, '..');
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const inputProps = job.propsFile ? JSON.parse(fs.readFileSync(job.propsFile,'utf8')) : job.inputProps || {};
  const runtime = JSON.parse(fs.readFileSync(path.join(root,'runtime.paths.json'),'utf8').replace(/^\uFEFF/,''));
  const serveUrl = await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:job.publicDir,outDir:job.bundleDir});
  const browser = await openBrowser('chrome',{browserExecutable:runtime.chromeExecutable,chromeMode:'chrome-for-testing'});
  const common = {serveUrl,inputProps,puppeteerInstance:browser,chromeMode:'chrome-for-testing',timeoutInMilliseconds:60000,logLevel:'warn'};
  const outputs=[];
  const hash=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  try {
    const composition = await selectComposition({...common,id:job.composition});
    await renderMedia({...common,composition,frameRange:job.frameRange,outputLocation:job.video,codec:'h264',crf:18,pixelFormat:'yuv420p',imageFormat:'png',scale:1,concurrency:1,
      onProgress:({progress})=>{if(progress===1) console.log('Preview frames complete');}});
    outputs.push({file:job.video,sha256:hash(job.video)});
    for(const frame of job.frames || [8,34,42,54,75,97]){
      const output=path.join(path.dirname(job.video),`${job.name}-${frame}.png`);
      await renderStill({...common,composition,frame,output,imageFormat:'png',scale:1});
      outputs.push({file:output,frame,sha256:hash(output)});
    }
    fs.writeFileSync(job.receipt,JSON.stringify({composition:job.composition,completed:true,jobSha256:hash(process.argv[2]),propsSha256:job.propsFile?hash(job.propsFile):null,outputs},null,2));
    console.log(JSON.stringify({completed:true,composition:job.composition,video:job.video}));
  }finally{await browser.close({silent:true});}
}
main().catch(err=>{console.error(err);process.exitCode=1;});
