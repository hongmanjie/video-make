// Reuse one real bundle/browser. PNG, full size, one tab at a time.
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createHash} = require('node:crypto');
const remotionRequire = createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle} = remotionRequire('@remotion/bundler');
const {prepareBundle} = require('./render_public_bundle.cjs');
const {openBrowser, selectComposition, renderStill, renderMedia} = remotionRequire('@remotion/renderer');

async function main() {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const root = path.resolve(__dirname, '..');
  const runtime = JSON.parse(fs.readFileSync(path.join(root, 'runtime.paths.json'), 'utf8').replace(/^\uFEFF/, ''));
  const started = performance.now();
  let prepared, browser;
  const results=[],translationLayoutFailures=[];
  const {translationReports,translationProblems}=require('./translation_layout_logs.cjs');
  const checkpoint = () => {
    const temporary = `${job.receipt}.tmp`;
    fs.writeFileSync(temporary, JSON.stringify({
      jobId:job.jobId, renderSignature:job.renderSignature, seconds:(performance.now()-started)/1000,
      frames:results, translationLayoutFailures, assetIO:prepared?.assetIO,
    }, null, 2));
    fs.renameSync(temporary, job.receipt);
  };
  checkpoint();
  try {
    prepared = await prepareBundle(bundle, {...job, entryPoint:job.entryPoint ? path.resolve(job.entryPoint) : path.join(root,'src/index.ts')});
    browser = await openBrowser('chrome', {browserExecutable:process.env.AI_CHROME || runtime.chromeExecutable,
      chromeMode:'chrome-for-testing'});
    const common = {serveUrl:prepared.serveUrl, puppeteerInstance:browser, timeoutInMilliseconds:120000,
      chromeMode:'chrome-for-testing', logLevel:'warn'};
    const inputProps=JSON.parse(fs.readFileSync(job.props,'utf8'));
    const composition=await selectComposition({...common,id:job.composition || 'AITopicInspection',inputProps});
    for(const target of job.frames) {
      const at=performance.now();
      const reports=translationReports();
      await renderStill({...common,composition,inputProps,frame:target.frame,output:target.output,
        imageFormat:'png',overwrite:true,scale:1,onBrowserLog:reports.accept});
      const translationLayout=reports.values();
      const problems=translationProblems(translationLayout);
      if(problems.length){translationLayoutFailures.push({frame:target.frame,translationLayout,problems});checkpoint();throw new Error('Chinese overlay layout: '+problems.join('; '));}
      const record={frame:target.frame,output:target.output,translationLayout,seconds:(performance.now()-at)/1000,
        sha256:createHash('sha256').update(fs.readFileSync(target.output)).digest('hex').toUpperCase()};
      results.push(record);
      checkpoint();
      console.log(JSON.stringify({rendered:record}));
    }
    if(job.video) {
      await renderMedia({...common,composition,inputProps,outputLocation:job.video,
        codec:'h264',audioCodec:'aac',crf:18,pixelFormat:'yuv420p',imageFormat:'png',concurrency:1,
        ...(job.frameRange ? {frameRange:job.frameRange} : {}), ...(job.muted ? {muted:true} : {})});
    }
  } finally {
    try {
      await browser?.close({silent:true});
    } finally {
      try { prepared?.dispose(); } finally { checkpoint(); }
    }
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
