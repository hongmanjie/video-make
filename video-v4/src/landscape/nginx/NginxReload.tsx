import React from 'react';
import {amber,crimson,cyan,ease,emerald,mark,mix,Pointer,Props,Word,Defs} from '../director/kit';
import {SheenSweep,spring} from '../director/Motion';
import {BadgePill,PacketStream,Pipe,StatusBeacon} from '../director/Flow';
import {BrowserCard,NginxHexBadge,RealTerminal,RedisCylinder} from '../director/Metaphors';

export const NginxReload:React.FC<Props>=p=>{
 const t=p.time;
 const tCmd=p.motionCues?.[1]?.at??8.3;     // nginx -t && nginx -s reload
 const tNew=p.motionCues?.[2]?.at??13.2;    // new workers spawn
 const tDrain=p.motionCues?.[3]?.at??17.7;  // old workers drain & gracefully exit
 const tPits=p.motionCues?.[4]?.at??26.3;   // 2 animated engineering pitfalls
 const tPit1=p.motionCues?.[5]?.at??29.6;   // GET reroute vs POST shield block
 const tPit2=p.motionCues?.[6]?.at??39.5;   // 8001/8002 session drop -> 3D Redis fixes both!
 const tClose=p.motionCues?.[7]?.at??47.8;  // Interactive 502 browser close!

 const cmdStr='nginx -t && nginx -s reload';
 const typed=cmdStr.slice(0,Math.floor(ease((t-tCmd)/1.45)*cmdStr.length));
 const showNew=spring(t-tNew,0.75,1.14);
 const drainOld=ease((t-tDrain)/3.6);
 const oldGone=ease((t-tDrain-3.2)/1.1);
 const pitPhase=spring(t-tPits,0.8,1.1);
 const pit1Pop=spring(t-tPit1,0.68,1.14);
 const postBlock=spring(t-(tPit1+4.5),0.62,1.16);
 const pit2Pop=spring(t-tPit2,0.68,1.14);
 const redisUp=spring(t-(tPit2+3.4),0.75,1.15);
 const closePhase=spring(t-tClose,0.8,1.12);
 const clickStatic=ease((t-(tClose+2.0))/0.65);
 const checkUp=spring(t-(tClose+3.8),0.65,1.14);

 const termOut=t>=tNew?[
  {text:'nginx: the configuration file /etc/nginx/nginx.conf syntax is ok',color:'#6ee7b7'},
  {text:'nginx: configuration file /etc/nginx/nginx.conf test is successful',color:'#93c5fd'},
 ]:t>=tCmd+1.3?[
  {text:'nginx: the configuration file /etc/nginx/nginx.conf syntax is ok',color:'#6ee7b7'},
 ]:[
  {text:'1000 nginx: master process   |   1021..1024 worker process',color:'#94a3b8'},
 ];

 return <g data-cover-unit="nginx-reload">
  <Defs/>

  {/* PHASE A: RealTerminal + Zero-Downtime Reload Handoff */}
  {pitPhase<0.98&&<g opacity={1-pitPhase}>
   <RealTerminal
    x={900}
    y={104}
    w={990}
    h={186}
    title="root@prod-gateway: ~"
    command={t>=tCmd?typed:'ps -eo pid,cmd | grep nginx'}
    outputLines={termOut}
    typingCursor={t>=tCmd&&typed.length<cmdStr.length}
   />

   {/* Incoming Traffic */}
   <g transform="translate(175 455)">
    <rect x={-135} y={-90} width={270} height={180} rx={24} fill="#101e34" stroke="#3b82f6" strokeWidth={3}/>
    <Word x={0} y={-16} size={34} c="#f8fafc" w={780} tier="secondary">持续用户流量</Word>
    <Word x={0} y={28} size={26} c="#6ee7b7" w={700} tier="secondary">0 条连接中断</Word>
    <StatusBeacon x={0} y={64} state="ok" time={t} r={8}/>
   </g>

   {/* Old Workers (v1 - PID 1021..1024) */}
   <g opacity={1-oldGone*0.72} transform={mark(mix(900,670,showNew),455,1)}>
    <rect x={-225} y={-136} width={450} height={272} rx={26} fill="#251a12" stroke={amber} strokeWidth={3} strokeDasharray={oldGone>0.3?'10 8':undefined}/>
    <Word x={0} y={-86} size={31} c="#fdba74" w={780} tier="secondary">旧 Worker（PID 1021..1024）</Word>
    <BadgePill x={0} y={-36} text={oldGone>0.6?'已优雅退场':t>=tDrain?'不接新客 · 送完老客':'处理当前连接'} bg="#431407" color="#fed7aa" border={amber} size={24}/>
    <Word x={-184} y={44} size={24} c="#fed7aa" align="start" w={640} tier="secondary">存量连接排空进度</Word>
    <rect x={-184} y={60} width={368} height={22} rx={11} fill="#3f2314"/>
    <rect x={-184} y={60} width={Math.max(0,368*(1-drainOld))} height={22} rx={11} fill={amber}/>
    <Word x={0} y={114} size={24} c="#fb923c" mono w={700} tier="code">{oldGone>0.6?'0 active · exited':`active: ${Math.max(0,Math.round(128*(1-drainOld)))}`}</Word>
   </g>

   {/* New Workers (v2 - PID 2081..2084, all 4 rendered!) */}
   {showNew>0.03&&<g opacity={showNew} transform={mark(mix(1320,1260,showNew),455,0.95+0.05*showNew)}>
    <rect x={-255} y={-136} width={510} height={272} rx={26} fill="#0c262b" stroke={emerald} strokeWidth={3.5}/>
    <SheenSweep id="rel-new-w" x={-255} y={-136} w={510} h={272} r={26} progress={(t-tNew-0.25)/0.8} color="#6ee7b7" opacity={0.28}/>
    <Word x={0} y={-86} size={31} c="#6ee7b7" w={800} tier="secondary">新 Worker（PID 2081..2084）</Word>
    <BadgePill x={0} y={-36} text="立刻接管全部新连接" bg="#064e3b" color="#a7f3d0" border="#34d399" size={25}/>
    <g transform="translate(0 54)">
     {[-168,-56,56,168].map((dx,i)=><g key={i} transform={`translate(${dx} 0)`}>
      <circle r={32} fill="#10363e" stroke={cyan} strokeWidth={3}/>
      <g transform={`rotate(${((t*190+i*90)%360).toFixed(1)})`}>
       <circle r={20} fill="none" stroke="#34d399" strokeWidth={4.5} strokeDasharray="22 12" strokeLinecap="round"/>
      </g>
      <Word x={0} y={56} size={25} c="#a7f3d0" mono w={680} tier="code">208{i+1}</Word>
     </g>)}
    </g>
   </g>}

   <Pipe points={[[900,198],[mix(900,670,showNew),319]]} color={amber} width={5} opacity={1-oldGone*0.6}/>
   {showNew>0.1&&<Pipe points={[[900,198],[1260,319]]} color={emerald} width={5} opacity={showNew}/>}
   <Pipe points={[[310,455],[mix(675,445,showNew),455]]} color={amber} width={6} dashed={t>=tNew} opacity={1-oldGone*0.7}/>
   <PacketStream points={[[310,455],[mix(675,445,showNew),455]]} time={t} count={3} speed={0.55} color={amber} active={t<tNew}/>
   {showNew>0.2&&<g opacity={showNew}>
    <Pipe points={[[310,510],[390,628],[1260,628],[1260,591]]} color={cyan} width={7} glow arrow/>
    <PacketStream points={[[310,510],[390,628],[1260,628],[1260,591]]} time={t} count={5} speed={0.58} color="#34d399" active={t>=tNew}/>
   </g>}
  </g>}

  {/* PHASE B: TWO ANIMATED MECHANISM SIMULATIONS (ZERO PPT TEXT BOXES!) */}
  {pitPhase>0.02&&closePhase<0.98&&<g opacity={pitPhase*(1-closePhase)}>
   <Word x={900} y={52} size={44} c="#f8fafc" w={840} tier="secondary">实际工程中最容易踩的两个坑</Word>

   {/* LEFT STAGE: Animated GET Reroute vs POST Shield Block */}
   <g opacity={Math.max(0.28,pit1Pop)} transform="translate(465 385)">
    <rect x={-415} y={-275} width={830} height={550} rx={28} fill="#0e1b30" stroke={pit1Pop>0.3?'#f59e0b':'#334155'} strokeWidth={3}/>
    <SheenSweep id="pit-1" x={-415} y={-275} w={830} h={550} r={28} progress={(t-tPit1-0.2)/0.85} color="#fcd34d" opacity={0.18}/>
    <BadgePill x={-260} y={-222} text="坑 01 · 重试边界" bg="#451a03" color="#fcd34d" border="#f59e0b" size={26}/>
    <Word x={135} y={-212} size={28} c="#e2e8f0" w={720} tier="secondary">后端断开，都重试吗？</Word>

    {/* Mini Nodes: :8001 (dead) and :8002 (alive) */}
    <g transform="translate(275 -75)">
     <rect x={-102} y={-48} width={204} height={96} rx={16} fill="#2a121b" stroke={crimson} strokeWidth={2.5}/>
     <Word x={0} y={-6} size={28} c="#fda4af" mono w={760} tier="code">:8001</Word>
     <Word x={0} y={28} size={24} c="#fecdd3" w={680} tier="secondary">中途断开 ✕</Word>
    </g>
    <g transform="translate(275 110)">
     <rect x={-102} y={-48} width={204} height={96} rx={16} fill="#063b2d" stroke={emerald} strokeWidth={2.5}/>
     <Word x={0} y={-6} size={28} c="#6ee7b7" mono w={760} tier="code">:8002</Word>
     <Word x={0} y={28} size={24} c="#a7f3d0" w={680} tier="secondary">健康节点 ✓</Word>
    </g>

    {/* Top Track: GET /api/orders hits dead 8001 -> curves cleanly down into 8002 with wide clearance from POST shield */}
    <BadgePill x={-255} y={-88} text="GET 查订单" bg="#064e3b" color="#6ee7b7" border="#34d399" size={25}/>
    <Pipe points={[[-148,-88],[96,-88],[96,110],[168,110]]} color={emerald} width={6} glow arrow/>
    <PacketStream points={[[-148,-88],[96,-88],[96,110],[168,110]]} time={t} count={3} speed={0.58} color={emerald} active={t>=tPit1}/>
    <Word x={-355} y={-28} size={24} c="#6ee7b7" align="start" w={720} tier="secondary">安全只读 → 自动绕行 :8002</Word>

    {/* Bottom Track: POST /api/pay hits 8001 -> BLOCKED BY GLOWING SHIELD! */}
    <g opacity={Math.max(0.3,postBlock)}>
     <BadgePill x={-255} y={110} text="POST 扣款" bg="#4c0519" color="#fda4af" border={crimson} size={25}/>
     <Pipe points={[[-148,110],[-46,110]]} color={crimson} width={6} dashed/>
     <PacketStream points={[[-148,110],[-56,110]]} time={t} count={2} speed={0.5} color={crimson} active={t>=tPit1+4.2}/>
     {/* Glowing Shield Stop Sign (clean 60px+ gap from green GET wire!) */}
     <g transform="translate(-22 110)">
      <path d="M0 -34 L28 -22 V4 C28 20 14 31 0 36 C-14 31 -28 20 -28 4 V-22 Z" fill="#9f1239" stroke="#fda4af" strokeWidth={3}/>
      <path d="M-10 -8 L10 12 M10 -8 L-10 12" stroke="#ffffff" strokeWidth={5} strokeLinecap="round"/>
     </g>
     <Word x={-215} y={208} size={26} c="#fda4af" align="start" w={780} tier="secondary">已发出后默认不重发 · 防重复扣款！</Word>
    </g>
   </g>

   {/* RIGHT STAGE: Animated User Session Drop -> 3D Redis Cylinder Unifies Both Nodes! */}
   <g opacity={Math.max(0.28,pit2Pop)} transform="translate(1335 385)">
    <rect x={-415} y={-275} width={830} height={550} rx={28} fill="#0e1b30" stroke={pit2Pop>0.3?'#38bdf8':'#334155'} strokeWidth={3}/>
    <SheenSweep id="pit-2" x={-415} y={-275} w={830} h={550} r={28} progress={(t-tPit2-0.2)/0.85} color="#7dd3fc" opacity={0.18}/>
    <BadgePill x={-260} y={-222} text="坑 02 · 状态共享" bg="#0c4a6e" color="#7dd3fc" border="#38bdf8" size={26}/>
    <Word x={145} y={-212} size={28} c="#e2e8f0" w={720} tier="secondary">只分流量，不同步数据</Word>

    {/* Node 8001 & Node 8002 */}
    <g transform="translate(-210 -82)">
     <rect x={-142} y={-54} width={284} height={108} rx={18} fill="#15263d" stroke={emerald} strokeWidth={2.5}/>
     <Word x={0} y={-10} size={28} c="#f8fafc" mono w={760} tier="code">业务服 :8001</Word>
     <Word x={0} y={30} size={25} c="#6ee7b7" w={720} tier="secondary">用户A · 已登录 ✓</Word>
    </g>
    <g transform="translate(210 -82)">
     <rect x={-142} y={-54} width={284} height={108} rx={18} fill="#15263d" stroke={redisUp>0.5?emerald:crimson} strokeWidth={2.5}/>
     <Word x={0} y={-10} size={28} c="#f8fafc" mono w={760} tier="code">业务服 :8002</Word>
     <Word x={0} y={30} size={25} c={redisUp>0.5?'#6ee7b7':'#fda4af'} w={720} tier="secondary">{redisUp>0.5?'读共享态 · 已登录 ✓':'本机无记录 · 掉线 ✕'}</Word>
    </g>

    {/* 3D Redis Cylinder springs up & unifies both servers with glowing cyan pipes! */}
    {redisUp>0.03&&<g opacity={redisUp} transform={`translate(0 ${mix(210,136,redisUp).toFixed(1)})`}>
     <Pipe points={[[-210,-164],[-210,-52],[-82,-14]]} color={cyan} width={5.5} glow/>
     <Pipe points={[[210,-164],[210,-52],[82,-14]]} color={cyan} width={5.5} glow/>
     <PacketStream points={[[-210,-164],[-210,-52],[-82,-14]]} time={t} count={2} speed={0.7} color={cyan} active/>
     <PacketStream points={[[82,-14],[210,-52],[210,-164]]} time={t} count={2} speed={0.7} color="#6ee7b7" active/>
     <RedisCylinder x={0} y={0} title="共享 Redis" subtitle="多机统一读写登录态" scale={1.04}/>
    </g>}
   </g>
  </g>}

  {/* PHASE C: Interactive Mini-502 Browser Close (Click /static/logo.png -> 200 OK -> Check Upstream!) */}
  {closePhase>0.02&&<g opacity={closePhase} transform={mark(900,350,0.95+0.05*closePhase)}>
   {/* Left: Interactive 502 Browser */}
   <g transform="translate(-372 0)">
    <BrowserCard x={0} y={0} w={600} h={370} urlHost="shop.cn" urlPath={clickStatic>0.5?'/static/logo.png':'/api/orders'} pathHighlight={clickStatic>0.4} dark>
     <g>
      <Word x={0} y={-54} size={40} c={crimson} w={840} tier="secondary">502 Bad Gateway · nginx</Word>
      {/* Static Image Test Row */}
      <rect x={-246} y={4} width={492} height={82} rx={16} fill={clickStatic>0.5?'#064e3b':'#182942'} stroke={clickStatic>0.5?'#34d399':'#3b5984'} strokeWidth={3}/>
      <Word x={-212} y={54} size={28} c="#f8fafc" mono align="start" w={720} tier="code">/static/logo.png</Word>
      <BadgePill
       x={148}
       y={45}
       text={clickStatic>0.5?'200 秒开 ✓':'点击测试'}
       bg={clickStatic>0.5?'#059669':'#1e3a5f'}
       color="#ffffff"
       border={clickStatic>0.5?'#6ee7b7':'#60a5fa'}
       size={25}
      />
      {/* Animated Pointer clicking the static test row */}
      <g opacity={1-ease((t-(tClose+3.4))/0.5)}>
       <Pointer x={mix(235,142,clickStatic)} y={mix(135,55,clickStatic)} down={Math.sin(clickStatic*Math.PI)}/>
      </g>
     </g>
    </BrowserCard>
   </g>

   {/* Right: Practical Diagnostic Conclusion */}
   <g transform="translate(384 0)">
    <rect x={-312} y={-195} width={624} height={390} rx={30} fill="#0d1b2e" stroke="#10b981" strokeWidth={3.5}/>
    <SheenSweep id="rel-close" x={-312} y={-195} w={624} h={390} r={30} progress={(t-tClose-2.2)/0.9} color="#6ee7b7" opacity={0.25}/>
    <NginxHexBadge x={0} y={-88} scale={0.78} glow dark/>
    <Word x={0} y={24} size={38} c="#ffffff" w={840} tier="secondary">静态图能秒开？</Word>
    <g opacity={Math.max(0.2,checkUp)}>
     <Word x={0} y={84} size={32} c="#6ee7b7" w={780} tier="secondary">✓ 别急着重启 Nginx</Word>
     <rect x={-236} y={106} width={472} height={54} rx={14} fill="#0c2a44" stroke="#38bdf8" strokeWidth={2.2+(Math.sin(t*5)+1)*0.9} opacity={0.92}/>
     <Word x={0} y={142} size={31} c="#7dd3fc" w={780} tier="secondary">→ 直接查它身后的上游服务</Word>
    </g>
   </g>

   {/* Clean 138px green connector with single sleek traveling pulse (zero dumbbell crowding, zero floating beacon!) */}
   <Pipe points={[[-68,0],[68,0]]} color={emerald} width={6} glow arrow/>
   <PacketStream points={[[-68,0],[68,0]]} time={t} count={1} speed={0.68} color="#6ee7b7" active={clickStatic>0.4}/>
  </g>}
 </g>;
};
