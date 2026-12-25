import React from 'react';
import {ReferenceAsciiSurface} from './ReferenceAscii';

export type StudyTone='paper'|'mint';
export type StudyTexture='grid'|'ascii';
export const studyColors=(tone:StudyTone)=>tone==='mint'?{
 paper:'#EDF6E9',ink:'#173D2D',muted:'#66786A',line:'#A8B9A6',surface:'#FCFFF9',blue:'#376C81',teal:'#26805A',gold:'#A9853D',core:'#244C3C',light:'#AFDBC0',soft:'#DAE8D4',code:'#466651',
}:{paper:'#EFE9DC',ink:'#28333C',muted:'#71756F',line:'#B1AFA4',surface:'#FFFEF8',blue:'#426FA5',teal:'#2E867F',gold:'#AB833A',core:'#283E50',light:'#ADD4D0',soft:'#DEDCCF',code:'#626C68'};

// A slow translation plus small, independent bends in each family of lines.
// Crossings form cells; there are no filled squares or decorative brightness waves.
const DriftingGrid:React.FC<{width:number;height:number;time:number;tone:StudyTone}>=({width:w,height:h,time:t,tone})=>{
 const palette=studyColors(tone),pitch=w>h?88:78,turnX=Math.floor(t*8.6/pitch),turnY=Math.floor(t*5.2/pitch),dx=t*8.6-turnX*pitch,dy=t*5.2-turnY*pitch;
 const vertical=Array.from({length:Math.ceil(w/pitch)+4},(_,i)=>{
  const id=i-turnX,x=(i-2)*pitch+dx;let d='';for(let y=-80;y<=h+100;y+=54){const bend=5.5*Math.sin(y/360+t*.23+id*.3)+2*Math.sin(y/780-t*.17);d+=(y===-80?'M':'L')+(x+bend).toFixed(2)+' '+y+' ';}
  return <path key={'v'+id} d={d} strokeWidth={id%4===0?1.5:1.05} opacity={id%4===0?.3:.22}/>;
 });
 const horizontal=Array.from({length:Math.ceil(h/pitch)+4},(_,i)=>{
  const id=i-turnY,y=(i-2)*pitch+dy;let d='';for(let x=-80;x<=w+100;x+=54){const bend=4.2*Math.sin(x/420-t*.19+id*.23)+1.8*Math.sin(x/870+t*.13);d+=(x===-80?'M':'L')+x+' '+(y+bend).toFixed(2)+' ';}
  return <path key={'h'+id} d={d} strokeWidth={id%4===0?1.5:1.05} opacity={id%4===0?.3:.22}/>;
 });
 return <g stroke={palette.line} fill="none">{vertical}{horizontal}</g>;
};

export const StudyBackground:React.FC<{width:number;height:number;time:number;texture:StudyTexture;tone:StudyTone}>=({width,height,time,texture,tone})=>texture==='ascii'?<ReferenceAsciiSurface width={width} height={height} time={time} paper={studyColors(tone).paper}/>:<svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position:'absolute',inset:0,pointerEvents:'none'}} aria-hidden="true">
 <rect width={width} height={height} fill={studyColors(tone).paper}/>
 <DriftingGrid width={width} height={height} time={time} tone={tone}/>
</svg>;
