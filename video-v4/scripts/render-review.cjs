// User-facing review cut. Formal publication still uses the stricter render.cjs.
const fs=require('node:fs');const path=require('node:path');const {spawnSync}=require('node:child_process');const {createRequire}=require('node:module');
const root=path.resolve(__dirname,'..');const runtime=require('../runtime.paths.json');
const id=process.argv[2];
const ci=process.argv.indexOf('--concurrency');const concurrency=ci<0?2:Number(process.argv[ci+1]);
if(!Number.isInteger(concurrency)||concurrency<1||concurrency>6)throw new Error('Use 1–6 render workers');
if(!id||!/^[a-z0-9][a-z0-9-]{1,70}$/.test(id))throw new Error('Select an explicit episode ID');
const check=spawnSync(runtime.workflowPython,[path.join(root,'scripts/workflow.py'),'validate-review','--episode',id],{stdio:'inherit'});
if(check.status!==0)process.exit(check.status||1);
const motionCheck=spawnSync(runtime.workflowPython,[path.join(root,'scripts/workflow.py'),'validate-motion','--episode',id],{stdio:'inherit'});
if(motionCheck.status!==0)process.exit(motionCheck.status||1);
const signature=()=>require('node:child_process').execFileSync(runtime.workflowPython,['-B','-c',`import sys;sys.path.insert(0,'scripts');import workflow as w;print(w.signature(w.read('episodes/${id}/production.json')))`],{cwd:root,encoding:'utf8'}).trim();
const inputSignature=signature();
(async()=>{
 const req=createRequire(require.resolve('@remotion/cli/package.json'));
 const {bundle}=req('@remotion/bundler');const {selectComposition,renderMedia,openBrowser}=req('@remotion/renderer');
 const lesson=JSON.parse(fs.readFileSync(path.join(root,'episodes',id,'production.json'),'utf8'));
 const inputProps={lesson,audioEnabled:true};
 const serveUrl=await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache/review-episode-bundle')});
 const browser=await openBrowser('chrome',{browserExecutable:runtime.chromeExecutable});
 try{
  const composition=await selectComposition({serveUrl,id:'FirstLessonPreview',inputProps,puppeteerInstance:browser});
  const out=path.join(root,'episodes',id,'output');fs.mkdirSync(out,{recursive:true});
  const stamp=new Date().toISOString().replace(/[:.]/g,'-');
  const ni=process.argv.indexOf('--output-name'),name=ni>=0?process.argv[ni+1]:`${id}-review-${stamp}.mp4`;
  if(!name||path.basename(name)!==name||!name.endsWith('.mp4'))throw new Error('Choose one local MP4 filename');
  const outputLocation=path.join(out,name);
  let last=-1;
  await renderMedia({serveUrl,composition,inputProps,outputLocation,codec:'h264',audioCodec:'aac',pixelFormat:'yuv420p',colorSpace:'bt709',ffmpegOverride:require('./verify-video-color.cjs').videoColorOverride,crf:18,x264Preset:'veryfast',concurrency,puppeteerInstance:browser,browserExecutable:runtime.chromeExecutable,
   onProgress:({progress})=>{const p=Math.floor(progress*20);if(p!==last){last=p;console.log('Episode review render '+Math.round(progress*100)+'%');}}});
  require('./verify-video-color.cjs').verifyVideoColor(outputLocation);
  if(signature()!==inputSignature)throw new Error('Visual inputs changed during full rendering; verify and render the current revision before delivery');
  fs.writeFileSync(path.join(out,'latest-review.json'),JSON.stringify({status:'complete-local-delivery-not-publication-approval',file:path.basename(outputLocation),episode:id,inputSignature,sourceTiming:lesson.timingSource,voiceProfile:lesson.voiceProfile,width:composition.width,height:composition.height,fps:composition.fps},null,2));
  console.log(outputLocation);
 }finally{await browser.close({silent:true});}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
