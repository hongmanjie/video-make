import React from 'react';
import {easeInOut,mix} from './kit';

export type CameraKeyframe={
 at:number;
 x:number;
 y:number;
 zoom:number;
 dur?:number;
};

export const evaluateCamera=(time:number,keyframes:CameraKeyframe[],vw=1800,vh=700)=>{
 if(!keyframes.length)return {x:vw/2,y:vh/2,zoom:1};
 let x=keyframes[0].x,y=keyframes[0].y,zoom=keyframes[0].zoom;
 for(let i=1;i<keyframes.length;i++){
  const prev=keyframes[i-1],cur=keyframes[i];
  const dur=cur.dur??0.85;
  if(time<=cur.at)break;
  if(time>=cur.at+dur){
   x=cur.x;y=cur.y;zoom=cur.zoom;
  }else{
   const t=easeInOut((time-cur.at)/dur);
   x=mix(prev.x,cur.x,t);
   y=mix(prev.y,cur.y,t);
   zoom=mix(prev.zoom,cur.zoom,t);
   break;
  }
 }
 return {x,y,zoom};
};

export const CameraRig:React.FC<{
 time:number;
 keyframes:CameraKeyframe[];
 vw?:number;
 vh?:number;
 children:React.ReactNode;
}>=({time,keyframes,vw=1800,vh=700,children})=>{
 const {x,y,zoom}=evaluateCamera(time,keyframes,vw,vh);
 const tx=vw/2-x*zoom;
 const ty=vh/2-y*zoom;
 return <g transform={`translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${zoom.toFixed(4)})`}>{children}</g>;
};
