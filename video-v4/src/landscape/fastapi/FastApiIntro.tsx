import React from 'react';
import {Props,Word,Defs,Lights,clamp,mix} from '../director/kit';
import {APPLE_TIMING,AppleCard,AppleDefs,AppleSquircleTile,houseEase,smoothSpring} from '../director/AppleSurface';
import {stagger} from '../director/Motion';

const STACKS=[
 {id:'java',label:'Java + Spring',sub:'企业级重型框架',accent:'#22c55e',x:320},
 {id:'go',label:'Go + Gin',sub:'极致原生并发',accent:'#06b6d4',x:706},
 {id:'node',label:'Node + Express',sub:'前后端统一 JS',accent:'#65a30d',x:1094},
 {id:'fastapi',label:'Python + FastAPI',sub:'极速开发 · AI 标配',accent:'#009688',x:1480},
];

export const FastApiLogo:React.FC<{r?:number}>=({r=52})=><g>
 <circle r={r} fill="#009688"/>
 <circle r={r*0.85} fill="none" stroke="#5eead4" strokeWidth={2} opacity={0.55}/>
 <path d={`M${(r*0.12).toFixed(1)} ${(-r*0.58).toFixed(1)} L${(-r*0.38).toFixed(1)} ${(r*0.08).toFixed(1)} H${(-r*0.04).toFixed(1)} L${(-r*0.15).toFixed(1)} ${(r*0.58).toFixed(1)} L${(r*0.42).toFixed(1)} ${(-r*0.12).toFixed(1)} H${(r*0.06).toFixed(1)} Z`} fill="#ffffff"/>
</g>;

const StackLogo=({id}:{id:string})=>{
 if(id==='java')return <g>
  <circle r={50} fill="#ecfdf5"/>
  <path d="M-26 16 C-26 -14 -4 -30 28 -28 C26 6 8 28 -20 26 C-23 26 -26 22 -26 16 Z" fill="#16a34a"/>
  <path d="M-20 20 C-4 6 8 -6 22 -20" fill="none" stroke="#ffffff" strokeWidth={5.5} strokeLinecap="round"/>
 </g>;
 if(id==='go')return <g>
  <circle r={50} fill="#ecfeff"/>
  <path d="M-36 -8 H-16 M-40 4 H-22 M-32 16 H-18" stroke="#0891b2" strokeWidth={5.5} strokeLinecap="round"/>
  <Word x={12} y={16} size={46} c="#0891b2" w={900} mono tier="secondary">Go</Word>
 </g>;
 if(id==='node')return <g>
  <polygon points="0,-46 40,-23 40,23 0,46 -40,23 -40,-23" fill="#539e43"/>
  <polygon points="0,-32 28,-16 28,16 0,32 -28,16 -28,-16" fill="#68b756"/>
  <Word x={0} y={13} size={32} c="#ffffff" w={860} mono tier="secondary">JS</Word>
 </g>;
 return <FastApiLogo r={52}/>;
};

export const FastApiIntro:React.FC<Props>=p=>{
 const t=p.time;
 const tFocus=p.motionCues?.[1]?.at??3.36;
 const tAsk=p.motionCues?.[2]?.at??13.7;
 const tWrap=p.motionCues?.[3]?.at??15.62;
 const tServe=p.motionCues?.[4]?.at??19.82;
 // intro-03 ("但一定是上手极快、写起来最省心的接口框架之一，如今在 AI 项目里出镜率极高")
 const tHighlight=tFocus+3.82;

 const focusP=smoothSpring(t-tFocus,APPLE_TIMING.slow);
 const highlightP=smoothSpring(t-tHighlight,0.82);
 const phaseB=smoothSpring(t-tAsk,0.92);
 // Clean early exit of Phase A siblings so zero ghost overlap with Phase B panels
 const sibExit=smoothSpring(t-tAsk,0.44);
 const wrapP=smoothSpring(t-tWrap,0.82);
 const serveP=smoothSpring(t-tServe,0.82);

 // Continuous physical journey of the FastAPI hero tile from x=1480 -> center x=900
 const heroX=mix(1480,900,phaseB);
 const heroY=mix(332-18*focusP,348,phaseB);

 // Gentle continuous packet travel once serving begins (calm 2.2s cycle)
 const reqCycle=t>=tServe?((t-tServe)%2.2)/2.2:0;
 const reqPhase=t>=tServe?houseEase(clamp(reqCycle*2.1)):0;
 const resPhase=t>=tServe&&reqCycle>0.46?houseEase(clamp((reqCycle-0.46)*2.1)):0;
 // Subtle highlight pulse on @app.get decorator during intro-05 ("把普通函数快速变成高性能网页接口")
 const decPulse=t>=tWrap&&t<tServe?smoothSpring(t-(tWrap+1.4),0.7):0;

 return <g data-cover-unit="fastapi-intro">
  <Defs/>
  <AppleDefs/>

  {/* Top context pill smoothly updates copy between Phase A and Phase B */}
  {sibExit<0.95&&<g opacity={smoothSpring(t-0.1,APPLE_TIMING.base)*(1-sibExit)}>
   <AppleCard x={900} y={66} w={560} h={62} radius={31} depth={4}>
    <Word x={0} y={10} size={27} c="#334155" w={720} tier="secondary">主流编程语言与热门后端技术栈</Word>
   </AppleCard>
  </g>}
  {phaseB>0.35&&<g opacity={clamp((phaseB-0.35)/0.65)}>
   <AppleCard x={900} y={66} w={610} h={62} radius={31} depth={4} accent="#009688" highlighted={wrapP>0.2}>
    <Word x={0} y={10} size={27} c="#0f766e" w={760} tier="secondary">
     {serveP>0.2?'外部网址请求  →  函数自动转为高性能网页接口':'FastAPI：把普通 Python 函数变成网页接口'}
    </Word>
   </AppleCard>
  </g>}

  {/* Phase A sibling tiles smoothly depart downward & fade cleanly */}
  {sibExit<0.99&&STACKS.filter(s=>s.id!=='fastapi').map((s,i)=>{
   const enter=smoothSpring(stagger(t,i,APPLE_TIMING.stagger,0.18),APPLE_TIMING.base);
   const sheen=(t-(0.95+i*0.32))/APPLE_TIMING.sheen;
   const dim=t>=tFocus?1-0.42*focusP:1;
   const tilt=(i-1.5)*0.45*(1-sibExit);
   return <g key={s.id} opacity={dim*(1-sibExit)} transform={`translate(0 ${(sibExit*28).toFixed(1)})`}>
    <AppleSquircleTile
     id={`fa-${s.id}`}
     x={s.x}
     y={332}
     w={236}
     h={236}
     radius={56}
     depth={16}
     label={s.label}
     sublabel={s.sub}
     accent={s.accent}
     icon={<StackLogo id={s.id}/>}
     enterProgress={enter}
     sheenProgress={sheen}
     highlighted={false}
     reflection
     tiltY={tilt}
    />
   </g>;
  })}

  {/* Phase A bottom summary strip -> 3 staggered Apple feature chips on intro-03 (exits cleanly before Phase B) */}
  {focusP>0.02&&sibExit<0.95&&<g opacity={focusP*(1-sibExit)} transform={`translate(0 ${(22*(1-focusP)).toFixed(1)})`}>
   {highlightP<0.15&&<AppleCard x={900} y={638} w={760} h={70} radius={35} depth={6} accent="#009688" highlighted>
    <Word x={0} y={10} size={29} c="#0f172a" w={780} tier="secondary">
     Python + FastAPI：纯计算虽非最快，却极好上手
    </Word>
   </AppleCard>}
   {highlightP>=0.05&&<g opacity={highlightP}>
    {[
     {txt:'上手极快 · 语法直觉',x:386,c:'#009688'},
     {txt:'写起来最省心的接口框架',x:900,c:'#2563eb'},
     {txt:'AI 项目里出镜率极高',x:1414,c:'#059669'},
    ].map((chip,i)=>{
     const cp=smoothSpring(stagger(t,i,0.95,tHighlight),0.72);
     return <g key={chip.txt} opacity={Math.max(0.18,cp)} transform={`translate(0 ${(18*(1-cp)).toFixed(1)})`}>
      <AppleCard x={chip.x} y={638} w={456} h={68} radius={34} depth={6} accent={chip.c} highlighted={cp>0.4}>
       <Word x={0} y={10} size={26} c="#0f172a" w={780} tier="secondary">{chip.txt}</Word>
      </AppleCard>
     </g>;
    })}
   </g>}
  </g>}

  {/* Phase B: Connecting ceramic rails behind the central FastAPI hero tile */}
  {wrapP>0.02&&<g opacity={wrapP}>
   {/* Left rail: Python function -> FastAPI */}
   <line x1={598} y1={348} x2={768} y2={348} stroke="#cbd5e1" strokeWidth={5} strokeLinecap="round"/>
   <line x1={598} y1={348} x2={mix(598,768,wrapP)} y2={348} stroke="#009688" strokeWidth={5} strokeLinecap="round"/>
   <polygon points="766,338 784,348 766,358" fill="#009688" opacity={wrapP}/>
  </g>}
  {serveP>0.02&&<g opacity={serveP}>
   {/* Right bidirectional rails: FastAPI <-> Web / App */}
   <line x1={1030} y1={322} x2={1208} y2={322} stroke="#dbeafe" strokeWidth={5} strokeLinecap="round"/>
   <line x1={1030} y1={376} x2={1208} y2={376} stroke="#ccfbf1" strokeWidth={5} strokeLinecap="round"/>
   {/* Incoming request capsule (right -> center) */}
   {reqPhase>0.02&&reqPhase<0.98&&<g transform={`translate(${mix(1202,1034,reqPhase).toFixed(1)} 322)`}>
    <rect x={-64} y={-20} width={128} height={40} rx={20} fill="#2563eb" filter="url(#apple-shadow-pill)"/>
    <Word x={0} y={9} size={25} c="#ffffff" w={760} mono tier="code">GET /ask</Word>
   </g>}
   {/* Outgoing JSON response capsule (center -> right) */}
   {resPhase>0.02&&resPhase<0.98&&<g transform={`translate(${mix(1034,1202,resPhase).toFixed(1)} 376)`}>
    <rect x={-62} y={-20} width={124} height={40} rx={20} fill="#009688" filter="url(#apple-shadow-pill)"/>
    <Word x={0} y={9} size={25} c="#ffffff" w={760} mono tier="code">200 JSON</Word>
   </g>}
  </g>}

  {/* Phase B Left Card: macOS light code editor showing an ordinary Python function */}
  {wrapP>0.02&&<g opacity={wrapP} transform={`translate(${mix(-46,0,wrapP).toFixed(1)} 0)`}>
   <AppleCard x={338} y={348} w={524} h={352} radius={30} depth={12} accent="#009688" highlighted>
    {/* macOS traffic lights + filename */}
    <Lights x={-224} y={-142}/>
    <Word x={-118} y={-133} size={25} c="#64748b" w={680} align="start" mono tier="secondary">app.py · 普通 Python 函数</Word>
    <line x1={-240} y1={-110} x2={240} y2={-110} stroke="#e2e8f0" strokeWidth={1.5}/>
    {/* Highlighted FastAPI decorator badge */}
    <rect x={-232} y={-90} width={464} height={46} rx={12} fill={decPulse>0.2?'#ccfbf1':'#f0fdfa'} stroke={decPulse>0.2?'#009688':'#99f6e4'} strokeWidth={decPulse>0.2?2.4:1.5}/>
    <Word x={-212} y={-59} size={27} c="#0f766e" w={780} align="start" mono tier="code">@app.get("/ask")</Word>
    <Word x={-212} y={-4} size={27} c="#0f172a" w={720} align="start" mono tier="code">def ask_ai(q: str):</Word>
    <Word x={-180} y={42} size={26} c="#475569" w={640} align="start" mono tier="code">ans = model.run(q)</Word>
    <Word x={-180} y={88} size={26} c="#2563eb" w={720} align="start" mono tier="code">return {"{"}"reply": ans{"}"}</Word>
    {/* Bottom gentle note */}
    <rect x={-232} y={118} width={464} height={42} rx={14} fill="#f8fafc"/>
    <Word x={0} y={147} size={25} c="#475569" w={680} tier="secondary">加一行装饰器 · 立刻变身线上接口</Word>
   </AppleCard>
  </g>}

  {/* Phase B Right Card: macOS Safari Browser receiving live JSON / model result */}
  {serveP>0.02&&<g opacity={serveP} transform={`translate(${mix(46,0,serveP).toFixed(1)} 0)`}>
   <AppleCard x={1466} y={348} w={516} h={352} radius={30} depth={12} accent="#2563eb" highlighted={resPhase>0.1}>
    <Lights x={-220} y={-142}/>
    {/* Safari URL pill */}
    <rect x={-124} y={-158} width={346} height={34} rx={17} fill="#f1f5f9"/>
    <Word x={48} y={-133} size={25} c="#334155" w={660} mono tier="code">api.demo.ai/ask?q=你好</Word>
    <line x1={-236} y1={-110} x2={236} y2={-110} stroke="#e2e8f0" strokeWidth={1.5}/>
    {/* Status badge */}
    <rect x={-224} y={-88} width={166} height={38} rx={19} fill="#ecfdf5" stroke="#a7f3d0" strokeWidth={1.5}/>
    <Word x={-141} y={-61} size={25} c="#047857" w={780} mono tier="secondary">200 OK</Word>
    <Word x={218} y={-61} size={25} c="#64748b" w={640} align="end" mono tier="secondary">14 ms</Word>
    {/* Structured JSON response panel */}
    <rect x={-224} y={-34} width={448} height={140} rx={16} fill="#f8fafc" stroke="#e2e8f0" strokeWidth={1.5}/>
    <Word x={-202} y={8} size={26} c="#64748b" w={680} align="start" mono tier="code">{"{"}</Word>
    <Word x={-194} y={46} size={25} c="#0f766e" w={760} align="start" mono tier="code">"reply": "模型结果已稳稳返回"</Word>
    <Word x={-202} y={84} size={26} c="#64748b" w={680} align="start" mono tier="code">{"}"}</Word>
    <Word x={0} y={145} size={25} c="#334155" w={680} tier="secondary">浏览器 / App / Agent 随时调用网址</Word>
   </AppleCard>
  </g>}

  {/* Continuous Hero Tile: Python + FastAPI glides smoothly from slot 4 -> Center Gateway */}
  <g>
   <AppleSquircleTile
    id="fa-fastapi"
    x={heroX}
    y={heroY}
    w={236}
    h={236}
    radius={56}
    depth={16}
    label={phaseB>0.55?'FastAPI 网关':'Python + FastAPI'}
    sublabel={phaseB>0.55?'路由 · 校验 · 异步转发':'极速开发 · AI 标配'}
    accent="#009688"
    icon={<FastApiLogo r={52}/>}
    enterProgress={smoothSpring(stagger(t,3,APPLE_TIMING.stagger,0.18),APPLE_TIMING.base)}
    sheenProgress={t>=tServe?(t-tServe-0.1)/APPLE_TIMING.sheen:t>=tHighlight+1.6?(t-(tHighlight+1.6))/APPLE_TIMING.sheen:t>=tFocus?(t-tFocus-0.15)/APPLE_TIMING.sheen:(t-1.9)/APPLE_TIMING.sheen}
    highlighted={t>=tFocus}
    reflection
    tiltY={1.5*0.45*(1-phaseB)}
   />
  </g>
 </g>;
};
