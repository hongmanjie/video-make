// The export action is only used when an actual video export has been requested.
const fs=require('node:fs');const path=require('node:path');const {spawnSync}=require('node:child_process');const {createRequire}=require('node:module');
const root=path.resolve(__dirname,'..');const runtime=require('../runtime.paths.json');
const id=process.argv[2];
if(!id){console.error('Supply an explicit episode ID from curriculum/course.json');process.exit(2);}
if(!/^[a-z0-9][a-z0-9-]{1,70}$/.test(id))throw new Error('Invalid episode ID');
const gate=spawnSync(runtime.workflowPython,[path.join(__dirname,'workflow.py'),'validate-release','--episode',id],{stdio:'inherit'});
if(gate.status!==0)process.exit(gate.status||1);
async function render(){
 const req=createRequire(require.resolve('@remotion/cli/package.json'));const {bundle}=req('@remotion/bundler');const {selectComposition,renderMedia}=req('@remotion/renderer');
 const lesson=JSON.parse(fs.readFileSync(path.join(root,'episodes',id,'production.json'),'utf8'));
 const inputProps={lesson,audioEnabled:true};
 const serveUrl=await bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache/release-bundle')});
 const composition=await selectComposition({serveUrl,id:'LessonProduction',inputProps,browserExecutable:runtime.chromeExecutable});
 const out=path.join(root,'episodes',id,'output');fs.mkdirSync(out,{recursive:true});
 const outputLocation=path.join(out,`${id}-${new Date().toISOString().replace(/[:.]/g,'-')}.mp4`);
 await renderMedia({serveUrl,composition,inputProps,outputLocation,codec:'h264',audioCodec:'aac',pixelFormat:'yuv420p',colorSpace:'bt709',ffmpegOverride:require('./verify-video-color.cjs').videoColorOverride,crf:18,concurrency:2,browserExecutable:runtime.chromeExecutable});
 require('./verify-video-color.cjs').verifyVideoColor(outputLocation);
 console.log('Exported; decode, inspect motion and listen to the actual result before delivering: '+outputLocation);
}
render().catch(e=>{console.error(e.stack);process.exitCode=1;});
