import React from 'react';
import {amber,crimson,cyan,ease,emerald,mark,mix,Props,Word,Defs} from '../director/kit';
import {CameraRig} from '../director/Camera';
import {pushAside,SheenSweep,spring,stagger} from '../director/Motion';
import {BadgePill,StatusBeacon} from '../director/Flow';

export const NginxConcurrency:React.FC<Props>=p=>{
 const t=p.time;
 const tMaster=p.motionCues?.[1]?.at??4.4;   // Master + 4 Workers pop in
 const tLoop=p.motionCues?.[3]?.at??19.0;     // Non-blocking event loop
 const tEpoll=p.motionCues?.[4]?.at??27.0;    // Linux epoll dispatch
 const tNotify=p.motionCues?.[5]?.at??36.3;   // Kernel notifies ready -> Worker replies

 const push=pushAside(t,0.35,{dur:0.85,heroFromX:900,heroToX:450,panelFromX:1980,panelToX:1340});
 const epollLive=t>=tLoop;
 const kernelNotify=t>=tNotify;

 const keyframes=[
  {at:0,x:900,y:350,zoom:1.0},
  {at:Math.max(0.2,tEpoll-0.3),x:1340,y:358,zoom:1.14,dur:0.85},
  {at:Math.max(0.4,tNotify+4.2),x:900,y:350,zoom:1.0,dur:0.9},
 ];

 const activeWorker=Math.floor(t*3.2)%4;
 const activeSlot=Math.floor(t*3.2)%8;
 const bellPulse=(Math.sin(t*12)+1)/2;
 // Smoothly fade out the left Apache panel during the epoll zoom so zero characters clip at the left viewport border!
 const leftFade=1-ease((t-(tEpoll-0.35))/0.55)+ease((t-(tNotify+4.25))/0.65);

 return <g data-cover-unit="nginx-concurrency">
  <Defs/>
  <CameraRig time={t} keyframes={keyframes}>
   {/* LEFT PANEL: Old Blocking Process-per-Connection */}
   <g opacity={Math.max(0,Math.min(1,leftFade))} transform={`translate(${push.heroX.toFixed(1)} 350) rotate(${(-push.recoil*0.35).toFixed(2)})`}>
    <rect x={-390} y={-312} width={780} height={624} rx={28} fill="#111a2c" stroke={crimson} strokeWidth={3}/>
    <Word x={-346} y={-248} size={38} c="#f8fafc" align="start" w={800} tier="secondary">传统模式 · 一连接一进程</Word>
    <BadgePill x={242} y={-260} text="原地干等 · 卡死" bg="#4c0519" color="#fda4af" border={crimson} size={24}/>

    <g transform="translate(-326 -184)">
     {Array.from({length:20},(_,i)=>{
      const col=i%5,row=Math.floor(i/5);
      const cx=col*134+52,cy=row*82+28;
      const working=(i+Math.floor(t*1.1))%8===0;
      return <g key={i} transform={`translate(${cx} ${cy})`}>
       <rect x={-56} y={-28} width={112} height={56} rx={12} fill={working?'#064e3b':'#1e293b'} stroke={working?emerald:'#9f1239'} strokeWidth={2}/>
       <circle cx={-32} cy={0} r={8} fill={working?emerald:amber} opacity={working?1:0.55}/>
       <Word x={14} y={8} size={24} c={working?'#a7f3d0':'#94a3b8'} w={680} tier="secondary">{working?'处理':'干等'}</Word>
      </g>;
     })}
    </g>

    <g transform="translate(-346 176)">
     <Word x={0} y={0} size={26} c="#cbd5e1" align="start" w={680} tier="secondary">内存占用（10,000 进程）</Word>
     <Word x={692} y={0} size={25} c={crimson} align="end" mono w={760} tier="code">97% 过载</Word>
     <rect x={0} y={16} width={692} height={24} rx={12} fill="#1e293b"/>
     <rect x={0} y={16} width={692*0.97} height={24} rx={12} fill={crimson}/>

     <Word x={0} y={76} size={26} c="#cbd5e1" align="start" w={680} tier="secondary">CPU 上下文切换开销</Word>
     <rect x={0} y={92} width={692} height={24} rx={12} fill="#1e293b"/>
     <rect x={0} y={92} width={692*0.94} height={24} rx={12} fill={crimson}/>
    </g>
   </g>

   {/* RIGHT PANEL: Nginx Master + 4 Workers + Linux epoll Event Loop */}
   {push.p>0.02&&<g data-cover-unit="nginx-concurrency-panel" opacity={ease(push.p/0.4)} transform={`translate(${push.panelX.toFixed(1)} 350)`}>
    <rect x={-400} y={-312} width={800} height={624} rx={28} fill="#0d1e2e" stroke="#10b981" strokeWidth={3}/>
    <SheenSweep id="conc-panel" x={-400} y={-312} w={800} h={624} r={28} progress={(t-1.1)/0.9} color="#6ee7b7" opacity={0.18}/>
    <Word x={-356} y={-248} size={38} c="#ecfdf5" align="start" w={800} tier="secondary">Nginx · 非阻塞事件驱动</Word>
    <BadgePill x={246} y={-260} text="四核仅开 4 Worker" bg="#064e3b" color="#6ee7b7" border="#10b981" size={24}/>

    {/* Master Process Header */}
    <g transform={mark(0,-172,0.95+0.05*spring(t-tMaster,0.6,1.14))}>
     <rect x={-356} y={-38} width={712} height={76} rx={18} fill="#142b47" stroke="#38bdf8" strokeWidth={2.5}/>
     <SheenSweep id="conc-master" x={-356} y={-38} w={712} h={76} r={18} progress={(t-tMaster-0.25)/0.75} color="#7dd3fc" opacity={0.32}/>
     <StatusBeacon x={-316} y={0} state="ok" time={t} r={9}/>
     <Word x={-288} y={11} size={32} c="#f8fafc" align="start" w={780} tier="secondary">Master 主进程</Word>
     <Word x={332} y={10} size={26} c="#93c5fd" align="end" w={620} tier="secondary">读配置 · 管手下 · 不直接接客</Word>
    </g>

    {/* Clean Corridor Dispatch Line (drawn cleanly between Worker bottom y=32 and Slot top y=82 — ZERO TEXT CROSSING!) */}
    {epollLive&&<g>
     <path
      d={`M${-308+activeSlot*88} 82 C${-308+activeSlot*88} 56, ${-264+activeWorker*176} 58, ${-264+activeWorker*176} 34`}
      fill="none"
      stroke="#34d399"
      strokeWidth={5.5}
      strokeLinecap="round"
     />
     <circle cx={-308+activeSlot*88} cy={82} r={7+bellPulse*4} fill="#34d399" opacity={0.45}/>
     <circle cx={-264+activeWorker*176} cy={34} r={6} fill="#6ee7b7"/>
    </g>}

    {/* 4 Worker Engines (bottom at y=+34) */}
    <g transform="translate(0 -34)">
     {[0,1,2,3].map(idx=>{
      const wx=-264+idx*176;
      const pop=spring(stagger(t,idx,0.1,tMaster+0.35),0.58,1.16);
      const sheen=(t-(tMaster+0.9+idx*0.16))/0.6;
      const hot=epollLive&&idx===activeWorker;
      const spin=((t*195+idx*90)%360).toFixed(1);
      return <g key={idx} opacity={pop} transform={`translate(${wx} ${mix(20,0,pop).toFixed(1)}) scale(${(0.94+0.06*pop).toFixed(3)})`}>
       <rect x={-76} y={-68} width={152} height={136} rx={20} fill={hot?'#065f46':'#11273d'} stroke={hot?'#34d399':'#2e5478'} strokeWidth={hot?3.5:2.2}/>
       <SheenSweep id={`conc-w-${idx}`} x={-76} y={-68} w={152} h={136} r={20} progress={sheen} color="#6ee7b7" opacity={0.35}/>
       <g transform={`translate(0 -12) rotate(${epollLive?spin:0})`}>
        <circle r={28} fill="none" stroke={hot?'#6ee7b7':'#38bdf8'} strokeWidth={5} strokeDasharray="34 14" strokeLinecap="round"/>
       </g>
       <circle cx={0} cy={-12} r={8} fill={hot?'#34d399':'#60a5fa'}/>
       <Word x={0} y={48} size={27} c="#f1f5f9" w={720} mono tier="secondary">Worker {idx+1}</Word>
      </g>;
     })}
    </g>

    {/* Kernel epoll Ready Queue (SLOTS ON TOP y=104, TITLE CLEANLY ON BOTTOM y=160 -> ZERO OVERLAP!) */}
    <g opacity={spring(t-tLoop+0.6,0.65,1.1)} transform="translate(0 124)">
     <rect x={-356} y={-52} width={712} height={118} rx={20} fill="#0a1626" stroke={epollLive?cyan:'#334155'} strokeWidth={2.5}/>
     {Array.from({length:8},(_,s)=>{
      const sx=-308+s*88;
      const ready=epollLive&&(s===activeSlot||(s+3)%8===activeSlot);
      return <g key={s} transform={`translate(${sx} -18)`}>
       <rect x={-34} y={-22} width={68} height={44} rx={10} fill={ready?'#059669':'#172940'} stroke={ready?'#6ee7b7':'#334e6d'} strokeWidth={2}/>
       <Word x={0} y={8} size={24} c={ready?'#ffffff':'#94a3b8'} w={700} tier="secondary">{ready?'就绪':'托管'}</Word>
      </g>;
     })}
     <Word x={-330} y={44} size={25} c="#7dd3fc" align="start" mono w={720} tier="code">Linux epoll 就绪队列</Word>
     <Word x={330} y={44} size={24} c={kernelNotify?'#6ee7b7':'#94a3b8'} align="end" w={680} tier="secondary">{kernelNotify?'事件就绪 → 主动通知 Worker':'免轮询 · 内核托管等待'}</Word>
    </g>

    {/* Calm Green Memory Bar (percentage cleanly aligned on header right — zero bar overlap!) */}
    <g transform="translate(-356 232)">
     <Word x={0} y={0} size={25} c="#a7f3d0" align="start" w={720} tier="secondary">内存极低（1 Master + 4 Worker）</Word>
     <Word x={712} y={0} size={25} c="#6ee7b7" align="end" mono w={780} tier="code">~14% · 扛万级并发</Word>
     <rect x={0} y={18} width={712} height={24} rx={12} fill="#0a1524" stroke="#1e3a52" strokeWidth={1.5}/>
     <rect x={0} y={18} width={712*0.14} height={24} rx={12} fill={emerald}/>
    </g>
   </g>}
  </CameraRig>
 </g>;
};
