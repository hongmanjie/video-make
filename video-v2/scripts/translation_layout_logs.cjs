// Consume actual browser font measurements in the existing still batch.
const PREFIX='SOURCE_TRANSLATION_LAYOUT ';
const translationReports=()=>{
 const reports=new Map();
 return {accept:(log)=>{
  const text=String(log?.text ?? '');const at=text.indexOf(PREFIX);if(at<0)return;
  let item;try{item=JSON.parse(text.slice(at+PREFIX.length));}catch{item={status:'invalid',invalid:'malformed layout report'};}
  const key=[item.sourceAssetSha256,item.sourceWidth,item.sourceHeight].join(':');reports.set(key,item);
 },values:()=>Array.from(reports.values())};
};
const translationProblems=reports=>reports.flatMap(report=>{
 if(report.status!=='pass')return [report.invalid || ('layout '+report.status)];
 if(!Array.isArray(report.regions)||!report.regions.length)return ['missing measured translation regions'];
 return report.regions.filter(r=>r.overflow || !Number.isFinite(r.fontSize) || r.fontSize<=0).map(r=>'region '+r.id+' overflow or invalid font');
});
module.exports={translationReports,translationProblems};
