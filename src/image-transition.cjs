// Cover-up timing ported from video-v3. Annotation/focus clocks stay independent.
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>{x=clamp(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;};
exports.coverUpPose=(elapsedMs,durationMs,height)=>{
  const t=clamp(elapsedMs/Math.max(1,durationMs)),p=ease(t);
  return {progress:p,complete:t>=1,incomingClipTop:(1-p)*height,incomingY:(1-p)*height*.25,
    previousClipBottom:p*height,previousY:-p*height*.075,previousScale:1-p*.055,opacity:1};
};
// Both surfaces share a single moving edge. Keep the outgoing frame at full scale.
exports.rollUpPose=(elapsedMs,durationMs,height)=>{
  const t=clamp(elapsedMs/Math.max(1,durationMs)),p=t*t*(3-2*t);
  return {progress:p,complete:t>=1,incomingClipTop:(1-p)*height,incomingY:(1-p)*height,
    previousClipBottom:p*height,previousY:-p*height,previousScale:1,opacity:1};
};
exports.openingPose=(elapsedMs,durationMs,height)=>{
  const t=clamp(elapsedMs/Math.max(1,durationMs)),p=.32+.68*(1-Math.pow(1-t,4));
  return {progress:p,complete:t>=1,incomingClipTop:(1-p)*height,incomingY:(1-p)*height*.42,
    previousClipBottom:p*height,previousY:0,previousScale:1,opacity:.72+.28*clamp(t/.22)};
};
const contain=(media,width,height)=>{
  const w=media?.imageWidth,h=media?.imageHeight;
  if(!w||!h||media.fit==='cover'||media.scroll||media.viewerTextTreatment?.mode==='parallel-translation')return {x:0,y:0,width,height};
  const scale=Math.min(width/w,height/h);
  return {x:(width-w*scale)/2,y:(height-h*scale)/2,width:w*scale,height:h*scale};
};
exports.transitionRegion=(media,previous,width,height)=>{
  const a=contain(media,width,height),b=previous?contain(previous,width,height):a;
  const x=Math.max(0,Math.min(a.x,b.x)-8),y=Math.max(0,Math.min(a.y,b.y)-8);
  const right=Math.min(width,Math.max(a.x+a.width,b.x+b.width)+8),bottom=Math.min(height,Math.max(a.y+a.height,b.y+b.height)+8);
  return {x,y,width:right-x,height:bottom-y};
};

// A large readable reveal; source is already visible on frame zero.
exports.impactPose=(elapsedMs,durationMs)=>{
 const t=clamp(elapsedMs/Math.max(1,durationMs)),p=1-Math.pow(1-t,4);
 const scale=t<.68?.76+(1.035-.76)*(1-Math.pow(1-t/.68,3)):1.035-.035*ease((t-.68)/.32);
 return {complete:t>=1,scale,y:140*(1-p),opacity:.72+.28*clamp(t/.2),blur:10*Math.pow(1-clamp(t/.55),2)};
};

const center = rect => ({x:rect.x+rect.width/2,y:rect.y+rect.height/2});
const between = (start,end,progress) => start+(end-start)*progress;
const smooth = (x) => { const t = clamp(x); return t*t*(3-2*t); };

const sourcePose = (previous,sourceWidth,height,refined,centeredEvidence) => {
  const source = contain(previous,sourceWidth,height);
  const previousSelection = previous.textSelection;
  const reading = refined && previous.scroll
    ? require('./visual-reading.cjs').readingViewportPose(Infinity,1,previous.scroll,previous.imageWidth,previous.imageHeight,sourceWidth,height,0,true)
    : null;
  return reading ?? (previousSelection
    ? require('./text-selection.cjs').readmeCameraPose(previousSelection,previous.imageWidth,previous.imageHeight,sourceWidth,height,Infinity,refined,centeredEvidence)
    : {...source,scale:source.width/previous.imageWidth});
};

exports.attachmentRestorePose = (previous, restore, width, height, sourceWidth, elapsedMs) => {
  const slotLeft=(width-sourceWidth)/2;
  // A post may have ended on a magnified quotation. Start from its exact final mask.
  const held=previous.readFocus?.length
    ? require('./source-focus-geometry.cjs').sourceFocusGeometry(
      {fromBounds:restore.fromBounds,toBounds:restore.fromBounds},sourceWidth,height,1)
    : sourcePose(previous,sourceWidth,height,true,true);
  const start={scale:held.scale,x:slotLeft+held.x-restore.crop.x*held.scale,y:held.y-restore.crop.y*held.scale};
  const bounds=restore.toBounds;
  const scale=Math.min(sourceWidth/bounds.width,height/bounds.height,1.25);
  const stop={scale,x:width/2-(bounds.x+bounds.width/2)*scale,y:height/2-(bounds.y+bounds.height/2)*scale};
  const t=smooth(elapsedMs/restore.durationMs);
  const edges=(b,p) => [Math.max(slotLeft,p.x+b.x*p.scale),Math.max(0,p.y+b.y*p.scale),
    Math.min(width-slotLeft,p.x+(b.x+b.width)*p.scale), Math.min(height,p.y+(b.y+b.height)*p.scale)];
  const from=edges(restore.fromBounds,start), to=edges(bounds,stop);
  const poseScale=start.scale*(stop.scale/start.scale)**t;
  return {scale:poseScale,
    x: width/2-between((width/2-start.x)/start.scale,(width/2-stop.x)/stop.scale,t)*poseScale,
    y: height/2-between((height/2-start.y)/start.scale,(height/2-stop.y)/stop.scale,t)*poseScale,
    edges:from.map((value,i)=>between(value,to[i],t)),
    rotateX:(held.rotateX??0)*(1-t),rotateY:(held.rotateY??0)*(1-t),rotateZ:(held.rotateZ??0)*(1-t)};
};

exports.attachmentPose = (media, previous, thumbnail, width, height, elapsedMs, durationMs, refined = false, detailBounds, viewports) => {
  const sourceWidth = viewports?.source ?? width;
  const targetWidth = viewports?.target ?? width;
  const previousPose = sourcePose(previous,sourceWidth,height,refined,viewports?.centeredEvidence);
  const origin = viewports?.restored ?? {...previousPose,x:(width-sourceWidth)/2+previousPose.x};
  const entry = {x:origin.x+thumbnail.x*origin.scale,y:origin.y+thumbnail.y*origin.scale,
    width:thumbnail.width*origin.scale,height:thumbnail.height*origin.scale};
  const measuredScale=viewports?.videoLead ? media.stageSubjectScale : undefined;
  const target = measuredScale ? {x:(targetWidth-media.imageWidth*measuredScale)/2,y:(height-media.imageHeight*measuredScale)/2,
    width:media.imageWidth*measuredScale,height:media.imageHeight*measuredScale} : contain(media,targetWidth,height);
  target.x += (width-targetWidth)/2;
  const targetScale = target.width/media.imageWidth;
  const startDetail = refined && detailBounds ? {
    x:target.x+detailBounds.x*targetScale, y:target.y+detailBounds.y*targetScale,
    width:detailBounds.width*targetScale, height:detailBounds.height*targetScale,
  } : target;
  const t = clamp(elapsedMs/Math.max(1,durationMs));
  const progress = refined ? smooth(t) : ease(t);
  const aperture = Object.fromEntries(Object.keys(entry).map(key=>[key,between(entry[key],target[key],progress)]));
  const scale = refined ? Math.max(aperture.width/between(startDetail.width,target.width,progress),
    aperture.height/between(startDetail.height,target.height,progress))
    : between(Math.max(entry.width/target.width,entry.height/target.height),1,progress);
  const point = center(aperture), destination = center(target), original = center(startDetail);
  const sourceCenterX = between(original.x,destination.x,progress);
  const sourceCenterY = between(original.y,destination.y,progress);
  const x=point.x-sourceCenterX*scale, y=point.y-sourceCenterY*scale;
  const thumbnailPose={x:x+startDetail.x*scale,y:y+startDetail.y*scale,
    width:startDetail.width*scale,height:startDetail.height*scale};
  return {aperture,entry,thumbnailPose,scale,x,y,progress,
    detailOpacity:smooth((t-.10)/.40), postOpacity:1-smooth((t-.19)/.81),
    released:smooth(t/.30)};
};
