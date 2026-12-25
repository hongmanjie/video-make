import React from 'react';
import {AbsoluteFill,Audio,staticFile,useCurrentFrame,useVideoConfig} from 'remotion';
import {Fonts} from '../Lesson';
import lesson from '../current-lesson.json';
import {clock,q} from '../learning-motion/Motion';
import {StudyBackground,studyColors,StudyTone,StudyTexture} from './StudyBackground';
import {action,bound,cadence,mix} from './StudyTiming';

export const STUDY_START=62.98;
export const STUDY_DURATION=35.44;
type Props={tone?:StudyTone;texture?:StudyTexture;landscape?:boolean;audioEnabled?:boolean};
type Palette=ReturnType<typeof studyColors>;
const c=clock('encode');
const cue=(id:string,phrase?:string)=>q(c,id,phrase)-9.3;
const tx=(x:number,y:number,text:React.ReactNode,size=46,fill='#28333C',anchor:'middle'|'start'|'end'='middle',weight=650)=><text x={x} y={y} fill={fill} textAnchor={anchor} fontSize={size} fontWeight={weight} fontFamily="V4Noto, sans-serif">{text}</text>;
const Trace:React.FC<{d:string;p:number;color:string;width?:number}>=({d,p,color,width=3})=><path d={d} pathLength={1} strokeDasharray={1} strokeDashoffset={1-bound(p)} stroke={color} strokeWidth={width} strokeLinecap="round" fill="none" opacity={bound(p)*.8}/>;
const point=(a:number[],b:number[],cc:number[],d:number[],p:number)=>{const u=1-p;return [u*u*u*a[0]+3*u*u*p*b[0]+3*u*p*p*cc[0]+p*p*p*d[0],u*u*u*a[1]+3*u*u*p*b[1]+3*u*p*p*cc[1]+p*p*p*d[1]];};

const Tokenizer:React.FC<{x:number;y:number;scale:number;time:number;color:Palette;opacity:number}>=({x,y,scale,time:t,color:k,opacity})=>{
 const processing=action(t,cue('encode-05'),4.3),layerShift=action(t,0,.6);
 return <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
  <ellipse cx="5" cy="160" rx="200" ry="22" fill={k.core} opacity=".10"/>
  {[2,1,0].map(i=><g key={i} transform={`translate(0 ${i*29+24*(1-layerShift)})`}>
   <path d="M-185 -46 L-16 -135 L185 -46 L16 46Z" fill={i===0?k.surface:k.soft} stroke={k.blue} strokeOpacity=".45" strokeWidth="2"/>
   <path d="M-185 -46 L16 46 V76 L-185 -15Z" fill={i===0?k.blue:k.core}/>
   <path d="M16 46 L185 -46 V-15 L16 76Z" fill={k.core}/>
   {i===0&&[0,1,2,3].map(j=><path key={j} d={`M${-100+j*37} ${-70+j*16} l72 -38`} stroke={k.blue} strokeWidth="9" strokeOpacity=".4" strokeLinecap="round"/>)}
   {i===1&&<path d={`M-160 0 L${-160+150*processing} ${66*processing}`} stroke={k.light} strokeWidth="5"/>}
  </g>)}
  {tx(0,234,'分词器',48,k.ink)}
  {tx(0,282,'Tokenizer',29,k.muted)}
 </g>;
};

const captionLines=(text:string,landscape:boolean)=>{
 if(landscape)return [text];
 const chars=Array.from(text),weight=(s:string)=>Array.from(s).reduce((a,c)=>a+(/[\u3400-\u9fff\uff00-\uffef]/.test(c)?1:.52),0);
 if(weight(text)<18)return [text];
 let cut=1,score=1e9;
 for(let i=1;i<chars.length;i++){
  if(/[a-z0-9]/i.test(chars[i-1])&&/[a-z0-9]/i.test(chars[i]))continue;
  const a=chars.slice(0,i).join(''),b=chars.slice(i).join(''),value=Math.max(weight(a),weight(b))+(/^[，。；：？！、”]/.test(b)?6:0)+(/[，。；：？！]$/.test(a)?-2:0);
  if(value<score){score=value;cut=i;}
 }
 return [chars.slice(0,cut).join(''),chars.slice(cut).join('')];
};

export const DesignStudy:React.FC<Props>=({tone='paper',texture='grid',landscape=false,audioEnabled=true})=>{
 const frame=useCurrentFrame(),{fps}=useVideoConfig(),t=frame/fps,k=studyColors(tone),w=landscape?1920:1080,h=landscape?1080:1920;
 const splitAt=cue('encode-06','切成'),caseAt=cue('encode-07'),numberAt=cue('encode-08','数字编号')-1.4,embeddingAt=cue('encode-09'),lookupAt=cue('encode-10','嵌入层')+.2;
 const embedding=action(t,embeddingAt+.13,cadence.rearrange),caseOpacity=action(t,caseAt,.38)*(1-action(t,numberAt-.45,.32));
 const words=['天冷了','，','出门','记得'],ids=[310,25,902,147],widths=landscape?[192,92,160,160]:[222,112,190,190];
 const starts=landscape?[1065,1189,1282,1406]:[354,478,571,695];
 const before=landscape?[1010,1230,1450,1670]:[200,420,650,875],after=landscape?[155,370,585,800]:before;
 const rowY=mix(landscape?510:952,landscape?555:640,embedding),idY=mix(landscape?744:1190,landscape?740:830,embedding);
 const table={x:landscape?1040:100,y:landscape?330:1000,w:landscape?770:880,h:landscape?530:475};
 const tableRow=(i:number)=>table.y+153+i*(landscape?100:88),tableHeader=table.y+64;
 const coreOpacity=1-action(t,embeddingAt,.18),coreScale=landscape?.88:1.1;
 const full=STUDY_START+t,caption=[...lesson.narration].reverse().find(b=>full>=b.start)?.text??'';
 const lines=captionLines(caption,landscape),longest=Math.max(1,...lines.map(line=>Array.from(line).reduce((n,ch)=>n+(/[\u3400-\u9fff\uff00-\uffef]/.test(ch)?1:.52),0))),font=landscape?Math.min(38,Math.floor(1680/longest)):Math.min(46,Math.floor(920/longest));
 const titleY=landscape?142:200;
 const phase=t>=embeddingAt?'按编号，查出对应的向量':t>=numberAt?'同一块文字，拿到同一个编号':t>=caseAt?'词元的长短，并不固定':t>=splitAt?'切出片段，保留先后顺序':'先把一句话，切成可处理的片段';
 return <AbsoluteFill style={{fontFamily:'V4Noto, sans-serif',color:k.ink,background:k.paper}}>
  <Fonts/>
  <StudyBackground width={w} height={h} time={t} texture={texture} tone={tone}/>
  <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{position:'absolute',inset:0,zIndex:1}}>
   <defs><filter id="study-soft-shadow" x="-20%" y="-30%" width="140%" height="180%"><feDropShadow dx="0" dy="9" stdDeviation="12" floodColor={k.core} floodOpacity=".08"/></filter></defs>
   {tx(landscape?124:540,landscape?40:76,'从模型到 Agent  /  01',landscape?21:29,k.muted,landscape?'start':'middle',500)}
   <text x={landscape?120:540} y={titleY} textAnchor={landscape?'start':'middle'} fontFamily="V4Display" fontSize={landscape?88:122} letterSpacing="5" fill={k.ink}>语言生成</text>
   <path d={landscape?'M125 165 H461':'M328 235 H750'} stroke={k.gold} strokeWidth={landscape?8:12} opacity=".32" strokeLinecap="round"/>
   {landscape&&<path d="M120 190 H1800" stroke={k.line} strokeWidth="1" opacity=".42"/>}
   {tx(landscape?1125:540,landscape?265:350,phase,landscape?40:43,k.ink)}
   <Tokenizer x={landscape?440:540} y={landscape?475:565} scale={coreScale} time={t} color={k} opacity={coreOpacity}/>

   {/* The same glyphs spread apart; they are not replaced by unrelated cards. */}
   {words.map((word,i)=>{
    const split=action(t,splitAt+i*cadence.stagger,.56),spreadX=mix(starts[i],before[i],split),x=mix(spreadX,after[i],embedding),rise=action(t,.12+i*.04,.44);
    const number=action(t,numberAt+i*.12,.46);
    return <g key={word}>
     <g transform={`translate(${x} ${rowY+22*(1-rise)})`} opacity={rise}>
      <rect x={-widths[i]/2} y="-60" width={widths[i]} height="112" rx="21" fill={k.surface} stroke={i%2?k.teal:k.blue} strokeWidth="2" opacity={split} filter="url(#study-soft-shadow)"/>
      {tx(0,20,word,landscape?55:62,k.ink)}
     </g>
     {i<3&&<Trace d={`M${mix(starts[i]+[93,31,62][i],before[i]+widths[i]/2,split)} ${rowY-77} V${rowY+70}`} p={action(t,cue('encode-05','剪刀')+i*.14,.3)*(1-split)} color={k.gold} width={5}/>}
     <g opacity={number}>
      <Trace d={`M${x} ${rowY+76} V${idY-62}`} p={number} color={k.blue} width={3}/>
      <g transform={`translate(${x} ${idY+18*(1-number)})`}>
       <rect x={-widths[i]/2} y="-50" width={widths[i]} height="100" rx="20" fill={k.core}/>
       <text x="0" y="18" fill={k.surface} fontFamily="Consolas, monospace" fontSize={landscape?49:55} fontWeight="600" textAnchor="middle">{ids[i]}</text>
      </g>
     </g>
    </g>;
   })}
   <g opacity={action(t,cue('encode-06','词元'),.3)*(1-embedding)*(landscape?1:1-action(t,numberAt,.3))}>
    {tx(landscape?1340:540,landscape?399:1048,'词元 · Token',landscape?34:38,k.teal)}
   </g>
   <g opacity={caseOpacity}>
    <rect x={landscape?850:105} y={landscape?655:1115} width={landscape?900:870} height={landscape?190:310} rx="25" fill={k.surface} stroke={k.line} strokeOpacity=".55"/>
    {tx(landscape?1300:540,landscape?703:1176,'一个字 · 几个字 · 单词的一部分',landscape?28:31,k.muted)}
    <g opacity={action(t,caseAt+.05,.35)}>{tx(landscape?1000:260,landscape?795:1280,'你',landscape?59:66,k.blue)}</g>
    <g opacity={action(t,cue('encode-07','几个字'),.3)}>{tx(landscape?1260:540,landscape?795:1280,'出门',landscape?59:66,k.teal)}</g>
    <g opacity={action(t,cue('encode-07','英文里'),.3)}>
     {['un','happy'].map((s,i)=>{const divide=action(t,cue('encode-07','英文里')+.2,.48),cx=(landscape?1545:540)+mix(i===0?-66:33,i===0?-88:51,divide);return <g key={s}>{tx(cx,landscape?792:1385,s,landscape?44:46,k.blue)}{i===0&&<Trace d={`M${(landscape?1545:540)-30} ${landscape?743:1335} V${landscape?810:1400}`} p={divide} color={k.gold} width={4}/>}</g>;})}
    </g>
   </g>

   <g opacity={action(t,embeddingAt+.62,.36)}>
    <g transform={`translate(0 ${16*(1-embedding)})`}>
     <rect x={landscape?120:180} y={landscape?310:435} width={landscape?715:720} height="76" rx="38" fill={k.surface} stroke={k.blue} strokeOpacity=".35"/>
     {tx(landscape?477:540,landscape?360:487,'切分与编号 · 已完成',landscape?32:35,k.blue)}
    </g>
    <rect x={table.x} y={table.y} width={table.w} height={table.h} rx="30" fill={k.surface} stroke={k.teal} strokeWidth="2" filter="url(#study-soft-shadow)"/>
    {tx(table.x+table.w/2,tableHeader,'嵌入层 · 按编号查表',landscape?41:43,k.teal)}
    <path d={`M${table.x+35} ${table.y+94} H${table.x+table.w-35}`} stroke={k.line} strokeOpacity=".45"/>
    {ids.map((id,i)=>{
     const at=lookupAt+i*.88,p=action(t,at,cadence.lookup),arrived=action(t,at+.45,.23),yy=tableRow(i),active=t>=at&&t<at+.88;
     const xx=table.x+89,vectorX=table.x+(landscape?180:195),vectorWidth=table.w-(landscape?218:235),sourceX=after[i];
     const control1=[sourceX,idY+(landscape?170:155)],control2=[table.x+(landscape?20:55),landscape?idY+170:yy-90];
     const dot=point([sourceX,idY+56],control1,control2,[xx,yy-10],p);
     return <g key={id}>
      <rect x={table.x+16} y={yy-44} width={table.w-32} height="72" rx="13" fill={k.teal} opacity={active?.1:arrived*.035}/>
      <text x={xx} y={yy+10} fontSize={landscape?37:39} fill={arrived>.8?k.teal:k.muted} fontFamily="Consolas, monospace" textAnchor="middle">{id}</text>
      {Array.from({length:12},(_,j)=>{const bar=action(t,at+.33+j*.015,.25),height=24+((i*19+j*13)%37);return <rect key={j} x={vectorX+j*vectorWidth/12} y={yy-height*.5} width={vectorWidth/12-9} height={height*bar} rx="5" fill={j%3===0?k.blue:k.teal} opacity={.48+((i+j*3)%5)*.1}/>;})}
      {active&&<>
       <Trace d={`M${sourceX} ${idY+56} C${control1} ${control2} ${xx} ${yy-10}`} p={p} color={k.teal} width={3}/>
       {p<1&&<g transform={`translate(${dot[0]} ${dot[1]})`}><rect x="-49" y="-28" width="98" height="56" rx="13" fill={k.core}/><text x="0" y="12" fontSize="31" fontFamily="Consolas, monospace" fill={k.surface} textAnchor="middle">{id}</text></g>}
      </>}
     </g>;
    })}
    <g opacity={action(t,cue('encode-10','词向量'),.33)}>{tx(landscape?1430:540,landscape?915:1547,'词向量 = 一组用于计算的数',landscape?34:37,k.teal)}</g>
   </g>
   {tx(landscape?960:540,landscape?947:1600,'分块、编号与向量为教学示意',landscape?23:26,k.muted,'middle',500)}
   {lines.map((line,i)=>tx(w/2,(landscape?1015:1730)+i*(landscape?50:65),line,font,k.ink,'middle',650))}
  </svg>
  {audioEnabled&&<Audio src={staticFile('design-study/voice-62.98-98.42.wav')} endAt={Math.round(STUDY_DURATION*fps)}/>}
 </AbsoluteFill>;
};
