// Sample the selected, actually aligned episode; never the historical default.
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module'),{execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..'),runtime=require('../runtime.paths.json'),id=process.argv[2];
if(!id||!/^[a-z0-9][a-z0-9-]{1,70}$/.test(id))throw new Error('Supply episode ID');
execFileSync(runtime.workflowPython,[path.join(root,'scripts/workflow.py'),'validate-review','--episode',id],{stdio:'inherit'});
const lesson=JSON.parse(fs.readFileSync(path.join(root,'episodes',id,'production.json'),'utf8'));
if(lesson.timingSource!=='audio-aligned')throw new Error('Use the actual aligned timeline');
const signature=()=>execFileSync(runtime.workflowPython,['-B','-c',`import sys;sys.path.insert(0,'scripts');import workflow as w;print(w.signature(w.read('episodes/${id}/production.json')))`],{cwd:root,encoding:'utf8'}).trim();
const inputSignature=signature();
const req=createRequire(require.resolve('@remotion/cli/package.json')),{bundle}=req('@remotion/bundler'),{renderStill,selectComposition,openBrowser}=req('@remotion/renderer');
(async()=>{
 const serveUrl=await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache/episode-inspection')});
 const browser=await openBrowser('chrome',{browserExecutable:runtime.chromeExecutable}),out=path.join(root,'episodes',id,'qa/landscape-r5');fs.mkdirSync(out,{recursive:true});
 const inputProps={lesson,audioEnabled:false},frames=[];
 try{const composition=await selectComposition({serveUrl,id:'LessonDraft',inputProps,puppeteerInstance:browser});
 const points=lesson.scenes.flatMap(s=>[s.start+.2,s.start+(s.end-s.start)*.52,s.end-.3]);
 if(id==='001-llm-generation'){
  for(const beatId of ['weather-04','encode-10','candidate-04','grow-03','grow-05','grow-06','inference-03','recall-01']){const b=lesson.narration.find(b=>b.id===beatId);points.push(b.start+.7);}
  points.push(59,61.5,74,329.5,331,372.2);
 }
 for(const time of [...new Set(points.map(t=>Math.round(t*composition.fps)))].sort((a,b)=>a-b)){
  const file=`frame-${String(time).padStart(5,'0')}.png`;await renderStill({composition,serveUrl,inputProps,frame:time,output:path.join(out,file),imageFormat:'png',puppeteerInstance:browser,logLevel:'error'});frames.push({file,frame:time,seconds:time/composition.fps});
 }
 }finally{await browser.close({silent:true});}
 if(signature()!==inputSignature)throw new Error('Source changed during native inspection; inspect current frames again');
 fs.writeFileSync(path.join(out,'frames.json'),JSON.stringify({episode:id,inputSignature,timing:'observed-audio',frames},null,2));console.log('Rendered '+frames.length+' frames: '+out);
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
