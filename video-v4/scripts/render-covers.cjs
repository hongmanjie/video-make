// Capture complete mechanism units from the actual lesson, then compose covers.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{createRequire}=require('node:module');
const root=path.resolve(__dirname,'..'),r=require('../runtime.paths.json'),id=process.argv[2];
if(!id||!/^[a-z0-9][a-z0-9-]{1,70}$/.test(id))throw new Error('Supply an explicit episode ID');
const ep=path.join(root,'episodes',id),lesson=require(path.join(ep,'production.json')),cover=require(path.join(ep,'cover.json'));
const preview=process.argv.includes('--preview');
const composeOnly=preview||process.argv.includes('--compose-only');
const out=preview?path.join(root,'.cache/cover-preview',id):path.join(ep,'output/covers');
if(!Array.isArray(cover.frames)||cover.frames.length<2||cover.frames.length>3)throw new Error('Choose 2–3 actual completed mechanism units in cover.json');
const digest=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const mirrorRoot=path.join(root,'public','episodes',id);
const capturePaths=new Map();
for(const f of cover.frames){
 const scene=lesson.scenes.find(s=>s.id===f.sceneId);
 if(!scene||f.time<scene.start||f.time>=scene.end||f.crop?.length!==4||!f.description)throw new Error('Cover frame must identify a real scene state and its complete bounds');
 if(f.artwork!==undefined){
  if(!Array.isArray(f.artwork)||f.artwork.length!==4||!f.artwork.every(Number.isInteger))throw new Error('Artwork needs four integer coordinates in the 1024×1024 capture');
  const [x,y,width,height]=f.artwork;
  if(x<0||y<0||width<1||height<1||x+width>1024||y+height>1024)throw new Error('Artwork must stay inside the 1024×1024 capture');
 }
 const mirror=path.resolve(root,'public',f.asset);
 const relative=path.relative(mirrorRoot,mirror);
 if(!relative||relative.startsWith('..'+path.sep)||path.isAbsolute(relative)||!relative.endsWith('.png')){
  throw new Error('Cover captures must stay inside the selected episode');
 }
 const source=path.join(ep,'public',relative);
 fs.mkdirSync(path.dirname(source),{recursive:true});
 fs.mkdirSync(path.dirname(mirror),{recursive:true});
 capturePaths.set(f,{source,mirror});
}
const req=createRequire(require.resolve('@remotion/cli/package.json')),{bundle}=req('@remotion/bundler'),{openBrowser,selectComposition,renderStill}=req('@remotion/renderer');
(async()=>{
 const bundleFor=stage=>bundle({entryPoint:path.join(root,'src/index.ts'),publicDir:path.join(root,'public'),outDir:path.join(root,'.cache',stage,id)});
 const captureUrl=composeOnly?null:await bundleFor('cover-capture-bundle');
 const browser=await openBrowser('chrome',{browserExecutable:r.chromeExecutable});
 try{
  for(const f of cover.frames){
   const {source,mirror}=capturePaths.get(f);
   if(composeOnly){
    if(!fs.existsSync(source)&&fs.existsSync(mirror)&&f.sha256===digest(mirror))fs.copyFileSync(mirror,source);
    if(!f.sha256||!fs.existsSync(source)||digest(source)!==f.sha256)throw new Error('Stored mechanism capture changed; recapture the actual frame');
   }else{
    const inputProps={lesson,time:f.time,crop:f.crop,unit:f.unit};
    const composition=await selectComposition({serveUrl:captureUrl,id:'MechanismStill',inputProps,puppeteerInstance:browser});
    await renderStill({serveUrl:captureUrl,composition,inputProps,frame:0,output:source,imageFormat:'png',puppeteerInstance:browser,logLevel:'error'});
   }
   f.sha256=digest(source);
   if(!fs.existsSync(mirror)||digest(mirror)!==f.sha256)fs.copyFileSync(source,mirror);
   console.log('Prepared completed '+f.sceneId+' mechanism');
  }
  if(!preview){
   const coverJson=JSON.stringify(cover,null,2)+'\n';
   fs.writeFileSync(path.join(ep,'cover.json'),coverJson);
   const studioLesson=JSON.parse(fs.readFileSync(path.join(root,'src/current-lesson.json'),'utf8'));
   if(studioLesson.id===id)fs.writeFileSync(path.join(root,'src/current-cover.json'),coverJson);
  }
  const url=await bundleFor('cover-bundle');
  fs.mkdirSync(out,{recursive:true});
  const files=[];
  for(const [comp,name] of [['CoverPortrait','3x4-1080x1440'],['CoverVertical','9x16-1080x1920'],['CoverLandscape','16x9-1920x1080'],['CoverClassic','4x3-1440x1080']]){
   const inputProps={lesson,cover},composition=await selectComposition({serveUrl:url,id:comp,inputProps,puppeteerInstance:browser});
   const output=path.join(out,`${lesson.title}-封面-${name}.png`);
   await renderStill({serveUrl:url,composition,inputProps,frame:0,output,imageFormat:'png',puppeteerInstance:browser,logLevel:'error'});
   files.push({file:path.basename(output),width:composition.width,height:composition.height,sha256:digest(output)});console.log('Cover '+name);
  }
  fs.writeFileSync(path.join(out,'covers.json'),JSON.stringify({episode:id,title:lesson.title,style:'porcelain-stacked-mechanism-frames',cover,files,status:'rendered-awaiting-visual-check'},null,2)+'\n');
 }finally{await browser.close({silent:true});}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
