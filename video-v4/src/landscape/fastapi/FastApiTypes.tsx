import React from 'react';
import {Props,Word,Defs,Lights,Pointer,clamp,mix} from '../director/kit';
import {AppleCard,AppleDefs,smoothSpring} from '../director/AppleSurface';

export const FastApiTypes:React.FC<Props>=p=>{
 const t=p.time;
 const tMark=p.motionCues?.[1]?.at??1.6;
 const tDirty=p.motionCues?.[2]?.at??6.2;
 const t422=p.motionCues?.[3]?.at??10.6;
 const tDocs=p.motionCues?.[4]?.at??16.2;
 const tSwagger=p.motionCues?.[5]?.at??23.2;
 const tTry=p.motionCues?.[6]?.at??29.9;

 const editorIn=smoothSpring(t-0.02,0.68);
 const markP=smoothSpring(t-tMark,0.72);
 const dirtyP=smoothSpring(t-tDirty,0.85);
 const rejectP=smoothSpring(t-t422,0.78);
 // Precise field highlight pulse inside 422 error card ("连哪一项填错了都标得清清楚楚")
 const locateP=smoothSpring(t-(t422+2.3),0.75);

 // Clean handoff on the right stage: Validation Gate exits completely before Swagger rises
 const gateExit=smoothSpring(t-tDocs,0.42);
 const docsEnter=smoothSpring(t-(tDocs+0.25),0.82);
 const expiredDocP=smoothSpring(t-(tDocs+2.28),0.78); // typ-06: "代码一改文档就过期"
 const swaggerP=smoothSpring(t-tSwagger,0.82);
 const swagRowsP=smoothSpring(t-(tSwagger+1.8),0.75);
 const swagBtnP=smoothSpring(t-(tSwagger+3.6),0.75);
 const tryP=smoothSpring(t-tTry,0.85);
 const clickT=t-(tTry+1.25);
 const clicked=clickT>0;
 const clickDown=clickT>0&&clickT<0.22?1:0;
 const res200P=smoothSpring(t-(tTry+1.45),0.7);
 // Live sync demo: code adds `coupon: str` right as narrator says "代码一改，文档立刻同步更新"
 const syncP=smoothSpring(t-(tTry+2.65),0.75);

 // Dirty packet slides from right toward the Pydantic Gate and halts right at the shield
 const pktX=mix(275,-65,dirtyP);
 const hitPulse=rejectP>0&&rejectP<1?Math.sin(rejectP*Math.PI):0;

 // Pointer path inside Swagger browser: moves cleanly onto the Execute button
 const ptrX=mix(1540,1495,tryP);
 const ptrY=mix(560,468,tryP);

 return <g data-cover-unit="fastapi-types">
  <Defs/>
  <AppleDefs/>

  {/* Top context pill updates cleanly between Act 1 (Validation) and Act 2 (Swagger Docs) */}
  {gateExit<0.95&&<g opacity={editorIn*(1-gateExit)}>
   <AppleCard x={900} y={56} w={760} h={62} radius={31} depth={5} accent="#e11d48" highlighted={rejectP>0.1}>
    <Word x={0} y={10} size={27} c={rejectP>0.1?'#be123c':'#334155'} w={760} tier="secondary">
     {rejectP>0.1?'类型标注自动拦截脏数据 · 精准返回 422 报错':'原理一：一行 Python 类型标注 · 自动拦下脏数据'}
    </Word>
   </AppleCard>
  </g>}
  {docsEnter>0.1&&<g opacity={docsEnter}>
   <AppleCard x={900} y={56} w={800} h={62} radius={31} depth={5} accent="#009688" highlighted>
    <Word x={0} y={10} size={27} c="#0f766e" w={760} tier="secondary">
     {syncP>0.2?'代码一改 · OpenAPI 交互文档立刻同步更新':'同一份类型标注 · 自动生成网页版 Swagger 交互文档'}
    </Word>
   </AppleCard>
  </g>}

  {/* ===================== PERSISTENT LEFT ANCHOR: Apple Light Code Card ===================== */}
  <g opacity={editorIn} transform={`translate(${mix(-28,0,editorIn).toFixed(1)} 0)`}>
   <AppleCard x={410} y={392} w={676} h={496} radius={32} depth={14} accent="#009688" highlighted={markP>0.2}>
    <Lights x={-298} y={-212}/>
    <Word x={-166} y={-203} size={25} c="#64748b" w={680} align="start" mono tier="secondary">order_api.py · 类型标注源码</Word>
    <line x1={-312} y1={-176} x2={312} y2={-176} stroke="#e2e8f0" strokeWidth={1.6}/>

    {/* Decorator */}
    <Word x={-292} y={-130} size={27} c="#0f766e" w={760} align="start" mono tier="code">@app.post("/order")</Word>
    <Word x={-292} y={-84} size={27} c="#0f172a" w={760} align="start" mono tier="code">def create_order(</Word>

    {/* Parameter 1: price: float */}
    <g transform="translate(0 -32)">
     {markP>0.05&&<rect x={-266} y={-30} width={546} height={46} rx={12} fill="#f0fdfa" stroke="#5eead4" strokeWidth={1.6} opacity={markP}/>}
     <Word x={-246} y={2} size={27} c="#0f172a" w={740} align="start" mono tier="code">price:</Word>
     <Word x={-130} y={2} size={27} c="#0f766e" w={840} align="start" mono tier="code">float</Word>
     <Word x={-38} y={2} size={27} c="#64748b" w={660} align="start" mono tier="code">,</Word>
     {markP>0.05&&<g opacity={markP}>
      <rect x={56} y={-23} width={212} height={36} rx={18} fill="#009688"/>
      <Word x={162} y={3} size={25} c="#ffffff" w={740} tier="secondary">商品价格 · 小数</Word>
     </g>}
    </g>

    {/* Parameter 2: count: int */}
    <g transform="translate(0 28)">
     {markP>0.05&&<rect x={-266} y={-30} width={546} height={46} rx={12} fill="#eff6ff" stroke="#93c5fd" strokeWidth={1.6} opacity={markP}/>}
     <Word x={-246} y={2} size={27} c="#0f172a" w={740} align="start" mono tier="code">count:</Word>
     <Word x={-130} y={2} size={27} c="#2563eb" w={840} align="start" mono tier="code">int</Word>
     {markP>0.05&&<g opacity={markP}>
      <rect x={56} y={-23} width={212} height={36} rx={18} fill="#2563eb"/>
      <Word x={162} y={3} size={25} c="#ffffff" w={740} tier="secondary">购买数量 · 整数</Word>
     </g>}
    </g>

    {/* Dynamic Parameter 3: appears on live sync ("代码一改，文档立刻同步更新") */}
    {syncP>0.02&&<g opacity={syncP} transform={`translate(0 ${mix(68,86,syncP).toFixed(1)})`}>
     <rect x={-266} y={-28} width={546} height={44} rx={12} fill="#fffbeb" stroke="#fbbf24" strokeWidth={1.8}/>
     <Word x={-246} y={2} size={26} c="#0f172a" w={740} align="start" mono tier="code">coupon:</Word>
     <Word x={-114} y={2} size={26} c="#d97706" w={840} align="start" mono tier="code">str</Word>
     <rect x={56} y={-23} width={212} height={36} rx={18} fill="#d97706"/>
     <Word x={162} y={3} size={25} c="#ffffff" w={740} tier="secondary">新增优惠券字段</Word>
    </g>}

    {/* Function body protected zone */}
    <Word x={-292} y={syncP>0.2?144:102} size={27} c="#0f172a" w={760} align="start" mono tier="code">):</Word>
    <rect x={-278} y={syncP>0.2?162:122} width={564} height={68} rx={16} fill="#f8fafc" stroke="#e2e8f0" strokeWidth={1.6}/>
    <Word x={-254} y={syncP>0.2?204:164} size={26} c="#475569" w={680} align="start" mono tier="code">return save_order(price, count)</Word>
    {rejectP>0.1&&gateExit<0.9&&<g opacity={rejectP*(1-gateExit)}>
     <rect x={108} y={136} width={166} height={40} rx={20} fill="#ecfdf5" stroke="#6ee7b7" strokeWidth={1.6}/>
     <Word x={191} y={165} size={25} c="#047857" w={780} tier="secondary">✓ 业务零污染</Word>
    </g>}
   </AppleCard>
  </g>

  {/* Connecting ceramic bridge arrow from left code -> right stage */}
  <g opacity={editorIn}>
   <line x1={762} y1={392} x2={866} y2={392} stroke={docsEnter>0.2?'#009688':'#94a3b8'} strokeWidth={5} strokeLinecap="round"/>
   <polygon points="862,382 882,392 862,402" fill={docsEnter>0.2?'#009688':'#94a3b8'}/>
  </g>

  {/* ===================== RIGHT STAGE A: Pydantic Validator Gate + HTTP 422 ===================== */}
  {gateExit<0.98&&<g opacity={1-gateExit} transform={`translate(0 ${(-20*gateExit).toFixed(1)})`}>
   <AppleCard x={1315} y={392} w={836} h={496} radius={32} depth={14} accent={rejectP>0.1?'#e11d48':'#009688'} highlighted={dirtyP>0.1}>
    <Word x={-372} y={-204} size={28} c="#0f172a" w={820} align="start" tier="secondary">FastAPI 自动校验闸</Word>
    <rect x={196} y={-232} width={180} height={42} rx={21} fill={rejectP>0.1?'#fff1f2':'#f0fdfa'}/>
    <Word x={286} y={-203} size={25} c={rejectP>0.1?'#be123c':'#0f766e'} w={780} tier="secondary">
     {rejectP>0.1?'已拦截脏数据':'等待请求校验'}
    </Word>
    <line x1={-384} y1={-174} x2={384} y2={-174} stroke="#e2e8f0" strokeWidth={1.6}/>

    {/* Vertical Pydantic Shield Bar */}
    <g transform={`translate(-228 -44) scale(${(1+0.04*hitPulse).toFixed(3)})`}>
     <rect x={-14} y={-92} width={28} height={184} rx={14} fill={rejectP>0.1?'#e11d48':'#009688'} opacity={0.92}/>
     <circle cx={0} cy={0} r={34} fill="#ffffff" stroke={rejectP>0.1?'#e11d48':'#009688'} strokeWidth={4}/>
     <Word x={0} y={10} size={28} c={rejectP>0.1?'#e11d48':'#009688'} w={900} tier="secondary">
      {rejectP>0.1?'✕':'✓'}
     </Word>
    </g>
    <Word x={-228} y={84} size={25} c="#475569" w={700} tier="secondary">校验闸</Word>

    {/* Incoming Dirty JSON Payload sliding toward shield */}
    {dirtyP>0.02&&<g opacity={dirtyP} transform={`translate(${pktX.toFixed(1)} -52)`}>
     <rect x={-146} y={-78} width={452} height={156} rx={22} fill="#fffbeb" stroke="#f59e0b" strokeWidth={2.2}/>
     <Word x={-122} y={-40} size={25} c="#b45309" w={780} align="start" tier="secondary">外部传来的脏数据请求</Word>
     <Word x={-122} y={4} size={26} c="#0f172a" w={740} align="start" mono tier="code">{"{"} "price": <tspan fill="#e11d48" fontWeight="900">"免费"</tspan>,</Word>
     <Word x={-106} y={46} size={26} c="#0f172a" w={740} align="start" mono tier="code">"count": 2 {"}"}</Word>
    </g>}

    {/* Precise HTTP 422 Error Card popping below once rejected */}
    {rejectP>0.02&&<g opacity={rejectP} transform={`translate(0 ${mix(24,0,rejectP).toFixed(1)})`}>
     <rect x={-376} y={102} width={752} height={122} rx={22} fill="#fff1f2" stroke="#fda4af" strokeWidth={2.2}/>
     <rect x={-354} y={120} width={144} height={40} rx={20} fill="#e11d48"/>
     <Word x={-282} y={148} size={25} c="#ffffff" w={840} mono tier="secondary">422 报错</Word>
     <Word x={-192} y={148} size={26} c="#9f1239" w={780} align="start" tier="secondary">直接退回 · 根本进不去业务代码</Word>
     <rect x={-360} y={168} width={720} height={42} rx={12} fill="#ffe4e6" opacity={locateP}/>
     <Word x={-350} y={197} size={25} c={locateP>0.3?'#9f1239':'#475569'} w={locateP>0.3?800:700} align="start" mono tier="code">字段定位: body → price · 期望小数 float，不能填字符串</Word>
    </g>}
   </AppleCard>
  </g>}

  {/* ===================== RIGHT STAGE B: Live Interactive macOS Safari Swagger /docs ===================== */}
  {docsEnter>0.02&&<g opacity={docsEnter} transform={`translate(${mix(34,0,docsEnter).toFixed(1)} 0)`}>
   <AppleCard x={1315} y={392} w={836} h={496} radius={32} depth={14} accent="#009688" highlighted={swaggerP>0.1}>
    {/* Safari Window Header */}
    <Lights x={-374} y={-212}/>
    <rect x={-246} y={-230} width={452} height={38} rx={19} fill="#f1f5f9"/>
    <Word x={-20} y={-203} size={25} c="#334155" w={680} mono tier="code">localhost:8000/docs · Swagger</Word>
    <rect x={228} y={-229} width={156} height={36} rx={18} fill="#f0fdfa" stroke="#99f6e4" strokeWidth={1.4}/>
    <Word x={306} y={-202} size={25} c="#0f766e" w={780} mono tier="secondary">OpenAPI</Word>
    <line x1={-392} y1={-176} x2={392} y2={-176} stroke="#e2e8f0" strokeWidth={1.6}/>

    {/* Pre-Swagger explanation card ("过去单独手写文档 -> 代码一改文档就过期") before swaggerP settles */}
    {swaggerP<0.85&&<g opacity={1-swaggerP}>
     <rect x={-356} y={-124} width={712} height={268} rx={24} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.8}/>
     <Word x={0} y={-64} size={31} c="#0f172a" w={820} tier="secondary">
      {expiredDocP>0.2?'过去手写文档发前端：一改代码就过期':'自动读取类型标注 · 生成交互文档'}
     </Word>
     {/* Animated old manual doc card turning stale amber on typ-06 */}
     <g transform={`translate(0 ${mix(20,0,expiredDocP).toFixed(1)})`}>
      <rect x={-268} y={-32} width={536} height={74} rx={18} fill={expiredDocP>0.2?'#fffbeb':'#ffffff'} stroke={expiredDocP>0.2?'#f59e0b':'#cbd5e1'} strokeWidth={2}/>
      <Word x={-236} y={14} size={26} c={expiredDocP>0.2?'#b45309':'#334155'} w={760} align="start" mono tier="secondary">API_文档_v2.md</Word>
      <rect x={42} y={-14} width={206} height={38} rx={19} fill={expiredDocP>0.2?'#fef3c7':'#f1f5f9'}/>
      <Word x={145} y={14} size={25} c={expiredDocP>0.2?'#b45309':'#64748b'} w={760} tier="secondary">
       {expiredDocP>0.2?'⚠ 文档已过期':'人工维护中'}
      </Word>
     </g>
     <rect x={-216} y={64} width={432} height={46} rx={23} fill="#f0fdfa" stroke="#5eead4" strokeWidth={1.6}/>
     <Word x={0} y={95} size={25} c="#0f766e" w={760} tier="secondary">FastAPI 改用 OpenAPI 标准自动同步…</Word>
    </g>}

    {/* Live Swagger Endpoint Panel building sequentially on typ-07a -> typ-07b */}
    {swaggerP>0.08&&<g opacity={swaggerP}>
     {/* Endpoint Header Strip */}
     <rect x={-374} y={-154} width={748} height={58} rx={16} fill="#ecfdf5" stroke="#6ee7b7" strokeWidth={1.8}/>
     <rect x={-358} y={-143} width={104} height={36} rx={10} fill="#059669"/>
     <Word x={-306} y={-116} size={25} c="#ffffff" w={860} mono tier="code">POST</Word>
     <Word x={-236} y={-116} size={27} c="#065f46" w={800} align="start" mono tier="code">/order</Word>
     <Word x={356} y={-116} size={25} c="#047857" w={700} align="end" tier="secondary">自动同步自代码</Word>

     {/* Live Parameter Table */}
     <g opacity={Math.max(0.25,swagRowsP)} transform={`translate(0 ${(14*(1-swagRowsP)).toFixed(1)})`}>
      <rect x={-374} y={-82} width={748} height={syncP>0.2?168:124} rx={18} fill="#f8fafc" stroke="#e2e8f0" strokeWidth={1.6}/>
      <Word x={-350} y={-44} size={25} c="#0f172a" w={760} align="start" mono tier="code">price  : float   = 99.5</Word>
      <Word x={-350} y={2} size={25} c="#0f172a" w={760} align="start" mono tier="code">count  : int     = 2</Word>
      {syncP>0.05&&<g opacity={syncP}>
       <rect x={-360} y={20} width={720} height={46} rx={12} fill="#fffbeb" stroke="#fbbf24" strokeWidth={1.6}/>
       <Word x={-344} y={51} size={25} c="#b45309" w={800} align="start" mono tier="code">coupon : str     = "VIP"   ← 实时同步出现</Word>
      </g>}
     </g>

     {/* Interactive Execute Button */}
     <g opacity={Math.max(0.22,swagBtnP)} transform={`translate(180 ${syncP>0.2?126:82}) scale(${clicked&&clickDown?0.95:1})`}>
      <rect x={-130} y={-26} width={260} height={52} rx={26} fill={clicked?'#059669':'#2563eb'} filter="url(#apple-shadow-pill)"/>
      <Word x={0} y={9} size={26} c="#ffffff" w={820} tier="secondary">
       {clicked?'✓ Execute 已执行':'Execute 试用接口'}
      </Word>
     </g>

     {/* Live 200 OK Result Strip */}
     {res200P>0.02&&<g opacity={res200P} transform={`translate(0 ${syncP>0.2?196:174})`}>
      <rect x={-374} y={-32} width={748} height={64} rx={16} fill="#f0fdfa" stroke="#5eead4" strokeWidth={1.8}/>
      <rect x={-356} y={-19} width={118} height={38} rx={12} fill="#009688"/>
      <Word x={-297} y={9} size={25} c="#ffffff" w={820} mono tier="code">200 OK</Word>
      <Word x={-218} y={9} size={25} c="#0f172a" w={720} align="start" mono tier="code">{"{"}"status": "ok", "total": 199.0{"}"}</Word>
     </g>}
    </g>}
   </AppleCard>

   {/* Crisp macOS Pointer gliding onto Execute button */}
   {tryP>0.05&&syncP<0.7&&<g opacity={tryP*(1-clamp((syncP-0.2)/0.5))}>
    <Pointer x={ptrX} y={ptrY} down={clickDown}/>
   </g>}
  </g>}
 </g>;
};
