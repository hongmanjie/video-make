import React from 'react';
import {clamp,easeInOut,mix,Word} from './kit';

/** Crisp deterministic spring easing with slight tactile overshoot (0 -> 1). */
export const spring=(t:number,dur=0.68,overshoot=1.18):number=>{
 if(t<=0)return 0;
 if(t>=dur)return 1;
 const u=clamp(t/dur);
 // Critically-to-slightly-underdamped spring curve, normalized to land exactly at 1.0
 const damp=overshoot>1?5.6/overshoot:7.2;
 const freq=overshoot>1?Math.PI*1.35:Math.PI*0.85;
 const raw=1-Math.exp(-damp*u)*(Math.cos(freq*u)+(damp/freq)*Math.sin(freq*u)*0.35);
 const end=1-Math.exp(-damp)*(Math.cos(freq)+(damp/freq)*Math.sin(freq)*0.35);
 return raw/end;
};

/** Smooth ease-out with gentle deceleration for push-aside and camera settles. */
export const settle=(t:number,dur=0.72):number=>{
 const u=clamp(t/dur);
 return 1-Math.pow(1-u,4);
};

/** Cascading stagger offset for arrays/grids (e.g. port cards or worker grids). */
export const stagger=(time:number,index:number,step=0.065,startAt=0):number=>time-startAt-index*step;

/** Physical push-aside coordinates: incoming panel enters from left and nudges hero smoothly to the right. */
export const pushAside=(
 time:number,
 triggerAt:number,
 opts:{dur?:number;heroFromX?:number;heroToX?:number;panelFromX?:number;panelToX?:number}={}
)=>{
 const dur=opts.dur??0.82;
 const raw=time-triggerAt;
 const p=raw<=0?0:spring(raw,dur,1.1);
 const heroX=mix(opts.heroFromX??900,opts.heroToX??1440,p);
 const panelX=mix(opts.panelFromX??-520,opts.panelToX??540,p);
 // Slight physical recoil tilt as the hero gets nudged to the side
 const recoil=raw>0&&raw<dur?Math.sin(clamp(raw/dur)*Math.PI)*3.2:0;
 return {p,heroX,panelX,recoil};
};

/** Specular diagonal sheen ("流光") sweeping across any rounded rect card. */
export const SheenSweep:React.FC<{
 id:string;
 x:number;
 y:number;
 w:number;
 h:number;
 r?:number;
 progress:number; // 0..1 sweeps left-to-right across card
 color?:string;
 opacity?:number;
}>=({id,x,y,w,h,r=22,progress,color='#ffffff',opacity=0.34})=>{
 if(progress<=0||progress>=1)return null;
 const sweepX=mix(x-w*0.55,x+w*1.55,easeInOut(progress));
 const bandW=Math.max(54,w*0.36);
 return <g pointerEvents="none">
  <defs>
   <clipPath id={`sheen-clip-${id}`}><rect x={x} y={y} width={w} height={h} rx={r}/></clipPath>
   <linearGradient id={`sheen-grad-${id}`} x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stopColor={color} stopOpacity="0"/>
    <stop offset="50%" stopColor={color} stopOpacity={opacity}/>
    <stop offset="100%" stopColor={color} stopOpacity="0"/>
   </linearGradient>
  </defs>
  <g clipPath={`url(#sheen-clip-${id})`}>
   <g transform={`translate(${sweepX.toFixed(1)} ${y+h/2}) skewX(-24)`}>
    <rect x={-bandW/2} y={-h} width={bandW} height={h*2} fill={`url(#sheen-grad-${id})`}/>
   </g>
  </g>
 </g>;
};

/**
 * Tactile 3D-bevel Hero Tile (inspired by Reference Ep.27 port cards):
 * - Enters with spring pop
 * - Supports glossy sheen sweep across the grid
 * - Can smoothly detach and fly to a pinned corner while sibling tiles scale away
 */
export const HeroTile:React.FC<{
 id:string;
 x:number;
 y:number;
 w?:number;
 h?:number;
 title:string;
 subtitle:string;
 accent?:string;
 icon?:React.ReactNode;
 enterProgress?:number;
 sheenProgress?:number;
 highlighted?:boolean;
 pinnedProgress?:number; // 0 = grid slot, 1 = flown to pinned corner
 pinX?:number;
 pinY?:number;
 pinScale?:number;
 dismissProgress?:number; // 0 = visible, 1 = receded & gone (for non-selected siblings)
 dark?:boolean;
}>=({
 id,x,y,w=246,h=228,title,subtitle,accent='#38bdf8',icon,
 enterProgress=1,sheenProgress=0,highlighted=false,
 pinnedProgress=0,pinX=195,pinY=108,pinScale=0.72,
 dismissProgress=0,dark=true,
})=>{
 if(enterProgress<=0.01||dismissProgress>=0.99)return null;
 const pin=easeInOut(pinnedProgress);
 const dis=easeInOut(dismissProgress);
 const cx=mix(x,pinX,pin);
 const cy=mix(y,pinY,pin)+mix(36,0,clamp(enterProgress));
 const sc=mix(0.88,1,clamp(enterProgress))*mix(1,Math.max(0.72,pinScale),pin);
 const op=clamp(enterProgress)*(1-dis);
 const bg=dark?'#131c2e':'#ffffff';
 const topGlow=dark?'#263652':'#e2e8f0';
 const border=highlighted||pin>0.15?accent:dark?'#2a3b59':'#cbd5e1';

 return <g opacity={op} transform={`translate(${cx.toFixed(1)} ${cy.toFixed(1)}) scale(${sc.toFixed(4)})`}>
  {/* Ambient highlight halo when selected or pinned */}
  {(highlighted||pin>0.2)&&<rect x={-w/2-6} y={-h/2-6} width={w+12} height={h+12} rx={30} fill={accent} opacity={0.18}/>}
  {/* Soft shadow */}
  <rect x={-w/2} y={-h/2+10} width={w} height={h} rx={26} fill="#020617" opacity={dark?0.48:0.12}/>
  {/* Card body */}
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={26} fill={bg} stroke={border} strokeWidth={highlighted||pin>0.15?3.5:2.2}/>
  {/* Subtle top bevel rim */}
  <path d={`M${-w/2+26} ${-h/2+2} H${w/2-26}`} stroke={topGlow} strokeWidth={2.5} strokeLinecap="round" opacity={0.85}/>
  {/* White rounded icon badge */}
  <rect x={-46} y={-h/2+24} width={92} height={92} rx={22} fill={dark?'#f8fafc':'#f1f5f9'}/>
  {icon&&<g transform={`translate(0 ${-h/2+70})`}>{icon}</g>}
  {/* Bold number / hero title */}
  <Word x={0} y={42} size={48} c={dark?'#ffffff':'#0f172a'} w={840} mono tier="secondary">{title}</Word>
  {/* Subtitle (keeps >= 25px even when pinned at 0.72x) */}
  <Word x={0} y={88} size={35} c={highlighted?accent:dark?'#94a3b8':'#475569'} w={680} tier="secondary">{subtitle}</Word>
  {/* Specular diagonal sheen */}
  <SheenSweep id={id} x={-w/2} y={-h/2} w={w} h={h} r={26} progress={sheenProgress} color={highlighted?accent:'#ffffff'} opacity={highlighted?0.38:0.26}/>
 </g>;
};
