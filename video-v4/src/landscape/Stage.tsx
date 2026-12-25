import React from 'react';
import {Easing} from 'remotion';
import {clock,q,z,clamp,lerp,Vector,Model as LegacyModel} from '../learning-motion/Motion';
import {P} from '../palette';
export {clock,q,z,clamp,lerp,P,Vector};
export const Navy='#243447',Mint='#9EDBC8',Gold='#E3BB69',Blue='#9ABCF4';
const easing=Easing.bezier(.22,.06,.14,1);
export const a=(t:number,start:number,d=.6)=>easing(clamp((t-start)/d));
export const txt=(x:number,y:number,value:React.ReactNode,size=44,color=P.ink,anchor:'start'|'middle'|'end'='middle',weight=650)=><text x={x} y={y} textAnchor={anchor} fontFamily="V4Noto, sans-serif" fontSize={size} fontWeight={weight} fill={color}>{value}</text>;
export const Head:React.FC<{children:React.ReactNode}>=({children})=><>{txt(900,48,children,40)}</>;
export const Note:React.FC<{children:React.ReactNode}>=({children})=><>{txt(900,690,children,25,P.muted,'middle',500)}</>;
export const Box:React.FC<{x:number;y:number;w:number;h:number;dark?:boolean;color?:string;children?:React.ReactNode;p?:number}>=({x,y,w,h,dark=false,color=P.line,children,p=1})=><g opacity={p}><rect x={x+2} y={y+6} width={w} height={h} rx="26" fill={Navy} opacity=".055"/><rect x={x} y={y} width={w} height={h} rx="26" fill={dark?Navy:P.surface} stroke={color} strokeWidth="2"/>{children}</g>;
export const Token:React.FC<{x:number;y:number;label:string;w?:number;color?:string;filled?:boolean;p?:number;size?:number}>=({x,y,label,w=146,color=P.blue,filled=false,p=1,size=46})=><g opacity={p} transform={`translate(${x} ${y+14*(1-p)})`}><rect x={-w/2} y="-43" width={w} height="86" rx="18" fill={filled?color:P.surface} stroke={color} strokeWidth="2"/>{txt(0,17,label,size,filled?P.surface:color)}</g>;
export const Draw:React.FC<{d:string;p:number;color?:string;width?:number}>=({d,p,color=P.blue,width=4})=><path d={d} pathLength={1} strokeDasharray="1" strokeDashoffset={1-clamp(p)} stroke={color} strokeWidth={width} opacity={clamp(p)} strokeLinecap="round" fill="none"/>;
export const point=(v:number[],p:number)=>{const u=1-p;return [u*u*u*v[0]+3*u*u*p*v[2]+3*u*p*p*v[4]+p*p*p*v[6],u*u*u*v[1]+3*u*u*p*v[3]+3*u*p*p*v[5]+p*p*p*v[7]];};
export const Flight:React.FC<{route:number[];p:number;label?:string;color?:string;trace?:boolean}>=({route:r,p,label,color=P.teal,trace=true})=>{
 const xy=point(r,clamp(p));return <g>{trace&&<path d={`M${r[0]} ${r[1]} C${r[2]} ${r[3]} ${r[4]} ${r[5]} ${r[6]} ${r[7]}`} fill="none" stroke={color} strokeWidth="3" opacity=".32"/>}{p>0&&p<1&&<g transform={`translate(${xy[0]} ${xy[1]})`}>{label?<><rect x={-Math.max(40,label.length*22)} y="-31" width={Math.max(80,label.length*44)} height="62" rx="16" fill={P.surface} stroke={color} strokeWidth="2"/>{txt(0,13,label,37,color)}</>:<circle r="8" fill={color}/>}</g>}</g>;
};
export const ReturnFlight:React.FC<{toX:number;p:number;label:string;startY?:number}>=({toX:x,p,label,startY=325})=>{
 const segments=[
  [1742,startY,1748,startY,1748,startY+8,1748,startY+35],
  [1748,startY+35,1748,470,1748,560,1748,615],
  [1748,615,1748,649,1748,650,1720,650],
  [1720,650,1400,650,x+160,650,x+35,650],
  [x+35,650,x,650,x,650,x,615],
  [x,615,x,570,x,520,x,477],
 ];
 const samples:number[][]=[];for(const segment of segments)for(let i=0;i<18;i++)samples.push(point(segment,i/17));
 let total=0;const distances=samples.map((v,i)=>{if(i)total+=Math.hypot(v[0]-samples[i-1][0],v[1]-samples[i-1][1]);return total;});
 const distance=clamp(p)*total,index=Math.max(1,distances.findIndex(v=>v>=distance)),previous=samples[index-1],next=samples[index],fraction=(distance-distances[index-1])/Math.max(.001,distances[index]-distances[index-1]);
 const xy=[lerp(previous[0],next[0],fraction),lerp(previous[1],next[1],fraction)];
 return <g>{p>0&&p<1&&<g transform={`translate(${xy[0]} ${xy[1]})`}><rect x="-48" y="-30" width="96" height="60" rx="15" fill={P.surface} stroke={P.teal} strokeWidth="2"/>{txt(0,13,label,37,P.teal)}</g>}</g>;
};
export const Machine:React.FC<{x:number;y:number;p:number;label?:string;scale?:number}>=({x,y,p,label='大模型',scale=1})=><g transform={`translate(${x} ${y}) scale(${scale})`}><LegacyModel x={0} y={0} p={p} scale={.73} label=""/>{txt(0,80,label,42,Gold)}</g>;
export const Weights:React.FC<{x:number;y:number;stage:number;p?:number;locked?:boolean;scale?:number}>=({x,y,stage,p=1,locked=false,scale=1})=><g transform={`translate(${x} ${y}) scale(${scale})`}>
 <rect x="-180" y="-180" width="360" height="360" rx="30" fill={Navy}/>
 {Array.from({length:36},(_,i)=>{const val=(s:number)=>((i*17+11+s*(i%3+1)*7)%89+10)/100;const v=lerp(val(Math.max(0,stage-1)),val(stage),p);return <rect key={i} x={-145+i%6*50} y={-145+Math.floor(i/6)*43} width="39" height="32" rx="6" fill={[Gold,Blue,Mint][i%3]} opacity={.15+v*.8}/>;})}
 {txt(0,151,'模型参数',38,Gold)}
 {locked&&<g transform="translate(150 -165)"><circle r="35" fill={P.teal}/><rect x="-16" y="-2" width="32" height="27" rx="5" fill={P.surface}/><path d="M-11 -2 V-14 Q0 -31 11 -14 V-2" stroke={P.surface} strokeWidth="5" fill="none"/></g>}
</g>;
export const written=(s:string,p:number)=>Array.from(s).slice(0,Math.floor(Array.from(s).length*clamp(p))).join('');
export const tokenWords=['天冷了','，','出门','记得'],tokenIds=[310,25,902,147];
