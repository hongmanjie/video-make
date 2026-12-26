'use strict'
const fs=require('fs'),assert=require('assert/strict'),crypto=require('crypto'),path=require('path');
const {digest}=require('./director.cjs');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const save=(f,x)=>fs.writeFileSync(f,JSON.stringify(x,null,2));
function signature(home){
 const files=['make.cjs','runtime.paths.json','animations.json','package.json',home+'/work/current.json'];
 for(const dir of [home+'/input','lib','scripts','wallpaper','fx','shared','public/topic-marks','public/fonts']){
  for(const f of fs.readdirSync(dir,{withFileTypes:true}))if(f.isFile())files.push(dir+'/'+f.name)
 }
 const take=home+'/work/'+read(home+'/work/current.json').folder;
 for(const f of ['voice.json','voice.mp3','alignment.json','asr.json'])files.push(take+'/'+f);
 for(const f of ['titles','ocr','timeline','inspection','evidence','mix','voice-status'])if(fs.existsSync(home+'/qa/'+f+'.json'))files.push(home+'/qa/'+f+'.json');
 return crypto.createHash('sha256').update(JSON.stringify(files.sort().map(f=>[f,digest(f)]))).digest('hex')
}
function checkVoice(folder,align,voice){
 const errors=[];
 if(!Number.isFinite(align.similarity)||align.similarity<.8||align.voiceHash!==digest(voice)||read(folder+'/voice.json').sha!==align.voiceHash)errors.push('配音与对齐不一致或低于 0.8');
 const asr=read(folder+'/asr.json');
 if(asr.missing?.length||asr.quality?.status!=='passed')errors.push('本期 ASR 存在缺段或异常，请检查 asr.json 并修复');
 return errors
}
function stage(home,audit,project){
 const qa=home+'/qa/',sig=signature(home);
 const review={signature:sig,files:audit.files,reviewer:'',videoScope:'',audioScope:'',covers:'',shots:project.plan.shots.map((s,i)=>({shot:i+1,atFrame:s.start+Math.floor(s.frames*.7),note:''})),warnings:project.warnings.map(issue=>({issue,resolution:''}))};
 const pending={...audit,signature:sig,reviewed:false,errors:project.errors,review};
 save(qa+'candidate.json',pending);save(qa+'review-template.json',review);
 console.log('待审成片',audit.folder,'检查成片后填写本次 qa/review.json，再运行 --approve')
}
function filled(v){return typeof v==='string'&&v.trim().length>=2&&!/^(ok|true|通过|已看|已审|无误|待审|完成|待填|同上)$/i.test(v.trim())}
function approve(home){
 const qa=home+'/qa/',stage=home+'/work/package',a=read(qa+'candidate.json'),r=read(qa+'review.json');
 const {review,...manifest}=a;
 const timeline=read(qa+'timeline.json');
 assert.equal(timeline.errors.length,0,'不能发布未解决的错误');
 assert.deepEqual(review.warnings.map(x=>x.issue),timeline.warnings,'候选警告与实际时间轴不一致');
 assert.deepEqual(review.shots.map(x=>x.shot),timeline.plan.shots.map((x,i)=>i+1),'候选镜头与时间轴不一致');
 assert(!a.errors.length&&a.signature===signature(home)&&r.signature===a.signature,'候选已过期，请重新导出核对');
 assert.deepEqual(r.files,a.files,'复看记录不对应当前文件');
 for(const k of ['reviewer','videoScope','audioScope','covers'])assert(filled(r[k]),'请如实记录 '+k);
 for(const [k,field] of [['shots','note'],['warnings','resolution']]){
  assert.equal(r[k]?.length,review[k].length,'请完成所有 '+k);
  for(const [i,row] of review[k].entries()){
   const x=r[k][i];assert.deepEqual({...x,[field]:''},row,'复看条目不一致');
   assert(filled(x[field]),'缺少具体记录 '+k+' '+(i+1))
  }
 }
 const id=digest(home+'/input/script.txt').slice(0,10),names=['cover-bilibili-4x3-'+id+'.png','cover-portrait-'+id+'.png','final-ai-topic-'+id+'.mp4','final-narration.txt','douyin-copy.txt'];
 assert.deepEqual(Object.keys(a.files).sort(),names.sort());
 for(const f of names)assert.equal(digest(stage+'/'+f),a.files[f],'成片或封面已经变动');
 let out=home+'/output/'+id;
 if(fs.existsSync(out)&&names.some(f=>!fs.existsSync(out+'/'+f)||digest(out+'/'+f)!==a.files[f]))out+='-'+a.signature.slice(0,10)+'-'+a.files[names.find(f=>f.endsWith('.mp4'))].slice(0,10);
 fs.mkdirSync(out,{recursive:true});
 for(const f of names){fs.copyFileSync(stage+'/'+f,out+'/'+f);assert.equal(digest(out+'/'+f),a.files[f])}
 const done={...manifest,folder:out,reviewed:true,approvedAt:new Date().toISOString(),review:r};
 save(qa+'package-manifest.json',done);save(qa+'approved-'+a.signature.slice(0,16)+'.json',done);
 console.log('已通过交付检查',path.resolve(out))
}
module.exports={signature,checkVoice,stage,approve};
