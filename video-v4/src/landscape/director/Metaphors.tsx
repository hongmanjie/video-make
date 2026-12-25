import React from 'react';
import {blue,amber,emerald,crimson,ink,muted,paperInk,Word,Lights,FloatRect,clamp} from './kit';
import {StatusBeacon} from './Flow';

export const ServerRack:React.FC<{
 x:number;
 y:number;
 title:string;
 subtitle?:string;
 state?:'ok'|'warn'|'err'|'idle';
 load?:number;
 time?:number;
 dark?:boolean;
 scale?:number;
 accent?:string;
}>=({x,y,title,subtitle,state='ok',load=0.32,time=0,dark=false,scale=1,accent=blue})=>{
 const w=292,h=152;
 const bodyFill=dark?'#132238':'#1e293b';
 const faceFill=dark?'#1c314f':'#29384d';
 const stroke=state==='err'?crimson:state==='warn'?amber:dark?'#3b5984':'#475569';
 const barColor=state==='err'?crimson:load>0.8?amber:emerald;
 return <g transform={`translate(${x} ${y}) scale(${scale})`}>
  {/* 3D depth chassis base */}
  <rect x={-w/2} y={-h/2+12} width={w} height={h} rx={20} fill="#020617" opacity={dark?0.55:0.18}/>
  <rect x={-w/2} y={-h/2+6} width={w} height={h} rx={20} fill="#0f172a"/>
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={20} fill={bodyFill} stroke={stroke} strokeWidth={3}/>
  {/* Top metallic highlight bevel */}
  <path d={`M${-w/2+24} ${-h/2+2} H${w/2-24}`} stroke="#94a3b8" strokeWidth={2} opacity={0.45} strokeLinecap="round"/>
  {[0,1].map(row=>{
   const ry=-h/2+18+row*58;
   return <g key={row}>
    <rect x={-w/2+16} y={ry} width={w-32} height={46} rx={10} fill={faceFill} stroke="#ffffff18" strokeWidth={1.5}/>
    {Array.from({length:7},(_,i)=><rect key={i} x={-w/2+30+i*14} y={ry+11} width={6} height={24} rx={3} fill="#0f172a"/>)}
    <rect x={-6} y={ry+15} width={96} height={14} rx={7} fill="#0f172a"/>
    <rect x={-6} y={ry+15} width={Math.max(8,96*clamp(row===0?load:load*0.72))} height={14} rx={7} fill={barColor} opacity={state==='err'?0.35:0.95}/>
    <StatusBeacon x={w/2-38} y={ry+23} state={row===0?state:state==='err'?'err':'ok'} time={time+row*0.9} r={7}/>
   </g>;
  })}
  {state==='err'&&<g>
   <rect x={-w/2} y={-h/2} width={w} height={h} rx={20} fill={crimson} opacity={0.14}/>
   <g transform={`translate(${w/2-12} ${-h/2+12})`}>
    <circle r={24} fill={crimson} stroke="#ffffff" strokeWidth={3}/>
    <path d="M-9 -9 L9 9 M9 -9 L-9 9" stroke="#ffffff" strokeWidth={5} strokeLinecap="round"/>
   </g>
  </g>}
  <Word x={0} y={h/2+44} size={36} c={dark?'#f1f5f9':ink} w={760} tier="secondary">{title}</Word>
  {subtitle&&<Word x={0} y={h/2+84} size={31} c={state==='err'?crimson:dark?'#93c5fd':accent} w={640} mono tier="secondary">{subtitle}</Word>}
 </g>;
};

export const BrowserCard:React.FC<{
 x:number;
 y:number;
 w?:number;
 h?:number;
 urlHost:string;
 urlPath?:string;
 pathHighlight?:boolean;
 dark?:boolean;
 children?:React.ReactNode;
}>=({x,y,w=460,h=300,urlHost,urlPath='',pathHighlight=false,dark=false,children})=>{
 const bg=dark?'#0f1c2e':'#ffffff';
 const barBg=dark?'#182942':'#f1f5f9';
 const border=dark?'#334e73':'#cbd5e1';
 const urlBg=dark?'#0b1524':'#ffffff';
 // Lights at -w/2+26 occupy up to -w/2+103; start URL bar cleanly at -w/2+122 (zero overlap!)
 const urlLeft=-w/2+122;
 const urlW=w-138;
 const hostWidth=urlHost.length*15.8;
 const pathX=urlLeft+14+hostWidth+4;
 const pathW=Math.max(84,urlPath.length*15.8+14);
 return <g transform={`translate(${x} ${y})`}>
  <FloatRect x={-w/2} y={-h/2} w={w} h={h} r={24} fill={bg}/>
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={24} fill="none" stroke={border} strokeWidth={2.5}/>
  <path d={`M${-w/2+24} ${-h/2} H${w/2-24} Q${w/2} ${-h/2} ${w/2} ${-h/2+24} V${-h/2+68} H${-w/2} V${-h/2+24} Q${-w/2} ${-h/2} ${-w/2+24} ${-h/2} Z`} fill={barBg}/>
  <Lights x={-w/2+26} y={-h/2+34}/>
  <rect x={urlLeft} y={-h/2+12} width={urlW} height={44} rx={12} fill={urlBg} stroke={pathHighlight?blue:border} strokeWidth={pathHighlight?2.5:1.5}/>
  <Word x={urlLeft+14} y={-h/2+43} size={28} c={dark?'#cbd5e1':muted} align="start" mono w={600} tier="code">{urlHost}</Word>
  {urlPath&&<g>
   {pathHighlight&&<rect x={pathX-5} y={-h/2+18} width={pathW} height={32} rx={7} fill={blue} opacity={0.18}/>}
   <Word x={pathX} y={-h/2+43} size={28} c={pathHighlight?blue:dark?'#7dd3fc':ink} align="start" mono w={760} tier="code">{urlPath}</Word>
  </g>}
  <line x1={-w/2} y1={-h/2+68} x2={w/2} y2={-h/2+68} stroke={border} strokeWidth={1.5}/>
  <g transform="translate(0 33)">{children}</g>
 </g>;
};

export const CodeCard:React.FC<{
 x:number;
 y:number;
 w?:number;
 h?:number;
 filename:string;
 lines:string[];
 activeLine?:number;
 accent?:string;
}>=({x,y,w=560,h=320,filename,lines,activeLine=-1,accent=amber})=>{
 const rowH=40;
 const startY=-h/2+102;
 return <g transform={`translate(${x} ${y})`}>
  <FloatRect x={-w/2} y={-h/2} w={w} h={h} r={22} fill="#0e1726"/>
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={22} fill="none" stroke="#3b5375" strokeWidth={2.5}/>
  <Lights x={-w/2+28} y={-h/2+32}/>
  <Word x={0} y={-h/2+41} size={28} c="#94a3b8" mono w={640} tier="code">{filename}</Word>
  <line x1={-w/2} y1={-h/2+60} x2={w/2} y2={-h/2+60} stroke="#1f324d" strokeWidth={2}/>
  {lines.map((line,i)=>{
   const ly=startY+i*rowH;
   const hot=i===activeLine;
   return <g key={i}>
    {hot&&<rect x={-w/2+14} y={ly-30} width={w-28} height={40} rx={9} fill={accent} opacity={0.22}/>}
    {hot&&<rect x={-w/2+14} y={ly-30} width={6} height={40} rx={3} fill={accent}/>}
    <Word x={-w/2+44} y={ly} size={25} c="#475569" mono align="end" w={600} tier="code">{String(i+1)}</Word>
    <Word x={-w/2+62} y={ly} size={27} c={hot?'#fef08a':'#e2e8f0'} mono align="start" w={hot?760:580} tier="code">{line}</Word>
   </g>;
  })}
 </g>;
};

export const RealTerminal:React.FC<{
 x:number;
 y:number;
 w?:number;
 h?:number;
 title:string;
 command:string;
 outputLines:{text:string;color?:string}[];
 typingCursor?:boolean;
}>=({x,y,w=660,h=228,title,command,outputLines,typingCursor=false})=>{
 return <g transform={`translate(${x} ${y})`}>
  <FloatRect x={-w/2} y={-h/2} w={w} h={h} r={20} fill="#0a1220"/>
  <rect x={-w/2} y={-h/2} width={w} height={h} rx={20} fill="none" stroke="#385478" strokeWidth={2.5}/>
  <path d={`M${-w/2+20} ${-h/2} H${w/2-20} Q${w/2} ${-h/2} ${w/2} ${-h/2+20} V${-h/2+52} H${-w/2} V${-h/2+20} Q${-w/2} ${-h/2} ${-w/2+20} ${-h/2} Z`} fill="#132136"/>
  <Lights x={-w/2+26} y={-h/2+26}/>
  <Word x={0} y={-h/2+35} size={26} c="#94a3b8" mono w={640} tier="code">{title}</Word>
  <Word x={-w/2+26} y={-h/2+92} size={28} c="#34d399" mono align="start" w={800} tier="code">$</Word>
  <Word x={-w/2+56} y={-h/2+92} size={28} c="#f8fafc" mono align="start" w={720} tier="code">{command}{typingCursor?'▎':''}</Word>
  {outputLines.map((row,i)=><Word key={i} x={-w/2+28} y={-h/2+134+i*36} size={25} c={row.color??'#93c5fd'} mono align="start" w={640} tier="code">{row.text}</Word>)}
 </g>;
};

export const RedisCylinder:React.FC<{
 x:number;
 y:number;
 title?:string;
 subtitle?:string;
 accent?:string;
 scale?:number;
}>=({x,y,title='共享 Redis',subtitle='统一登录态存储',accent='#e11d48',scale=1})=>{
 return <g transform={`translate(${x} ${y}) scale(${scale})`}>
  {/* Ground glow */}
  <ellipse cx={0} cy={62} rx={108} ry={24} fill={accent} opacity={0.28}/>
  {/* 3D Cylinder body */}
  <path d="M-94 -36 V44 A94 24 0 0 0 94 44 V-36 Z" fill="#881337" stroke="#fda4af" strokeWidth={2.5}/>
  {/* Middle ring */}
  <path d="M-94 4 A94 24 0 0 0 94 4" fill="none" stroke="#fda4af" strokeWidth={2} opacity={0.65}/>
  {/* Glossy top cap */}
  <ellipse cx={0} cy={-36} rx={94} ry={24} fill={accent} stroke="#fecdd3" strokeWidth={2.5}/>
  <ellipse cx={-20} cy={-40} rx={44} ry={9} fill="#ffffff" opacity={0.28}/>
  <Word x={0} y={14} size={27} c="#ffffff" w={840} mono tier="secondary">{title}</Word>
  {subtitle&&<Word x={0} y={96} size={26} c="#bae6fd" w={700} tier="secondary">{subtitle}</Word>}
 </g>;
};

export const CountdownRing:React.FC<{
 x:number;
 y:number;
 secondsLeft:number;
 total?:number;
 r?:number;
}>=({x,y,secondsLeft,total=10,r=38})=>{
 const pct=clamp(secondsLeft/total);
 const circ=2*Math.PI*r;
 return <g transform={`translate(${x} ${y})`}>
  <circle r={r+10} fill="#0f172a" opacity={1}/>
  <circle r={r} fill="#0f172a" stroke="#334155" strokeWidth={7}/>
  <circle r={r} fill="none" stroke={amber} strokeWidth={7} strokeDasharray={`${(circ*pct).toFixed(1)} ${circ.toFixed(1)}`} strokeLinecap="round" transform="rotate(-90)"/>
  <Word x={0} y={10} size={28} c="#fef08a" mono w={820} tier="code">{Math.ceil(secondsLeft)}s</Word>
 </g>;
};

export const NginxHexBadge:React.FC<{
 x:number;
 y:number;
 scale?:number;
 glow?:boolean;
 subtitle?:string;
 dark?:boolean;
}>=({x,y,scale=1,glow=false,subtitle,dark=false})=><g transform={`translate(${x} ${y}) scale(${scale})`}>
 {glow&&<circle r={112} fill="#009639" opacity={0.22}/>}
 <polygon points="0,-92 80,-46 80,46 0,92 -80,46 -80,-46" fill="#009639" stroke="#6ee7b7" strokeWidth={4}/>
 <polygon points="0,-78 68,-39 68,39 0,78 -68,39 -68,-39" fill="none" stroke="#ffffff38" strokeWidth={2}/>
 <path d="M-34 36 V-36 L34 36 V-36" fill="none" stroke="#ffffff" strokeWidth={15} strokeLinecap="round" strokeLinejoin="round"/>
 {subtitle&&<Word x={0} y={132} size={34} c={dark?'#86efac':'#047857'} w={780} tier="secondary">{subtitle}</Word>}
</g>;

export const ArchivalCard:React.FC<{
 x:number;
 y:number;
 year:string;
 title:string;
 caption:string;
 tilt?:number;
}>=({x,y,year,title,caption,tilt=-3})=><g transform={`translate(${x} ${y}) rotate(${tilt})`}>
 <rect x={-178} y={-126} width={356} height={252} rx={12} fill="#5c462e" opacity={0.14} transform="translate(8 14)"/>
 <rect x={-178} y={-126} width={356} height={252} rx={12} fill="#fffdf8" stroke="#d9cbb3" strokeWidth={3}/>
 <rect x={-158} y={-106} width={316} height={154} rx={8} fill="#221d17"/>
 <Word x={0} y={-36} size={58} c="#f6e7c8" w={820} mono>{year}</Word>
 <Word x={0} y={24} size={32} c="#f59e0b" w={720} tier="secondary">{title}</Word>
 <Word x={0} y={98} size={30} c={paperInk} w={680} tier="secondary">{caption}</Word>
</g>;
