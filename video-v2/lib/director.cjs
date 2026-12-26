'use strict'
const fs=require('fs'),path=require('path'),crypto=require('crypto'),cp=require('child_process');
const digest=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const normalized=s=>String(s).normalize('NFKC').toLowerCase().replace(/%/g,'百分号').replace(/[\s\p{P}]/gu,'');
const profiles=[
 [/扫描|文字识别|数字化|OCR/i,[39,38],'扫描与文字识别'],
 [/拆解|拆开|硬件|零件|组装|书脊/,[38,18],'拆解过程'],
 [/限制|权限|封禁|放行|拦截|禁止|授权/,[41,43,33],'权限或对照'],
 [/流量|传输|传给|流向|发送|爬虫|请求|接口|API/i,[40,18],'传输路径'],
 [/合并|堆积|规模|扩容|激增|消失|越来越多/,[42,31],'数量变化'],
 [/相比|一边|另一边|过去|对比|却|另一款/,[43,37],'双方对照'],
 [/时间轴|示例图|原表|比较条件|公告|条款|截图|原文|证据|原话|原图/,[44,33,12],'原句与出处'],
 [/\d.*(?:%|％|次|倍|GB|吨|分|秒|万)/i,[35,34,44],'读数时保留口径'],
 [/先|然后|最后/,[18,17],'有先后关系的动作']
];
function guide(text,last){
 const hits=profiles.filter(([r])=>r.test(text));
 let ids=[...new Set(hits.flatMap(x=>x[1]))].filter(x=>x!==last);
 return {text,types:ids.length?ids.slice(0,3):last===9?[33,44]:[9,33],reason:hits.map(x=>x[2]).join('、')||'优先看清原图'}
}
function inspect(home,files){
 const results={};
 for(const f of files){
  const file=path.resolve(home,'input',f),sha=digest(file);
  try{
   let lines=JSON.parse(cp.execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',fs.readFileSync('scripts/regions.ps1','utf8')],{windowsHide:true,encoding:'utf8',timeout:20000,maxBuffer:5e6,env:{...process.env,MOTION_OCR_FILE:file}}));
   for(const line of lines)line.text=line.text.replace(/(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff，。])/gu,'');
   results[f]={sha,lines}
  }catch{results[f]={sha,lines:[],warning:'无可用识别结果，请按网格确认完整区域'}}
 }
 fs.writeFileSync(home+'/qa/ocr.json',JSON.stringify(results,null,2));
 const file=home+'/input/script.txt';
 if(fs.existsSync(file))fs.writeFileSync(home+'/qa/cover-suggestions.json',JSON.stringify({logos:require('./titles.cjs').suggest(home+'/input',fs.readFileSync(file,'utf8')),images:files},null,2));
 if(fs.existsSync(file)){
  let last=null;
  const list=fs.readFileSync(file,'utf8').trim().split(/(?<=[。！？；])|\n+/u).filter(Boolean).map(text=>{
   const hint=guide(text,last);last=hint.types[0];return hint
  });
  fs.writeFileSync(home+'/qa/suggestions.json',JSON.stringify(list,null,2))
 }
}
function envelope(rects){
 let x=Math.max(0,Math.min(...rects.map(r=>r[0]))-.012),y=Math.max(0,Math.min(...rects.map(r=>r[1]))-.009);
 return [x,y,Math.min(1,Math.max(...rects.map(r=>r[0]+r[2]))+.012)-x,Math.min(1,Math.max(...rects.map(r=>r[1]+r[3]))+.009)-y]
}
function locate(lines,quote){
 let text='',index=[];const key=normalized(quote);
 for(const line of lines){let t=normalized(line.text);text+=t;index.push(...Array(t.length).fill(line.rect))}
 let a=text.indexOf(key);
 if(!key||a<0||a!==text.lastIndexOf(key))return null;
 return envelope(index.slice(a,a+key.length))
}
function expand(lines,r){
 const intersect=lines.filter(({rect:[x,y,w,h]})=>Math.min(x+w,r[0]+r[2])>Math.max(x,r[0])&&Math.min(y+h,r[1]+r[3])-Math.max(y,r[1])>h*.35);
 return intersect.length?envelope([r,...intersect.map(z=>z.rect)]):r
}
function context(home,imgs){
 const ocr=home+'/qa/ocr.json',db=fs.existsSync(ocr)?read(ocr):{};
 const hashes=Object.fromEntries(imgs.map(x=>[x,digest(home+'/input/'+x)]));
 return {hashes,lines:f=>db[f]&&db[f].sha===hashes[f]?db[f].lines:[]}
}
function focus(s,ctx){
 const lines=ctx.lines(s.images?.[0]);
 if([12,33,44].includes(s.type)&&lines.length){
  const q=s.type===44?s.items:[s.quote||s.find];
  const found=q.filter(Boolean).map(x=>locate(lines,x));
  if(s.type===44){
   if(!s.rects&&found.every(Boolean))s.rects=found;
   else if(s.rects)s.rects=s.rects.map(r=>expand(lines,r))
  }else if(!s.rect&&found[0])s.rect=found[0];
  else if(s.rect)s.rect=expand(lines,s.rect)
 }
}
module.exports={inspect,guide,normalized,context,focus,locate,expand,digest};
