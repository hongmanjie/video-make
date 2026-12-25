import React from 'react';
import {AbsoluteFill} from 'remotion';
import {DesktopStyle,MacDesktop} from './MacDesktop';

export const lightWallpapers=['mac-blue','mac-coast','mac-orbit','mac-grid','mac-dots'] as const;
export type Wallpaper=typeof lightWallpapers[number];
export const isWallpaper=(name?:string):name is Wallpaper=>lightWallpapers.some(v=>v===name);

const coastLayers=[
  ['#91bde6','#c4dfef','M-50 1630 Q40 1590 188 1641T510 1653 C620 1640 733 1576 794 1582S1036 1482 1140 1492'],
  ['#428bd0','#9ccbea','M-50 1570 C142 1550 326 1707 492 1706 Q652 1688 718 1690 C874 1687 976 1560 1150 1574'],
  ['#2163b2','#4f9dcb','M-50 1694 Q145 1620 344 1724 T743 1762 C992 1720 970 1660 1160 1625'],
  ['#174b96','#2986b4','M-50 1617 C99 1631 212 1757 373 1797 S663 1856 762 1809 S1044 1727 1150 1728'],
  ['#103566','#13649f','M-50 1720 C132 1758 195 1800 304 1857 S740 1957 880 1862 T1150 1796']
];
const Coast:React.FC<{time:number}>=({time:t})=>
  <svg width="1080" height="1920" viewBox="0 0 1080 1920">
    <defs>
      <linearGradient id="dawn" x2="0" y2="1">
        <stop stopColor="#70bef5"/><stop offset=".14" stopColor="#def2ff"/><stop offset=".275" stopColor="#f5f9ff"/>
        <stop offset=".71" stopColor="#f5f9ff"/><stop offset=".82" stopColor="#ffe1be"/><stop offset=".92" stopColor="#fcad87"/>
      </linearGradient>
      <radialGradient id="sunlight"><stop stopColor="#fff5ce"/><stop offset="1" stopColor="#ffe2a5" stopOpacity="0"/></radialGradient>
      {coastLayers.map(([hi,lo],i)=><linearGradient key={i} id={'ridge'+i} x1="0" y1="0" x2=".23" y2="1">
        <stop stopColor={hi}/><stop offset=".7" stopColor={lo}/></linearGradient>)}
      <linearGradient id="mist" x1="0" y1="0" x2="0" y2="1">
        <stop stopColor="white" stopOpacity=".8"/><stop offset="1" stopColor="white" stopOpacity="0"/>
      </linearGradient>
    </defs>
    <rect width="1080" height="1920" fill="url(#dawn)"/>
    <g fill="url(#mist)" transform={'translate('+Math.sin(t*.32)*52+' 0)'}>
      <path d="M-80 87C170 100 192 3 531 44Q647 60 839 21Q603 130 -80 184Z"/>
      <path d="M1200 50C878 90 954 200 323 185Q761 253 1200 166Z"/>
      <path d="M-100 276 Q120 221 317 239T769 219 Q386 341 -100 359Z"/>
    </g>
    <circle cx="791" cy="1536" r="257" fill="url(#sunlight)"/>
    <circle cx="791" cy={1536-10*Math.sin(.31*t)} r="66" fill="#fffbeb"/>
    {coastLayers.map(([, ,path],i)=><g key={i} transform={'translate('+((i+1)*6*Math.sin(.21*t+i))+' 0)'}>
      <path d={path+'V1980H-60Z'} fill={'url(#ridge'+i+')'} stroke="#ebf9ff" strokeOpacity=".23" strokeWidth="2"/>
    </g>)}
  </svg>;

const Orbit:React.FC<{time:number}>=({time:t})=>{
  const drift=32*Math.sin(t*.4), swell=52*Math.sin(t*.29+1.1);
  return <svg viewBox="0 0 1080 1920" width="1080" height="1920">
    <defs>
      {[
        ['#3d3ee3','#9c81ff','#ffb8ef','#ffa982'],['#ea75c5','#ffaaa7','#fff0d8','#ffb38b'],
        ['#284ace','#769aff','#ddc5ff','#9763f2'],['#edf1ff','#fff5fd','#fce1ed','#ffcdcd'],
      ].map((colors,i)=><linearGradient key={i} id={'silkArc'+i} x1="0" y1=".55" x2=".9" y2=".2">
        {colors.map((c,j)=><stop key={c} stopColor={c} offset={j/3}/>)}
      </linearGradient>)}
      <radialGradient id="orbLight"><stop stopColor="#fff" stopOpacity=".96"/><stop offset=".65" stopColor="#f5f9ff" stopOpacity=".81"/><stop offset="1" stopColor="#f5f9ff" stopOpacity="0"/></radialGradient>
    </defs>
    <rect width="1080" height="1920" fill="#f5f9ff"/>
    {[false,true].map(b=><g key={String(b)} transform={b?'translate(1080 1920) rotate(180) scale(1 1.08)':undefined}>
      <path d={'M-80 -40H1160V165Q795 '+(72+drift)+' 627 269T-80 373Z'} fill="url(#silkArc3)"/>
      <path d={'M-60 -90H1020C612 127 553 '+(395+swell)+' 71 306L-60 262Z'} fill={b?'url(#silkArc1)':'url(#silkArc0)'}/>
      <path d={'M-50 -50H'+(655+drift)+'C419 14 243 230 97 150Q3 112 -50 178Z'} fill={b?'url(#silkArc0)':'url(#silkArc2)'}/>
      <path d={'M1140 -70C'+(811+swell)+' -62 749 380 452 425C720 458 953 159 1140 143Z'} fill={b?'url(#silkArc2)':'url(#silkArc1)'} stroke="#fff8" strokeWidth="3"/>
      <path d={'M1140 -90Q'+(1039+drift)+' 384 687 484Q972 440 1140 213Z'} fill={b?'url(#silkArc1)':'url(#silkArc0)'}/>
      <ellipse cx="541" cy={b?309:286} rx="604" ry="264" fill="url(#orbLight)"/>
    </g>)}
  </svg>;
};

const Paper:React.FC<{time:number;dots:boolean}>=({time:t,dots})=>{
  const x=43*Math.sin(.31*t),y=33*Math.cos(.37*t);
  const size=dots?32:52;
  return <AbsoluteFill style={{background:dots?
    'radial-gradient(ellipse 80% 32% at '+(10+x/3)+'% 0%,#83dbec,transparent),radial-gradient(ellipse 73% 30% at 104% 18%,#dcdcff,transparent),radial-gradient(ellipse 94% 34% at 86% 103%,#78c6ff,transparent),radial-gradient(ellipse 65% 18% at 8% 95%,#b0f7e7,transparent),#f8fcff':
    'linear-gradient(154deg,#acd6fb,#ebf7ff 23%,#fafdff 54%,#e6f3ff 79%,#a2ccfa)'}}>
    <svg width="1080" height="1920">
      <defs>
        <pattern id={dots?'dotPaper':'graphPaper'} width={size*4} height={size*4} x={540-size*12} y={24} patternUnits="userSpaceOnUse">
          {Array.from({length:16},(_,i)=>{
            const u=i%4*size,v=Math.floor(i/4)*size;
            return dots?<circle key={i} cx={u+4} cy={v+4} r={2.25} fill="#367fa9" opacity=".32"/>:
              <path key={i} d={'M'+u+' '+(v+size)+'v-'+size+'h'+size} stroke="#5794d7" opacity=".27" fill="none" strokeWidth="1.55"/>;
          })}
          {!dots&&<path d="M1 208V1H208" fill="none" stroke="#599bea" opacity=".37" strokeWidth="2"/>}
        </pattern>
        <linearGradient id="paperFade" x1="0" x2="0" y1="0" y2="1">
          <stop stopColor="white"/><stop offset=".23" stopColor="#777"/><stop offset=".33" stopColor="#444"/><stop offset=".69" stopColor="#444"/><stop offset=".88" stopColor="#999"/><stop offset="1" stopColor="white"/>
        </linearGradient>
        <mask id="paperMask"><rect width="1080" height="1920" fill="url(#paperFade)"/></mask>
      </defs>
      <rect width="1080" height="1920" fill={dots?'url(#dotPaper)':'url(#graphPaper)'} mask="url(#paperMask)"/>
      {dots?[[56,0],[1000,1930]].map(([cx,cy],i)=><g key={i} fill="none" stroke="white">
        {[196,238,388,396].map((r,k)=><circle key={k} cx={cx+x} cy={cy+y} r={r+k*x*.18} strokeWidth={k===1?4:2} opacity={k===1?.68:.55}/>)}
      </g>):<>
        {[[124,232],[956,232],[124,440],[956,440],[124,1480],[956,1480],[124,1688],[956,1688],[332,1896],[748,1896]].map(([u,v],i)=>
          <path key={i} d={'M'+(u-10)+' '+v+'h20m-10 -10v20'} stroke="#3986d7" strokeWidth={3} opacity={.46+.18*Math.sin(t*1.1+i)}/>)}
        {[24,1688].map((v,i)=><g key={i} transform={'translate('+(i?748:124)+' '+v+')'}>
          <rect width="208" height="208" fill="#66abff" opacity=".08"/>
          <path d="M0 208V0H208V208Z" fill="none" stroke="#498feb" strokeWidth="3" opacity=".52" strokeDasharray="150 682" strokeDashoffset={-t*57-230*i}/>
        </g>)}
      </>}
    </svg>
  </AbsoluteFill>;
};

export const MacWallpaper:React.FC<{name:Wallpaper}>=({name})=>{
  const time=React.useContext(DesktopStyle).timeMs/1000;
  if(name==='mac-blue')return <MacDesktop/>;
  return <AbsoluteFill>{name==='mac-coast'?<Coast time={time}/>:name==='mac-orbit'?<Orbit time={time}/>:<Paper time={time} dots={name==='mac-dots'}/>}</AbsoluteFill>;
};
