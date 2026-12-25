import React from "react";
import {SurfaceContext} from './StudioSurface';
import {LayoutContext} from "./VisualV5";
import {Img,staticFile} from "remotion";
import {SourceTranslationOverlay,SourceTranslationLabel} from "./SourceTranslationOverlay";
import {SourcePointer} from "./SourcePointer";
import {POINTER_STYLE} from "./source-pointer-style.cjs";
import {sourceFocusGeometry,sourceSelectionGeometry,type SourceFocusPlan} from "./source-focus-geometry.cjs";
export type {SourceFocusPlan};
export type SourceFocusMark = {id:string;type:string;x:number;y:number;x2?:number;y2?:number;width?:number;height?:number;color?:string;strokeWidth?:number;opacity?:number;drawProgress?:number};
export const SourceFocus:React.FC<{plan:SourceFocusPlan;width:number;height:number;elapsedMs:number;marks?:SourceFocusMark[];compactPointer?:boolean}> = ({plan,width,height,elapsedMs,marks=[],compactPointer}) => {
  const {safeReading}=React.useContext(LayoutContext);
  const progress=Math.max(0,Math.min(1,elapsedMs/plan.durationMs));
  const pose=sourceFocusGeometry(plan,width,height,progress);
  const paper=React.useContext(SurfaceContext);
  const extend=paper && (pose.mask.width>=width*.88 || plan.readingViewport) && !plan.panelLayout && !plan.fromPanel;
  const selection=sourceSelectionGeometry(plan,width,height,progress);
  const fade=(p:number)=>Math.max(0,Math.min(1,p));
  const legend=plan.viaBounds && progress<.5 ? plan.fromPanel : plan.panelLayout;
  const opacity=plan.viaBounds && progress<.5 ? fade(1-progress/.24) : fade((progress-.78)/.22);
  const leaving=plan.viaBounds && progress<.5;
  const score=leaving ? plan.fromPanel?.score : plan.panelLayout?.score;
  const highlight=plan.highlightPx;
  const drag=elapsedMs*30/1000-((plan.dragFrame??0)-(plan.startFrame??0));
  const linear=plan.dragFrame===undefined?fade((progress-.35)/.39):fade((drag+1)/14);
  const draw=safeReading ? linear*(.55+.45*linear*(3-2*linear)) : linear;
  const scoreTime=((plan.scoreFrame??0)-(plan.startFrame??0))*1000/30;
  const scoreInk=leaving ? opacity : fade((elapsedMs-scoreTime+120)/190);
  // The opening push stays clear. For a drag, soften only outside the measured line.
  // For a box selection, retain the complete target including its surrounding context.
  const line=highlight && plan.dragFrame!==undefined;
  const amount=!plan.contextBlur ? 0 : line
    ? fade((drag+1)/4)*fade((20-drag)/6)
    : selection ? fade((progress-.15)/.14)*fade((.79-progress)/.29) : 0;
  const box=line?{x:highlight[0],y:highlight[1],width:highlight[2],height:highlight[3]}:plan.toBounds;
  const margin=4/pose.scale;
  const pixels=<>
    <Img src={staticFile(plan.sourceAsset)} style={{position:"absolute",inset:0,width:"100%",height:"100%",maxWidth:"none"}} />
    <SourceTranslationOverlay treatment={plan.translationOverlay} sourceWidth={plan.sourceWidth} sourceHeight={plan.sourceHeight}/>
  </>;
  return <div style={{position:"absolute",inset:0,pointerEvents:"none",background:plan.panelLayout||plan.fromPanel?'white':undefined}}> 
    {extend && <div style={{position:'absolute',top:pose.mask.y,width,height:pose.mask.height,background:paper}}/>}
    <div style={{position:"absolute",left:pose.mask.x,top:pose.mask.y,width:pose.mask.width,height:pose.mask.height,overflow:"hidden",borderRadius:plan.panelLayout||plan.fromPanel||extend?0:4,
      ...(plan.panelLayout||plan.fromPanel||extend?{}:{boxShadow:"0 10px 26px rgba(7,3,15,.15)",outline:"1.5px solid rgba(180,158,211,.5)"})}}>
      <div style={{position:"absolute",left:pose.x-pose.mask.x,top:pose.y-pose.mask.y,
        width:plan.sourceWidth,height:plan.sourceHeight,transform:`scale(${pose.scale})`,transformOrigin:"0 0"}}>
        <div style={{position:'absolute',inset:0,
          filter:amount>0?'blur('+(3.6*amount/pose.scale)+'px) brightness('+(1-.04*amount)+')':undefined}}>{pixels}</div>
        {amount>0 && <div data-context-focus="blur-context" style={{position:'absolute',inset:0,
          clipPath:'inset('+[box.y,plan.sourceWidth-box.x-box.width,plan.sourceHeight-box.y-box.height,box.x]
            .map(d=>Math.max(0,d-margin)+'px').join(' ')+' round '+margin+'px)'}}>{pixels}</div>}
        {highlight && <div style={{position:'absolute',left:highlight[0]-4,top:highlight[1]-3,
          width:(highlight[2]+8)*draw,height:highlight[3]+6,
          mixBlendMode:'multiply',background:plan.dragFrame===undefined?'#86fb7a':safeReading?'linear-gradient(102deg,#89caff94,#90a9ff70)':'rgba(86,151,241,.31)',borderRadius:3}}/>}
        {score && !plan.liftPx && scoreInk>0 && <div style={{position:'absolute',left:score[0]-score[3]*.14,top:score[1]-score[3]*.12,
          width:(score[2]+score[3]*.28)*scoreInk,height:score[3]*1.24,
          background:'#ffdf76',mixBlendMode:'multiply',borderRadius:score[3]*.2}}/>}
      </div>
      <svg viewBox={`0 0 ${plan.sourceWidth} ${plan.sourceHeight}`} style={{position:"absolute",left:pose.x-pose.mask.x,top:pose.y-pose.mask.y,width:plan.sourceWidth*pose.scale,height:plan.sourceHeight*pose.scale,overflow:"visible"}}>
        {marks.map(mark=>{
          const attrs={fill:"none",stroke:mark.color??"#e17670",strokeWidth:mark.strokeWidth??4,opacity:mark.opacity??1,vectorEffect:"non-scaling-stroke" as const,strokeLinecap:"round" as const};
          if(mark.type==='rect')return <rect key={mark.id} x={mark.x} y={mark.y} width={mark.width} height={mark.height} {...attrs}/>;
          if(mark.type==='circle')return <ellipse key={mark.id} cx={mark.x+(mark.width??0)/2} cy={mark.y+(mark.height??0)/2} rx={(mark.width??0)/2} ry={(mark.height??0)/2} {...attrs}/>;
          return <line key={mark.id} x1={mark.x} y1={mark.y} x2={mark.x2??mark.x+(mark.width??0)} y2={mark.y2??mark.y} pathLength={1} strokeDasharray="1" strokeDashoffset={1-(mark.drawProgress??1)} {...attrs}/>;
        })}
      </svg>
    </div>
    {legend && opacity>0 && <div style={{position:'absolute',inset:0,opacity}}>
      <div style={{position:'absolute',left:64,right:64,top:legend.plotHeight-3,borderTop:'1px solid #dce4e7'}}/>
      {legend.legend.map((box,i)=><div key={i} style={{position:'absolute',left:box.left,top:box.top,
        width:box.width*box.scale,height:box.height*box.scale,overflow:'hidden'}}>
        <Img src={staticFile(plan.sourceAsset)} style={{position:'absolute',maxWidth:'none',
          width:plan.sourceWidth*box.scale,height:plan.sourceHeight*box.scale,left:-box.x*box.scale,top:-box.y*box.scale}}/>
      </div>)}
    </div>}
    <SourceTranslationLabel treatment={plan.translationOverlay}/>
    {highlight && plan.dragFrame!==undefined && drag>=-4 && drag<20 &&
      <svg width={width} height={height} style={{position:'absolute',inset:0,opacity:fade((drag+4)/4)*fade((20-drag)/5)}}>
        <SourcePointer x={pose.x+(highlight[0]+highlight[2]*draw)*pose.scale-14*fade(-drag/4)}
          y={pose.y+(highlight[1]+highlight[3]*.67)*pose.scale} width={width} height={height}
          pressed={drag>=0 && drag<14} pressProgress={fade(drag/2)} sizeRatio={.79}/>
      </svg>}
    {selection&&selection.opacity>0?<svg width={width} height={height} style={{position:'absolute',inset:0,overflow:'visible',opacity:selection.opacity}}>
      {selection.draw>0?<g>
        <rect x={selection.rect.x} y={selection.rect.y} width={selection.rect.width} height={selection.rect.height} fill={POINTER_STYLE.selectionFill} stroke="rgba(255,255,255,.9)" strokeWidth={5.5} rx={3}/>
        <rect x={selection.rect.x} y={selection.rect.y} width={selection.rect.width} height={selection.rect.height} fill="none" stroke={POINTER_STYLE.selectionStroke} strokeWidth={2.5} rx={3}/>
      </g>:null}
      {selection.draw>.94?[[0,0],[1,0],[0,1],[1,1]].map(([dx,dy],i)=><rect key={i} x={selection.rect.x+dx*selection.rect.width-4} y={selection.rect.y+dy*selection.rect.height-4} width={8} height={8} fill="#fff" stroke={POINTER_STYLE.selectionStroke}/>):null}
      <SourcePointer x={selection.cursor.x} y={selection.cursor.y} width={width} height={height} pressed={selection.pressed} pressProgress={selection.pressProgress} sizeRatio={compactPointer ? .79 : 1}/>
    </svg>:null}
  </div>;
};
