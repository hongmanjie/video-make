import React, {useLayoutEffect, useRef, useState} from 'react';
import type {SourceTranslationRegion} from './SourceTranslationOverlay';
export type TranslationTreatment={mode:string;label?:string;sourceExcerpt?:string;chineseText?:string;chineseSummary?:string;sourceAssetSha256?:string;attempts?:unknown[];reason?:string;protectedTokens?:string[];layout?:string;chinesePages?:string[];sourceWidth?:number;sourceHeight?:number;regions?:SourceTranslationRegion[]};
// Legacy parallel translation stays compatible. New source-overlay-translation
// is painted in the actual SourceImage/CameraMedia/SourceFocus native-pixel layer.
export const EvidenceTranslation:React.FC<{width:number;height:number;treatment:TranslationTreatment;elapsedMs?:number;durationMs?:number;renderSource:(width:number,height:number)=>React.ReactNode}> = ({width,height,treatment,elapsedMs=0,durationMs=10000,renderSource})=>{
  const pages=treatment.chinesePages?.length?treatment.chinesePages:[treatment.chineseText??''];
  const index=Math.min(pages.length-1,Math.floor(Math.max(0,elapsedMs)/(durationMs/pages.length)));
  const horizontal=width>height*1.45,padding=horizontal?28:22,gap=24;
  const sw=horizontal?width*.40:width-padding*2,sh=horizontal?height-padding*2:height*.38;
  const tx=horizontal?sw+padding+gap:padding,ty=horizontal?padding:sh+padding+gap;
  const tw=horizontal?width-tx-padding:width-padding*2;
  const paragraphs=pages[index].split(/\n+/).filter(Boolean);
  const baseFont=horizontal?(width>1400&&pages[index].length<230?38:32):34;
  const [font,setFont]=useState(baseFont);
  const textRef=useRef<HTMLDivElement>(null);
  useLayoutEffect(()=>setFont(baseFont),[baseFont,width,height,pages[index]]);
  // Fit the actual rendered text, including unbroken model names and numbers,
  // into its allotted space. Do not clip a translated condition or last line.
  useLayoutEffect(()=>{
    const node=textRef.current;if(!node)return;
    const availableHeight=height-ty-padding;
    const availableWidth=tw;
    const contentHeight=node.scrollHeight;
    const contentWidth=Math.max(node.scrollWidth,...Array.from(node.querySelectorAll('p')).map(p=>p.scrollWidth));
    if(contentHeight>availableHeight||contentWidth>availableWidth){
      const ratio=Math.min(availableHeight/contentHeight,availableWidth/contentWidth);
      setFont(previous=>Math.max(1,Math.min(previous-1,Math.floor(previous*ratio))));
    }
  },[font,height,ty,padding,tw,pages[index]]);
  // An overlay must never shrink its real source into the legacy 40% column.
  if(treatment.mode==='source-overlay-translation')return <>{renderSource(width,height)}</>;
  if(treatment.layout==='caption-band'){
    return <div style={{position:'relative',width,height}}>{renderSource(width,height)}
      <div style={{position:'absolute',bottom:3,left:8,right:8,textAlign:'center',fontFamily:'"Microsoft YaHei", sans-serif',color:'#eeeaf8'}}>
        <div style={{fontSize:17,lineHeight:1.3,color:'#b5a8cf',marginBottom:5}}>原文中译</div>
        {pages[index].split('\n').map((line,i)=><div key={i} style={{fontSize:30,lineHeight:1.3,fontWeight:600}}>{line}</div>)}
      </div>
    </div>;
  }
  return <div style={{position:'relative',width,height,background:'#f8fafc',color:'#203449',fontFamily:'"Microsoft YaHei", "Noto Sans SC", sans-serif'}}>
    <div style={{position:'absolute',left:padding,top:padding,width:sw,height:sh,overflow:'hidden',borderRadius:6,background:'white'}}>{renderSource(sw,sh)}</div>
    <div ref={textRef} style={{position:'absolute',left:tx,top:ty,width:tw}}>
      <div style={{display:'flex',alignItems:'center',gap:12,marginBottom:18,color:'#617c94',fontSize:22,fontWeight:700}}><span style={{width:4,height:24,background:'#418bba',borderRadius:2}}/>{treatment.label??'原文中译'}</div>
      {paragraphs.map((text,i)=><p key={i} style={{margin:'0 0 18px',fontSize:font,lineHeight:1.5,fontWeight:600,overflowWrap:'anywhere'}}>
        {text.split(/([A-Za-z][A-Za-z0-9._+\-/]*(?:[ \t]+[A-Za-z0-9][A-Za-z0-9._+\-/]*)*|\d+(?:[.,]\d+)?(?:[KMBkmb]|%)?)/g).map((s,n)=><span key={n} style={{color:/^\d|^[A-Za-z]/.test(s)?'#226e9c':undefined,fontWeight:/^\d/.test(s)?800:undefined,whiteSpace:/^\d|^[A-Za-z]/.test(s)?'nowrap':undefined}}>{s}</span>)}
      </p>)}
    </div>
  </div>;
};
