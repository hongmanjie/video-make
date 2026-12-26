'use strict';
const fs=require('fs'),path=require('path'),{digest}=require('./director.cjs');
const {json,write}=require('./plan.cjs');
function lock(home) {
 const original=home+'/input/narration-user-final.txt',script=home+'/input/script.txt',file=home+'/qa/locked-script.json';
 if(!fs.existsSync(original)&&!fs.existsSync(script))throw Error('请先放入本期 input/narration-user-final.txt');
 if(!fs.existsSync(original))fs.copyFileSync(script,original);
 const hash=digest(original);
 if(fs.existsSync(script)&&digest(script)!==hash&&(!fs.existsSync(file)||json(file).hash!==digest(script)))
  throw Error('两份稿件不一致。核实用户原件，保留 narration-user-final.txt 后移走冲突的 script.txt');
 const raw=fs.readFileSync(original,'utf8').replace(/^\uFEFF/,'').trim();
 if(!raw)throw Error('口播为空');
 if(!fs.existsSync(script)||digest(script)!==hash)fs.copyFileSync(original,script);
 write(file,{hash,NARRATION_SOURCE:'user-provided',NARRATION_SENTENCES:raw.split(/(?<=[。！？!?；])|\n+/).map(s=>s.trim()).filter(Boolean)})
}
function status(home,review){
 const work=home+'/work/',qa=home+'/qa/',result={episode:path.resolve(home)};
 if(!fs.existsSync(home)){result.state='未建期';return result}
 result.state='待制作';
 if(fs.existsSync(work+'current.json')){
  const dir=work+json(work+'current.json').folder+'/';
  result.voice=path.resolve(dir+'voice.mp3');
  result.state='已生成配音，请检查对齐和本期原稿';
  if(fs.existsSync(qa+'voice-status.json'))result.version=json(qa+'voice-status.json');
  if(fs.existsSync(qa+'candidate.json')){
   const c=json(qa+'candidate.json'),m=fs.existsSync(qa+'package-manifest.json')&&json(qa+'package-manifest.json');
   const valid=folder=>Object.entries(c.files).every(([f,h])=>fs.existsSync(folder+'/'+f)&&digest(folder+'/'+f)===h);
   const approved=m?.reviewed&&m.signature===c.signature&&JSON.stringify(m.files)===JSON.stringify(c.files)&&valid(m.folder);
   const folder=approved?m.folder:home+'/work/package';
   if(c.signature===require('./delivery.cjs').signature(home)&&valid(folder)){
    result.state=approved?'已交付':'候选待审';
    result.files=Object.keys(c.files).map(f=>path.resolve(folder,f))
   }else result.state='候选已过期，请重新渲染'
  }
 }
 if(review)write(qa+'review-media.json',result);
 return result
}
module.exports={lock,status};
