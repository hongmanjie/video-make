// Geometry is measured in the same physical source pixels as the retained crop.
const clamp = x => Math.min(1,Math.max(0,x));
const ease = x => {x=clamp(x);return x*x*x*(x*(x*6-15)+10);};
const view = (bounds,width,height) => {
  const scale=Math.min(width/bounds.width,height/bounds.height);
  const mask={x:(width-bounds.width*scale)/2,y:(height-bounds.height*scale)/2,width:bounds.width*scale,height:bounds.height*scale};
  return {scale,x:mask.x-bounds.x*scale,y:mask.y-bounds.y*scale,mask};
};
const whole=(b,width,height,inset)=>{
  const pose=view(b,width-2*inset,height);
  pose.x+=inset;
  pose.mask.x+=inset;
  return pose;
};
const framed=(b,layout,width,height)=>{
  if(!layout)return view(b,width,height);
  const scale=layout.scale;
  const mask={x:(width-b.width*scale)/2,y:(layout.plotHeight-b.height*scale)/2,width:b.width*scale,height:b.height*scale};
  return {scale,x:mask.x-b.x*scale,y:mask.y-b.y*scale,mask};
};
const blend=(from,to,t)=>{
  if(t<=0)return from;
  if(t>=1)return to;
  const mix=(a,b)=>a+(b-a)*t;
  return {scale:mix(from.scale,to.scale),x:mix(from.x,to.x),y:mix(from.y,to.y),
    mask:Object.fromEntries(['x','y','width','height'].map(k=>[k,mix(from.mask[k],to.mask[k])]))};
};
exports.sourceFocusGeometry = (plan,width,height,progress) => {
  const hold=plan.preset==='pointer-select-focus-v2' ? plan.selectionEndProgress??.42 : 0;
  const from=plan.overviewInset && !plan.viaBounds
    ? whole(plan.fromBounds,width,height,plan.overviewInset??0) : framed(plan.fromBounds,plan.fromPanel,width,height);
  // A measured destination lane can keep a single post clear of the player buttons.
  // Leave the overview and its selection in the original full-stage coordinates.
  const lane=!plan.panelLayout && !plan.viaBounds && plan.readingViewport;
  const to=framed(plan.toBounds,plan.panelLayout,lane ? lane.width : width,height);
  if(lane){
    to.x+=lane.left;
    to.mask.x+=lane.left;
  }
  const p=clamp(progress);
  if(plan.viaBounds){
    const full=whole(plan.viaBounds,width,height,plan.overviewInset??0);
    return p<=.5 ? blend(from,full,ease(p/.47)) : blend(full,to,ease((p-.53)/.47));
  }
  if(plan.preset==='x-post-open-v1'){
    // Move on the first frame after the establishing view, then brake to a stable hold.
    return blend(from,to,p*(.32+p*(2.36-1.68*p)));
  }
  return blend(from,to,ease((p-hold)/(1-hold)));
};
exports.sourceSelectionGeometry=(plan,width,height,progress)=>{
  if(plan.preset!=='pointer-select-focus-v2')return null;
  const pose=whole(plan.fromBounds,width,height,plan.overviewInset??0),b=plan.toBounds,p=clamp(progress),hold=plan.selectionEndProgress??.42;
  const approach=ease(p/.12),draw=ease((p-.17)/(hold-.17)),fade=1-clamp((p-hold)/.12);
  const rect={x:pose.x+b.x*pose.scale,y:pose.y+b.y*pose.scale,width:b.width*pose.scale,height:b.height*pose.scale};
  return {rect:{...rect,width:rect.width*draw,height:rect.height*draw},
    cursor:{x:rect.x-26*(1-approach)+rect.width*draw,y:rect.y-20*(1-approach)+rect.height*draw},
    pressed:p>=.12&&p<=hold,opacity:fade,draw,pressProgress:clamp((p-.12)/.06)};
};
