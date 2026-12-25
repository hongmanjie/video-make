import React from 'react';
import {useVideoConfig} from 'remotion';
import {POINTER_STYLE, pointerLayout} from './source-pointer-style.cjs';

/** Codex browser cursor artwork; visual tip stays on the exact source coordinate. */
export const SourcePointer:React.FC<{x:number;y:number;width:number;height:number;pressed:boolean;pressProgress:number;sizeRatio?:number}> = ({x,y,width,height,pressed,pressProgress,sizeRatio=1}) => {
  const {width:outputWidth} = useVideoConfig();
  const layout = pointerLayout({x,y,width,height,outputWidth,pressed,sizeRatio});
  const radius = sizeRatio*(18 + Math.max(0,Math.min(1,pressProgress))*7);
  // Video-only hold feedback. It does not move the pointer or selection coordinates.
  const haloX = Math.max(radius+3,Math.min(width-radius-3,x));
  const haloY = Math.max(radius+3,Math.min(height-radius-3,y));
  const glowFilter = layout.scale > 0
    ? `drop-shadow(0 0 ${POINTER_STYLE.glowNear/layout.scale}px rgba(51,156,255,.9)) drop-shadow(0 0 ${POINTER_STYLE.glowFar/layout.scale}px rgba(51,156,255,.48))`
    : undefined;
  return <>
    {pressed?<g opacity={.82}>
      <circle cx={haloX} cy={haloY} r={radius} fill={POINTER_STYLE.selectionFill} stroke="white" strokeWidth={5.5}/>
      <circle cx={haloX} cy={haloY} r={radius} fill="none" stroke={POINTER_STYLE.glow} strokeWidth={2.5}/>
    </g>:null}
    {layout.scale > 0 && <g transform={`translate(${layout.x} ${layout.y}) scale(${layout.scale*layout.flipX} ${layout.scale*layout.flipY})`}>
      <image href={POINTER_STYLE.assetDataUrl} x={layout.imageX} y={layout.imageY}
        width={POINTER_STYLE.imageWidth} height={POINTER_STYLE.imageHeight}
        preserveAspectRatio="xMidYMid meet" style={{filter:glowFilter}}/>
    </g>}
  </>;
};

export const TextDrag:React.FC<{bounds:{x:number;y:number;width:number;height:number};cursor:{x:number;y:number};
  width:number;height:number;draw:number;pressed:boolean;cursorOpacity:number;selectionOpacity?:number;
  left?:number;top?:number}> = ({bounds,cursor,width,height,draw,pressed,cursorOpacity,selectionOpacity=1,left=0,top=0}) => (
  <svg data-text-drag-pressed={pressed} width={width} height={height}
    style={{position:'absolute',left,top,overflow:'visible',pointerEvents:'none',zIndex:6}}>
    {draw>0 && <rect data-browser-text-selection x={bounds.x} y={bounds.y}
      width={bounds.width*draw} height={bounds.height} fill="#4082e6" opacity={.34*selectionOpacity}/>}
    {cursorOpacity>0 && <g opacity={cursorOpacity}>
      <SourcePointer {...cursor} width={width} height={height} pressed={pressed} pressProgress={draw} sizeRatio={.79}/>
    </g>}
  </svg>
);
