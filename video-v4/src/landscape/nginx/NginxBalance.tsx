import React from 'react';
import {amber,blue,crimson,ease,emerald,ink,mark,mix,Props,Word,Defs} from '../director/kit';
import {HeroTile,spring} from '../director/Motion';
import {BadgePill,PacketStream,Pipe} from '../director/Flow';
import {CodeCard,CountdownRing,NginxHexBadge,ServerRack} from '../director/Metaphors';

const UPSTREAM_LINES=[
 'upstream orders_pool {',
 '  server 127.0.0.1:8001;',
 '  server 127.0.0.1:8002;',
 '  server 127.0.0.1:8003;',
 '}',
];

const LbIcon=({color}:{color:string})=><g>
 <circle cx={-16} cy={0} r={8} fill={color}/>
 <circle cx={16} cy={-14} r={7} fill={color}/>
 <circle cx={16} cy={14} r={7} fill={color}/>
 <path d="M-8 0 L9 -11 M-8 0 L9 11" stroke={color} strokeWidth={4}/>
</g>;

export const NginxBalance:React.FC<Props>=p=>{
 const t=p.time;
 const tUpstream=p.motionCues?.[1]?.at??4.1;  // upstream config + 3 servers spring open!
 const tRR=p.motionCues?.[2]?.at??8.9;         // round robin highlight
 const tFail=p.motionCues?.[3]?.at??13.2;      // 8001 crashes!
 const tPause=p.motionCues?.[4]?.at??18.0;     // 10s circuit-breaker countdown ticks!
 const tCalm=p.motionCues?.[5]?.at??22.1;      // user feels nothing

 const scaleOut=spring(t-tUpstream,0.85,1.12);
 const confPop=spring(t-tUpstream,0.72,1.12);
 const node1Down=t>=tFail;
 const showRing=t>=tPause;
 const secsLeft=Math.max(0.5,10-(t-tPause)*0.95);

 const y1=mix(355,148,scaleOut);
 const y2=mix(355,355,scaleOut);
 const y3=mix(355,562,scaleOut);

 const overload=scaleOut<0.45;
 const load1=node1Down?0:overload?0.96:0.34;
 const load2=node1Down?0.52:0.34;
 const load3=node1Down?0.50:0.34;

 return <g data-cover-unit="nginx-balance">
  <Defs/>

  {/* Pinned 03 Load Balancing Corner Anchor */}
  <HeroTile
   id="bal-pin"
   x={148}
   y={104}
   w={316}
   h={224}
   title="03"
   subtitle="负载均衡"
   accent="#f59e0b"
   icon={<LbIcon color="#f59e0b"/>}
   enterProgress={1}
   sheenProgress={(t-0.3)/0.7}
   highlighted
   pinnedProgress={1}
   pinX={148}
   pinY={104}
   pinScale={0.72}
   dark={false}
  />

  {/* Left Top: Compact Client Status Strip */}
  <g transform="translate(505 124)">
   <rect x={-215} y={-68} width={430} height={136} rx={22} fill="#ffffff" stroke={overload?crimson:emerald} strokeWidth={3}/>
   <Word x={0} y={-20} size={30} c={ink} mono w={800} tier="code">shop.cn/api/orders</Word>
   <BadgePill
    x={0}
    y={30}
    text={overload?'午高峰拥堵 · 单机告急':t>=tCalm?'200 OK · 用户全程无感知':node1Down?'故障自动切换 · 200 OK':'网址不变 · 稳定响应'}
    bg={overload?'#ffe4e6':'#dcfce7'}
    color={overload?crimson:'#047857'}
    border={overload?'#fda4af':'#6ee7b7'}
    size={24}
   />
  </g>

  {/* Left Bottom: Live 5-line upstream config card */}
  <g opacity={Math.max(0.25,confPop)} transform={`translate(${mix(-460,405,confPop).toFixed(1)} 478)`}>
   <CodeCard
    x={0}
    y={0}
    w={550}
    h={304}
    filename="nginx.conf · upstream"
    lines={UPSTREAM_LINES}
    activeLine={node1Down?2:t>=tRR?1:0}
    accent={node1Down?emerald:blue}
   />
  </g>

  {/* Center: Nginx Load Balancer */}
  <g transform={mark(940,355,0.96)}>
   <NginxHexBadge x={0} y={0} scale={0.98} glow subtitle="Nginx 负载均衡"/>
   <g transform="translate(56 -180)">
    <BadgePill
     x={0}
     y={0}
     text={node1Down?'跳过 :8001 · 暂停 10s':t>=tRR?'默认轮询 · 1 → 2 → 3':'upstream 统一入口'}
     bg={node1Down?'#059669':blue}
     color="#ffffff"
     border="#93c5fd"
     size={25}
    />
   </g>
  </g>

  {/* Right: 1 -> 3 Backend Servers */}
  <ServerRack
   x={1515}
   y={y1}
   title="订单服务 :8001"
   subtitle={node1Down?'已宕机 · 暂停派单':overload?'96% 高峰拥堵！':'~33% · 轮询 #1'}
   state={node1Down?'err':overload?'warn':'ok'}
   load={load1}
   time={t}
   scale={0.78}
  />

  {scaleOut>0.04&&<g opacity={scaleOut}>
   <ServerRack x={1515} y={y2} title="订单服务 :8002" subtitle={node1Down?'自动接管流量':'~33% · 轮询 #2'} state="ok" load={load2} time={t+0.4} scale={0.78}/>
   <ServerRack x={1515} y={y3} title="订单服务 :8003" subtitle={node1Down?'自动接管流量':'~33% · 轮询 #3'} state="ok" load={load3} time={t+0.9} scale={0.78}/>
  </g>}

  {/* Pipes & live packet streams (elbow at x=756 gives wide clearance from the top status pill) */}
  <Pipe points={[[722,124],[756,124],[756,355],[846,355]]} color={overload?crimson:blue} width={6.5} arrow/>
  <PacketStream points={[[722,124],[756,124],[756,355],[846,355]]} time={t} count={4} speed={0.78} color={overload?amber:blue} active/>

  {/* Outgoing to :8001 (cleanly split around CountdownRing when active — zero stroke ever crosses the timer!) */}
  {showRing?(
   <>
    <Pipe points={[[1036,325],[1185,325],[1185,y1],[1238,y1]]} color={crimson} width={6} dashed/>
    <Pipe points={[[1346,y1],[1388,y1]]} color={crimson} width={6} dashed/>
   </>
  ):(
   <>
    <Pipe points={[[1036,325],[1185,325],[1185,y1],[1388,y1]]} color={node1Down?crimson:overload?amber:emerald} width={6} dashed={node1Down} arrow={!node1Down}/>
    <PacketStream points={[[1036,325],[1185,325],[1185,y1],[1388,y1]]} time={t} count={overload?4:2} speed={overload?0.44:0.65} color={overload?crimson:emerald} active={!node1Down}/>
   </>
  )}

  {/* Live 10s -> 0s Circuit-Breaker Countdown Ring cleanly seated in gap beside crashed :8001! */}
  {showRing&&<g opacity={spring(t-tPause,0.45,1.15)}>
   <CountdownRing x={1292} y={y1} secondsLeft={secsLeft} total={10} r={38}/>
  </g>}

  {/* Outgoing to :8002 & :8003 */}
  {scaleOut>0.3&&<g opacity={ease((scaleOut-0.3)/0.45)}>
   <Pipe points={[[1036,355],[1388,y2]]} color={emerald} width={6} arrow/>
   <Pipe points={[[1036,385],[1185,385],[1185,y3],[1388,y3]]} color={emerald} width={6} arrow/>
   <PacketStream points={[[1036,355],[1388,y2]]} time={t+0.32} count={node1Down?3:2} speed={0.68} color={emerald} active/>
   <PacketStream points={[[1036,385],[1185,385],[1185,y3],[1388,y3]]} time={t+0.64} count={node1Down?3:2} speed={0.68} color={blue} active/>
  </g>}
 </g>;
};
