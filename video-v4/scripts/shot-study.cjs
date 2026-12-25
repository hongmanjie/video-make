// Render a local JSON example without switching selected episodes or changing the voice.
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module');
const req=createRequire(require.resolve('@remotion/cli/package.json'));
const {bundle}=req('@remotion/bundler'),{selectComposition,renderMedia,renderStill,openBrowser}=req('@remotion/renderer');
const root=path.resolve(__dirname,'..'),cfg=require('../runtime.paths.json');
const file=process.argv[2]||'qa/direction-lab/props.json';
const inputProps=JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const dest=path.join(root,inputProps.lesson.closeUp?'qa/interface-lab':'qa/direction-lab',path.basename(file,'.json'));
(async()=>{
 fs.mkdirSync(dest,{recursive:true});
 const serveUrl=await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache/study-'+path.basename(dest))});
 const browser=await openBrowser('chrome',{browserExecutable:process.env.REMOTION_BROWSER_EXECUTABLE||cfg.chromeExecutable});
 try {
  const sound=Boolean(!inputProps.lesson.audio&&inputProps.lesson.scenes.some(s=>s.shot?.sound||s.shot?.sfx||(inputProps.lesson.closeUp&&s.shot?.sound!==false))&&!process.env.STUDY_SILENT);
  inputProps.audioEnabled=sound;
  const common={serveUrl,puppeteerInstance:browser,inputProps};
  const composition=await selectComposition({...common,id:'LessonDraft'});
  const seconds=process.argv.slice(3);
  const proof=seconds[0]==='--proof';
  if(seconds.length&&!proof){
   for(const t of seconds){
    await renderStill({...common,composition,frame:Math.round(Number(t)*composition.fps),scale:.4,output:path.join(dest,t+'.png')});
    console.log(t);
   }
  }else{
   let last=-1;
   await renderMedia({...common,composition,outputLocation:path.join(dest,proof?'proof.mp4':sound?'demo.mp4':'silent.mp4'),muted:proof||!sound,
    ...(proof?{scale:.3,everyNthFrame:12}:{}),
    codec:'h264',crf:16,pixelFormat:'yuv420p',colorSpace:'bt709',ffmpegOverride:require('./verify-video-color.cjs').videoColorOverride,concurrency:5,
    onProgress:({progress})=>{const n=Math.floor(progress*20);if(n!==last){last=n;console.log(n*5+'%');}}});
  }
 }finally{await browser.close({silent:true});}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
