import React from 'react';
import {Img,staticFile} from 'remotion';

export type Still={minGlyph?:number;textFree?:boolean;src:string;aspect:number;focus?:[number,number,number,number];label?:string};
export type Track={review?:[number,number];frames:string[];start:number;end:number;duration:number;before:number;after:number;subject:string;hint:string};
export type Shell={name:string;command:string;output:string[];changed:string;result:string;highlight:number};
export type Stack={layers:string[];active:number;detail:string;title:string};
export type Look='mist'|'ink'|'paper';
export type Shot={sfx?:import('./Accents').SoundCue[];plates?:import('./Source').Plate[];capture?:boolean;mail?:{prompt?:string;body?:string;sender?:string;to:string;subject:string;reply:string};sound?:boolean;track?:Track;photos?:Still[];shell?:Shell;stack?:Stack;look?:Look};
export type Props={closeUp?:boolean;time:number;motionCues?:{at:number}[];shot?:Shot};
export const clamp=(n:number)=>Math.max(0,Math.min(1,n));
export const ease=(t:number)=>{const x=clamp(t);return x*x*(3-2*x)};
export const easeOut=(t:number)=>{const x=clamp(t);return 1-(1-x)*(1-x)*(1-x)};
export const easeInOut=(t:number)=>{const x=clamp(t);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2};
export const mix=(a:number,b:number,t:number)=>a+(b-a)*t;
export const ink='#152034',muted='#556376',blue='#1a65f5',amber='#ff642d',emerald='#059669',crimson='#e11d48',cyan='#0ea5e9',gold='#d97706',paperInk='#2c241b';
export const mark=(x:number,y:number,s=1)=>'translate('+x+' '+y+') scale('+s+')';
export const anchor=({time,motionCues=[]}:Props,i:number)=>time-(motionCues[i]?.at??Infinity);
export const Word=({x,y,children,size=36,c=ink,w=670,align='middle',mono=false,tier}:{x:number;y:number;children:React.ReactNode;size?:number;c?:string;w?:number;align?:'start'|'end'|'middle';mono?:boolean;tier?:'primary'|'secondary'|'code'})=>
 <text x={x} y={y} textAnchor={align} fontFamily={mono?'Consolas,V4Noto':'V4Noto'} fontSize={size} fontWeight={w} fill={c} data-secondary-text={tier==='secondary'?'1':undefined} data-code-text={tier==='code'?'1':undefined} style={{fontVariantNumeric:'tabular-nums'}}>{children}</text>;
export const Defs=()=><defs>
 <filter id="d-shadow" x="-40%" y="-45%" width="185%" height="205%"><feDropShadow dx={0} dy={19} stdDeviation={22} floodColor="#031c3b" floodOpacity=".16"/><feDropShadow dx={0} dy={2} stdDeviation={3} floodOpacity=".08"/></filter>
 <linearGradient id="d-metal" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#fff"/><stop offset="1" stopColor="#e7eaf0"/></linearGradient>
 </defs>;
export const FloatRect=({x,y,w,h,r=32,fill='white'}:{x:number;y:number;w:number;h:number;r?:number;fill?:string})=>
 <rect x={x} y={y} width={w} height={h} rx={r} fill={fill} filter="url(#d-shadow)" stroke="#1026451c" strokeWidth={2}/>;
export const Lights=({x,y}:{x:number;y:number})=><g transform={mark(x,y)}>{['#ff5f57','#febc2e','#28c840'].map((c,i)=><circle key={c} cx={i*33} r={10.8} fill={c} stroke="#0001"/>)}</g>;
export const Photo=({src,x,y,w,h,r=22,zoom=1,fx=.5,fy=.5,contain=false}:{src:string;x:number;y:number;w:number;h:number;r?:number;zoom?:number;fx?:number;fy?:number;contain?:boolean})=>
 <foreignObject x={x} y={y} width={w} height={h}>
  <div style={{width:w,height:h,borderRadius:r,overflow:'hidden',position:'relative'}}>
   <Img src={staticFile(src)} style={{display:'block',objectFit:contain?'contain':'cover',width:'100%',height:'100%',transformOrigin:(fx*100)+'% '+(fy*100)+'%',transform:'scale('+zoom+')'}}/>
  </div>
 </foreignObject>;
export const Pointer=({x,y,down=0}:{x:number;y:number;down?:number})=><g transform={mark(x,y,1-.15*down)}>
 <path fill="#101419" stroke="white" strokeLinejoin="round" strokeWidth={5} style={{filter:'drop-shadow(1px 4px 4px #09152e52)'}} d="M0 0 L16 56 L27 37 L50 33 Z"/>
</g>;

