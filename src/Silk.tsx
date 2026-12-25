import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';

// A slow current at the edges. Keep the title and caption lanes quiet.
export const Silk: React.FC<{timeMs?:number}> = ({timeMs}) => {
  const frame=useCurrentFrame(), {fps}=useVideoConfig();
  const t=(timeMs ?? frame*1000/fps)*.001;
  return <AbsoluteFill style={{background:'linear-gradient(150deg,#10162e,#191631 50%,#0b1022)',overflow:'hidden'}}>
    <AbsoluteFill style={{background:
      'radial-gradient(ellipse 65% 27% at '+(12+10*Math.sin(t*.32))+'% 26%,#4256a57d,transparent),'+
      'radial-gradient(ellipse 63% 24% at 92% '+(74+4*Math.sin(.29*t))+'%,#583b978c,transparent),'+
      'radial-gradient(ellipse 47% 25% at 105% 6%,#45346788,transparent)'}}/>
    <svg viewBox="0 0 1080 1920" style={{position:'absolute',inset:0}}>
      <defs>
        <linearGradient id="silk-line">
          <stop stopColor="#86eaff"/><stop offset=".32" stopColor="#9fafff" stopOpacity=".09"/>
          <stop offset=".72" stopColor="#b3a1ff" stopOpacity=".15"/><stop offset="1" stopColor="#e2b9ff"/>
        </linearGradient>
      </defs>
      {[0,1].map(side=><g key={side} transform={side?'rotate(180 540 960)':''}>
        {Array.from({length:31},(_,i)=>{
          const u=i/30, phase=t*.43+side*2+u*.86;
          const y=172+305*u+70*Math.sin(phase);
          return <path key={i} fill="none" stroke="url(#silk-line)" strokeWidth={i%8===0?1.9:1.05}
            opacity={.07+.22*(1-u)} d={'M -120 '+y+' C '+(180+110*Math.sin(phase))+' '+(620-132*u)+' 540 '+(612-210*u+60*Math.sin(phase))+' 1210 '+(295+405*u+120*Math.cos(phase))}/>;
        })}
      </g>)}
    </svg>
    <AbsoluteFill style={{background:'linear-gradient(#080b173d,transparent 27%, transparent 71%,#090c19a6 86%)'}}/>
  </AbsoluteFill>;
};
