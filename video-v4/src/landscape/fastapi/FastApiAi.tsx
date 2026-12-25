import React from 'react';
import {Props,Word,Defs,Lights,clamp,mix} from '../director/kit';
import {APPLE_TIMING,AppleCard,AppleDefs,AppleSquircleTile,houseEase,smoothSpring} from '../director/AppleSurface';
import {stagger} from '../director/Motion';
import {FastApiLogo} from './FastApiIntro';

const AI_PILLARS=[
 {id:'infer',title:'模型推理',sub:'大模型推理 · 本地脚本',color:'#7c3aed',bg:'#f5f3ff',y:284},
 {id:'rag',title:'向量检索',sub:'知识库 Embedding 与召回',color:'#2563eb',bg:'#eff6ff',y:410},
 {id:'tool',title:'工具调用',sub:'Agent 搜索 · 查库 · 执行',color:'#d97706',bg:'#fffbeb',y:536},
];

const STREAM_TEXT='正在检索知识库并实时流式生成回答……';

export const FastApiAi:React.FC<Props>=p=>{
 const t=p.time;
 const tEco=p.motionCues?.[1]?.at??3.30;
 const tWrap=p.motionCues?.[2]?.at??9.46;
 const tStream=p.motionCues?.[3]?.at??13.92;
 const tUbiquitous=p.motionCues?.[4]?.at??17.04;
 // ai-02b ("模型推理、向量检索、工具调用全都是 Python") starts 2.44s after ai-02a
 const tPillars=tEco+2.44;

 const headerIn=smoothSpring(t-0.12,0.75);
 const ecoIn=smoothSpring(t-tEco,0.82);
 const wrapIn=smoothSpring(t-tWrap,0.86);
 const streamIn=smoothSpring(t-tStream,0.82);
 const ubiqIn=smoothSpring(t-tUbiquitous,0.82);

 // Smooth typewriter streaming token reveal inside right macOS AI chat window
 const streamFrac=t>=tStream?clamp((t-tStream)/3.6):0;
 const visibleChars=Math.max(0,Math.floor(streamFrac*Array.from(STREAM_TEXT).length));
 const shownStream=Array.from(STREAM_TEXT).slice(0,visibleChars).join('');
 const cursorOn=t>=tStream&&Math.floor((t-tStream)*2.5)%2===0;

 // Calm gliding SSE token dots along emerald rails (1.8s cycle)
 const tokenPhase=t>=tStream?((t-tStream)%1.8)/1.8:0;

 return <g data-cover-unit="fastapi-ai">
  <Defs/>
  <AppleDefs/>

  {/* Top context pill */}
  <g opacity={headerIn}>
   <AppleCard x={900} y={54} w={720} h={62} radius={31} depth={5} accent="#009688" highlighted={wrapIn>0.2}>
    <Word x={0} y={10} size={27} c={wrapIn>0.2?'#0f766e':'#334155'} w={760} tier="secondary">
     {ubiqIn>0.2?'如今几乎所有大模型与 Agent 后端 · 都能看见 FastAPI':'大模型与 Agent 时代：扎根 Python 生态的线上接口层'}
    </Word>
   </AppleCard>
  </g>

  {/* ===================== LEFT ZONE: Python AI Core Ecosystem ===================== */}
  <g opacity={smoothSpring(t-0.02,0.68)}>
   {/* Soft porcelain outer container grouping the 3 Python AI pillars */}
   <AppleCard x={392} y={392} w={612} h={504} radius={34} depth={12} accent="#2563eb" highlighted={ecoIn>0.1&&wrapIn<0.15}>
    <rect x={-272} y={-224} width={294} height={44} rx={22} fill="#eff6ff" stroke="#bfdbfe" strokeWidth={1.6}/>
    <Word x={-125} y={-194} size={25} c="#1d4ed8" w={820} tier="secondary">Python 人工智能生态</Word>
    <Word x={270} y={-194} size={25} c="#64748b" w={680} align="end" tier="secondary">全栈原生 Python</Word>
   </AppleCard>

   {/* 3 ceramic capability cards illuminate right as narrator speaks each pillar on ai-02b */}
   {AI_PILLARS.map((item,i)=>{
    const ep=smoothSpring(t-(tPillars+i*0.95),0.74);
    const dy=mix(16,0,ep);
    const active=ep>0.25;
    return <g key={item.id} opacity={Math.max(0.32,ep)} transform={`translate(392 ${(item.y+dy).toFixed(1)})`}>
     <rect x={-268} y={-48} width={536} height={96} rx={22} fill={active?'#ffffff':'#f8fafc'} stroke={item.color} strokeOpacity={active?0.62:0.22} strokeWidth={active?2.4:1.6} filter="url(#apple-shadow-pill)"/>
     <rect x={-250} y={-32} width={64} height={64} rx={18} fill={item.bg}/>
     {item.id==='infer'&&<g transform="translate(-218 0)">
      <circle r={18} fill="none" stroke={item.color} strokeWidth={3.5}/>
      <circle r={7} fill={item.color}/>
     </g>}
     {item.id==='rag'&&<g transform="translate(-218 0)">
      <rect x={-16} y={-14} width={32} height={8} rx={4} fill={item.color}/>
      <rect x={-16} y={-2} width={24} height={8} rx={4} fill={item.color} opacity={0.7}/>
      <rect x={-16} y={10} width={32} height={8} rx={4} fill={item.color} opacity={0.45}/>
     </g>}
     {item.id==='tool'&&<g transform="translate(-218 0)">
      <path d="M-12 -12 L12 12 M-12 12 L12 -12" stroke={item.color} strokeWidth={4.5} strokeLinecap="round"/>
      <circle r={6} fill="#ffffff" stroke={item.color} strokeWidth={3}/>
     </g>}
     <Word x={-166} y={-7} size={29} c="#0f172a" w={820} align="start" tier="secondary">{item.title}</Word>
     <Word x={-166} y={27} size={25} c="#475569" w={640} align="start" tier="secondary">{item.sub}</Word>
     <rect x={166} y={-18} width={88} height={36} rx={18} fill={item.bg}/>
     <Word x={210} y={8} size={25} c={item.color} w={760} mono tier="secondary">.py</Word>
    </g>;
   })}
  </g>

  {/* ===================== CENTER: FastAPI Ceramic Wrapper Gateway ===================== */}
  {wrapIn>0.02&&<g opacity={wrapIn}>
   {/* Smooth emerald connection rails from Python Core -> FastAPI -> Right Clients */}
   <line x1={704} y1={388} x2={774} y2={388} stroke="#009688" strokeWidth={5} strokeLinecap="round"/>
   <polygon points="770,378 788,388 770,398" fill="#009688"/>

   {/* Outgoing streaming rails to top Chat + bottom Concurrency cards */}
   {streamIn>0.05&&<g opacity={streamIn}>
    <path d="M1018 352 C1054 352 1054 274 1094 274" fill="none" stroke="#99f6e4" strokeWidth={5} strokeLinecap="round"/>
    <path d="M1018 424 C1054 424 1054 522 1094 522" fill="none" stroke="#bfdbfe" strokeWidth={5} strokeLinecap="round"/>
    {/* Calm gliding SSE token spheres */}
    {[0,0.34,0.68].map((off,idx)=>{
     const u=(tokenPhase+off)%1;
     const e=houseEase(u);
     const cx=mix(1022,1090,e);
     const cyTop=mix(352,274,e);
     const cyBot=mix(424,522,e);
     return <g key={idx}>
      <circle cx={cx} cy={cyTop} r={7} fill="#009688" opacity={Math.sin(u*Math.PI)}/>
      <circle cx={cx} cy={cyBot} r={7} fill="#2563eb" opacity={Math.sin(u*Math.PI)}/>
     </g>;
    })}
   </g>}

   <AppleSquircleTile
    id="fa-ai-gate"
    x={900}
    y={374}
    w={216}
    h={216}
    radius={52}
    depth={14}
    label="套一层 FastAPI"
    sublabel="几分钟变线上接口"
    accent="#009688"
    icon={<FastApiLogo r={48}/>}
    enterProgress={wrapIn}
    sheenProgress={(t-tWrap-0.2)/APPLE_TIMING.sheen}
    highlighted
    reflection
   />
  </g>}

  {/* ===================== RIGHT ZONE: Streaming Output + Concurrent AI Users ===================== */}
  {streamIn>0.02&&<g opacity={streamIn} transform={`translate(${mix(34,0,streamIn).toFixed(1)} 0)`}>
   {/* Top macOS Streaming Chat Card */}
   <AppleCard x={1412} y={272} w={628} h={248} radius={30} depth={12} accent="#009688" highlighted>
    <Lights x={-274} y={-90}/>
    <Word x={-146} y={-81} size={25} c="#475569" w={700} align="start" tier="secondary">大模型实时对话端</Word>
    <rect x={112} y={-106} width={178} height={36} rx={18} fill="#f0fdfa" stroke="#5eead4" strokeWidth={1.5}/>
    <Word x={201} y={-80} size={25} c="#0f766e" w={780} tier="secondary">自带流式输出</Word>
    <line x1={-288} y1={-56} x2={288} y2={-56} stroke="#e2e8f0" strokeWidth={1.5}/>

    {/* User question bubble */}
    <rect x={-12} y={-40} width={296} height={46} rx={18} fill="#2563eb"/>
    <Word x={136} y={-9} size={25} c="#ffffff" w={720} tier="secondary">帮我总结这份文档重点</Word>

    {/* Streaming AI token response bubble */}
    <rect x={-284} y={22} width={568} height={74} rx={20} fill="#f8fafc" stroke="#99f6e4" strokeWidth={1.8}/>
    <Word x={-260} y={67} size={26} c="#0f172a" w={720} align="start" tier="secondary">
     {shownStream}{cursorOn?' ▍':''}
    </Word>
   </AppleCard>

   {/* Bottom Concurrent Clients Card */}
   <g transform={`translate(0 ${(18*(1-ubiqIn)).toFixed(1)})`} opacity={Math.max(0.55,ubiqIn)}>
    <AppleCard x={1412} y={528} w={628} h={198} radius={30} depth={12} accent="#2563eb" highlighted={ubiqIn>0.2}>
     <Word x={-278} y={-56} size={27} c="#0f172a" w={820} align="start" tier="secondary">同时扛住多路高并发</Word>
     <Word x={278} y={-56} size={25} c="#0f766e" w={740} align="end" tier="secondary">大模型后端常见入口</Word>
     {[
      {label:'网页对话',x:-186,c:'#009688',bg:'#f0fdfa'},
      {label:'手机 App',x:0,c:'#2563eb',bg:'#eff6ff'},
      {label:'Agent 编排',x:186,c:'#7c3aed',bg:'#f5f3ff'},
     ].map((u,i)=>{
      const up=smoothSpring(stagger(t,i,0.14,tStream+0.35),0.68);
      return <g key={u.label} opacity={up} transform={`translate(${u.x} 24)`}>
       <rect x={-84} y={-44} width={168} height={88} rx={20} fill={u.bg} stroke={u.c} strokeOpacity={0.35} strokeWidth={1.8}/>
       <Word x={0} y={-4} size={26} c="#0f172a" w={780} tier="secondary">{u.label}</Word>
       <Word x={0} y={28} size={25} c={u.c} w={740} tier="secondary">● 流式在线</Word>
      </g>;
     })}
    </AppleCard>
   </g>
  </g>}
 </g>;
};
