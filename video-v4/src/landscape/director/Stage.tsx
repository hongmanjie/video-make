import {Readability} from './Readability';
import type {Look} from './kit';
import React from 'react';
import {AbsoluteFill} from 'remotion';

const BACKGROUNDS:Record<Look,string>={
 mist:'radial-gradient(ellipse at 50% 24%,#ffffff 0%,#f6f8fb 54%,#e9eef6 100%)',
 ink:'radial-gradient(ellipse at 50% 34%,#13233b 0%,#0a1220 56%,#050810 100%)',
 paper:'radial-gradient(ellipse at 50% 38%,#fdfaf3 15%,#f4ead7 66%,#e6d7bb 100%)',
};

const GRID_OVERLAY:Record<Look,string>={
 mist:'none',
 ink:'radial-gradient(rgba(147,197,253,0.045) 1.1px, transparent 1.1px)',
 paper:'radial-gradient(rgba(120,92,58,0.045) 1.2px, transparent 1.2px)',
};

export const Stage:React.FC<{closeUp?:boolean;caption?:{text:string;size:number};look?:Look;children:React.ReactNode}>=({caption,look='mist',children,closeUp})=>{
 const theme:Look=look??'mist';
 const dark=theme==='ink';
 return <AbsoluteFill style={{fontFamily:'V4Noto, sans-serif',background:BACKGROUNDS[theme],overflow:'hidden'}}>
  {GRID_OVERLAY[theme]!=='none'&&<div style={{position:'absolute',inset:0,backgroundImage:GRID_OVERLAY[theme],backgroundSize:'40px 40px',opacity:.7,pointerEvents:'none'}}/>}
  {/* Subtle Apple bright studio tabletop horizon on mist */}
  {theme==='mist'&&<div style={{position:'absolute',left:0,right:0,bottom:0,height:'36%',background:'linear-gradient(180deg,rgba(241,245,249,0) 0%,rgba(226,232,240,0.45) 100%)',pointerEvents:'none'}}/>}
  {/* Subtle 3D perspective studio floor & horizon glow on dark ink look */}
  {dark&&<>
   <div style={{position:'absolute',left:'8%',right:'8%',bottom:'-16%',height:'48%',background:'radial-gradient(ellipse at center,rgba(30,108,245,0.18),transparent 70%)',pointerEvents:'none'}}/>
   <svg style={{position:'absolute',left:0,bottom:0,width:'100%',height:290,opacity:0.22,pointerEvents:'none'}} viewBox="0 0 1920 290" preserveAspectRatio="none">
    <defs>
     <linearGradient id="stage-floor-fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor="#60a5fa" stopOpacity="0"/>
      <stop offset="100%" stopColor="#60a5fa" stopOpacity="0.65"/>
     </linearGradient>
    </defs>
    {[0,1,2,3,4,5,6].map(i=>{
     const y=36+i*i*6.5;
     return <line key={'h'+i} x1={0} y1={y} x2={1920} y2={y} stroke="url(#stage-floor-fade)" strokeWidth={1.3}/>;
    })}
    {Array.from({length:17},(_,i)=>{
     const topX=320+(i/16)*1280;
     const botX=-380+(i/16)*2680;
     return <line key={'v'+i} x1={topX} y1={24} x2={botX} y2={290} stroke="url(#stage-floor-fade)" strokeWidth={1.2}/>;
    })}
   </svg>
  </>}
  {theme==='paper'&&<div style={{position:'absolute',inset:0,boxShadow:'inset 0 0 140px rgba(120,86,44,0.13)',pointerEvents:'none'}}/>}
  <div style={{position:'absolute',left:60,top:156,width:1800,height:720}}>{children}</div>
  {caption&&<div style={{position:'absolute',top:closeUp?898:902,height:closeUp?152:142,left:56,right:56,display:'flex',alignItems:'center',justifyContent:'center',pointerEvents:'none'}}>
   <div
    data-key-text="narration"
    style={dark?{
     color:'#f8fafc',
     fontSize:caption.size,
     fontWeight:740,
     whiteSpace:'pre',
     textAlign:'center',
     lineHeight:1.32,
     letterSpacing:'0.02em',
     WebkitTextStroke:'4px #070d18',
     paintOrder:'stroke fill',
     textShadow:'0 3px 12px rgba(3,7,18,0.62)',
    }:{
     color:theme==='paper'?'#1f1912':'#0f172a',
     fontSize:caption.size,
     fontWeight:760,
     whiteSpace:'pre',
     textAlign:'center',
     lineHeight:1.32,
     letterSpacing:'0.02em',
     WebkitTextStroke:theme==='paper'?'5px rgba(253,250,243,0.92)':'5px rgba(255,255,255,0.94)',
     paintOrder:'stroke fill',
     textShadow:'0 2px 10px rgba(15,23,42,0.12)',
    }}
   >{caption.text}</div>
  </div>}
  <Readability enabled={!!closeUp}/>
 </AbsoluteFill>;
};
