// Paragraph-scale reading clocks. A narration cue is not a new camera shot.
const stable=v=>v&&typeof v==='object'?Array.isArray(v)?v.map(stable):Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])])):v;
const key=v=>JSON.stringify(stable(v));
const clamp=n=>Math.min(1,Math.max(0,Number(n)||0));
const smooth=t=>t*t*(3-2*t);
exports.viewportMask=(width,height,{left=0,right=0,top=0,bottom=0},progress)=>{
 if(progress<=0)return undefined;
 const alpha=(1-Math.min(1,progress/.72))**2;
 const outside=`rgba(0,0,0,${alpha})`;
 const axis=(direction,extent,before,after)=>{
  const a=Math.max(0,before),b=Math.max(0,after);
  return `linear-gradient(to ${direction}, ${outside} ${Math.max(0,a-16)}px, #000 ${a}px, #000 ${extent-b}px, ${outside} ${Math.min(extent,extent-b+16)}px)`;
 };
 return {maskImage:`${axis('right',width,left,right)}, ${axis('bottom',height,top,bottom)}`,maskComposite:'intersect'};
};
const framing=m=>key([m.kind,m.asset,m.imageWidth,m.imageHeight,m.fit??'contain',m.focus??'50% 50%',m.scroll??null,m.viewerTextTreatment??null]);
const marks=m=>key((m.callouts??[]).map(c=>Object.fromEntries(['type','x','y','width','height','color','targetText','sourceId','animation','brushStyle','startMs','drawMs','startProgress','endProgress'].map(k=>[k,c[k]]))));
exports.readingClocks=(shots,fps=30,carrySelection=false,continuousEvidence=false)=>{
 const at=ms=>Math.round(ms*fps/1000);
 const out=shots.map(s=>({offsetMs:0,durationMs:Math.max(1,s.endMs-s.startMs),annotationOffsetMs:0,
  annotationDurationMs:Math.max(1,s.endMs-s.startMs),selectionOffsetMs:0,selectionDurationMs:Math.max(1,at(s.endMs)-at(s.startMs))*1000/fps}));
 for(const annotation of [false,true]){
  let i=0;
  while(i<shots.length){
   const first=shots[i],m=first.media??{};let j=i+1;
   if(m.kind==='image')while(j<shots.length){
    const next=shots[j],previous=shots[j-1],n=next.media??{};
    if(n.kind!=='image'||Math.abs(next.startMs-previous.endMs)>1000/fps+.01||framing(n)!==framing(m)||(annotation&&marks(n)!==marks(m)))break;
    j++;
   }
   for(let k=i;k<j;k++){
    if(annotation){out[k].annotationOffsetMs=shots[k].startMs-first.startMs;out[k].annotationDurationMs=shots[j-1].endMs-first.startMs;}
    else{out[k].offsetMs=shots[k].startMs-first.startMs;out[k].durationMs=shots[j-1].endMs-first.startMs;}
   }
   i=j;
  }
 }
 if (carrySelection) {
  for(let first=0;first<shots.length;) {
   const view=shots[first].media;
   let next=first+1;
   if(view?.textSelection) {
    const identity=key([view.asset,view.textSelection,view.viewerTextTreatment??null]);
    while(next<shots.length && shots[next-1].endMs===shots[next].startMs) {
     const media=shots[next].media;
     if(!media?.textSelection||key([media.asset,media.textSelection,media.viewerTextTreatment??null])!==identity)break;
     next++;
    }
    const from=at(shots[first].startMs),duration=(at(shots[next-1].endMs)-from)*1000/fps;
    for(let i=first;i<next;i++) {
     out[i].selectionOffsetMs=(at(shots[i].startMs)-from)*1000/fps;
     out[i].selectionDurationMs=duration;
    }
   }
   first=next;
  }
 }
 if (continuousEvidence) {
  const shown = new Set();
  let atReturn = false;
  for (const [i,shot] of shots.entries()) {
   const media = shot.media;
   if (media?.xCaptureLayout !== 'full-interface') continue;
   const url = media.captureUrl ?? media.sourceUrl ?? '';
   const identity = /^(?:https?:\/\/)(?:(?:www|mobile)\.)?(?:x|twitter)\.com\/[^/]+\/status\/(\d+)/i.exec(url)?.[1]
    ?? media.userScreenshot?.originalSha256 ?? media.asset;
   const offset = media.textSelection ? out[i].selectionOffsetMs : out[i].offsetMs;
   if (offset === 0) {
    atReturn = shown.has(identity);
    shown.add(identity);
   }
   out[i].settledPost = atReturn;
  }
 }
 return out;
};
exports.scrollPose=(elapsedMs,durationMs,scroll,maxScroll)=>{
 const from=clamp(scroll.from),to=clamp(scroll.to);
 const a=Math.max(0,Number(scroll.holdStartMs)||0),b=Math.max(0,Number(scroll.holdEndMs)||0);
 const p=smooth(clamp((elapsedMs-a)/Math.max(1,durationMs-a-b)));
 return {offset:(from+(to-from)*p)*Math.max(0,maxScroll),progress:p,scale:1};
};
exports.readingViewportPose=(elapsedMs,durationMs,scroll,sourceWidth,sourceHeight,stageWidth,stageHeight,entryMs=0,refined=false)=>{
 const column=scroll.column??{x:0,width:sourceWidth};
 const columnScale=stageWidth/column.width;
 const overflow=sourceHeight*columnScale-stageHeight;
 if(overflow<=24||scroll.to<scroll.from)return null;
 const overview=scroll.overviewMs??0;
 const delay=overview?entryMs:0;
 const held=overview?{...scroll,holdStartMs:Math.max(scroll.holdStartMs??0,overview+delay)}:scroll;
 const offset=exports.scrollPose(elapsedMs,durationMs,held,overflow).offset;
 const lead=scroll.openingPost ? 0 : Math.min(refined?180:150,overview/4);
 const p=clamp((elapsedMs-delay-lead)/Math.max(1,overview-lead));
 const progress=overview ? scroll.openingPost ? p*(.32+p*(2.36-1.68*p)) : smooth(p) : 1;
 const contain=Math.min(stageWidth/sourceWidth,stageHeight/sourceHeight);
 const lerp=(from,to)=>from+(to-from)*progress;
 const scale=refined?contain*(columnScale/contain)**progress:lerp(contain,columnScale);
 const x=refined ? stageWidth/2-lerp(sourceWidth/2,column.x+column.width/2)*scale
  : lerp((stageWidth-sourceWidth*contain)/2,-column.x*columnScale);
 const y=refined ? stageHeight/2-lerp(sourceHeight/2,(stageHeight/2+offset)/columnScale)*scale
  : lerp((stageHeight-sourceHeight*contain)/2,-offset);
 return {
  x,y,progress,
  width:sourceWidth*scale,height:sourceHeight*scale,scale,
  settled:progress===1,
 };
};
exports.isReadingFocus=(plan,media,previous)=>{
 if(media?.scroll||previous?.scroll)return true;
 if([media?.contentKind,previous?.contentKind].some(k=>k==='chart'||k==='table'))return false;
 return !!plan&&plan.sourceHeight/plan.sourceWidth>1.8&&[plan.fromBounds,plan.toBounds].every(b=>b&&b.x===0&&b.width===plan.sourceWidth);
};
