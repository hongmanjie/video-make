'use strict'
const fs=require('fs'),assert=require('assert'),path=require('path');
const captions=require('./captions.cjs'),director=require('./director.cjs'),evidence=require('./evidence.cjs');
const mapping=require('./mapping.json');
const types=[null,...mapping.rules.map(r=>r.animation)];
const imageCount={2:1,5:1,6:1,7:3,8:2,9:1,10:2,11:3,12:1,25:2,26:4,27:3,28:2,33:1,34:1,35:1,36:1,37:2,44:1};
const labels={3:2,11:2,13:2,14:4,15:2,16:2,17:4,18:3,19:5,20:4,21:3,22:3,23:3,24:5,30:6,31:1,32:3,38:3,39:3,40:2,41:3,42:2,43:4,44:2};
const json=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const write=(f,v)=>fs.writeFileSync(f,JSON.stringify(v,null,2));
const files=home=>fs.readdirSync(home+'/input',{withFileTypes:true}).filter(x=>x.isFile()&&/\.(png|jpe?g|webp)$/i.test(x.name)).map(x=>x.name).sort((a,b)=>a.localeCompare(b,'zh',{numeric:true}));
const str=(s,len=20)=>typeof s==='string'&&s.trim().length&&[...s].length<=len;
const len=s=>[...s].reduce((v,c)=>v+(/[ -~]/.test(c)?.56:1),0);
function lines(text,max=14){
 let segments=[],row='',at=0;
 for(let token of text.match(/[A-Za-z0-9]+(?:[.\/+\-][A-Za-z0-9]+)*%?|./gu)||[]){
 if(row&&len(row+token)>max&&!/^[，。？！、”）》；：,%]/.test(token)){segments.push({at:at-row.length,text:row.trim()});row=''}
 row+=token;at+=token.length
 }
 if(row)segments.push({at:at-row.length,text:row.trim()});return segments.filter(x=>x.text)
}
function validate(s,imgs){
 const n=s.type;
 assert(Number.isInteger(n)&&n>=1&&n<=44,'type 必须是 1 至 44 的整数');
 assert(Array.isArray(s.images||[])&&(s.images||[]).length===(imageCount[n]||0)&&(!s.images||s.images.every(x=>imgs.includes(x))),'图片数量或文件名不正确，需要 '+(imageCount[n]||0)+' 张 input 原图');
 if(labels[n])assert(s.items?.length===labels[n]&&Array.isArray(s.items)&&s.items.every(v=>str(v,n===44?34:16)),'items 需要 '+labels[n]+' 个短标签');
 const integer=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b;
 if(n<3)assert(integer(s.year,1000,9999)&&integer(s.factor,1,99),'翻牌须有年份和倍数');
 if(n===3)assert(s.values?.length===2&&s.values.every(x=>integer(x,0,99999))&&s.values[0]<s.values[1],'两个递增整数');
 if(n===4)assert(integer(s.factor,2,20),'factor 须为 2 至 20');
 if(n===13)assert(integer(s.percent,1,99),'percent 须为整数 1 到 99');
 if(n===14)assert(s.values?.length===3&&s.values.every(x=>integer(x,0,100)),'14 需要三个整数百分比');
 if(n===16)assert(s.seconds?.length===2&&s.seconds.every(x=>Number.isFinite(x)&&x>0&&x<=9999&&Number.isInteger(10*x))&&s.seconds[0]>s.seconds[1],'seconds 前后两项秒数必须递减，最多一位小数');
 if(n===29)assert(str(s.word,4)&&/^[A-Za-z0-9]+$/.test(s.word),'word 只能是 1–4 个英文字母或数字');
 if([12,33,36].includes(n)||s.rect)assert(Array.isArray(s.rect)&&s.rect.length===4&&s.rect.every(x=>Number.isFinite(x)&&x>=0)&&s.rect[2]>.005&&s.rect[3]>.005&&s.rect[0]+s.rect[2]<=1.000001&&s.rect[1]+s.rect[3]<=1.000001,'rect 须为原图比例 [左,上,宽,高] 且完整在图内');
 if(n===33)assert(str(s.quote,46)&&len(s.quote)<=40,'quote 须为完整原句，最多 40 个汉字宽度');
 if([34,35].includes(n))assert(str(s.unit,14)&&Array.isArray(s.rows)&&s.rows.length>=2&&s.rows.length<=4&&s.rows.every(r=>Array.isArray(r)&&r.length===2&&str(r[0],24)&&(n===34?Number.isFinite(r[1])&&r[1]>=0:str(String(r[1]),14)))&&(n===35||s.rows.some(r=>r[1]>0)),'rows 需要 2–4 项 [行名,值]，unit 标明口径和单位');
 if(n===36)assert(str(s.xAxis,18)&&str(s.yAxis,18),'放大窗须给完整横纵轴名称和单位');
 if(n===37)assert(s.items?.length===2&&s.items.every(x=>str(x,15)),'需要两张关联图的说明 items');
 if(n===44){
  assert(s.items.every(x=>len(x)<=26),'每个摘录最多 26 个汉字宽度');
  if(s.rects!==undefined){
   assert(Array.isArray(s.rects)&&s.rects.length===2,'请给两处完整摘录的 rects');
   for(let rect of s.rects)validate({type:12,images:s.images,rect},imgs)
  }
 }
 if(n===42)assert(['grow','reduce'].includes(s.mode),'mode 必须为 grow 或 reduce');
 if(n===38)assert(s.mode===undefined||['split','assemble'].includes(s.mode),'38 模式 split / assemble');
 if(s.soundDb!=null)assert(Number.isFinite(s.soundDb)&&s.soundDb>=-12&&s.soundDb<=0,'soundDb 允许 -12 到 0');
 if(s.accent!==undefined)assert(typeof s.accent==='boolean','accent 应为布尔值');
}
function prepare(home){
 const raw=fs.readFileSync(home+'/input/script.txt','utf8').replace(/^\uFEFF/,'').trim(),imgs=files(home);
 assert(raw&&imgs.length,'需要 input/script.txt 和至少一张图片');
 const file=home+'/input/board.json',custom=fs.existsSync(file);
 let plan=custom?json(file):null;
 if(!custom){
  let heads=lines(raw.replace(/\s+/g,' ').split(/[。？！]/)[0]||raw,10);
  let title=heads.slice(0,2).map(x=>x.text.replace(/[，。、；：！？]+$/,'')).filter(Boolean);
  if(title.length<2)title=['本期看点',title[0]||'画面预览'];
  const breaks=[0,...Array.from(raw.matchAll(/[！。，？；\n]/g),m=>m.index+1).filter(i=>i<raw.length-1)];
  const shots=[];let last=-1;
  imgs.forEach((file,i)=>{let target=raw.length*i/imgs.length,pos=breaks.filter(a=>a>last).sort((a,b)=>Math.abs(a-target)-Math.abs(b-target))[0];if(pos==null)return;shots.push({from:pos,type:9,images:[file]});last=pos});
  plan={title,shots};write(home+'/qa/auto-board.json',plan);
 }
 assert(Array.isArray(plan.title)&&plan.title.length===2&&plan.title.every(t=>str(t,36)),'title 必须写两行');
 assert(Array.isArray(plan.shots)&&plan.shots.length,'请填写 shots 数组');
 if(plan.terms)assert(Array.isArray(plan.terms)&&plan.terms.every(v=>str(v,48)),'terms 为专名数组');
 const sources=director.context(home,imgs);
 let prev=-1;
 for(let [i,s] of plan.shots.entries()){
  try{
   delete s.scopeImages;delete s.fileIndex;delete s.independent;delete s.scopes;delete s.originalType;
   director.focus(s,sources);
   if(s.type===44&&!s.rects&&home!=='tests')throw Error('无法唯一定位两段摘录，请按 grid 填 rects，或用 09 全图');
   validate(s,imgs);
   let pos=s.at!=null?(str(s.at,128)?raw.indexOf(s.at,prev+1):-1):(s.from??(i===0?0:-1));
   assert(Number.isInteger(pos)&&pos>prev&&pos<raw.length&&(!i?pos===0:true),'at 要按顺序与原稿逐字匹配，首镜从开头开始');
   s.from=pos;prev=pos;
  }catch(e){throw Error('第 '+(i+1)+' 镜 '+(types[s.type]||'')+' / '+e.message)}
 }
 if(plan.cover)assert(imgs.includes(plan.cover),'封面图须位于 input');
 if(plan.bgm!=null)assert(typeof plan.bgm==='boolean');
 if(plan.coverFocus?.rect)validate({type:12,images:[plan.coverFocus.source],rect:plan.coverFocus.rect},imgs);
 if(plan.coverSubject)assert(imgs.includes(plan.coverSubject),'coverSubject 必须使用本期图片');
 if(plan.coverRect)validate({type:12,images:[plan.coverSubject||plan.cover],rect:plan.coverRect},imgs);
 const heads=require('./titles.cjs').titles(plan,raw,home+'/input');
 write(home+'/qa/titles.json',heads);
 const unused=imgs.filter(x=>!plan.shots.some(s=>s.images?.includes(x)||Array.isArray(s.sources)&&s.sources.some(r=>r?.file===x))&&x!==plan.coverSubject&&!plan.coverLogos?.includes(x)&&x!==plan.cover&&x!==plan.coverFocus?.source);
 const audit=evidence.audit(plan,raw,sources);
 audit.errors.push(...heads.errors);audit.warnings.push(...heads.warnings);
 write(home+'/qa/evidence.json',audit);
 return {raw,plan,imgs,custom,unused,audit}
}
function timeline(ctx,align,duration){
 const {raw,plan}=ctx;
 assert(align.text===raw,'稿件已改变，须重新配音');
 let ms=align.ms.slice(),next=duration*1000;
 for(let i=ms.length-1;i>=0;i--){if(ms[i]!=null)next=Math.min(next,ms[i]);ms[i]=next}
 const frame=i=>i===0?0:i===raw.length?Math.ceil(duration*30):Math.round(ms[i]*.03);
 const caps=captions.arrange(raw,frame,plan.terms),warnings=[...ctx.audit.warnings],errors=[...ctx.audit.errors,...captions.problems(caps)];
 if(!ctx.custom)errors.push('请用正式分镜 board.json 替换保底预览');
 for(let [i,s] of plan.shots.entries()){
  let end=plan.shots[i+1]?.from??raw.length;
  s.start=frame(s.from);s.frames=frame(end)-s.start;
  assert(s.frames>=9,'第 '+(i+1)+' 镜不足 0.3 秒，请合并或后移起点');
  if(s.frames<45)warnings.push('第 '+(i+1)+' 镜短于 1.5 秒，请检查可读性');
  const passage=raw.slice(s.from,end);
  if(s.hit){let idx=passage.indexOf(s.hit);assert(idx>=0,'hit 必须在该镜口播中');s.focus=frame(s.from+idx)-s.start}
  if(s.frames>330)warnings.push('第 '+(i+1)+' 镜长于 11 秒，可按文意拆分');
 }

 if(!ctx.custom)warnings.push('自动按文件名排序展示完整图片，未判断图文语义，请由制作 AI 编排 board.json');
 if(ctx.unused.length)warnings.push('未用图 '+ctx.unused.join('、'));
 return {plan,caps,warnings,errors,body:frame(raw.length),total:frame(raw.length)+108}
}
module.exports={json,write,prepare,timeline,lines,types,validate,files,mapping}
