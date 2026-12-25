// Time-correct 5fps proof of every scene; final export uses series-profile fps.
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module');
const root=path.resolve(__dirname,'..'),r=require('../runtime.paths.json'),id=process.argv[2];
if(!id||!/^[a-z0-9-]+$/.test(id))throw new Error('Specify an episode');
const preflight=require('node:child_process').spawnSync(r.workflowPython,[path.join(root,'scripts/workflow.py'),'validate-review','--episode',id],{stdio:'inherit'});
if(preflight.status!==0)process.exit(preflight.status||1);
const req=createRequire(require.resolve('@remotion/cli/package.json')),{bundle}=req('@remotion/bundler'),{selectComposition,renderMedia,openBrowser}=req('@remotion/renderer');
(async()=>{
 const lesson=JSON.parse(fs.readFileSync(path.join(root,'episodes',id,'production.json'),'utf8')),inputProps={lesson,audioEnabled:true};
 const stamp=()=>require('node:child_process').execFileSync(r.workflowPython,['-B','-c',`import sys;sys.path.insert(0,'scripts');import workflow as w;print(w.signature(w.read('episodes/${id}/production.json')))`],{cwd:root,encoding:'utf8'}).trim();
 const inputSignature=stamp();
 const out=path.join(root,'episodes',id,'qa/motion-proof');fs.mkdirSync(out,{recursive:true});
 const serveUrl=await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache/proof-bundle')});
 const browser=await openBrowser('chrome',{browserExecutable:r.chromeExecutable});
 try{
  const composition=await selectComposition({serveUrl,id:'FirstLessonPreview',inputProps,puppeteerInstance:browser});
  let last=-1;
  const everyNthFrame=composition.fps/5;if(!Number.isInteger(everyNthFrame))throw new Error('Proof requires a frame rate divisible by 5');
  await renderMedia({serveUrl,composition,inputProps,outputLocation:path.join(out,'continuous-5fps.mp4'),everyNthFrame,scale:.3,codec:'h264',audioCodec:'aac',crf:15,x264Preset:'veryfast',pixelFormat:'yuv420p',colorSpace:'bt709',ffmpegOverride:require('./verify-video-color.cjs').videoColorOverride,concurrency:4,puppeteerInstance:browser,onProgress:({progress})=>{const n=Math.floor(progress*10);if(n!==last){last=n;console.log('Motion proof '+Math.round(progress*100)+'%');}}});
  if(stamp()!==inputSignature)throw new Error('Source changed during proof rendering; inspect the current version again');
  fs.writeFileSync(path.join(out,'source.json'),JSON.stringify({inputSignature,audioSha256:lesson.audio.sha256,productionSha256:require('node:crypto').createHash('sha256').update(JSON.stringify(lesson)).digest('hex'),everyNthFrame,fps:5,scale:.3,dimensions:[composition.width*.3,composition.height*.3],nativeFps:composition.fps,notFinalQuality:true},null,2));
 }finally{await browser.close({silent:true});}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
