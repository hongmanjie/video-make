import React from 'react';
import {AbsoluteFill} from 'remotion';

export const DesktopStyle=React.createContext({light:false,mac:false,timeMs:0,continuousPaper:false});

// Draw in programme coordinates, including behind the transparent centre stage.
// The two folds drift independently. Keep the reading lanes almost white.
export const MacDesktop:React.FC=()=>{
  const {timeMs}=React.useContext(DesktopStyle);
  const a=34*Math.sin(timeMs/3200), b=54*Math.sin(.9+timeMs/4100);
  return <AbsoluteFill style={{background:'linear-gradient(162deg,#c6e4ff 0%,#f8fbff 26%,#eff6ff 58%,#edf5ff 82%,#badfff 100%)',overflow:'hidden'}}>
    <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{position:'absolute',inset:0}}>
      <defs>
        <linearGradient id="macSea" x1="0" y1="0" x2=".9" y2=".75">
          <stop stopColor="#284fdc"/><stop offset=".29" stopColor="#399afb"/><stop offset=".62" stopColor="#9bdfff"/><stop offset="1" stopColor="#e4f2ff"/>
        </linearGradient>
        <linearGradient id="macSnow" x1=".12" y1="1" x2=".85" y2=".1">
          <stop stopColor="#d1edff"/><stop offset=".39" stopColor="#f9fcff"/><stop offset=".7" stopColor="#e5f1ff"/><stop offset="1" stopColor="#a9caff"/>
        </linearGradient>
        <linearGradient id="macIce" x1="0" y1=".85" x2=".96" y2=".18">
          <stop stopColor="#deeaff" stopOpacity="0"/><stop offset=".42" stopColor="#a6d7ff"/><stop offset=".9" stopColor="#548ef7"/><stop offset="1" stopColor="#3a60e2"/>
        </linearGradient>
        <linearGradient id="macShine" x1="0" x2=".9" y1="0" y2=".15">
          <stop stopColor="white" stopOpacity=".06"/><stop offset=".68" stopColor="white" stopOpacity=".94"/><stop offset="1" stopColor="white" stopOpacity=".2"/>
        </linearGradient>
      </defs>
      {[false,true].map(bottom=>{
        const u=bottom?b:a,v=bottom?a:b;
        return <g key={String(bottom)} transform={bottom?'translate(1080 1956) rotate(180) scale(1 1.13)':undefined}>
          <path fill="url(#macSea)" d={'M-15 -90H1150V90Q860 5 595 97T-15 '+(344+u)+'Z'}/>
          <path fill="url(#macSnow)" stroke="url(#macShine)" strokeWidth="3" d={'M-30 '+(330+u)+'C200 '+(-20+v)+' 536 '+(296+u)+' 899 -80H1130V438C766 234 273 244 -30 475Z'}/>
          <path fill="url(#macIce)" d={'M1150 -44C'+(911+u)+' 78 981 356 541 '+(432+v)+'S26 419 -40 725L-40 850H1150Z'}/>
          <path fill="#ffffff" opacity=".48" d={'M1110 2C'+(977+u)+' 92 1065 387 561 '+(464+v)+'C249 504 101 529 -40 724L-40 850H1110Z'}/>
          <path fill="#f6faff" stroke="url(#macShine)" strokeWidth="4" d={'M1160 '+(149+u)+'C952 411 920 '+(432+v)+' 441 '+(488+v)+'Q-30 538 -40 880V995H1160Z'}/>
        </g>;
      })}
    </svg>
    <AbsoluteFill style={{background:'radial-gradient(ellipse 62% 17% at 49% 14%,#ffffffd4,transparent),radial-gradient(ellipse 58% 14% at 50% 79%,#ffffffcc,transparent),linear-gradient(180deg,transparent 18%,#f5f9ff 32%,#f5f9ff 66%,transparent 83%)'}}/>
  </AbsoluteFill>;
};
