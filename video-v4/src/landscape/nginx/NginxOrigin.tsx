import React from 'react';
import {amber,crimson,ease,emerald,mark,mix,paperInk,Props,Word,Defs,Lights} from '../director/kit';
import {pushAside,SheenSweep,spring,stagger} from '../director/Motion';
import {BadgePill} from '../director/Flow';
import {ArchivalCard,NginxHexBadge} from '../director/Metaphors';

const C_SNIPPET=[
 '/* nginx-0.1.0 核心逻辑示意 */',
 'ngx_epoll_process_events(cycle) {',
 '  n = epoll_wait(ep, events, 512, t);',
 '  /* non-blocking: never wait idle */',
 '}',
];

export const NginxOrigin:React.FC<Props>=p=>{
 const t=p.time;
 const tC10k=p.motionCues?.[1]?.at??6.3;    // 10,000 connections target
 const tApache=p.motionCues?.[2]?.at??13.3;  // Apache dark window slides in from left, pushing C10K right!
 const tWait=p.motionCues?.[3]?.at??20.0;    // 90% waiting -> RAM/CPU explode
 const tIgor=p.motionCues?.[4]?.at??33.2;    // Rambler + Igor Sysoev
 const tOpenSrc=p.motionCues?.[5]?.at??38.6; // 2002 -> 2004-10-04 nginx-0.1.0 open source

 const enterCard=spring(t,0.72,1.16);
 const c10kPop=spring(t-0.35,0.72,1.14);
 const counterVal=t<tC10k
  ?Math.round(mix(80,1800,ease(t/Math.max(1,tC10k))))
  :Math.round(mix(1800,10000,ease((t-tC10k)/4.2)));
 const push=pushAside(t,tApache,{dur:0.86,heroFromX:900,heroToX:1435,panelFromX:-560,panelToX:565});
 const explode=ease((t-tWait)/2.6);
 const apacheExit=ease((t-tIgor)/0.42);
 const igorP=spring(t-(tIgor+0.28),0.72,1.12);
 const openP=spring(t-tOpenSrc,0.78,1.14);

 return <g data-cover-unit="nginx-origin">
  <Defs/>

  {/* HERO OBJECT: 2002 C10K Archival Card (centered with live rising counter right from t=0.35s, then physically pushed right!) */}
  <g opacity={enterCard} transform={`translate(${push.heroX.toFixed(1)} ${mix(345,305,igorP).toFixed(1)}) scale(${mix(1.06,0.92,push.p).toFixed(3)}) rotate(${(push.recoil*0.72).toFixed(2)})`}>
   <ArchivalCard x={0} y={-44} year="2002" title="C10K 难题" caption="单机同时扛 10,000 并发" tilt={-2.5}/>
   {c10kPop>0.02&&<g opacity={c10kPop} transform={mark(0,148,0.95+0.05*c10kPop)}>
    <rect x={-215} y={-54} width={430} height={110} rx={22} fill="#fffaf0" stroke="#c9b492" strokeWidth={3}/>
    <Word x={0} y={-6} size={46} c="#b45309" mono w={860} tier="secondary">{counterVal.toLocaleString()}+</Word>
    <Word x={0} y={34} size={27} c={paperInk} w={680} tier="secondary">一台普通机器要同时扛住的并发</Word>
   </g>}
  </g>

  {/* Live incoming connection dots orbiting & streaming toward C10K card immediately from t=0.3s (eliminates 5.4s hold!) */}
  {push.p<0.45&&<g opacity={c10kPop*(1-push.p*2)}>
   <ellipse cx={900} cy={350} rx={480} ry={275} fill="none" stroke="#d97706" strokeWidth={2.5} strokeDasharray="10 14" opacity={0.35}/>
   {Array.from({length:16},(_,i)=>{
    const angle=(i/16)*Math.PI*2+t*0.62;
    const rad=mix(445,345,((t*0.65+i*0.14)%1));
    const dx=900+Math.cos(angle)*rad*1.26;
    const dy=350+Math.sin(angle)*rad*0.74;
    return <circle key={i} cx={dx.toFixed(1)} cy={dy.toFixed(1)} r={8.5} fill={i%3===0?'#ea580c':'#d97706'} opacity={0.82}/>;
   })}
  </g>}

  {/* LEFT SLIDING WINDOW: Apache 1-connection-1-process pushes C10K right, then slides cleanly off-screen left before Igor enters (zero cross-fade ghost!) */}
  {push.p>0.01&&apacheExit<0.98&&<g opacity={ease(push.p/0.35)*(1-ease((t-tIgor)/0.32))} transform={`translate(${mix(push.panelX,-580,apacheExit).toFixed(1)} 350)`}>
   <rect x={-480} y={-295} width={960} height={590} rx={28} fill="#111927" stroke={explode>0.4?crimson:'#334155'} strokeWidth={3}/>
   <Lights x={-440} y={-255}/>
   <Word x={0} y={-245} size={32} c="#f8fafc" w={800} tier="secondary">Apache 传统模式 · 一连接一进程</Word>
   <line x1={-480} y1={-216} x2={480} y2={-216} stroke="#1f2e45" strokeWidth={2}/>
   <SheenSweep id="origin-apache" x={-480} y={-295} w={960} h={590} r={28} progress={(t-tApache-0.35)/0.85} color="#ffffff" opacity={0.14}/>

   <g transform="translate(-418 -178)">
    {Array.from({length:15},(_,i)=>{
     const col=i%5,row=Math.floor(i/5);
     const px=col*172+74,py=row*86+30;
     const pop=spring(stagger(t,i,0.045,tApache+0.2),0.5,1.12);
     const active=(i+Math.floor(t*1.3))%7===0;
     return <g key={i} opacity={pop} transform={`translate(${px} ${py}) scale(${(0.95+0.05*pop).toFixed(3)})`}>
      <rect x={-72} y={-30} width={144} height={60} rx={14} fill={active?'#064e3b':'#1e293b'} stroke={active?emerald:explode>0.4?'#9f1239':'#475569'} strokeWidth={2.2}/>
      <circle cx={-44} cy={0} r={8} fill={active?emerald:amber}/>
      <Word x={14} y={9} size={27} c={active?'#a7f3d0':'#94a3b8'} w={680} tier="secondary">{active?'处理中':'干等中'}</Word>
     </g>;
    })}
   </g>

   <g transform="translate(-426 118)">
    <Word x={0} y={0} size={26} c="#cbd5e1" align="start" w={700} tier="secondary">10,000 个进程内存占用</Word>
    <Word x={852} y={0} size={26} c={explode>0.3?crimson:amber} align="end" mono w={780} tier="code">{Math.round(mix(38,98,explode))}%</Word>
    <rect x={0} y={18} width={852} height={24} rx={12} fill="#1e293b"/>
    <rect x={0} y={18} width={852*mix(0.38,0.98,explode)} height={24} rx={12} fill={explode>0.3?crimson:amber}/>

    <Word x={0} y={84} size={26} c="#cbd5e1" align="start" w={700} tier="secondary">CPU 上下文切换开销</Word>
    <Word x={852} y={84} size={26} c={explode>0.3?crimson:amber} align="end" w={760} tier="secondary">{explode>0.5?'机器被活活拖垮！':'持续飙升'}</Word>
    <rect x={0} y={102} width={852} height={24} rx={12} fill="#1e293b"/>
    <rect x={0} y={102} width={852*mix(0.30,0.95,explode)} height={24} rx={12} fill={crimson}/>
   </g>
  </g>}

  {/* BREAKTHROUGH ARCHIVAL ARTIFACT: Rambler + Igor Sysoev + 2004-10-04 nginx-0.1.0 C-Source Release Card */}
  {igorP>0.02&&<g opacity={igorP} transform={`translate(${mix(-520,570,igorP).toFixed(1)} 350)`}>
   <rect x={-510} y={-285} width={1020} height={570} rx={30} fill="#fffdf8" stroke="#009639" strokeWidth={3.5}/>
   <SheenSweep id="origin-nginx" x={-510} y={-285} w={1020} h={570} r={30} progress={(t-tOpenSrc-0.15)/0.95} color="#10b981" opacity={0.24}/>

   {/* Top archival metadata badges (cleanly inside -510..+510 with generous >=60px margin!) */}
   <BadgePill x={-245} y={-224} text="Rambler 门户 · 日均数亿访问" bg="#fef3c7" color="#92400e" border="#fcd34d" size={24}/>
   <g opacity={Math.max(0.25,openP)}>
    <BadgePill x={295} y={-224} text="2004-10-04 开源" bg="#dcfce7" color="#047857" border="#6ee7b7" size={24}/>
   </g>

   {/* Left: Author & Emblem (shifted cleanly left for >=90px gap before code window) */}
   <g transform="translate(-310 -24)">
    <g transform={`scale(${(0.95+0.08*openP).toFixed(3)})`}>
     <NginxHexBadge x={0} y={-48} scale={0.95} glow={openP>0.15}/>
    </g>
    <Word x={0} y={84} size={36} c={paperInk} w={840} tier="secondary">伊戈尔·瑟索耶夫</Word>
    <Word x={0} y={124} size={25} c="#57534e" mono w={660} tier="secondary">Igor Sysoev · Nginx 作者</Word>
   </g>

   {/* Right: Authentic 2004-10-04 nginx-0.1.0 C-Source Archival Card (with progressive scanner highlight!) */}
   <g transform="translate(212 -16)">
    <rect x={-262} y={-146} width={524} height={272} rx={20} fill="#0f172a" stroke="#334155" strokeWidth={2.5}/>
    <Lights x={-232} y={-114}/>
    <Word x={20} y={-105} size={25} c="#94a3b8" mono w={660} tier="code">ngx_epoll_module.c</Word>
    <line x1={-262} y1={-84} x2={262} y2={-84} stroke="#1e293b" strokeWidth={2}/>
    {C_SNIPPET.map((line,i)=>{
     const rowPop=spring(t-(tIgor+0.6+i*0.38),0.45,1.08);
     const scanLine=openP>0.15?(1+(Math.floor((t-tOpenSrc)*1.15)%3)):2;
     const hot=i===scanLine&&openP>0.15;
     return <g key={i} opacity={rowPop}>
      {hot&&<rect x={-248} y={-62+i*38} width={496} height={34} rx={8} fill="#059669" opacity={0.34}/>}
      <Word x={-238} y={-36+i*38} size={24} c={i===0||i===3?'#6ee7b7':hot?'#fef08a':'#e2e8f0'} mono align="start" w={hot?760:580} tier="code">{line}</Word>
     </g>;
    })}
   </g>

   {/* Bottom 2002 -> 2004 Animated Milestone Progress Bar with continuous moving beacon */}
   <g transform="translate(-410 198)">
    <line x1={0} y1={0} x2={820} y2={0} stroke="#d6cbb8" strokeWidth={8} strokeLinecap="round"/>
    <line x1={0} y1={0} x2={820*Math.max(0.14,openP)} y2={0} stroke="#009639" strokeWidth={8} strokeLinecap="round"/>
    <circle cx={0} cy={0} r={12} fill="#b45309" stroke="#fffdf8" strokeWidth={3}/>
    <circle cx={820*Math.max(0.14,openP)} cy={0} r={10+Math.sin(t*6)*2.5} fill="#34d399" stroke="#fffdf8" strokeWidth={3}/>
    <circle cx={820} cy={0} r={12} fill={openP>0.55?'#009639':'#cbd5e1'} stroke="#fffdf8" strokeWidth={3}/>
    {openP>0.4&&<circle cx={(820*((t*0.38)%1)).toFixed(1)} cy={0} r={6} fill="#fef08a" opacity={0.9}/>}
    <Word x={0} y={40} size={26} c="#92400e" mono align="start" w={760} tier="code">2002 从零重写</Word>
    <Word x={820} y={40} size={26} c={openP>0.4?'#047857':'#78716c'} mono align="end" w={760} tier="code">2004-10-04 nginx-0.1.0 开源</Word>
   </g>
  </g>}
 </g>;
};
