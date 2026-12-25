import React from 'react';
import {AbsoluteFill,Easing,interpolate} from 'remotion';
import {CAPTION_FONT_FAMILY} from './fonts';
import type {StoryBeat} from './StoryBeats';

type Cards=Extract<StoryBeat,{kind:'labels'}>;
const curve=Easing.bezier(.18,.83,.24,1);
const ramp=(ms:number,span:number)=>interpolate(ms,[0,span],[0,1],{easing:curve,extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const units=(s:string)=>[...s].reduce((n,c)=>n+(/[ -~]/.test(c)&&!/[WM@%]/.test(c)?.71:1),0);
const fit=(s:string,w:number,max:number)=>Math.min(max,Math.floor(w/Math.max(1,units(s))));
const mask:React.CSSProperties={position:'absolute',inset:0,borderRadius:'inherit',padding:3,
  mask:'linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0)',maskComposite:'exclude'};

// A stack assembles inside the icon. No added words or switches that imply real UI.
const AppGlyph:React.FC<{age:number;size:number;phrase:string}>=({age,size,phrase})=>
  <div style={{position:'relative',flexShrink:0,width:size,height:size,borderRadius:'25%',
    background:'radial-gradient(circle at 67% 2%,#77dafa,transparent 50%),linear-gradient(154deg,#54afff,#1968ff 59%,#3649de)',
    boxShadow:'0 8px 18px -4px #1b57d865,inset 0 2px 2px #fff9,inset 0 -3px 5px #233aa466'}}>
    <svg width={size} height={size} viewBox="0 0 100 100">
      {/耗时|速度|延迟|分钟|秒|更快/.test(phrase)?<g stroke="white" strokeWidth="5" strokeLinecap="round" fill="none">
        <circle cx="50" cy="51" r="32" />
        <path d="M50 28V51L65 59" strokeLinejoin="round" transform={'rotate('+(ramp(age,440)-1)*105+' 50 51)'}/>
      </g>:[2,1,0].map(i=>{
        const p=ramp(age-36*(2-i),265);
        return <path key={i} d="M18 34Q14 31 19 28L47 15Q50 14 53 15L81 28Q86 31 82 34L54 48Q50 50 46 48Z"
          fill="white" stroke="white" strokeWidth="1.7" fillOpacity={1-.33*i} opacity={p}
          transform={'translate(0 '+(i*17-13*(1-p))+')'}/>;
      })}
    </svg>
  </div>;

export const MacCards:React.FC<{beat:Cards;frame:number;fps:number;focus:number;
  parts:(s:string)=>string[]}>=({beat,frame,fps,focus,parts})=>{
  const text=beat.variant==='text',single=beat.labels.length===1;
  const out=ramp((beat.endFrame-frame)*1000/fps,185);
  return <AbsoluteFill data-text-cards={text?beat.id:undefined} data-parameter-cards={!text?beat.id:undefined}
      style={{zIndex:50,justifyContent:'center',alignItems:'center',pointerEvents:'none',fontFamily:CAPTION_FONT_FAMILY}}>
    <AbsoluteFill style={{background:'radial-gradient(ellipse at center,#48729e49,#24466c38 62%,#263b541a)',
      maskImage:'linear-gradient(transparent,#000 24%,#000 76%,transparent)',opacity:focus}}/>
    <div style={{display:'grid',justifyItems:'center',gap:20,opacity:out}}>
      {beat.labels.map((item,i)=>{
        const age=(frame-item.frame)*1000/fps;
        const p=ramp(age,230),finish=ramp(age-185,250);
        const zoom=.865+.153*p-.018*finish;
        const sweep=Math.min(1,Math.max(0,age/570));
        const [prefix,key,tail]=parts(item.text);
        const numeric=/\d/.test(key);
        const icon=text&&single&&units(item.text)<=9;
        const budget=icon?508:single?667:638;
        const long=units(item.text)>11;
        const font=text?(long?Math.min(56,Math.floor(budget*1.85/units(item.text))):fit(item.text,budget,single?98:73)):Math.max(32,fit(item.text,378,66));
        const width=icon?Math.max(520,Math.min(780,Math.ceil(units(item.text)*font)+256)):776;
        const tint='#1164df';
        return <div key={i} style={{width,position:'relative',visibility:age<0?'hidden':'visible',
          transform:'translateY('+((1-p)*47-(1-out)*16)+'px) scale('+(zoom*(.95+.05*out))+')',opacity:.3+.7*p,
          borderRadius:single?53:36,background:'linear-gradient(122deg,#fffffffa,#f7fbfff2 60%,#e5f2ffef)',
          boxShadow:'0 24px 48px -13px #15305f54,0 4px 11px #2c4c7926,inset 0 -3px 7px #a2bddd52,0 0 0 1px #6483a853',
          overflow:'hidden',boxSizing:'border-box'}}>
          <div style={{display:'flex',justifyContent:text?(single?'center':'flex-start'):'space-between',alignItems:'center',boxSizing:'border-box',
            padding:single?'36px 42px':'23px 37px',minHeight:single?211:142,gap:icon?29:18}}>
            {icon&&<AppGlyph size={121} age={age} phrase={item.text}/>}
            {!single&&text&&<div style={{width:40,height:40,borderRadius:'50%',flexShrink:0,background:'#267bfa',
              boxShadow:'0 0 0 5px #fff,0 0 0 9px #539bf8',margin:'0 13px',scale:p}}/>}
            {!text&&<span style={{color:'#31435b',maxWidth:263,flexShrink:0,fontSize:fit(item.label??'',490,39),fontWeight:750,lineHeight:1.25,overflowWrap:'anywhere'}}>{item.label}</span>}
            <div style={{color:text?'#121d31':tint,fontSize:font,fontWeight:850,lineHeight:1.23,textWrap:'balance',
              textAlign:text?(single?'center':'left'):'right',overflowWrap:'anywhere',fontVariantNumeric:'tabular-nums',transform:'translateY('+((1-p)*14)+'px)'}}>
              {text?<>{prefix}<span style={{color:numeric?tint:undefined,position:'relative'}}>{key}</span>{tail}</>:item.text}
            </div>
          </div>
          <div style={{...mask,background:'linear-gradient(154deg,#fff 19%,#fff7 46%,#9dbdea6b 74%,#fff 91%)'}}/>
          <div style={{...mask,padding:6,opacity:Math.sin(Math.PI*sweep),background:'linear-gradient(110deg,transparent '+(130*sweep-30)+'%,#79caff '+(130*sweep-15)+'%,#fff '+(130*sweep-7)+'%,transparent '+(130*sweep)+'%)'}}/>
        </div>;
      })}
    </div>
  </AbsoluteFill>;
};
