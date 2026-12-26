'use strict'
const {createCanvas}=require('@napi-rs/canvas');
const g=createCanvas(1,1).getContext('2d');
g.font='700 54px "Microsoft YaHei"';
const width=x=>g.measureText(x).width;
const segmenter=new Intl.Segmenter('zh-CN',{granularity:'word'});
const close=/^[，。、？！：；.,%!?”’）)》】]/u,open=/[“‘（(《【]$/u;
const clean=x=>x.replace(/\s+/gu,' ').trim();
const endCost=t=>/[。！？；!?][”’）]?$/u.test(t)?0:/[，：,：:][”’）]?$/u.test(t)?2:/[、]$/u.test(t)?6:16;
function boundaries(raw,terms=[]){
 const cuts=new Set([...segmenter.segment(raw)].map(x=>x.index));
 cuts.add(raw.length);
 function protect(i,n){for(let j=i+1;j<i+n;j++)cuts.delete(j)}
 for(const m of raw.matchAll(/[+-]?\d+(?:[.,]\d+)*(?:\s*[万亿千百多]*\s*(?:GB|MB|TB|KB|GB\/s|tokens?|[BMK]|[%％倍年档期次吨秒个元天张页份组]))?|[a-zA-Z][\w.+/-]*(?:[ \t]+(?:[A-Za-z][\w.+/-]*|\d+(?:\.\d+)*[BMK]?)){0,3}|[“《「][^”》」\n]{1,11}[”》」]/giu)){
   if(width(m[0])<=810)protect(m.index,m[0].length);
 }
 for(const t of ['就能','三组方案','每一页','过去得逐页','收走','带来的','挂上了','对声湃','其他平台','声湃','中国用户','巴拿马计划','时间轴','爬虫','公众号','人工智能','开源模型','生成式','简体中文','Claude Code','MacBook Air',...terms]){
  if(!t.trim())throw Error('terms 不能包含空串');
  let i=0;while((i=raw.indexOf(t,i))>=0){protect(i,t.length);i+=t.length}
 }
 return [...cuts].filter(i=>!i||i===raw.length||(!close.test(raw.slice(i).replace(/^\s+/u,''))&&!open.test(raw.slice(0,i).trimEnd())&&!/\s/u.test(raw[i]))).sort((a,b)=>a-b)
}
// Optimize caption time and both line lengths together, without rewriting a character.
function arrange(raw,frame,terms=[],limit=810,maxLines=2){
 const ix=boundaries(raw,terms),n=ix.length-1,dp=Array(n+1).fill(null);
 dp[n]={score:0};const ws=new Map();
 function line(i,j){
  const k=i+':'+j;
  if(!ws.has(k)){const s=clean(raw.slice(ix[i],ix[j]));ws.set(k,{s,w:width(s)})}
  return ws.get(k)
 }
 for(let i=n-1;i>=0;i--){
  for(let j=i+1;j<=n;j++){
   const block=line(i,j);if(block.w>limit*maxLines+60)break;
   if(!block.s||!dp[j])continue;
   const frames=frame(ix[j])-frame(ix[i]);
   let cost=12+endCost(block.s)+Math.max(0,frames-98)*.6+Math.max(0,36-frames)*.5+(frames<24?1200:0)+(block.w<140?90:0);
   if(/[。！？；]/u.test(block.s.slice(0,-2)))cost+=19;
   const awkward=(a,b)=>(/^(的|了|着|过|地|得|们)/u.test(b)?24:0)+(/(的|就|同时|以及|和|或|对|由|在|把|也|比|向|给|但|让|及|通过|将)$/u.test(a)?15:0);
   cost+=awkward(block.s,raw.slice(ix[j]));
   if(/[，。：；][^，。：；]{1,2}$/u.test(block.s))cost+=28;
   function keep(lines,extra){
    const score=dp[j].score+cost+extra;
    if(!dp[i]||score<dp[i].score)dp[i]={score,j,lines}
   }
   if(block.w<=limit)keep([block.s],0);
   if(maxLines>1)for(let k=i+1;k<j;k++){
    const a=line(i,k);if(a.w>limit)break;
    const b=line(k,j);if(b.w>limit||!a.s||!b.s)continue;
    keep([a.s,b.s],5+(/[，。：；][^，。：；]{1,2}$/u.test(a.s)?27:0)+awkward(a.s,b.s)+Math.abs(a.w-b.w)/45+endCost(a.s)*.42+(Math.min(a.w,b.w)<135?65:0))
   }
  }
 }
 if(!dp[0])throw Error('字幕有无法安全放入一行的长词，请检查 terms 或独立网址');
 const out=[];
 for(let i=0;i<n;i=dp[i].j)out.push({start:frame(ix[i]),end:frame(ix[dp[i].j]),lines:dp[i].lines});
 if(out.flatMap(c=>c.lines).join('').replace(/\s/g,'')!==raw.replace(/\s/g,''))throw Error('字幕与原稿不符');
 return out
}
function problems(caps){
 return caps.flatMap((c,i)=>{
  let r=[];if(c.end-c.start<24)r.push('字幕 '+(i+1)+' 不足 0.8 秒');
  if(c.lines.some(s=>width(s)>810))r.push('字幕 '+(i+1)+' 超宽');
  if(c.lines.length===2&&c.lines.some(s=>s.replace(/\p{P}/gu,'').trim().length<2))r.push('字幕 '+(i+1)+' 孤字换行');
  return r
 })
}
module.exports={arrange,problems,width,boundaries};
