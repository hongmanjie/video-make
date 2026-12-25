import React from 'react';
import {Props,Word,Defs,mix} from '../director/kit';
import {APPLE_TIMING,AppleCard,AppleDefs,AppleSquircleTile,houseEase,smoothSpring} from '../director/AppleSurface';
import {FastApiLogo} from './FastApiIntro';

const ENGINES=[
 {id:'gpu',title:'GPU 加速集群',sub:'大模型推理 · 并行张量计算',color:'#7c3aed',bg:'#f5f3ff',y:236},
 {id:'cpp',title:'底层 C++ 引擎',sub:'高性能图像处理 · 矩阵算子',color:'#2563eb',bg:'#eff6ff',y:388},
 {id:'queue',title:'后台任务队列',sub:'重耗时离线任务异步消化',color:'#d97706',bg:'#fffbeb',y:540},
];

const RECAP_PILLARS=[
 {id:'type',title:'类型标注',sub:'省掉重复校验与文档',color:'#009688',bg:'#f0fdfa',x:368},
 {id:'async',title:'ASGI 异步',sub:'把等网络的时间全用起来',color:'#2563eb',bg:'#eff6ff',x:900},
 {id:'ai',title:'AI 时代常见入口',sub:'Python + Agent 轻巧组合',color:'#059669',bg:'#ecfdf5',x:1432},
];

export const FastApiBoundary:React.FC<Props>=p=>{
 const t=p.time;
 const tCpu=p.motionCues?.[1]?.at??5.78;
 const tArch=p.motionCues?.[2]?.at??14.72;
 const tRecap=p.motionCues?.[3]?.at??25.40;
 const tFinale=p.motionCues?.[4]?.at??32.88;

 // Exact sub-beat milestones for continuous calm progression
 const tCpuBlock=tCpu+5.08;   // bnd-04: "受 Python 自身解释器开销的限制，还会卡住当前事件循环"
 const tFrontDoor=tArch+5.82; // bnd-06: "FastAPI 只稳稳守在最外层，负责接请求、做校验和流式转发"
 const tPillar2=tRecap+4.74;  // bnd-08: "用异步把等网络的时间全利用起来"
 const tClose=tFinale+2.70;   // bnd-09b: "这套轻巧顺手的组合，自然成了最常见的一层接口入口"

 const actAIn=smoothSpring(t-0.02,0.65);
 const cpuIn=smoothSpring(t-tCpu,0.82);
 const cpuBlockP=smoothSpring(t-tCpuBlock,0.82);

 // Clean zero-ghosting transitions: Act A -> Act B -> Act C
 const actAExit=smoothSpring(t-tArch,0.42);
 const actBIn=smoothSpring(t-(tArch+0.25),0.82);
 const actBExit=smoothSpring(t-tRecap,0.42);
 const actCIn=smoothSpring(t-(tRecap+0.25),0.85);
 const closeP=smoothSpring(t-tClose,0.85);

 // Calm pulse animations
 const ioFlow=(t%2.0)/2.0;
 const offloadFlow=t>=tArch?((t-tArch)%2.1)/2.1:0;
 const cpuPulse=0.5+0.5*Math.sin(t*4.2);

 return <g data-cover-unit="fastapi-boundary">
  <Defs/>
  <AppleDefs/>

  {/* ===================== ACT A: Clear Engineering Boundary (I/O vs Pure CPU) ===================== */}
  {actAExit<0.98&&<g opacity={1-actAExit} transform={`translate(0 ${(-20*actAExit).toFixed(1)})`}>
   <g opacity={actAIn}>
    <AppleCard x={900} y={54} w={760} h={62} radius={31} depth={5} accent={cpuIn>0.2?'#e11d48':'#009688'} highlighted>
     <Word x={0} y={10} size={27} c={cpuIn>0.2?'#be123c':'#0f766e'} w={760} tier="secondary">
      {cpuIn>0.2?'工程边界：快在等待型 I/O · 怕纯 CPU 重计算卡死循环':'看清能力边界：FastAPI 到底快在哪里？'}
     </Word>
    </AppleCard>
   </g>

   {/* Left Card: Green I/O Fast Zone */}
   <g opacity={actAIn}>
    <AppleCard x={468} y={386} w={784} h={484} radius={32} depth={12} accent="#009688" highlighted={cpuIn<0.2}>
     <rect x={-352} y={-208} width={272} height={46} rx={23} fill="#ecfdf5" stroke="#6ee7b7" strokeWidth={1.6}/>
     <Word x={-216} y={-177} size={26} c="#047857" w={820} tier="secondary">✓ 擅长：等待型任务</Word>
     <Word x={352} y={-177} size={25} c="#64748b" w={660} align="end" tier="secondary">异步丝滑起飞</Word>
     <line x1={-356} y1={-144} x2={356} y2={-144} stroke="#e2e8f0" strokeWidth={1.5}/>

     {[
      {label:'等网络回包',sub:'微服务 · 外部 API 调用',y:-72},
      {label:'等数据库查询',sub:'PostgreSQL · Redis 读写',y:28},
      {label:'等大模型回复',sub:'LLM 推理 · 流式输出等待',y:128},
     ].map((item,i)=>{
      const dotX=mix(-160,310,houseEase((ioFlow+i*0.28)%1));
      return <g key={item.label} transform={`translate(0 ${item.y})`}>
       <rect x={-348} y={-38} width={696} height={76} rx={20} fill="#f0fdfa" stroke="#99f6e4" strokeWidth={1.8}/>
       <Word x={-322} y={-4} size={27} c="#0f766e" w={820} align="start" tier="secondary">{item.label}</Word>
       <Word x={-322} y={26} size={25} c="#475569" w={640} align="start" tier="secondary">{item.sub}</Word>
       {/* Smooth emerald lane indicator */}
       <line x1={76} y1={0} x2={318} y2={0} stroke="#ccfbf1" strokeWidth={8} strokeLinecap="round"/>
       <circle cx={Math.max(82,Math.min(312,dotX))} cy={0} r={9} fill="#009688"/>
      </g>;
     })}

     <Word x={0} y={210} size={25} c="#047857" w={760} tier="secondary">遇到等待立刻切换 · 事件循环完全不卡顿</Word>
    </AppleCard>
   </g>

   {/* Right Card: Crimson Pure CPU Heavy Compute Limit */}
   <g opacity={Math.max(0.28,cpuIn)} transform={`translate(${mix(28,0,cpuIn).toFixed(1)} 0)`}>
    <AppleCard x={1332} y={386} w={784} h={484} radius={32} depth={12} accent="#e11d48" highlighted={cpuIn>0.15}>
     <rect x={-352} y={-208} width={286} height={46} rx={23} fill="#fff1f2" stroke="#fda4af" strokeWidth={1.6}/>
     <Word x={-209} y={-177} size={26} c="#be123c" w={820} tier="secondary">✕ 边界：纯 CPU 重计算</Word>
     <Word x={352} y={-177} size={25} c="#64748b" w={660} align="end" tier="secondary">解释器开销限制</Word>
     <line x1={-356} y1={-144} x2={356} y2={-144} stroke="#e2e8f0" strokeWidth={1.5}/>

     {/* Two heavy compute task cards */}
     <g transform="translate(-174 -58)">
      <rect x={-166} y={-50} width={332} height={100} rx={22} fill="#fff1f2" stroke="#fda4af" strokeWidth={2}/>
      <Word x={0} y={-8} size={28} c="#9f1239" w={820} tier="secondary">接口里硬跑图像处理</Word>
      <Word x={0} y={28} size={25} c="#64748b" w={640} tier="secondary">高密像素循环 · 占满核心</Word>
     </g>
     <g transform="translate(174 -58)">
      <rect x={-166} y={-50} width={332} height={100} rx={22} fill="#fff1f2" stroke="#fda4af" strokeWidth={2}/>
      <Word x={0} y={-8} size={28} c="#9f1239" w={820} tier="secondary">硬算大矩阵运算</Word>
      <Word x={0} y={28} size={25} c="#64748b" w={640} tier="secondary">纯 Python 循环算力吃紧</Word>
     </g>

     {/* Blocked Event Loop visual warning bar escalates on bnd-04 */}
     <g opacity={Math.max(0.32,cpuBlockP)} transform={`translate(0 ${(14*(1-cpuBlockP)).toFixed(1)})`}>
      <rect x={-348} y={26} width={696} height={144} rx={24} fill={cpuBlockP>0.3?'#fff1f2':'#f8fafc'} stroke="#e11d48" strokeWidth={2.2}/>
      <Word x={-320} y={66} size={27} c="#be123c" w={820} align="start" tier="secondary">当前事件循环被死死卡住</Word>
      <Word x={320} y={66} size={26} c="#e11d48" w={820} align="end" mono tier="secondary">CPU {Math.round(62+38*cpuBlockP)}%</Word>
      {/* Saturated red progress meter */}
      <rect x={-320} y={96} width={640} height={30} rx={15} fill="#fee2e2"/>
      <rect x={-320} y={96} width={640*Math.min(1,0.52+0.47*cpuBlockP)} height={30} rx={15} fill="#e11d48" opacity={0.8+0.2*cpuPulse}/>
      <Word x={0} y={154} size={25} c="#64748b" w={680} tier="secondary">算不完之前，连其他简单请求也无法切换响应</Word>
     </g>

     <Word x={0} y={210} size={25} c="#be123c" w={760} tier="secondary">FastAPI 没改掉 Python 纯计算慢的底子</Word>
    </AppleCard>
   </g>
  </g>}

  {/* ===================== ACT B: Real-World Production Offload Architecture ===================== */}
  {actBIn>0.02&&actBExit<0.98&&<g opacity={actBIn*(1-actBExit)} transform={`translate(0 ${(-18*actBExit).toFixed(1)})`}>
   <AppleCard x={900} y={54} w={740} h={62} radius={31} depth={5} accent="#009688" highlighted>
    <Word x={0} y={10} size={27} c="#0f766e" w={760} tier="secondary">真实工程分工：FastAPI 稳守最外层 · 重计算全部专业分流</Word>
   </AppleCard>

   {/* Left Front-Door FastAPI Gateway Card */}
   <AppleCard x={450} y={388} w={640} h={472} radius={34} depth={14} accent="#009688" highlighted>
    <g transform="translate(0 -122)">
     <FastApiLogo r={54}/>
    </g>
    <Word x={0} y={-24} size={36} c="#0f172a" w={840} tier="secondary">FastAPI 外层入口</Word>
    <Word x={0} y={18} size={26} c="#0f766e" w={740} tier="secondary">轻装上阵 · 只干最擅长的三件事</Word>

    {[
     {txt:'1. 接住外部高并发请求',y:82},
     {txt:'2. 自动校验参数与格式',y:138},
     {txt:'3. 异步流式转发给用户',y:194},
    ].map((r,i)=>{
     const rowP=smoothSpring(t-(tFrontDoor+i*1.05),0.68);
     return <g key={r.txt} opacity={Math.max(0.38,rowP)} transform={`translate(0 ${r.y})`}>
      <rect x={-264} y={-24} width={528} height={46} rx={16} fill={rowP>0.35?'#ccfbf1':'#f0fdfa'} stroke={rowP>0.35?'#009688':'#99f6e4'} strokeWidth={rowP>0.35?2.2:1.6}/>
      <Word x={0} y={7} size={25} c="#0f766e" w={rowP>0.35?820:740} tier="secondary">{r.txt}</Word>
     </g>;
    })}
   </AppleCard>

   {/* Smooth branching offload rails -> 3 Specialized Compute Engines staggered to bnd-05 */}
   {ENGINES.map((e,i)=>{
    const ep=smoothSpring(t-(tArch+0.8+i*1.45),0.78);
    const midX=895;
    const u=houseEase((offloadFlow+i*0.3)%1);
    const px=mix(782,1000,u);
    const py=mix(388,e.y,u);
    return <g key={e.id} opacity={Math.max(0.24,ep)}>
     <path
      d={`M778 388 C${midX} 388 ${midX} ${e.y} 1004 ${e.y}`}
      fill="none"
      stroke={e.color}
      strokeWidth={4.5}
      strokeLinecap="round"
      strokeOpacity={0.65}
     />
     {ep>0.5&&<circle cx={px} cy={py} r={7.5} fill={e.color} opacity={Math.sin(u*Math.PI)}/>}
     <circle cx={1004} cy={e.y} r={7} fill={e.color}/>
     <AppleCard x={1354} y={e.y} w={676} h={124} radius={28} depth={10} accent={e.color} highlighted>
      <rect x={-310} y={-36} width={16} height={72} rx={8} fill={e.color}/>
      <Word x={-270} y={-8} size={31} c="#0f172a" w={820} align="start" tier="secondary">{e.title}</Word>
      <Word x={-270} y={30} size={25} c="#475569" w={640} align="start" tier="secondary">{e.sub}</Word>
      <rect x={166} y={-22} width={144} height={44} rx={22} fill={e.bg}/>
      <Word x={238} y={9} size={25} c={e.color} w={760} tier="secondary">承接重算</Word>
     </AppleCard>
    </g>;
   })}
  </g>}

  {/* ===================== ACT C: Apple Keynote Full-Circle Finale (bnd-07..09b) ===================== */}
  {actCIn>0.02&&<g opacity={actCIn}>
   {/* Returning Hero FastAPI Ceramic Squircle centered at top */}
   <AppleSquircleTile
    id="fa-finale-hero"
    x={900}
    y={186}
    w={222}
    h={222}
    radius={54}
    depth={16}
    label="FastAPI"
    sublabel="轻巧 · 顺手 · 大模型时代最常见接口入口"
    accent="#009688"
    icon={<FastApiLogo r={52}/>}
    enterProgress={actCIn}
    sheenProgress={t>=tClose?(t-tClose)/APPLE_TIMING.sheen:(t-tFinale-0.1)/APPLE_TIMING.sheen}
    highlighted
    reflection
   />

   {/* 3 Porcelain Recap Pillars rising right on bnd-07, bnd-08, bnd-09a */}
   {RECAP_PILLARS.map((item,i)=>{
    const starts=[tRecap+0.45,tPillar2,tFinale];
    const rp=smoothSpring(t-starts[i],0.82);
    const active=rp>0.25||closeP>0.2;
    const dy=mix(26,0,Math.max(actCIn*0.35,rp))+mix(0,-6,closeP);
    return <g key={item.id} opacity={Math.max(0.28,rp)} transform={`translate(0 ${dy.toFixed(1)})`}>
     <AppleCard x={item.x} y={554} w={482} h={168} radius={30} depth={12} accent={item.color} highlighted={active}>
      <rect x={-204} y={-58} width={146} height={36} rx={18} fill={item.bg}/>
      <Word x={-131} y={-32} size={25} c={item.color} w={780} tier="secondary">亮点 0{i+1}</Word>
      <Word x={-204} y={14} size={34} c="#0f172a" w={840} align="start" tier="secondary">{item.title}</Word>
      <Word x={-204} y={54} size={25} c="#475569" w={680} align="start" tier="secondary">{item.sub}</Word>
     </AppleCard>
    </g>;
   })}
  </g>}
 </g>;
};
