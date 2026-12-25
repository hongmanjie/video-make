import React from 'react';
import {amber,blue,crimson,ease,emerald,ink,muted,Props,Word,Defs} from '../director/kit';
import {HeroTile,pushAside,spring,stagger} from '../director/Motion';
import {BadgePill,PacketStream,Pipe} from '../director/Flow';
import {BrowserCard,CodeCard,NginxHexBadge,ServerRack} from '../director/Metaphors';

const PILLARS=[
 {id:'static',title:'01',sub:'静态直出',accent:'#10b981',x:450,y:215},
 {id:'proxy',title:'02',sub:'反向代理',accent:'#1a65f5',x:900,y:215},
 {id:'lb',title:'03',sub:'负载均衡',accent:'#f59e0b',x:1350,y:215},
];

const CONF_LINES=[
 'location /static/ {',
 '  root /var/www/html;',
 '}',
 'location /api/ {',
 '  proxy_pass http://127.0.0.1:8001;',
 '}',
];

const CoreIcon=({id,color}:{id:string;color:string})=>{
 if(id==='static')return <g><rect x={-18} y={-22} width={36} height={44} rx={6} fill={color} opacity={0.2} stroke={color} strokeWidth={4}/><path d="M-10 -6 H10 M-10 6 H6" stroke={color} strokeWidth={4} strokeLinecap="round"/></g>;
 if(id==='proxy')return <g><path d="M-24 0 H24 M12 -10 L24 0 L12 10" fill="none" stroke={color} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round"/></g>;
 return <g><circle cx={-16} cy={0} r={8} fill={color}/><circle cx={16} cy={-14} r={7} fill={color}/><circle cx={16} cy={14} r={7} fill={color}/><path d="M-8 0 L9 -11 M-8 0 L9 11" stroke={color} strokeWidth={4}/></g>;
};

export const NginxProxy:React.FC<Props>=p=>{
 const t=p.time;
 const tStatic=p.motionCues?.[1]?.at??4.6;   // sendfile comparison strip
 const tProxy=p.motionCues?.[2]?.at??14.6;   // 02 pins top-left! Browser + nginx.conf slide in!
 const tRule=p.motionCues?.[3]?.at??24.2;    // highlight /api/ proxy_pass
 const t502=p.motionCues?.[4]?.at??33.6;     // solve 502 mystery
 const tDown=p.motionCues?.[5]?.at??42.6;    // 8001 stopped -> static 200, /api 502 bounces back to Browser!

 const pinProxy=spring(t-tProxy,0.82,1.08);
 const dismissOthers=ease((t-tProxy)/0.5);
 const pushIn=pushAside(t,tProxy+0.2,{dur:0.82,heroFromX:1120,heroToX:1060,panelFromX:-520,panelToX:420});
 const sendPop=spring(t-tStatic,0.65,1.12);
 const backendDown=t>=tDown;
 const activeLine=t>=tRule?4:t>=tProxy+0.6?1:-1;

 return <g data-cover-unit="nginx-proxy">
  <Defs/>

  {/* PHASE A: 3 Glossy Capability Cards (upper row) + live overview flow ribbon (eliminates 5.2s hold!) */}
  {t<tStatic&&<g opacity={spring(t-0.3,0.6,1.1)*(1-ease((t-(tStatic-0.35))/0.35))}>
   <Pipe points={[[240,470],[1560,470]]} color="#94a3b8" width={5} opacity={0.55}/>
   <PacketStream points={[[240,470],[1560,470]]} time={t} count={4} speed={0.75} color={emerald} active/>
   <BadgePill x={900} y={470} text="站在网站最前头的三大核心职责" bg="#0f172a" color="#f8fafc" border="#34d399" size={28}/>
  </g>}
  {PILLARS.map((tile,i)=>{
   const isProxy=tile.id==='proxy';
   const enter=spring(stagger(t,i,0.12,0.04),0.62,1.15);
   const overviewCycle=t<tStatic?Math.floor((t/Math.max(1,tStatic))*3)%3:-1;
   const sheen=t<tStatic?((t-(0.4+i*1.3))/0.65):(t-(0.85+i*0.22))/0.62;
   const hi=(t<tStatic&&overviewCycle===i)||(tile.id==='static'&&t>=tStatic&&t<tProxy)||(isProxy&&t>=tProxy-0.3);
   return <HeroTile
    key={tile.id}
    id={`prx-${tile.id}`}
    x={tile.x}
    y={tile.y}
    w={316}
    h={224}
    title={tile.title}
    subtitle={tile.sub}
    accent={tile.accent}
    icon={<CoreIcon id={tile.id} color={tile.accent}/>}
    enterProgress={enter}
    sheenProgress={sheen}
    highlighted={hi}
    pinnedProgress={isProxy?pinProxy:0}
    pinX={148}
    pinY={104}
    pinScale={0.72}
    dismissProgress={isProxy?0:dismissOthers}
    dark={false}
   />;
  })}

  {/* Traditional Copy vs sendfile Zero-Copy Comparison Strip (scaled up for commanding stage presence!) */}
  {t>=tStatic&&dismissOthers<0.95&&<g opacity={sendPop*(1-dismissOthers)} transform="translate(900 500)">
   <rect x={-770} y={-152} width={1540} height={304} rx={28} fill="#ffffff" stroke="#cbd5e1" strokeWidth={3}/>
   {/* Top Row: Traditional copy through user-space memory */}
   <g transform="translate(0 -72)">
    <Word x={-720} y={9} size={29} c={muted} align="start" w={760} tier="secondary">传统做法（来回拷贝）</Word>
    <BadgePill x={-295} y={0} text="硬盘" bg="#f1f5f9" color={muted} border="#cbd5e1" size={27}/>
    <BadgePill x={-55} y={0} text="内核" bg="#f1f5f9" color={muted} border="#cbd5e1" size={27}/>
    <BadgePill x={215} y={0} text="程序内存" bg="#fff7ed" color="#c2410c" border="#fdba74" size={27}/>
    <BadgePill x={545} y={0} text="网卡发出" bg="#f1f5f9" color={muted} border="#cbd5e1" size={27}/>
    <Pipe points={[[-225,0],[-125,0]]} color="#94a3b8" width={5} dashed arrow/>
    <Pipe points={[[15,0],[115,0]]} color="#f59e0b" width={5} dashed arrow/>
    <Pipe points={[[315,0],[445,0]]} color="#f59e0b" width={5} dashed arrow/>
    <PacketStream points={[[15,0],[115,0]]} time={t} count={1} speed={0.55} color={amber} active/>
    <PacketStream points={[[315,0],[445,0]]} time={t+0.5} count={1} speed={0.55} color={amber} active/>
   </g>
   <line x1={-720} y1={0} x2={720} y2={0} stroke="#e2e8f0" strokeWidth={2.5}/>
   {/* Bottom Row: sendfile kernel zero-copy straight to NIC */}
   <g transform="translate(0 72)">
    <Word x={-720} y={9} size={30} c="#047857" align="start" w={820} tier="secondary">sendfile 零拷贝直通</Word>
    <BadgePill x={-295} y={0} text="硬盘" bg="#dcfce7" color="#047857" border="#6ee7b7" size={28}/>
    <BadgePill x={100} y={0} text="操作系统内核直通" bg="#059669" color="#ffffff" border="#34d399" size={29}/>
    <BadgePill x={545} y={0} text="网卡极速发出" bg="#dbeafe" color={blue} border="#93c5fd" size={28}/>
    <Pipe points={[[-225,0],[-72,0]]} color={emerald} width={7} glow arrow/>
    <Pipe points={[[272,0],[418,0]]} color={emerald} width={7} glow arrow/>
    <PacketStream points={[[-225,0],[-72,0]]} time={t} count={2} speed={1.1} color={emerald} active/>
    <PacketStream points={[[272,0],[418,0]]} time={t+0.35} count={2} speed={1.1} color={emerald} active/>
   </g>
  </g>}

  {/* PHASE B: Live Browser (Top-Left beside pin) + nginx.conf (Bottom-Left) + Nginx -> Static & :8001 (Right) */}
  {pushIn.p>0.02&&<g opacity={ease(pushIn.p/0.4)}>
   {/* Compact Live Browser Card (so Browser is ALWAYS in the loop!) */}
   <g transform={`translate(${(pushIn.panelX+115).toFixed(1)} 162) scale(0.92)`}>
    <BrowserCard x={0} y={0} w={510} h={246} urlHost="shop.cn" urlPath={t>=tRule?'/api/orders':'/static/logo.png'} pathHighlight={t>=tRule}>
     <g transform="translate(0 -4)">
      <rect x={-222} y={-68} width={444} height={58} rx={12} fill="#f0fdf4" stroke="#86efac" strokeWidth={2}/>
      <Word x={-198} y={-30} size={27} c={ink} align="start" mono w={720} tier="code">/static/logo.png</Word>
      <BadgePill x={148} y={-39} text="200 OK" bg="#dcfce7" color="#047857" border="#86efac" size={27}/>

      <rect x={-222} y={4} width={444} height={58} rx={12} fill={backendDown?'#fff1f2':'#eff6ff'} stroke={backendDown?crimson:'#93c5fd'} strokeWidth={2}/>
      <Word x={-198} y={42} size={27} c={ink} align="start" mono w={720} tier="code">/api/orders</Word>
      <BadgePill
       x={148}
       y={33}
       text={backendDown?'502 错误':t>=tRule?'200 OK':'待转发'}
       bg={backendDown?'#ffe4e6':t>=tRule?'#dbeafe':'#f1f5f9'}
       color={backendDown?crimson:t>=tRule?blue:muted}
       border={backendDown?'#fda4af':'#93c5fd'}
       size={27}
      />
     </g>
    </BrowserCard>
   </g>

   {/* Compact nginx.conf Rule Card (Bottom-Left) */}
   <g transform={`translate(${(pushIn.panelX+45).toFixed(1)} 504)`}>
    <CodeCard x={0} y={0} w={600} h={342} filename="nginx.conf" lines={CONF_LINES} activeLine={activeLine} accent={t>=tRule?blue:emerald}/>
   </g>

   {/* Center-Right: Nginx Reverse Proxy Gateway */}
   <g transform={`translate(${pushIn.heroX.toFixed(1)} 326)`}>
    <NginxHexBadge x={0} y={0} scale={0.96} glow subtitle={backendDown?'Nginx 正常运行':'Nginx 反向代理'}/>
   </g>

   {/* Far Right Top: Local Static Files */}
   <g transform="translate(1540 165)">
    <rect x={-168} y={-78} width={336} height={156} rx={22} fill="#ffffff" stroke="#86efac" strokeWidth={3}/>
    <BadgePill x={0} y={-78} text="本地静态文件 · 200" bg="#dcfce7" color="#047857" border="#86efac" size={24}/>
    <Word x={0} y={-4} size={26} c="#047857" mono w={720} tier="code">/var/www/html</Word>
    <Word x={0} y={38} size={24} c={muted} w={640} tier="secondary">后端停机照样秒开</Word>
   </g>

   {/* Far Right Bottom: Backend App Server :8001 */}
   <ServerRack
    x={1540}
    y={490}
    title="订单服务 :8001"
    subtitle={backendDown?'已停止 · 连接被拒':'动态业务上游'}
    state={backendDown?'err':'ok'}
    load={backendDown?0:0.42}
    time={t}
    scale={0.86}
   />

   {/* Pipes: Browser <-> Nginx (extra separation so red 502 pill never crowds incoming blue curve) */}
   <Pipe points={[[770,174],[928,174],[928,288],[968,288]]} color={blue} width={5.5} arrow/>
   <PacketStream points={[[770,174],[928,174],[928,288],[968,288]]} time={t} count={2} speed={0.62} color={emerald} active/>

   {/* When 8001 is DOWN: Red 502 packet physically returns along arrow from Nginx ALL THE WAY BACK INTO BROWSER! */}
   {backendDown&&<g>
    <Pipe points={[[968,364],[848,364],[848,236],[770,236]]} color={crimson} width={6} arrow/>
    <PacketStream points={[[968,364],[848,364],[848,236],[770,236]]} time={t} count={2} speed={0.62} color={crimson} label="502" active/>
   </g>}

   {/* Pipe: Nginx -> Local Static (labeled /static) */}
   <Pipe points={[[1150,295],[1260,295],[1260,165],[1370,165]]} color={emerald} width={5.5} arrow/>
   <PacketStream points={[[1150,295],[1260,295],[1260,165],[1370,165]]} time={t} count={2} speed={0.65} color={emerald} active/>
   <BadgePill x={1260} y={118} text="/static" bg="#dcfce7" color="#047857" border="#86efac" size={24}/>

   {/* Pipe: Nginx -> Backend :8001 (labeled /api) */}
   <Pipe points={[[1150,355],[1260,355],[1260,490],[1410,490]]} color={backendDown?crimson:amber} width={5.5} dashed={backendDown} arrow={!backendDown}/>
   <PacketStream points={[[1150,355],[1260,355],[1260,490],[1410,490]]} time={t} count={2} speed={0.56} color={blue} active={t>=tRule&&!backendDown}/>
   <BadgePill x={1260} y={544} text={backendDown?'连不上 :8001':'/api → :8001'} bg={backendDown?'#ffe4e6':'#eff6ff'} color={backendDown?crimson:blue} border={backendDown?'#fda4af':'#93c5fd'} size={24}/>

   {/* 502 discovery banner at top-right cleanly clear of BrowserCard and /static pill */}
   {t>=t502&&<g opacity={spring(t-t502,0.55,1.14)} transform="translate(1150 38)">
    <BadgePill x={0} y={0} text={backendDown?'Nginx 没坏 → 上游 8001 挂了！':'隐藏后端 · 统一入口分流'} bg={backendDown?'#e11d48':'#0f172a'} color="#ffffff" border="#fda4af" size={27}/>
   </g>}
  </g>}
 </g>;
};
