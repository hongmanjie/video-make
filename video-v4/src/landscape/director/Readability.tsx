import React,{useLayoutEffect,useRef} from 'react';
import {cancelRender,useCurrentFrame,useVideoConfig} from 'remotion';

// Tiered readability check on 1920x1080 rendered coordinates:
// - Primary key text & subtitles: >= 47.5px
// - Secondary UI / code / diagram annotations (data-secondary-text or data-code-text): >= 23.5px
export const Readability:React.FC<{enabled:boolean}>=({enabled})=>{
 const marker=useRef<HTMLSpanElement>(null);
 const frame=useCurrentFrame(),{width,fps}=useVideoConfig();
 useLayoutEffect(()=>{
  const root=marker.current?.parentElement;
  if(!root||!enabled)return;
  const ratio=root.getBoundingClientRect().width/width;
  if(!ratio)return;
  const rows=root.querySelectorAll<HTMLElement|SVGTextElement>('text, tspan, [data-key-text], foreignObject *');
  for(let i=0;i<rows.length;i++){
   const el=rows[i];
   if(!el.textContent?.trim()||!Array.from(el.childNodes).some(n=>n.nodeType===3&&n.textContent?.trim()))continue;
   let visible=1;
   let secondary=false;
   for(let e:Element|null=el;e&&e!==root;e=e.parentElement){
    const style=getComputedStyle(e);
    if(style.display==='none'||style.visibility==='hidden'){visible=0;break;}
    visible*=Number(style.opacity);
    if(e.hasAttribute('data-secondary-text')||e.hasAttribute('data-code-text'))secondary=true;
    if(visible<.025)break;
   }
   if(visible<.025)continue;
   let size=parseFloat(getComputedStyle(el).fontSize);
   if(el instanceof SVGGraphicsElement){
    const m=el.getScreenCTM();
    if(m)size*=Math.min(Math.hypot(m.a,m.b),Math.hypot(m.c,m.d))/ratio;
   }else if(el instanceof HTMLElement&&el.offsetHeight>0){
    size*=el.getBoundingClientRect().height/(el.offsetHeight*ratio);
   }
   const minPx=secondary?23.5:47.5;
   if(size<minPx){
    const tier=secondary?'secondary/code (min 24px)':'primary (min 48px)';
    cancelRender(new Error('Small text at '+(frame/fps).toFixed(2)+'s: '+el.textContent.trim().slice(0,42)+' ('+size.toFixed(1)+'px, '+tier+'). Reframe or zoom this shot.'));
    return;
   }
  }
 },[frame,width,fps,enabled]);
 return <span ref={marker} style={{display:'none'}}/>;
};
