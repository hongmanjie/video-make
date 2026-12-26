'use strict'
const {guide,normalized}=require('./director.cjs');
const str=v=>typeof v==='string'&&v.trim().length>0;
const comparable=[3,14,16,34,35];
function values(s){
 switch(s.type){
 case 1:case 2:return [s.year,s.factor];
 case 3:case 14:return s.values;
 case 4:return [s.factor];
 case 13:return [s.percent];
 case 16:return s.seconds;
 case 34:case 35:return s.rows.map(r=>r[1]);
 default:return []
 }
}
const nums=s=>(String(s).normalize('NFKC').replace(/(?<=\d),(?=\d{3}(?:[^\d]|$))/g,'').match(/[+-]?\d+(?:\.\d+)?/g)||[]).map(Number);
function audit(plan,raw,ctx){
 const errors=[],warnings=[],bindings=[],suggestions=[];
 const allowed=f=>Object.hasOwn(ctx.hashes,f);
 for(const [i,s] of plan.shots.entries()){
  let prev=plan.shots[i-1],text=raw.slice(s.from,plan.shots[i+1]?.from??raw.length);
  const err=x=>errors.push('第 '+(i+1)+' 镜 '+x),warn=x=>warnings.push('第 '+(i+1)+' 镜 '+x);
  suggestions.push({shot:i+1,selected:s.type,...guide(text,prev?.type)});
  if(prev?.type===s.type)warn('连续使用同一动画，建议考虑 '+suggestions.at(-1).types.join(' / '));
  if(s.images?.some(f=>plan.shots.slice(0,Math.max(0,i-1)).some(k=>k.images?.includes(f))&&!prev?.images?.includes(f)))warn('重复回看原图，确认旁白有回指');
  if([12,33,36,44].includes(s.type)&&!ctx.lines(s.images[0]).length)warn('未找到本图有效 OCR，须人工核对完整区域');
  if(s.type===33||s.type===44){
   const ocr=normalized(ctx.lines(s.images[0]).map(x=>x.text).join(''));
   for(const q of s.type===33?[s.quote]:s.items)if(!ocr.includes(normalized(q)))warn('请按原图核对摘录「'+q+'」')
  }
  let vs=values(s);
  if(!vs.length)continue;
  const refs=s.sources;
  if(!Array.isArray(refs)||![1,vs.length].includes(refs.length)){err('请提供 sources，共用一条或每个值一条，包含 file、metric、period、unit、quote');continue}
  if(refs.some(r=>!r||!allowed(r.file)||!['metric','period','unit','quote'].every(k=>str(r[k])))){err('来源文件不存在或证据字段缺失');continue}
  const keys=new Set(refs.map(r=>JSON.stringify([r.period.trim(),r.metric.trim(),r.unit.trim()])));
  if(comparable.includes(s.type)&&keys.size>1){
   if(s.type!==34&&s.type!==35){err('比较口径不同，请改为独立读数');continue}
   s.originalType=s.type;s.type=35;s.independent=true;s.unit='分别统计';
   s.scopes=refs.map(r=>[r.metric,r.period,r.unit].join(' · '));
   if(s.scopes.some(x=>[...x].length>35))err('独立读数说明超过 35 字，请拆镜');
   warn('指标、周期或单位不同，已取消共同标尺，分别标明口径')
  }
  if(s.type===34&&!s.unit.normalize('NFKC').includes(refs[0].unit.normalize('NFKC')))err('图表标题必须包含来源单位');
  if(s.type===34&&/全年/.test(s.unit)&&!/(全年|年度|一整年)/.test(refs[0].period))err('图表写有全年，来源未标明同一年度');
  const seen=new Set();
  for(const [j,v] of vs.entries()){
   const r=refs.length===1?refs[0]:refs[j],ocr=ctx.lines(r.file).map(x=>x.text).join('');
   const numbers=nums(v);
   if(numbers.length?numbers.some(x=>!nums(r.quote).includes(x)):!normalized(r.quote).includes(normalized(v)))err('第 '+(j+1)+' 项的值未在来源摘录中找到，请核对单位、原文或改用截图');
   if((s.type===13||s.type===14||/[%％]/.test(String(v)+r.unit))&&!str(r.base))err('百分比需填写 base 说明分母或比较基准');
   if(s.type===35&&!s.independent&&r.unit!=='文本'&&numbers.length&&/[^\d.,\s+-]/.test(v)&&!String(v).normalize('NFKC').includes(r.unit.normalize('NFKC')))err('第 '+(j+1)+' 行单位和来源不一致');
   if(s.type===35&&!s.independent&&numbers.length===0&&vs.some(x=>nums(x).length))err('数量与文字状态请分开呈现');
   if(!seen.has(r)){
    if(!ocr||!normalized(ocr).includes(normalized(r.quote)))warn('对照 '+r.file+' 人工核实来源摘录和统计条件');
    if(s.images?.length&&!s.images.includes(r.file)&&!s.independent)err('画面和来源不一致，请展示对应原图');
    bindings.push({shot:i+1,...r,sha256:ctx.hashes[r.file]});seen.add(r)
   }
  }
 }
 if(plan.coverFocus){
  let {value,label,source}=plan.coverFocus;
  if(!str(value)||!str(label)||value.length>22||label.length>22||!allowed(source))errors.push('coverFocus 需简短 value、label 和原图 source');
  else if(nums(value).some(x=>!nums(raw).includes(x)&&!bindings.some(b=>b.file===source&&nums(b.quote).includes(x))))errors.push('封面数字缺少口播或本图依据')
 }
 for(const m of raw.matchAll(/\d+(?:\.\d+)?[%％]/g)){
  if(!bindings.some(b=>str(b.base)&&nums(b.quote).includes(parseFloat(m[0]))))warnings.push('口播 '+m[0]+' 需复核来源与基准，不能由不同口径的数字推导')
 }
 return {errors:[...new Set(errors)],warnings:[...new Set(warnings)],bindings,suggestions}
}
module.exports={audit};
