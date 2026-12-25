import React from 'react';
import {getSvgPath} from 'figma-squircle';
import {clamp,mix,Word} from './kit';

/**
 * Apple / Onda-inspired restrained motion & materiality primitives.
 * - Zero cartoon bounce: overdamped smooth physical settle (Onda SPRING_SMOOTH)
 * - Continuous curvature Apple App Icon geometry via figma-squircle
 * - Tactile 3D ceramic extrusion lip + dual-layer contact/ambient shadows + floor reflection
 */

export const APPLE_TIMING={
 fast:0.35,
 base:0.68,
 slow:1.08,
 sheen:1.45,
 stagger:0.11,
} as const;

/** Exact cubic-bezier(0.16, 1, 0.3, 1) — Onda HOUSE_EASE (fast start, silky long settle). */
export const houseEase=(raw:number):number=>{
 const t=clamp(raw);
 if(t<=0)return 0;
 if(t>=1)return 1;
 // Fast accurate Newton solve for cubic-bezier(0.16, 1, 0.3, 1)
 const cx=3*0.16,bx=3*(0.3-0.16)-cx,ax=1-cx-bx;
 const cy=3*1,by=3*(1-1)-cy,ay=1-cy-by;
 let u=t;
 for(let i=0;i<5;i++){
  const x=((ax*u+bx)*u+cx)*u-t;
  const dx=(3*ax*u+2*bx)*u+cx;
  if(Math.abs(dx)<1e-5)break;
  u=clamp(u-x/dx);
 }
 return ((ay*u+by)*u+cy)*u;
};

/** Overdamped smooth spring (Onda SPRING_SMOOTH): calm, weighty, ZERO cartoonish overshoot. */
export const smoothSpring=(t:number,dur:number=APPLE_TIMING.base):number=>{
 if(t<=0)return 0;
 if(t>=dur)return 1;
 return houseEase(t/dur);
};

/** Generate a continuous-curvature Apple squircle SVG path centered at (0,0). */
export const squirclePath=(w:number,h:number,r:number,smoothing=0.68):string=>
 getSvgPath({width:w,height:h,cornerRadius:Math.min(r,w/2,h/2),cornerSmoothing:smoothing});

/** Shared SVG defs for Apple multi-layer contact + ambient shadows and ceramic gradients. */
export const AppleDefs:React.FC=()=><defs>
 {/* Soft multi-layer Apple elevation shadow for bright ceramic tiles (Images 2 & 4) */}
 <filter id="apple-shadow-light" x="-40%" y="-30%" width="180%" height="200%">
  <feDropShadow dx="0" dy="22" stdDeviation="20" floodColor="#1e293b" floodOpacity="0.11"/>
  <feDropShadow dx="0" dy="6" stdDeviation="6" floodColor="#0f172a" floodOpacity="0.08"/>
 </filter>
 <filter id="apple-shadow-pill" x="-30%" y="-40%" width="160%" height="220%">
  <feDropShadow dx="0" dy="10" stdDeviation="12" floodColor="#1e293b" floodOpacity="0.09"/>
  <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="#0f172a" floodOpacity="0.06"/>
 </filter>
 {/* Deep soft studio shadow for dark obsidian ceramic tiles (Image 3) */}
 <filter id="apple-shadow-dark" x="-40%" y="-30%" width="180%" height="200%">
  <feDropShadow dx="0" dy="20" stdDeviation="18" floodColor="#000000" floodOpacity="0.58"/>
  <feDropShadow dx="0" dy="5" stdDeviation="5" floodColor="#000000" floodOpacity="0.42"/>
 </filter>
 {/* Luminous ceramic white top face */}
 <linearGradient id="apple-ceramic-face" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0%" stopColor="#ffffff"/>
  <stop offset="72%" stopColor="#fafbfd"/>
  <stop offset="100%" stopColor="#f2f5fa"/>
 </linearGradient>
 {/* 3D porcelain extrusion lip underneath bright squircle (Image 4) */}
 <linearGradient id="apple-ceramic-lip" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0%" stopColor="#e5ebf3"/>
  <stop offset="65%" stopColor="#d4dce9"/>
  <stop offset="100%" stopColor="#c6d0e0"/>
 </linearGradient>
 {/* Dark obsidian ceramic face + top rim light (Image 3) */}
 <linearGradient id="apple-obsidian-face" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0%" stopColor="#202a3c"/>
  <stop offset="55%" stopColor="#151c29"/>
  <stop offset="100%" stopColor="#101521"/>
 </linearGradient>
 <linearGradient id="apple-obsidian-rim" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0%" stopColor="#ffffff" stopOpacity="0.34"/>
  <stop offset="35%" stopColor="#94a3b8" stopOpacity="0.12"/>
  <stop offset="100%" stopColor="#0f172a" stopOpacity="0.4"/>
 </linearGradient>
 {/* Reflection vertical fade mask */}
 <linearGradient id="apple-reflect-fade" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0%" stopColor="#ffffff" stopOpacity="0.22"/>
  <stop offset="55%" stopColor="#ffffff" stopOpacity="0.05"/>
  <stop offset="100%" stopColor="#ffffff" stopOpacity="0"/>
 </linearGradient>
</defs>;

/**
 * Flagship Apple Ceramic Squircle Tile (Images 2, 3 & 4):
 * - True continuous-curvature squircle via figma-squircle
 * - Tactile 3D extruded porcelain lip (light) or obsidian glass rim (dark)
 * - Dual-layer soft contact + ambient shadow
 * - Optional subtle tabletop reflection below tile
 * - Calm, slow, wide specular sheen sweep (1.45s default)
 */
export const AppleSquircleTile:React.FC<{
 id:string;
 x:number;
 y:number;
 w?:number;
 h?:number;
 radius?:number;
 depth?:number;
 label?:string;
 sublabel?:string;
 accent?:string;
 icon?:React.ReactNode;
 enterProgress?:number;
 sheenProgress?:number;
 highlighted?:boolean;
 dark?:boolean;
 reflection?:boolean;
 tiltY?:number; // subtle 2.5D horizontal skew/perspective cue (-1..1)
}>=({
 id,x,y,w=228,h=228,radius=54,depth=14,label,sublabel,accent='#009688',
 icon,enterProgress=1,sheenProgress=0,highlighted=false,dark=false,reflection=true,tiltY=0,
})=>{
 if(enterProgress<=0.01)return null;
 const p=clamp(enterProgress);
 const cy=y+mix(28,0,p);
 const sc=mix(0.94,1,p);
 const dPath=squirclePath(w,h,radius,0.68);
 const sheenP=sheenProgress>0&&sheenProgress<1?houseEase(sheenProgress):0;
 const sheenX=mix(-w*0.85,w*0.85,sheenP);

 return <g opacity={p} transform={`translate(${x.toFixed(1)} ${cy.toFixed(1)}) scale(${sc.toFixed(4)})`}>
  {/* Subtle glossy tabletop reflection hugging right beneath the tile (soft frosted ceramic reflection) */}
  {reflection&&!dark&&<g transform={`translate(0 ${(h*0.66+depth+12).toFixed(1)}) scale(1 -0.26)`} opacity={0.14*p}>
   <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2).toFixed(1)})`}>
    <path d={dPath} fill="#cbd5e1"/>
   </g>
   <circle cx={0} cy={0} r={w*0.22} fill={accent} opacity={0.28}/>
  </g>}

  {/* Outer elevated group with dual-layer contact + ambient shadow */}
  <g filter={dark?'url(#apple-shadow-dark)':'url(#apple-shadow-light)'} transform={tiltY?`skewY(${(tiltY*1.6).toFixed(2)})`:undefined}>
   {/* Active soft ambient highlight aura when focused */}
   {highlighted&&<g transform={`translate(${(-w/2-8).toFixed(1)} ${(-h/2-8).toFixed(1)})`}>
    <path d={squirclePath(w+16,h+16,radius+6,0.68)} fill={accent} opacity={dark?0.22:0.12}/>
   </g>}

   {/* 3D Ceramic Extrusion Lip underneath */}
   <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2+depth).toFixed(1)})`}>
    <path d={dPath} fill={dark?'#070b14':'url(#apple-ceramic-lip)'}/>
   </g>

   {/* Top Ceramic / Obsidian Face */}
   <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2).toFixed(1)})`}>
    <path
     d={dPath}
     fill={dark?'url(#apple-obsidian-face)':'url(#apple-ceramic-face)'}
     stroke={highlighted?accent:dark?'url(#apple-obsidian-rim)':'#ffffff'}
     strokeWidth={highlighted?2.2:1.6}
     strokeOpacity={highlighted?0.65:1}
    />
    {/* Crisp subtle hairline outer contour on bright porcelain so edge stays razor-clean */}
    {!dark&&!highlighted&&<path d={dPath} fill="none" stroke="#dbe3ef" strokeWidth={1.2} opacity={0.85}/>}
   </g>

   {/* Calm, broad, velvety diagonal specular sheen (never frantic!) */}
   {sheenP>0&&<g pointerEvents="none">
    <defs>
     <clipPath id={`sq-clip-${id}`}>
      <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2).toFixed(1)})`}><path d={dPath}/></g>
     </clipPath>
     <linearGradient id={`sq-sheen-${id}`} x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stopColor="#ffffff" stopOpacity="0"/>
      <stop offset="50%" stopColor="#ffffff" stopOpacity={dark?0.22:0.52}/>
      <stop offset="100%" stopColor="#ffffff" stopOpacity="0"/>
     </linearGradient>
    </defs>
    <g clipPath={`url(#sq-clip-${id})`}>
     <g transform={`translate(${sheenX.toFixed(1)} 0) skewX(-22)`}>
      <rect x={-w*0.24} y={-h} width={w*0.48} height={h*2} fill={`url(#sq-sheen-${id})`}/>
     </g>
    </g>
   </g>}

   {/* Center icon / artwork */}
   {icon&&<g transform={`translate(0 ${label&&dark?-26:0})`}>{icon}</g>}

   {/* Optional internal text (for Image-3 dark port cards) */}
   {dark&&label&&<Word x={0} y={48} size={38} c="#ffffff" w={800} tier="secondary">{label}</Word>}
   {dark&&sublabel&&<Word x={0} y={84} size={25} c={highlighted?accent:'#94a3b8'} w={640} tier="secondary">{sublabel}</Word>}
  </g>

  {/* Clean external typography right below bright ceramic squircle & reflection (Image 4!) */}
  {!dark&&label&&<Word x={0} y={h/2+depth+84} size={36} c="#0f172a" w={820} tier="secondary">{label}</Word>}
  {!dark&&sublabel&&<Word x={0} y={h/2+depth+122} size={26} c={highlighted?accent:'#64748b'} w={660} tier="secondary">{sublabel}</Word>}
 </g>;
};

/** Elevated Apple white ceramic card/pill (matching Image 2 right-side hash cards & clean UI panels). */
export const AppleCard:React.FC<{
 x:number;
 y:number;
 w:number;
 h:number;
 radius?:number;
 depth?:number;
 dark?:boolean;
 accent?:string;
 highlighted?:boolean;
 children?:React.ReactNode;
}>=({x,y,w,h,radius=28,depth=8,dark=false,accent,highlighted=false,children})=>{
 const dPath=squirclePath(w,h,radius,0.65);
 return <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} filter={dark?'url(#apple-shadow-dark)':'url(#apple-shadow-light)'}>
  {depth>0&&<g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2+depth).toFixed(1)})`}>
   <path d={dPath} fill={dark?'#070b14':'url(#apple-ceramic-lip)'}/>
  </g>}
  <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2).toFixed(1)})`}>
   <path
    d={dPath}
    fill={dark?'url(#apple-obsidian-face)':'url(#apple-ceramic-face)'}
    stroke={highlighted&&accent?accent:dark?'url(#apple-obsidian-rim)':'#e2e8f0'}
    strokeWidth={highlighted?2.8:1.4}
   />
  </g>
  {children}
 </g>;
};
