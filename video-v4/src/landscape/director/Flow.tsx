import React from 'react';
import {blue,clamp,ease,emerald,crimson,amber,mix,Word} from './kit';

export type Point=[number,number];

const segmentLengths=(pts:Point[])=>{
 const lens:number[]=[];
 let total=0;
 for(let i=1;i<pts.length;i++){
  const d=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);
  lens.push(d);
  total+=d;
 }
 return {lens,total};
};

export const samplePolyline=(pts:Point[],u:number):{x:number;y:number;angle:number}=>{
 const {lens,total}=segmentLengths(pts);
 if(!pts.length)return {x:0,y:0,angle:0};
 if(pts.length===1||total<=0)return {x:pts[0][0],y:pts[0][1],angle:0};
 const dist=clamp(u)*total;
 let acc=0;
 for(let i=0;i<lens.length;i++){
  const len=lens[i];
  if(acc+len>=dist||i===lens.length-1){
   const t=len>0?clamp((dist-acc)/len):0;
   const [x0,y0]=pts[i],[x1,y1]=pts[i+1];
   return {x:mix(x0,x1,t),y:mix(y0,y1,t),angle:Math.atan2(y1-y0,x1-x0)*180/Math.PI};
  }
  acc+=len;
 }
 const last=pts[pts.length-1];
 return {x:last[0],y:last[1],angle:0};
};

export const pointsToPath=(pts:Point[],radius=16)=>{
 if(pts.length<2)return '';
 if(pts.length===2)return `M${pts[0][0]} ${pts[0][1]} L${pts[1][0]} ${pts[1][1]}`;
 let d=`M${pts[0][0]} ${pts[0][1]}`;
 for(let i=1;i<pts.length-1;i++){
  const prev=pts[i-1],cur=pts[i],next=pts[i+1];
  const d1=Math.hypot(cur[0]-prev[0],cur[1]-prev[1]);
  const d2=Math.hypot(next[0]-cur[0],next[1]-cur[1]);
  const r=Math.min(radius,d1/2,d2/2);
  const ax=cur[0]+(prev[0]-cur[0])*(r/Math.max(1,d1));
  const ay=cur[1]+(prev[1]-cur[1])*(r/Math.max(1,d1));
  const bx=cur[0]+(next[0]-cur[0])*(r/Math.max(1,d2));
  const by=cur[1]+(next[1]-cur[1])*(r/Math.max(1,d2));
  d+=` L${ax.toFixed(1)} ${ay.toFixed(1)} Q${cur[0]} ${cur[1]} ${bx.toFixed(1)} ${by.toFixed(1)}`;
 }
 const last=pts[pts.length-1];
 return `${d} L${last[0]} ${last[1]}`;
};

export const Pipe:React.FC<{
 points:Point[];
 color?:string;
 width?:number;
 dashed?:boolean;
 progress?:number;
 glow?:boolean;
 opacity?:number;
 arrow?:boolean;
}>=({points,color='#94a3b8',width=5,dashed=false,progress=1,glow=false,opacity=1,arrow=false})=>{
 const d=pointsToPath(points);
 const {total}=segmentLengths(points);
 const end=samplePolyline(points,clamp(progress));
 return <g opacity={opacity}>
  {glow&&<path d={d} fill="none" stroke={color} strokeWidth={width+8} strokeLinecap="round" strokeLinejoin="round" opacity={0.18}/>}
  <path
   d={d}
   fill="none"
   stroke={color}
   strokeWidth={width}
   strokeLinecap="round"
   strokeLinejoin="round"
   strokeDasharray={dashed?'10 12':progress<1?`${total} ${total}`:undefined}
   strokeDashoffset={!dashed&&progress<1?total*(1-clamp(progress)):undefined}
  />
  {arrow&&progress>.15&&<g transform={`translate(${end.x.toFixed(1)} ${end.y.toFixed(1)}) rotate(${end.angle.toFixed(1)})`}>
   <path d="M-12 -8 L3 0 L-12 8" fill="none" stroke={color} strokeWidth={Math.max(4,width-1)} strokeLinecap="round" strokeLinejoin="round"/>
  </g>}
 </g>;
};

export const PacketStream:React.FC<{
 points:Point[];
 time:number;
 count?:number;
 speed?:number;
 color?:string;
 radius?:number;
 active?:boolean;
 reverse?:boolean;
 label?:string;
 startAt?:number;
}>=({points,time,count=3,speed=0.55,color=blue,radius=9,active=true,reverse=false,label,startAt=0})=>{
 if(!active||time<startAt)return null;
 const elapsed=time-startAt;
 const fade=ease(elapsed/0.35);
 return <g opacity={fade}>
  {Array.from({length:count},(_,i)=>{
   const raw=(elapsed*speed+i/count)%1;
   const u=reverse?1-raw:raw;
   const pt=samplePolyline(points,u);
   const edge=Math.min(ease(raw/0.12),ease((1-raw)/0.12));
   return <g key={i} transform={`translate(${pt.x.toFixed(1)} ${pt.y.toFixed(1)})`} opacity={edge}>
    <circle r={radius+6} fill={color} opacity={0.22}/>
    <circle r={radius} fill={color} stroke="#ffffff" strokeWidth={2.5}/>
    {label&&i===0&&<g transform="translate(0 -24)">
     <rect x={-44} y={-19} width={88} height={32} rx={10} fill={color}/>
     <Word x={0} y={5} size={24} c="#ffffff" w={700} tier="secondary">{label}</Word>
    </g>}
   </g>;
  })}
 </g>;
};

export const StatusBeacon:React.FC<{
 x:number;
 y:number;
 state:'ok'|'warn'|'err'|'idle';
 time:number;
 r?:number;
}>=({x,y,state,time,r=8})=>{
 const palette={ok:emerald,warn:amber,err:crimson,idle:'#94a3b8'};
 const c=palette[state];
 const pulse=state==='idle'?0:(Math.sin(time*5.2)+1)/2;
 return <g transform={`translate(${x} ${y})`}>
  {state!=='idle'&&<circle r={r+5+pulse*7} fill={c} opacity={0.25*(1-pulse*0.6)}/>}
  <circle r={r} fill={c}/>
  <circle cx={-r*0.28} cy={-r*0.28} r={r*0.32} fill="#ffffff" opacity={0.7}/>
 </g>;
};

export const BadgePill:React.FC<{
 x:number;
 y:number;
 text:string;
 bg?:string;
 color?:string;
 border?:string;
 size?:number;
 tier?:'primary'|'secondary'|'code';
}>=({x,y,text,bg='#eff6ff',color=blue,border='#bfdbfe',size=30,tier='secondary'})=>{
 const units=Array.from(text).reduce((n,ch)=>n+(ch.charCodeAt(0)>255?1:0.62),0);
 const w=Math.max(108,units*size+44);
 const h=size+24;
 return <g transform={`translate(${x} ${y})`}>
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={h/2} fill={bg} stroke={border} strokeWidth={2.5}/>
  <Word x={0} y={size*0.34} size={size} c={color} w={720} tier={tier}>{text}</Word>
 </g>;
};
