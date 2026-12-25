import React from 'react';
import {AbsoluteFill} from 'remotion';
import {ink} from './Kit';

export const Desktop:React.FC<{time:number;caption?:{text:string;size:number};children:React.ReactNode}>=({time,caption,children})=>{
 const offset=45*Math.sin(time*.45);
 return <AbsoluteFill style={{fontFamily:'V4Noto, sans-serif',color:ink,background:'linear-gradient(130deg,#d7e9ff,#f4f9ff 50%,#dfe7ff)'}}>
  <svg width={1920} height={1080} style={{position:'absolute'}}>
   <defs>
    <linearGradient id="silk" x1=".1" x2=".8" y1="0" y2=".8"><stop stopColor="#5aabff" stopOpacity=".52"/><stop offset=".5" stopColor="white" stopOpacity=".73"/><stop offset="1" stopColor="#749fff" stopOpacity=".36"/></linearGradient>
    <pattern id="dots" width={26} height={26} patternUnits="userSpaceOnUse"><circle cx={2} cy={2} r={1.25} fill="#1d66cd" opacity=".135"/></pattern>
   </defs>
   {[0,1,2].map(i=><path key={i} d={`M-20 ${190+i*145+offset} Q ${455-offset} ${1200-i*50} 1040 ${550+i*106} T2050 ${-390+i*245-offset} V1140H-20Z`} fill="url(#silk)" opacity={.45-.085*i} stroke="#fff" strokeWidth={3}/>)}
   <rect width="100%" height="100%" fill="url(#dots)"/>
  </svg>
  <div style={{position:'absolute',left:60,top:184,width:1800,height:700}}>{children}</div>
  {caption&&<div style={{position:'absolute',top:913,height:144,left:48,right:48,display:'flex',alignItems:'center',justifyContent:'center'}}>
   <div data-key-text="narration" style={{color:'white',background:'#13223df5',borderRadius:23,padding:'13px 34px 16px',fontSize:caption.size,fontWeight:620,whiteSpace:'pre',textAlign:'center',lineHeight:1.3,boxShadow:'0 8px 20px #2955a01c'}}>{caption.text}</div>
  </div>}
 </AbsoluteFill>;
};
