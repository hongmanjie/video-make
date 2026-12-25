import React from 'react';
import {DesktopStyle} from './MacDesktop';

type Rect = {x:number;y:number;width:number;height:number};
type LensProps = {
  id?:string;
  bounds:Rect;
  source:React.ReactNode;
  pixelScale:number;
  growth:number;
  originX?:number;
  clearance?:{left:number;right:number};
  lift:number;
  elapsedMs:number;
};

// The clear center samples the actual source, including translations. A second,
// compressed sample at the lip bends surrounding colors without distorting type.
export const LiquidLens:React.FC<LensProps> = ({
  bounds:{x,y,width,height},source,id,lift,elapsedMs,pixelScale,growth,originX,clearance,
})=>{
  const {mac}=React.useContext(DesktopStyle);
  const t=Math.min(1,Math.max(0,lift));
  const scale=1+growth*t;
  const u=1/(pixelScale*scale);
  const anchor=originX??.5;
  const expansion=(scale-1)*width;
  const room=(limit:number|undefined,delta:number)=>limit===undefined ? Infinity : Math.max(0,(limit-delta)/scale);
  const breathe=mac?1+.095*Math.sin(Math.min(1,Math.max(0,elapsedMs/350))*Math.PI):1;
  const padY=Math.min(13*u,height*(mac?.28:.24))*t*breathe;
  const padX=Math.min(32*u,height*(mac?.52:.50))*t*breathe;
  const left=Math.min(padX,room(clearance?.left,expansion*anchor));
  const right=Math.min(padX,room(clearance?.right,expansion*(1-anchor)));
  // At a tight boundary flatten the rim, never crop a leading or trailing glyph.
  const radius=Math.min(height*.5+padY,Math.min(left,right)*(mac?1.18:1.8)+padY,46*u);
  const rim:React.CSSProperties={position:'absolute',top:-padY,bottom:-padY,left:-left,right:-right,borderRadius:radius};
  const sweep=Math.min(1,Math.max(0,elapsedMs)/540);
  const glint=100*sweep;
  const liftPx=originX===undefined ? Math.min(4,height*pixelScale*growth*.16) : Math.min(2,height*pixelScale*growth*.12);
  const inset:React.CSSProperties={position:'absolute',inset:0,borderRadius:'inherit'};
  const pixels=<div style={{position:'absolute',left:-x,top:-y}}>{source}</div>;
  return <div data-text-lift={id} data-liquid-lens data-mac-glass={mac||undefined} style={{position:'absolute',left:x,top:y,width,height,scale,
    translate:`0 ${-liftPx*t/pixelScale}px`,transformOrigin:`${100*anchor}% ${originX===undefined?50:18}%`,pointerEvents:'none'}}>
    <div style={{...rim,opacity:t,overflow:'hidden',backdropFilter:`blur(${4*u}px) saturate(1.35)`,
      background:mac?'#d6edffb0':'#dce9ff69',boxShadow:mac?[
        `0 ${10*u}px ${18*u}px #14325a4a`,`0 ${2*u}px ${5*u}px #12459555`,
        `0 0 0 ${1.8*u}px #347feeaa`,`0 0 ${18*u}px #6dc8ff4d`,
      ].join(','):[
        `0 ${10*u}px ${19*u}px #11183d40`,`0 ${2*u}px ${4*u}px #1933554a`,
        `0 0 0 ${1.4*u}px #738eb196`,
      ].join(',')}}>
      <div style={{position:'absolute',left,top:padY,width,height,transform:'scale(.86,.79)',
        filter:`blur(${2.2*u}px) saturate(1.65)`,opacity:.82}}>{pixels}</div>
      <div style={{...inset,background:mac?'linear-gradient(157deg,#fff,#e1f4ffc9 29%,#deedffbb 60%,#7ebcffe0 93%,white)':'linear-gradient(162deg,#fcffffad,#c9e5ff47 27%,#ece9ff42 66%,#91d6fa73 91%,#fff8)'}}/>
    </div>
    <div style={{...rim,overflow:'hidden'}}>
      {/* Extend the clear face into the rim. Fade in the unscaled edge sample
          only at the curved lip so the source rectangle has no visible seam. */}
      <div style={{position:'absolute',inset:0,
        maskImage:`linear-gradient(to right,transparent,black ${left}px,black calc(100% - ${right}px),transparent),linear-gradient(to bottom,transparent,black ${padY}px,black calc(100% - ${padY}px),transparent)`,
        maskComposite:'intersect'}}>
        <div style={{position:'absolute',left,top:padY,width,height}}>{pixels}</div>
      </div>
    </div>
    {mac?<div aria-hidden style={{...rim,opacity:t,overflow:'hidden',
      background:'radial-gradient(ellipse 50% 13% at 36% 2%,#fff,transparent),radial-gradient(ellipse 44% 9% at 70% 98%,#fff,transparent)',
      boxShadow:[`inset 0 ${3*u}px ${4*u}px #fff`,`inset 0 ${-4*u}px ${6*u}px #316bba7a`,
        `inset ${4*u}px 0 ${5*u}px #fff9`,`inset ${-4*u}px 0 ${6*u}px #7ecafa66`].join(',')}}>
      <div style={{...inset,padding:2.7*u,mask:'linear-gradient(white 0 0) content-box,linear-gradient(white 0 0)',maskComposite:'exclude',
        background:`conic-gradient(from ${168+92*sweep}deg,#98ceff,#fff 15%,#fff 28%,#88b9f5 38%,#fcfeff 52%,#fff 65%,#78a9f4 83%,#eafbff 92%,#98ceff)`}}/>
      <div style={{...inset,padding:Math.min(7*u,padY),mask:'linear-gradient(white 0 0) content-box,linear-gradient(white 0 0)',maskComposite:'exclude',
        background:`linear-gradient(120deg,transparent ${glint-24}%,#fff ${glint}%,transparent ${glint+17}%)`,
        opacity:Math.sin(Math.PI*sweep)}}/>
    </div>:<div aria-hidden style={{...rim,opacity:t,background:[
      'radial-gradient(ellipse 36% 15% at 29% 4%,#fff,transparent)',
      'radial-gradient(ellipse 35% 12% at 69% 95%,#ffffffed,transparent)',
      'radial-gradient(ellipse at 28% 0%,#fff9,transparent 31%)',
      'linear-gradient(165deg,#ffffff1f,transparent 38%,#4bbbfa09 65%,#c0a4fa33)',
    ].join(','),boxShadow:[
      `inset 0 ${3*u}px ${3*u}px #fffe`,`inset ${3*u}px 0 ${6*u}px #b9def5ae`,
      `inset 0 ${-5*u}px ${6*u}px #384f846b`,`inset ${-3*u}px 0 ${6*u}px #96a0ec6b`,
    ].join(',')}}>
      <div style={{...inset,padding:2.6*u,mask:'linear-gradient(white 0 0) content-box,linear-gradient(white 0 0)',maskComposite:'exclude',
        background:`conic-gradient(from ${216+sweep*42}deg,#efffff,#abc8ed,#ffffff 17%,#fff9 24%,#7184af80 36%,#fefff9 53%,#e6f7ff 66%,#fff 72%,#92a3e3 87%,#f1ffff)`}}/>
      <div style={{...inset,background:`linear-gradient(116deg,transparent ${glint-24}%,#fff7 ${glint-18}%,transparent ${glint-2}%)`,
        opacity:Math.sin(Math.PI*sweep)*.4}}/>
    </div>}
  </div>;
};
