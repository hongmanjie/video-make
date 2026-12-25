import React from 'react';
import {Props,Word,Defs,clamp,mix} from '../director/kit';
import {AppleCard,AppleDefs,houseEase,smoothSpring} from '../director/AppleSurface';

export const FastApiAsync:React.FC<Props>=p=>{
 const t=p.time;
 const tWsgi=p.motionCues?.[1]?.at??3.70;
 const tAsgi=p.motionCues?.[2]?.at??12.62;
 const tSwitch=p.motionCues?.[3]?.at??16.92;
 const tBench=p.motionCues?.[4]?.at??23.80;
 const tWsgiLlm=tWsgi+4.44; // asy-03: "或者等远端大模型回复，当前线程就只能原地站着不动"

 const wsgiIn=smoothSpring(t-0.02,0.68);
 const asgiIn=smoothSpring(t-tAsgi,0.82);
 const wsgiActive=smoothSpring(t-tWsgi,0.82);
 const wsgiLlmP=smoothSpring(t-tWsgiLlm,0.78);
 const benchP=smoothSpring(t-tBench,0.85);

 // Left WSGI: Req #1 enters slot and stalls; #2 -> #3 -> #4 physically pile up across asy-02..asy-03
 const wsgiStall=smoothSpring(t-(tWsgi+0.9),0.8);
 const spinDeg=(t*115)%360;
 const wsgiWaitSec=t>=tWsgi?Math.min(8.5,Math.max(0.2,(t-tWsgi)*0.9)):0;
 const wsgiPulse=t>=tWsgi?((t-tWsgi)%2.0)/2.0:0;

 // Right ASGI: continuous physical event-loop cycle starting at tSwitch
 const loopT=Math.max(0,t-tSwitch);
 // Phase 1 (0..1.4s): #1 hits await -> glides up into I/O Waiting Tray
 const park1=smoothSpring(loopT,1.15);
 // Phase 2 (1.0..4.4s): Event loop handles #2, #3, #4 sequentially without blocking
 const serve2=smoothSpring(loopT-1.05,1.0);
 const serve3=smoothSpring(loopT-2.15,1.0);
 const serve4=smoothSpring(loopT-3.25,1.0);
 // Phase 3 (4.5..6.0s): #1's external reply arrives -> drops back from tray -> completes!
 const resume1=smoothSpring(loopT-4.45,1.25);

 // Req #1 position inside Right ASGI card local coords
 const r1X=resume1>0.01?mix(10,305,resume1):mix(-260,10,park1);
 const r1Y=resume1>0.01?mix(-66,84,houseEase(clamp(resume1*1.4))):mix(84,-66,park1);
 const ioProgress=clamp((loopT-0.5)/4.0);

 return <g data-cover-unit="fastapi-async">
  <Defs/>
  <AppleDefs/>

  {/* Top context pill */}
  <g opacity={wsgiIn}>
   <AppleCard x={900} y={54} w={830} h={60} radius={30} depth={5} accent="#009688" highlighted={asgiIn>0.2}>
    <Word x={0} y={10} size={27} c={asgiIn>0.2?'#0f766e':'#334155'} w={760} tier="secondary">
     {benchP>0.2?'等待网络与外部服务场景：并发吞吐追上 Node · 逼近 Go':'原理二：名字里的 Fast 来自现代 ASGI 异步架构'}
    </Word>
   </AppleCard>
  </g>

  {/* ===================== LEFT CARD: Legacy WSGI Synchronous Blocking ===================== */}
  <g opacity={wsgiIn} transform={`translate(${mix(-24,0,wsgiIn).toFixed(1)} 0)`}>
   <AppleCard x={468} y={338} w={788} h={426} radius={32} depth={12} accent="#e11d48" highlighted={wsgiActive>0.1&&asgiIn<0.15}>
    {/* Header */}
    <rect x={-356} y={-184} width={224} height={44} rx={22} fill="#fff1f2" stroke="#fda4af" strokeWidth={1.6}/>
    <Word x={-244} y={-154} size={25} c="#be123c" w={820} mono tier="secondary">老 WSGI · 同步</Word>
    <Word x={354} y={-154} size={25} c="#64748b" w={680} align="end" tier="secondary">一条卡住 · 线程原地干等</Word>
    <line x1={-360} y1={-126} x2={360} y2={-126} stroke="#e2e8f0" strokeWidth={1.5}/>

    {/* External DB / LLM box at top right — switches emphasis to LLM reply on asy-03 */}
    <rect x={44} y={-102} width={312} height={74} rx={20} fill={wsgiLlmP>0.3?'#fff1f2':'#f8fafc'} stroke={wsgiLlmP>0.3?'#fda4af':'#cbd5e1'} strokeWidth={1.8}/>
    <Word x={200} y={-70} size={25} c="#334155" w={760} tier="secondary">
     {wsgiLlmP>0.3?'远端大模型回复中':'数据库查询中'}
    </Word>
    <Word x={200} y={-40} size={25} c="#e11d48" w={680} tier="secondary">已卡住 {wsgiWaitSec.toFixed(1)}s…</Word>

    {/* Vertical blocking wait tether from Worker #1 -> External Service */}
    {wsgiStall>0.05&&<g opacity={wsgiStall}>
     <line x1={182} y1={-24} x2={182} y2={42} stroke="#e11d48" strokeWidth={3.5} strokeDasharray="7 7"/>
     <circle cx={182} cy={mix(40,-20,wsgiPulse)} r={6} fill="#e11d48" opacity={Math.sin(wsgiPulse*Math.PI)}/>
     <rect x={-32} y={-10} width={196} height={36} rx={18} fill="#fff1f2"/>
     <Word x={66} y={16} size={25} c="#be123c" w={740} tier="secondary">线程死等回包</Word>
    </g>}

    {/* Single-Thread Worker Track */}
    <rect x={-356} y={36} width={712} height={96} rx={24} fill="#f8fafc" stroke="#e2e8f0" strokeWidth={1.8}/>
    <Word x={-334} y={24} size={25} c="#64748b" w={680} align="start" tier="secondary">当前线程轨道</Word>

    {/* Queued blocked requests #2 -> #3 -> #4 slide up sequentially across asy-02..asy-03 */}
    {[
     {num:2,bx:-108,at:tWsgi+1.6},
     {num:3,bx:-206,at:tWsgiLlm+0.3},
     {num:4,bx:-304,at:tWsgiLlm+2.2},
    ].map(q=>{
     const qp=smoothSpring(t-q.at,0.72);
     const x=mix(q.bx-44,q.bx,qp);
     return <g key={q.num} opacity={Math.max(0.22,qp)} transform={`translate(${x.toFixed(1)} 84)`}>
      <rect x={-44} y={-32} width={88} height={64} rx={16} fill="#fff1f2" stroke="#fda4af" strokeWidth={1.8}/>
      <Word x={0} y={-2} size={25} c="#be123c" w={800} mono tier="secondary">#{q.num}</Word>
      <Word x={0} y={24} size={25} c="#e11d48" w={660} tier="secondary">堵住</Word>
     </g>;
    })}

    {/* Red blocking wall */}
    <line x1={-46} y1={46} x2={-46} y2={122} stroke="#e11d48" strokeWidth={4.5} strokeLinecap="round" opacity={Math.max(0.3,wsgiStall)}/>

    {/* Stalled Request #1 inside worker */}
    <g transform={`translate(${mix(-40,162,wsgiActive).toFixed(1)} 84)`}>
     <rect x={-172} y={-34} width={344} height={68} rx={20} fill="#ffffff" stroke="#e11d48" strokeWidth={2.4}/>
     <g transform={`translate(-134 0) rotate(${spinDeg.toFixed(1)})`}>
      <circle r={16} fill="none" stroke="#fee2e2" strokeWidth={4}/>
      <path d="M0 -16 A16 16 0 0 1 16 0" fill="none" stroke="#e11d48" strokeWidth={4} strokeLinecap="round"/>
     </g>
     <Word x={-100} y={9} size={25} c="#0f172a" w={780} align="start" tier="secondary">请求 #1 原地站着不动</Word>
    </g>

    {/* Footer summary badge */}
    <rect x={-356} y={148} width={712} height={46} rx={16} fill="#fff1f2"/>
    <Word x={0} y={179} size={25} c="#9f1239" w={740} tier="secondary">同步模式：等待外部回复期间，后续请求全部干等</Word>
   </AppleCard>
  </g>

  {/* ===================== RIGHT CARD: Modern ASGI Asynchronous Event Loop ===================== */}
  {asgiIn>0.02&&<g opacity={asgiIn} transform={`translate(${mix(28,0,asgiIn).toFixed(1)} 0)`}>
   <AppleCard x={1332} y={338} w={788} h={426} radius={32} depth={12} accent="#009688" highlighted>
    {/* Header */}
    <rect x={-356} y={-184} width={288} height={44} rx={22} fill="#f0fdfa" stroke="#5eead4" strokeWidth={1.6}/>
    <Word x={-212} y={-154} size={25} c="#0f766e" w={820} mono tier="secondary">ASGI · async / await</Word>
    <Word x={354} y={-154} size={25} c="#0f766e" w={720} align="end" tier="secondary">遇到等待 · 立刻转身接下一单</Word>
    <line x1={-360} y1={-126} x2={360} y2={-126} stroke="#e2e8f0" strokeWidth={1.5}/>

    {/* Upper Zone: Non-Blocking External I/O Waiting Tray */}
    <rect x={-356} y={-106} width={712} height={88} rx={22} fill="#f0fdfa" stroke="#99f6e4" strokeWidth={1.8}/>
    <Word x={-334} y={-70} size={25} c="#0f766e" w={760} align="start" tier="secondary">await 挂起等待区</Word>
    <Word x={-334} y={-38} size={25} c="#475569" w={640} align="start" tier="secondary">等数据库 / 外部服务回包</Word>
    {/* Live I/O progress bar inside waiting tray */}
    <rect x={140} y={-90} width={196} height={20} rx={10} fill="#ccfbf1"/>
    <rect x={140} y={-90} width={Math.max(12,196*ioProgress)} height={20} rx={10} fill="#009688"/>
    <Word x={238} y={-34} size={25} c="#0f766e" w={760} tier="secondary">
     {ioProgress>=0.98?'✓ 外部结果已回来':'后台等待回包…'}
    </Word>

    {/* Curved async handoff guide paths */}
    <path d="M-36 36 C-36 2 -12 -14 14 -18" fill="none" stroke="#5eead4" strokeWidth={3} strokeDasharray="6 6"/>
    <path d="M132 -18 C178 -14 210 2 224 36" fill="none" stroke="#009688" strokeWidth={3} strokeDasharray="6 6" opacity={resume1>0.05?1:0.35}/>

    {/* Lower Zone: Active Event Loop Track */}
    <rect x={-356} y={36} width={712} height={96} rx={24} fill="#f8fafc" stroke="#99f6e4" strokeWidth={2}/>
    <Word x={-334} y={22} size={25} c="#0f766e" w={740} align="start" tier="secondary">ASGI 事件循环（零空转）</Word>

    {/* Requests #2, #3, #4 glide smoothly across Event Loop while #1 waits upstairs */}
    {[
     {id:'#2',p:serve2,slotX:-120},
     {id:'#3',p:serve3,slotX:18},
     {id:'#4',p:serve4,slotX:156},
    ].map(item=>{
     if(item.p<=0.02)return null;
     const x=mix(-290,item.slotX,item.p);
     const done=item.p>0.82;
     return <g key={item.id} opacity={item.p} transform={`translate(${x.toFixed(1)} 84)`}>
      <rect x={-58} y={-33} width={116} height={66} rx={16} fill={done?'#ecfdf5':'#ffffff'} stroke="#009688" strokeWidth={2}/>
      <Word x={0} y={-4} size={25} c="#0f766e" w={820} mono tier="secondary">{item.id}</Word>
      <Word x={0} y={22} size={25} c="#059669" w={720} tier="secondary">{done?'✓ 已发':'处理'}</Word>
     </g>;
    })}

    {/* Request #1 smooth physical journey: Track -> await Tray -> Resumed & Completed! */}
    <g transform={`translate(${r1X.toFixed(1)} ${r1Y.toFixed(1)})`}>
     <rect x={-68} y={-33} width={136} height={66} rx={18} fill={resume1>0.7?'#009688':'#ffffff'} stroke="#009688" strokeWidth={2.5} filter="url(#apple-shadow-pill)"/>
     <Word x={0} y={-4} size={25} c={resume1>0.7?'#ffffff':'#0f766e'} w={840} mono tier="secondary">#1</Word>
     <Word x={0} y={22} size={25} c={resume1>0.7?'#ccfbf1':'#0f766e'} w={700} tier="secondary">
      {resume1>0.7?'✓ 完成':park1>0.5?'await':'收到'}
     </Word>
    </g>

    {/* Footer summary badge */}
    <rect x={-356} y={148} width={712} height={46} rx={16} fill="#ecfdf5"/>
    <Word x={0} y={179} size={25} c="#047857" w={760} tier="secondary">
     {resume1>0.2?'等结果回来无缝接着发出去 · 吞吐翻倍飙升':'边等回包边接单 · 把等待时间全部利用起来'}
    </Word>
   </AppleCard>
  </g>}

  {/* ===================== BOTTOM STRIP: I/O Concurrency Throughput Benchmark (asy-07) ===================== */}
  {benchP>0.02&&<g opacity={benchP} transform={`translate(0 ${(24*(1-benchP)).toFixed(1)})`}>
   <AppleCard x={900} y={626} w={1652} h={104} radius={30} depth={8} accent="#009688" highlighted>
    <Word x={-786} y={-10} size={26} c="#0f172a" w={820} align="start" tier="secondary">等待型 I/O 吞吐示意</Word>
    <Word x={-786} y={24} size={25} c="#64748b" w={640} align="start" tier="secondary">网络与外部服务场景</Word>

    {/* 3 sleek Apple horizontal bars side by side in clean layout */}
    {[
     {name:'老 WSGI 同步',w:128,color:'#94a3b8',bg:'#f1f5f9',x:-486},
     {name:'FastAPI (ASGI)',w:242,color:'#009688',bg:'#f0fdfa',x:-164},
     {name:'Node.js / Go',w:264,color:'#2563eb',bg:'#eff6ff',x:158},
    ].map((b,i)=>{
     const bp=smoothSpring(t-(tBench+0.15+i*0.18),0.85);
     return <g key={b.name} transform={`translate(${b.x} 0)`}>
      <Word x={0} y={-14} size={25} c={i===1?'#0f766e':'#334155'} w={i===1?820:700} align="start" tier="secondary">{b.name}</Word>
      <rect x={0} y={4} width={286} height={22} rx={11} fill={b.bg}/>
      <rect x={0} y={4} width={Math.max(14,b.w*bp)} height={22} rx={11} fill={b.color}/>
     </g>;
    })}

    {/* Right takeaway badge */}
    <rect x={512} y={-28} width={286} height={56} rx={28} fill="#009688"/>
    <Word x={655} y={9} size={25} c="#ffffff" w={820} tier="secondary">追上 Node · 逼近 Go</Word>
   </AppleCard>
  </g>}
 </g>;
};
