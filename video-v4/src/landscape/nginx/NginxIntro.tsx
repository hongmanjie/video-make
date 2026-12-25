import React from 'react';
import {blue,crimson,ease,emerald,mark,mix,Props,Word,Defs} from '../director/kit';
import {HeroTile,pushAside,SheenSweep,spring,stagger} from '../director/Motion';
import {BadgePill,PacketStream,Pipe} from '../director/Flow';
import {BrowserCard,NginxHexBadge} from '../director/Metaphors';

const TILES=[
 {id:'shop',title:'电商首页',sub:'高并发商品页',accent:'#38bdf8',x:440,y:215},
 {id:'food',title:'外卖点单',sub:'午高峰下单',accent:'#f59e0b',x:900,y:215},
 {id:'video',title:'视频网站',sub:'海量媒体分发',accent:'#8b5cf6',x:1360,y:215},
 {id:'cloud',title:'云盘下载',sub:'大文件传输',accent:'#06b6d4',x:440,y:485},
 {id:'502',title:'502',sub:'Nginx 报错',accent:'#f43f5e',x:900,y:485},
 {id:'pay',title:'支付接口',sub:'安全网关接入',accent:'#10b981',x:1360,y:485},
];

const TileIcon=({id,color}:{id:string;color:string})=>{
 if(id==='502')return <g><polygon points="0,-24 26,20 -26,20" fill={color}/><path d="M0 -8 V5" stroke="#fff" strokeWidth={5} strokeLinecap="round"/><circle cx={0} cy={13} r={3} fill="#fff"/></g>;
 if(id==='shop')return <g><path d="M-22 -14 H-14 L-9 8 H14 L20 -8 H-10" fill="none" stroke={color} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round"/><circle cx={-6} cy={17} r={3.8} fill={color}/><circle cx={12} cy={17} r={3.8} fill={color}/></g>;
 if(id==='food')return <g><path d="M-4 -22 L-16 2 H0 L-4 22 L16 -4 H0 Z" fill={color}/></g>;
 if(id==='video')return <g><circle r={23} fill={color} opacity={0.2} stroke={color} strokeWidth={3.5}/><polygon points="-7,-12 14,0 -7,12" fill={color}/></g>;
 if(id==='cloud')return <g><path d="M-18 10 H18 a10 10 0 0 0 2 -19 a14 14 0 0 0 -26 -2 a9 9 0 0 0 -12 11 a10 10 0 0 0 0 10 Z" fill={color} opacity={0.22} stroke={color} strokeWidth={3.5}/><path d="M0 -4 V14 M-7 8 L0 15 L7 8" fill="none" stroke={color} strokeWidth={3.8} strokeLinecap="round" strokeLinejoin="round"/></g>;
 return <g><path d="M0 -24 L20 -15 V2 C20 14 10 22 0 25 C-10 22 -20 14 -20 2 V-15 Z" fill={color} opacity={0.22} stroke={color} strokeWidth={3.5}/><path d="M-8 1 L-2 7 L10 -6" fill="none" stroke={color} strokeWidth={4.2} strokeLinecap="round" strokeLinejoin="round"/></g>;
};

export const NginxIntro:React.FC<Props>=p=>{
 const t=p.time;
 const tPin=Math.min(2.1,p.motionCues?.[1]?.at??3.4); // 502 browser reveals right inside sentence 1!
 const tAlive=p.motionCues?.[2]?.at??8.7;   // flip emerald "Nginx 活着!"
 const tPush=p.motionCues?.[4]?.at??15.4;   // push browser left & reveal Nginx global engine
 const tStat=p.motionCues?.[5]?.at??19.9;   // ~1/3 global top sites 3x3 matrix

 const pinP=spring(t-tPin,0.78,1.08);
 const dismissOthers=ease((t-tPin)/0.45);
 const showBrowser=spring(t-(tPin+0.15),0.68,1.12);
 const aliveFlip=spring(t-tAlive,0.6,1.16);
 const push=pushAside(t,tPush,{dur:0.82,heroFromX:960,heroToX:480,panelFromX:1980,panelToX:1290});
 const statPop=spring(t-tStat,0.65,1.14);

 // Subtle live pulse on 502 highlight box between tPin and tAlive so opening never feels frozen
 const errGlow=0.55+0.45*Math.sin(t*4.5);

 return <g data-cover-unit="nginx-intro">
  <Defs/>

  {/* Kinetic frame-0 glowing request arcs converging across the 6 web-service cards */}
  {dismissOthers<0.95&&<g opacity={1-dismissOthers}>
   <Pipe points={[[120,210],[1680,210]]} color="#1e3a5f" width={3} opacity={0.55}/>
   <Pipe points={[[120,470],[1680,470]]} color="#1e3a5f" width={3} opacity={0.55}/>
   <PacketStream points={[[120,210],[1680,210]]} time={t} count={4} speed={0.55} color="#38bdf8" active/>
   <PacketStream points={[[1680,470],[120,470]]} time={t+0.25} count={4} speed={0.55} color="#34d399" active/>
  </g>}

  {/* 6-Card Coherent Web-Service Array with diagonal glossy sheen + immediate 502 pulse & pin-to-corner */}
  {TILES.map((tile,i)=>{
   const is502=tile.id==='502';
   const enter=spring(stagger(t,i,0.06,0.0),0.56,1.18);
   const sheen=(t-(0.18+i*0.14))/0.55;
   return <HeroTile
    key={tile.id}
    id={tile.id}
    x={tile.x}
    y={tile.y}
    w={304}
    h={224}
    title={tile.title}
    subtitle={tile.sub}
    accent={tile.accent}
    icon={<TileIcon id={tile.id} color={tile.accent}/>}
    enterProgress={enter}
    sheenProgress={sheen}
    highlighted={is502}
    pinnedProgress={is502?pinP:0}
    pinX={155}
    pinY={86}
    pinScale={0.70}
    dismissProgress={is502?0:dismissOthers}
    dark
   />;
  })}

  {/* Main Stage: 502 Browser (pushed smoothly to left when Nginx Engine enters!) */}
  {showBrowser>0.01&&<g opacity={showBrowser} transform={`translate(${push.heroX.toFixed(1)} 365) scale(${mix(0.95,0.88,push.p).toFixed(3)}) rotate(${(-push.recoil*0.4).toFixed(2)})`}>
   <BrowserCard x={0} y={0} w={640} h={390} urlHost="shop.cn" urlPath="/api/orders" dark>
    <g>
     <Word x={0} y={-44} size={60} c={crimson} w={860}>502 Bad Gateway</Word>
     <line x1={-220} y1={-4} x2={220} y2={-4} stroke="#334e73" strokeWidth={2.5}/>
     {/* Live pulsing nginx/1.26 focus box */}
     <g transform="translate(0 46)">
      <rect x={-148} y={-30} width={296} height={60} rx={15} fill="#064e3b" stroke="#34d399" strokeWidth={2.5+errGlow*1.5}/>
      <Word x={0} y={11} size={34} c="#6ee7b7" mono w={800} tier="secondary">nginx/1.26</Word>
      <SheenSweep id="intro-ng" x={-148} y={-30} w={296} h={60} r={15} progress={((t-tPin)%2.8)/0.85} color="#a7f3d0" opacity={0.42}/>
     </g>
     {/* Alive proof badge pops in on tAlive */}
     {aliveFlip>0.02&&<g opacity={aliveFlip} transform={mark(0,118,0.95+0.05*aliveFlip)}>
      <BadgePill x={0} y={0} text="能发回这页报错 → 说明它活得好好的！" bg="#059669" color="#ffffff" border="#6ee7b7" size={28}/>
     </g>}
    </g>
   </BrowserCard>
  </g>}

  {/* Right Panel slides in with spring physics, showing Nginx Engine + 3x3 Global Site Matrix! */}
  {push.p>0.01&&<g data-cover-unit="nginx-intro-panel" opacity={ease(push.p/0.4)} transform={`translate(${push.panelX.toFixed(1)} 365)`}>
   <rect x={-360} y={-262} width={720} height={524} rx={30} fill="#0e1e33" stroke="#10b981" strokeWidth={3}/>
   <SheenSweep id="intro-panel" x={-360} y={-262} w={720} h={524} r={30} progress={(t-tPush-0.3)/0.85} color="#6ee7b7" opacity={0.22}/>

   <NginxHexBadge x={-190} y={-76} scale={0.96} glow dark/>
   <g transform="translate(108 -86)">
    <Word x={0} y={-14} size={42} c="#ffffff" w={840} tier="secondary">开源网站服务器</Word>
    <Word x={0} y={36} size={28} c="#93c5fd" w={660} tier="secondary">守在网站最前面</Word>
    <BadgePill x={0} y={88} text="高性能 · 统一大门" bg="#064e3b" color="#6ee7b7" border="#34d399" size={25}/>
   </g>

   {/* Visual 3x3 Global Website Matrix: 3 of 9 light up emerald (1/3!) */}
   {statPop>0.02&&<g opacity={statPop} transform={mark(0,128,0.95+0.05*statPop)}>
    <rect x={-316} y={-52} width={632} height={148} rx={22} fill="#0a1628" stroke="#1f3a59" strokeWidth={2.5}/>
    <g transform="translate(-266 0)">
     {Array.from({length:9},(_,k)=>{
      const col=k%3,row=Math.floor(k/3);
      const lit=k===0||k===4||k===8;
      const sx=col*64,sy=(row-1)*38+22;
      const pop=spring(stagger(t,k,0.04,tStat),0.45,1.12);
      return <g key={k} opacity={pop} transform={`translate(${sx} ${sy})`}>
       <rect x={-24} y={-13} width={48} height={26} rx={7} fill={lit?'#059669':'#1e293b'} stroke={lit?'#6ee7b7':'#334155'} strokeWidth={2}/>
       {lit&&<circle cx={0} cy={0} r={5} fill="#ffffff"/>}
      </g>;
     })}
    </g>
    <g transform="translate(88 18)">
     <Word x={0} y={-16} size={46} c="#6ee7b7" mono w={860} tier="secondary">每 3 个就占 1 个</Word>
     <Word x={0} y={32} size={27} c="#cbd5e1" w={680} tier="secondary">全球高流量网站的守门入口</Word>
    </g>
   </g>}
  </g>}

  {/* Connecting live packet flow once pushed side-by-side */}
  {push.p>0.55&&<g opacity={ease((push.p-0.55)/0.4)}>
   <Pipe points={[[764,365],[928,365]]} color={blue} width={6} glow arrow/>
   <PacketStream points={[[764,365],[928,365]]} time={t} count={3} speed={0.78} color={emerald} active/>
  </g>}
 </g>;
};
