import React from "react";
import {Img,staticFile} from "remotion";
import {SourceTranslationOverlay,SourceTranslationLabel} from "./SourceTranslationOverlay";
import {SourcePointer} from "./SourcePointer";
import {POINTER_STYLE} from "./source-pointer-style.cjs";
import {sourceFocusGeometry,sourceSelectionGeometry,type SourceFocusPlan} from "./source-focus-geometry.cjs";
export type {SourceFocusPlan};
export type SourceFocusMark = {id:string;type:string;x:number;y:number;x2?:number;y2?:number;width?:number;height?:number;color?:string;strokeWidth?:number;opacity?:number;drawProgress?:number};
export const SourceFocus:React.FC<{plan:SourceFocusPlan;width:number;height:number;elapsedMs:number;marks?:SourceFocusMark[]}> = ({plan,width,height,elapsedMs,marks=[]}) => {
  const progress=Math.max(0,Math.min(1,elapsedMs/plan.durationMs));
  const pose=sourceFocusGeometry(plan,width,height,progress);
  const selection=sourceSelectionGeometry(plan,width,height,progress);
  return <div style={{position:"absolute",inset:0,pointerEvents:"none"}}>
    <div style={{position:"absolute",left:pose.mask.x,top:pose.mask.y,width:pose.mask.width,height:pose.mask.height,overflow:"hidden",borderRadius:4,
      boxShadow:"0 10px 26px rgba(7,3,15,.15)",outline:"1.5px solid rgba(180,158,211,.5)"}}>
      <div style={{position:"absolute",left:pose.x-pose.mask.x,top:pose.y-pose.mask.y,
        width:plan.sourceWidth,height:plan.sourceHeight,transform:`scale(${pose.scale})`,transformOrigin:"0 0"}}>
        <Img src={staticFile(plan.sourceAsset)} style={{position:"absolute",inset:0,width:"100%",height:"100%",maxWidth:"none"}} />
        <SourceTranslationOverlay treatment={plan.translationOverlay} sourceWidth={plan.sourceWidth} sourceHeight={plan.sourceHeight}/>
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
    <SourceTranslationLabel treatment={plan.translationOverlay}/>
    {selection&&selection.opacity>0?<svg width={width} height={height} style={{position:'absolute',inset:0,overflow:'visible',opacity:selection.opacity}}>
      {selection.draw>0?<g>
        <rect x={selection.rect.x} y={selection.rect.y} width={selection.rect.width} height={selection.rect.height} fill={POINTER_STYLE.selectionFill} stroke="rgba(255,255,255,.9)" strokeWidth={5.5} rx={3}/>
        <rect x={selection.rect.x} y={selection.rect.y} width={selection.rect.width} height={selection.rect.height} fill="none" stroke={POINTER_STYLE.selectionStroke} strokeWidth={2.5} rx={3}/>
      </g>:null}
      {selection.draw>.94?[[0,0],[1,0],[0,1],[1,1]].map(([dx,dy],i)=><rect key={i} x={selection.rect.x+dx*selection.rect.width-4} y={selection.rect.y+dy*selection.rect.height-4} width={8} height={8} fill="#fff" stroke={POINTER_STYLE.selectionStroke}/>):null}
      <SourcePointer x={selection.cursor.x} y={selection.cursor.y} width={width} height={height} pressed={selection.pressed} pressProgress={selection.pressProgress}/>
    </svg>:null}
  </div>;
};
