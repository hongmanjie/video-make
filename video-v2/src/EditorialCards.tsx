import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import {CAPTION_FONT_FAMILY, TITLE_FONT_FAMILY} from './fonts';
import type {StoryBeat} from './StoryBeats';
import {DesktopStyle} from './MacDesktop';
import {MacCards} from './MacCards';

type Cards = Extract<StoryBeat, {kind:'labels'}>;
const clamp = {extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
const release = Easing.bezier(.3,0,.25,1);
const launch = Easing.bezier(.16,.84,.23,1);
const units = (s:string) => [...s].reduce((n,c)=>n+(/[\u2e80-\uffffMW]/.test(c) ? 1 : .65),0);

// Keep the entire spoken phrase together. Accent one quantity, never reword the quote.
function phraseParts(text:string) {
  const hit = /(?:[A-Za-z][A-Za-z0-9.-]*-)?\d+(?:[.,]\d+)*(?:[a-zA-Z]+|[%％]|倍|万|亿|分|元)?/u.exec(text);
  return hit ? [text.slice(0,hit.index),hit[0],text.slice(hit.index+hit[0].length)] : ['',text,''];
}

export const cardFocus = (elapsed:number,remaining:number) =>
  interpolate(elapsed,[0,190],[0,1],{...clamp,easing:launch})*
  interpolate(remaining,[0,180],[0,1],{...clamp,easing:release});

const star = 'M24 0C26 18 30 22 48 24C30 26 26 30 24 48C22 30 18 26 0 24C18 22 22 18 24 0Z';
const rim: React.CSSProperties = {
  position:'absolute', inset:0, borderRadius:'inherit', padding:2.5,
  mask:'linear-gradient(white 0 0) content-box,linear-gradient(white 0 0)',maskComposite:'exclude',
};

export const EditorialCards:React.FC<{beat:Cards;frame:number;fps:number}> = ({beat,frame,fps}) => {
  const elapsed=(start:number)=>(frame-start)*1000/fps;
  const left=-elapsed(beat.endFrame);
  const focus=cardFocus(elapsed(beat.startFrame),left);
  const {mac}=React.useContext(DesktopStyle);
  if(mac)return <MacCards beat={beat} frame={frame} fps={fps} focus={focus} parts={phraseParts}/>;
  const out=interpolate(left,[0,166],[0,1],{...clamp,easing:release});
  const text=beat.variant==='text';
  const single=beat.labels.length===1;
  return <AbsoluteFill data-text-cards={text?beat.id:undefined} data-parameter-cards={!text?beat.id:undefined}
    style={{zIndex:50,pointerEvents:'none',alignItems:'center',justifyContent:'center',fontFamily:CAPTION_FONT_FAMILY}}>
    <AbsoluteFill style={{background:'radial-gradient(ellipse at center,#1e173980,#100e2aab)',opacity:focus}}/>
    <div style={{display:'grid',justifyItems:'center',gap:22,opacity:out,translate:`0 ${-16*(1-out)}px`}}>
      {beat.labels.map((item,index)=>{
        const ms=elapsed(item.frame);
        const rise=interpolate(ms,[0,205],[0,1],{...clamp,easing:launch});
        const settle=ms<195 ? interpolate(ms,[0,195],[.86,1.018],{...clamp,easing:launch}) :
          interpolate(ms,[195,380],[1.018,1],{...clamp,easing:release});
        const stroke=interpolate(ms,[75,415],[0,1],{...clamp,easing:launch});
        const sweep=interpolate(ms,[40,565],[0,1],{...clamp,easing:release});
        const glint=Math.sin(Math.PI*sweep);
        const [before,key,after]=phraseParts(item.text);
        const accent=key!==item.text || /\d/.test(key);
        const length=units(item.text);
        const size=text ? Math.min(single?94:74,Math.floor(666/Math.min(12,Math.max(1,length)))) : Math.min(64,Math.floor(375/Math.max(1,length)));
        const radius=text&&single ? 44:31;
        const width=text&&single ? Math.min(810,Math.max(500,Math.ceil(length*size)+160)) : 770;
        return <div key={index} style={{visibility:ms<0?'hidden':'visible',position:'relative',width,
          opacity:.86+.14*rise,transform:`translateY(${(1-rise)*36}px) rotate(${-2.2*(1-rise)}deg) scale(${settle*(.96+.04*out)})`,
          transformOrigin:'50% 70%'}}>
          <div style={{position:'relative',isolation:'isolate',overflow:'hidden',borderRadius:radius,
            background:'radial-gradient(ellipse at 3% -30%,#7058ac 0%,transparent 53%),radial-gradient(ellipse at 101% 116%,#5353b4,transparent 47%),linear-gradient(112deg,#282042,#15152f 63%,#252046)',
            boxShadow:'0 22px 42px #11082f66,0 4px 6px #100c2859,inset 0 4px 12px #f3e9ff28,inset 0 -5px 8px #09072387'}}>
            <svg viewBox="0 0 800 206" preserveAspectRatio="none" width="100%" height="100%" style={{position:'absolute',inset:0}}>
              {[0,1,2,3,4,5].map(i=><path key={i} d={`M ${420-i*30} 224 Q ${708-i*12} ${186-i*6} 829 ${12+i*17}`} fill="none"
                stroke="#b6aeff" strokeWidth={i===0?2:1.2} opacity={.32-i*.04} />)}
              <path d="M-4 157 Q 21 14 301 -14 L-8 -12Z" fill="#efeaff" opacity=".07"/>
            </svg>
            <div style={{position:'relative',minHeight:text?(single?198:146):134,padding:text?'20px 43px 28px':'18px 44px',
              display:'flex',alignItems:'center',justifyContent:text?'center':'space-between',gap:22,boxSizing:'border-box'}}>
              {!text&&<div style={{maxWidth:270,lineHeight:1.22,overflowWrap:'anywhere',color:'#ece9ff',fontWeight:850,fontSize:34}}>{item.label}</div>}
              <div style={{fontFamily:text?TITLE_FONT_FAMILY:CAPTION_FONT_FAMILY,color:text?'#fffdf9':'#ffdc66',fontSize:size,
                fontWeight:900,lineHeight:1.18,letterSpacing:text?2:0,textAlign:'center',textWrap:'balance',overflowWrap:'anywhere',
                textShadow:'0 4px 4px #08062161',translate:`0 ${(1-rise)*7}px`}}>
                {text ? <>{before}<span style={{position:'relative',color:accent?'#ffda59':'inherit',
                  fontSize:accent && length<8 ? '1.16em':undefined,marginInline:accent?'0.035em':undefined}}>{key}
                  {single&&length<10&&<svg viewBox="0 0 200 18" preserveAspectRatio="none" style={{position:'absolute',width:'106%',height:16,left:'-3%',bottom:-6,overflow:'visible'}}>
                    <path d="M1 14 Q71 -1 197 5 Q201 6 193 9 Q107 7 7 17 Z" fill="#ffcf47" style={{clipPath:`inset(0 ${(1-stroke)*100}% 0 0)`}}/>
                  </svg>}
                </span>{after}</>:item.text}
              </div>
            </div>
            <div style={{...rim,background:'linear-gradient(147deg,#fff9e3,#e3d6ff70 32%,#989aff29 53%,#cdc0ff8c 85%,#fffaec)'}}/>
            <AbsoluteFill style={{background:'linear-gradient(115deg,transparent 37%,#fff1 46%,#fff4 50%,transparent 61%)',
              opacity:glint*.74,translate:`${(sweep-.5)*185}% 0`}}/>
          </div>
          {single&&text&&<svg viewBox="0 0 72 72" width="72" height="72" style={{position:'absolute',top:-26,right:-18,
            scale:rise*(.76+.4*glint),rotate:`${(stroke-1)*30}deg`,filter:'drop-shadow(0 1px 6px #ffde7666)'}}>
            <path d={star} fill="#ffdf78" transform="translate(11 9)"/><path d={star} fill="white" transform="translate(47 44) scale(.45)"/>
          </svg>}
        </div>;
      })}
    </div>
  </AbsoluteFill>;
};
