import React from 'react';
import {Props,Word,Defs,mix} from '../director/kit';
import {APPLE_TIMING,AppleCard,AppleDefs,smoothSpring,squirclePath} from '../director/AppleSurface';
import {stagger} from '../director/Motion';
import {FastApiLogo} from './FastApiIntro';

const DJANGO_BLOCKS=['ORM 数据库层','Admin 管理后台','HTML 模板引擎','用户与权限系统'];
const FLASK_NOTES=[
 {label:'手写字段校验',dx:-144,dy:62},
 {label:'手写缺字段判断',dx:144,dy:62},
 {label:'手写前端接口文档',dx:0,dy:118},
];

export const FastApiOrigin:React.FC<Props>=p=>{
 const t=p.time;
 const tDjango=p.motionCues?.[1]?.at??7.08;
 const tFlask=p.motionCues?.[2]?.at??9.98;
 const tSync=p.motionCues?.[3]?.at??17.46;
 const tSeb=p.motionCues?.[4]?.at??24.84;
 const tLayers=p.motionCues?.[5]?.at??33.32;
 const tTypes=p.motionCues?.[6]?.at??39.74;

 // Beat-synced sub-moments within Act A and Act B
 const tTwoChoices=3.94;          // orig-02: "那时候用 Python 写后端接口，主流选择无非两个。"
 const tManualStamp=tFlask+5.24;  // orig-05: "全得程序员一行行手写。"
 const tSyncStall=tSync+3.40;     // orig-07: "一个请求卡在等数据库回话，整个进程就只能原地干等。"
 const tStandBase=tSeb+4.96;      // orig-09: "干脆站在两个成熟底座上，拼出了 FastAPI。"

 // Clean transition between Act A (2018 pain points) and Act B (3-layer Apple Ceramic Stack)
 const actAExit=smoothSpring(t-tSeb,0.44);
 const actBEnter=smoothSpring(t-(tSeb+0.24),0.82);

 const twoChoicesP=smoothSpring(t-tTwoChoices,0.82);
 const djangoP=smoothSpring(t-tDjango,0.78);
 const flaskP=smoothSpring(t-tFlask,0.78);
 const manualStampP=smoothSpring(t-tManualStamp,0.68);
 const syncP=smoothSpring(t-tSync,0.78);
 const syncStallP=smoothSpring(t-tSyncStall,0.85);

 // Act B staggered layer rise: Author intro -> Stand on 2 bases -> Starlette -> Pydantic -> FastAPI
 const authorP=smoothSpring(t-(tSeb+0.32),0.78);
 const baseP=smoothSpring(t-tStandBase,0.84);
 const starP=smoothSpring(t-tLayers,0.76);
 const pydP=smoothSpring(t-(tLayers+2.1),0.76);
 const crownP=smoothSpring(t-(tLayers+4.2),0.76);
 const typeP=smoothSpring(t-tTypes,0.82);

 // Calm spinner angle & live wait counter for stalled sync DB wait in Act A
 const spinDeg=(t*115)%360;
 const waitSec=t>=tSync?Math.min(4.8,Math.max(0.2,(t-tSync)*0.65)):0;
 const dbPulse=t>=tSync?((t-tSync)%1.8)/1.8:0;

 // Ceramic slab helper for Act B architectural stack
 const CeramicSlab=({x,y,w,h,accent,title,sub,tag,enter,glow,icon}:{
  x:number;y:number;w:number;h:number;accent:string;title:string;sub:string;tag:string;
  enter:number;glow:boolean;icon:React.ReactNode;
 })=>{
  if(enter<=0.01)return null;
  const dy=mix(34,0,enter);
  const sc=mix(0.95,1,enter);
  const dPath=squirclePath(w,h,28,0.68);
  return <g opacity={enter} transform={`translate(${x.toFixed(1)} ${(y+dy).toFixed(1)}) scale(${sc.toFixed(4)})`} filter="url(#apple-shadow-light)">
   {glow&&<g transform={`translate(${(-w/2-6).toFixed(1)} ${(-h/2-6).toFixed(1)})`}>
    <path d={squirclePath(w+12,h+12,32,0.68)} fill={accent} opacity={0.14}/>
   </g>}
   {/* 3D porcelain extrusion depth */}
   <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2+12).toFixed(1)})`}>
    <path d={dPath} fill="url(#apple-ceramic-lip)"/>
   </g>
   {/* Crisp ceramic top surface */}
   <g transform={`translate(${(-w/2).toFixed(1)} ${(-h/2).toFixed(1)})`}>
    <path d={dPath} fill="url(#apple-ceramic-face)" stroke={glow?accent:'#dbe3ef'} strokeWidth={glow?2.6:1.4}/>
   </g>
   {/* Left accent porcelain stripe */}
   <rect x={-w/2+18} y={-h/2+20} width={8} height={h-40} rx={4} fill={accent}/>
   {/* Icon badge */}
   <g transform={`translate(${(-w/2+78).toFixed(1)} 0)`}>{icon}</g>
   {/* Copy */}
   <Word x={-w/2+136} y={-10} size={34} c="#0f172a" w={820} align="start" tier="secondary">{title}</Word>
   <Word x={-w/2+136} y={28} size={26} c="#475569" w={640} align="start" tier="secondary">{sub}</Word>
   {/* Right role pill */}
   <rect x={w/2-176} y={-22} width={152} height={44} rx={22} fill={accent} opacity={0.11}/>
   <Word x={w/2-100} y={9} size={25} c={accent} w={760} tier="secondary">{tag}</Word>
  </g>;
 };

 return <g data-cover-unit="fastapi-origin">
  <Defs/>
  <AppleDefs/>

  {/* ===================== ACT A: Pre-2018 Python Backend Pain Points ===================== */}
  {actAExit<0.98&&<g opacity={1-actAExit} transform={`translate(0 ${(-24*actAExit).toFixed(1)})`}>
   {/* Era Pill */}
   <g opacity={smoothSpring(t-0.1,APPLE_TIMING.base)}>
    <AppleCard x={900} y={56} w={610} h={62} radius={31} depth={5}>
     <Word x={0} y={10} size={27} c="#334155" w={760} tier="secondary">2018 年之前 · Python 后端接口的两大难题</Word>
    </AppleCard>
   </g>

   {/* Left Card: Django heavy stack — gently rises on orig-01 and locks forward on orig-02/03 */}
   <g opacity={smoothSpring(t-0.02,0.68)} transform={`translate(${mix(34,0,twoChoicesP).toFixed(1)} ${(16*(1-twoChoicesP)).toFixed(1)})`}>
    <AppleCard x={480} y={292} w={740} h={336} radius={32} depth={12} accent="#15803d" highlighted={djangoP>0.1&&flaskP<0.1}>
     {/* Header */}
     <rect x={-334} y={-136} width={154} height={48} rx={24} fill="#dcfce7"/>
     <Word x={-257} y={-103} size={28} c="#166534" w={840} mono tier="secondary">Django</Word>
     <Word x={-160} y={-103} size={27} c="#475569" w={680} align="start" tier="secondary">大而全 · 搭一个小接口太沉重</Word>
     {/* Heavy stacked modules pressing down */}
     {DJANGO_BLOCKS.map((b,i)=>{
      const bp=smoothSpring(stagger(t,i,0.38,tDjango),0.62);
      const drop=mix(-18,0,bp);
      const bx=-170+(i%2)*340;
      const by=-26+Math.floor(i/2)*72+drop;
      return <g key={b} opacity={Math.max(0.28,bp)} transform={`translate(${bx} ${by.toFixed(1)})`}>
       <rect x={-154} y={-26} width={308} height={52} rx={16} fill="#f1f5f9" stroke="#cbd5e1" strokeWidth={1.6}/>
       <Word x={0} y={9} size={26} c="#334155" w={700} tier="secondary">{b}</Word>
      </g>;
     })}
     {/* Tiny squished API goal pill at bottom */}
     <rect x={-210} y={98} width={420} height={46} rx={23} fill="#fef2f2" stroke="#fecaca" strokeWidth={1.6}/>
     <Word x={0} y={129} size={26} c="#b91c1c" w={740} tier="secondary">只想写个小接口 · 却背着整套重壳</Word>
    </AppleCard>
   </g>

   {/* Right Card: Flask light core + manual glue notes */}
   <g opacity={Math.max(0.32,twoChoicesP)} transform={`translate(${mix(-34,0,twoChoicesP).toFixed(1)} ${(16*(1-twoChoicesP)).toFixed(1)})`}>
    <AppleCard x={1320} y={292} w={740} h={336} radius={32} depth={12} accent="#d97706" highlighted={flaskP>0.1&&syncP<0.1}>
     <rect x={-334} y={-136} width={138} height={48} rx={24} fill="#fef3c7"/>
     <Word x={-265} y={-103} size={28} c="#92400e" w={840} mono tier="secondary">Flask</Word>
     <Word x={-176} y={-103} size={27} c="#475569" w={680} align="start" tier="secondary">够轻巧 · 校验与文档全靠一行行手写</Word>
     {/* Light core capsule */}
     <rect x={-136} y={-58} width={272} height={60} rx={30} fill="#f8fafc" stroke="#94a3b8" strokeWidth={2}/>
     <Word x={0} y={-19} size={28} c="#0f172a" w={780} tier="secondary">轻巧微内核</Word>
     {/* 3 amber manual glue-code chips synced right to narrated items */}
     {FLASK_NOTES.map((n,i)=>{
      const np=smoothSpring(t-(tFlask+0.5+i*1.55),0.68);
      const nx=n.dx,ny=n.dy+mix(16,0,np);
      return <g key={n.label} opacity={Math.max(0.22,np)} transform={`translate(${nx} ${ny.toFixed(1)})`}>
       <rect x={-130} y={-23} width={260} height={46} rx={15} fill={manualStampP>0.2?'#fff1f2':'#fffbeb'} stroke={manualStampP>0.2?'#fda4af':'#fcd34d'} strokeWidth={1.8}/>
       <Word x={0} y={9} size={25} c={manualStampP>0.2?'#be123c':'#b45309'} w={740} tier="secondary">+ {n.label}</Word>
      </g>;
     })}
    </AppleCard>
   </g>

   {/* Bottom Strip: Synchronous Blocking Bottleneck (orig-06..07) */}
   {syncP>0.02&&<g opacity={syncP} transform={`translate(0 ${(26*(1-syncP)).toFixed(1)})`}>
    <AppleCard x={900} y={584} w={1580} h={134} radius={32} depth={10} accent="#e11d48" highlighted>
     <Word x={-752} y={-12} size={28} c="#be123c" w={820} align="start" tier="secondary">老一代同步模式</Word>
     <Word x={-752} y={26} size={25} c="#64748b" w={640} align="start" tier="secondary">一条卡住 · 整进程干等</Word>
     {/* Waiting requests physically slide in and jam behind red wall on orig-07 */}
     {[3,2].map((num,idx)=>{
      const rp=smoothSpring(t-(tSyncStall+idx*0.65),0.72);
      const bx=-378+idx*156-mix(48,0,rp);
      return <g key={num} opacity={Math.max(0.28,rp)} transform={`translate(${bx.toFixed(1)} 0)`}>
       <rect x={-68} y={-32} width={136} height={64} rx={20} fill="#fff1f2" stroke="#fda4af" strokeWidth={2}/>
       <Word x={0} y={-2} size={25} c="#be123c" w={760} tier="secondary">请求 #{num}</Word>
       <Word x={0} y={24} size={25} c="#e11d48" w={640} tier="secondary">排队干等</Word>
      </g>;
     })}
     {/* Blocking red divider */}
     <line x1={-136} y1={-40} x2={-136} y2={40} stroke="#e11d48" strokeWidth={4} strokeLinecap="round"/>
     {/* Active thread stalled waiting for DB */}
     <rect x={-106} y={-38} width={446} height={76} rx={24} fill="#f8fafc" stroke={syncStallP>0.2?'#e11d48':'#cbd5e1'} strokeWidth={2}/>
     <g transform={`translate(-66 0) rotate(${spinDeg.toFixed(1)})`}>
      <circle r={17} fill="none" stroke="#e2e8f0" strokeWidth={4.5}/>
      <path d="M0 -17 A17 17 0 0 1 17 0" fill="none" stroke="#e11d48" strokeWidth={4.5} strokeLinecap="round"/>
     </g>
     <Word x={-32} y={9} size={26} c="#0f172a" w={760} align="start" tier="secondary">请求 #1 卡住等数据库 ({waitSec.toFixed(1)}s)</Word>
     {/* Dashed slow link + slow pulse dot to Database pill */}
     <line x1={342} y1={0} x2={474} y2={0} stroke="#94a3b8" strokeWidth={3} strokeDasharray="8 8"/>
     <circle cx={mix(350,468,dbPulse)} cy={0} r={6} fill="#e11d48" opacity={Math.sin(dbPulse*Math.PI)}/>
     <rect x={486} y={-36} width={258} height={72} rx={22} fill="#eff6ff" stroke="#bfdbfe" strokeWidth={2}/>
     <Word x={615} y={9} size={27} c="#1d4ed8" w={760} tier="secondary">数据库回话中</Word>
    </AppleCard>
   </g>}
  </g>}

  {/* ===================== ACT B: Dec 2018 Three-Layer Apple Ceramic Stack ===================== */}
  {actBEnter>0.01&&<g opacity={actBEnter}>
   {/* Top Creator Milestone Pill */}
   <AppleCard x={900} y={56} w={890} h={62} radius={31} depth={5} accent="#009688" highlighted>
    <Word x={0} y={10} size={27} c="#0f766e" w={760} tier="secondary">2018 年底 · 哥伦比亚工程师 Sebastián Ramírez 拼出 FastAPI</Word>
   </AppleCard>

   {/* Left-Center: 3-Layer Porcelain Architecture Stack (Bottom -> Mid -> Crown) */}
   <g>
    {/* Connecting vertical energy pins once layers settle */}
    {crownP>0.1&&<g opacity={crownP}>
     <line x1={590} y1={266} x2={590} y2={504} stroke="#99f6e4" strokeWidth={6} strokeLinecap="round"/>
     <circle cx={590} cy={306} r={7} fill="#009688"/>
     <circle cx={590} cy={464} r={7} fill="#2563eb"/>
    </g>}

    {/* Bottom Slab: Starlette */}
    <CeramicSlab
     x={590} y={548} w={820} h={124}
     accent="#2563eb" title="Starlette" sub="底层网络路由 · ASGI 异步转发引擎" tag="异步底座"
     enter={Math.max(authorP*0.55,baseP,starP)} glow={starP>0.1&&pydP<0.1}
     icon={<g>
      <circle r={34} fill="#eff6ff"/>
      <polygon points="0,-20 6,-6 21,-6 9,3 14,18 0,9 -14,18 -9,3 -21,-6 -6,-6" fill="#2563eb"/>
     </g>}
    />

    {/* Middle Slab: Pydantic */}
    <CeramicSlab
     x={590} y={386} w={820} h={124}
     accent="#e11d48" title="Pydantic" sub="数据校验 · 类型解析 · 错误定位" tag="校验底座"
     enter={Math.max(baseP,pydP)} glow={pydP>0.1&&crownP<0.1}
     icon={<g>
      <circle r={34} fill="#fff1f2"/>
      <path d="M0 -20 L18 -11 V4 C18 14 10 21 0 24 C-10 21 -18 14 -18 4 V-11 Z" fill="#e11d48"/>
      <path d="M-7 2 L-2 7 L9 -5" fill="none" stroke="#ffffff" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round"/>
     </g>}
    />

    {/* Top Crown Slab: FastAPI */}
    <CeramicSlab
     x={590} y={224} w={820} h={124}
     accent="#009688" title="FastAPI" sub="站在成熟底座上 · 做最顺手的连接层" tag="顶层整合"
     enter={Math.max(smoothSpring(t-(tStandBase+1.1),0.8),crownP)} glow={crownP>0.1||typeP>0.1}
     icon={<FastApiLogo r={34}/>}
    />
   </g>

   {/* Right Card: Python Type Hints solving Validation + Docs in one stroke (orig-12) */}
   {typeP>0.02&&<g opacity={typeP} transform={`translate(${mix(42,0,typeP).toFixed(1)} 0)`}>
    <AppleCard x={1395} y={386} w={610} h={448} radius={34} depth={14} accent="#009688" highlighted>
     <Word x={0} y={-166} size={30} c="#0f766e" w={820} tier="secondary">Python 原生类型标注</Word>
     <Word x={0} y={-126} size={25} c="#64748b" w={640} tier="secondary">写一次类型 · 一次解决两件最烦人的活</Word>

     {/* Code pill */}
     <rect x={-262} y={-96} width={524} height={80} rx={20} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.8}/>
     <Word x={0} y={-46} size={27} c="#0f172a" w={760} mono tier="code">price: float, count: int</Word>

     {/* Smooth branching curves down to 2 porcelain outcome pills */}
     <path d="M-80 -14 C-80 28 -140 34 -140 72" fill="none" stroke="#009688" strokeWidth={4} strokeLinecap="round"/>
     <path d="M80 -14 C80 28 140 34 140 72" fill="none" stroke="#2563eb" strokeWidth={4} strokeLinecap="round"/>
     <circle cx={-140} cy={72} r={6} fill="#009688"/>
     <circle cx={140} cy={72} r={6} fill="#2563eb"/>

     {/* Outcome 1: Auto Validation */}
     <g transform="translate(-140 132)">
      <rect x={-124} y={-54} width={248} height={108} rx={22} fill="#f0fdfa" stroke="#99f6e4" strokeWidth={2}/>
      <Word x={0} y={-10} size={29} c="#0f766e" w={820} tier="secondary">✓ 自动校验</Word>
      <Word x={0} y={28} size={25} c="#475569" w={640} tier="secondary">脏数据直接拦下</Word>
     </g>

     {/* Outcome 2: Auto Docs */}
     <g transform="translate(140 132)">
      <rect x={-124} y={-54} width={248} height={108} rx={22} fill="#eff6ff" stroke="#bfdbfe" strokeWidth={2}/>
      <Word x={0} y={-10} size={29} c="#1d4ed8" w={820} tier="secondary">✓ 自动文档</Word>
      <Word x={0} y={28} size={25} c="#475569" w={640} tier="secondary">随时给前端试用</Word>
     </g>
    </AppleCard>
   </g>}
  </g>}
 </g>;
};
