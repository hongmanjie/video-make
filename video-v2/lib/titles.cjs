'use strict'
const fs=require('fs'),path=require('path'),{width}=require('./captions.cjs');
const catalog='public/topic-marks';
const files=dir=>fs.existsSync(dir)?fs.readdirSync(dir,{withFileTypes:true}).filter(e=>e.isFile()).map(e=>e.name):[];
function logoPath(input,f){
 if(typeof f!=='string'||!/\.(svg|png|webp|jpe?g)$/i.test(f))throw Error('标识文件格式不支持');
 if(files(input).includes(f))return path.join(input,f);
 if(files(catalog).includes(f))return path.join(catalog,f);
 throw Error('未找到主题标识 '+f)
}
function suggest(input,raw){
 const found=files(input).filter(f=>/^logo[-_0-9]*\.(svg|png|webp|jpe?g)$/i.test(f)).slice(0,2);
 if(found.length)return found;
 return files(catalog).filter(f=>f.endsWith('.svg')&&new RegExp('\\b'+f.slice(0,-4).replace(/[^a-zA-Z0-9_-]/g,'')+'\\b','i').test(raw)).slice(0,2)
}
const clean=s=>s.normalize('NFKC').replace(/(?<=\d),(?=\d{3})/g,'').replace(/(\d)\s+(?=%|亿|万|倍|吨|gb|tb|mb|秒|天|元|b\b)/gi,'$1').toLowerCase();
function titles(plan,raw,input){
 const errors=[],warnings=[];
 if(!plan.coverTitle)plan.coverTitle=[...plan.title];
 const rows=[['顶部',plan.title],['封面',plan.coverTitle]];
 if(plan.coverSubject&&plan.coverLogos?.length)errors.push('封面只选主题图或 Logo 组合之一');
 if(!plan.coverSubject&&!plan.coverLogos&&!plan.coverFocus&&!plan.cover)plan.coverLogos=suggest(input,plan.title.join(' '));
 if(plan.coverLogos){
  if(!Array.isArray(plan.coverLogos)||plan.coverLogos.length>2)throw Error('coverLogos 使用 1–2 个文件名');
  for(const f of plan.coverLogos)logoPath(input,f)
 }
 if(!plan.coverSubject&&!plan.coverLogos?.length&&!plan.coverFocus&&!plan.cover)warnings.push('尚未指定主体或 Logo。请检查首张图适不适合做封面。');
 const support=clean(raw);
 const titles={};
 for(const [type,lines] of rows){
  if(!Array.isArray(lines)||lines.length!==2||lines.some(t=>typeof t!=='string'||!t.trim()||/[\r\n]/.test(t))){
   errors.push(type+'标题必须恰好两行');continue
  }
  if(lines.some(line=>width(line)>795))errors.push(type+'标题过长，请缩短完整短语');
  titles[type]=lines.join(' ')
 }
 for(const [field,limit] of [['douyinTitle',30],['bilibiliTitle',60]]){
  const value=plan[field]??plan.title.join('，');
  if(typeof value!=='string'||!value.trim()||[...value].length>limit)errors.push(field+' 须在 '+limit+' 字内');
  else titles[field]=value
 }
 const fragments=plan.titleEvidence||[];
 if(!Array.isArray(fragments)||fragments.some(x=>typeof x!=='string'||!x.trim()||!raw.includes(x)))errors.push('titleEvidence 需要逐字摘自本期口播');
 if(!fragments.length)warnings.push('请核对标题主体与结果，建议填 titleEvidence 原句');
 const anchor=Array.isArray(fragments)&&fragments.length?clean(fragments.join(' ')):support;
 const protectedUnits=/\d+(?:\.\d+)*(?:%|亿|万|倍|吨|gb|tb|mb|秒|天|元|b)?/gi;
 const seen=anchor.match(protectedUnits)||[];
 for(const [k,text] of Object.entries(titles)){
  for(const n of clean(text).match(protectedUnits)||[])if(!seen.includes(n))errors.push(k+' 数值或单位未在标题依据中出现「'+n+'」');
  if(/传闻|据传|传出|据称|被曝|爆料|疑似|预计|有望|或将|预测/.test(anchor)&&!/传闻|据传|传出|据称|被曝|爆料|疑似|预计|有望|或将|预测|或|可能|据报道/.test(text))errors.push(k+' 缺少传闻或预测限定词');
  if(/碾压|暴涨|封神|炸裂|吊打|史上|全球首|彻底|首次/.test(text))warnings.push(k+' 含强判断，需核对比较范围和原始措辞');
  if(/增长|提升|增加|暴涨/.test(text)&&/倍/.test(text))warnings.push(k+' 请区分增幅和最终倍数，并标出比较对象')
 }
 return {titles,errors:[...new Set(errors)],warnings:[...new Set(warnings)]}
}
module.exports={titles,logoPath,suggest};
