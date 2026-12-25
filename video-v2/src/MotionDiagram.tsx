import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';
import type {StoryBeat} from './StoryBeats';
import {CAPTION_FONT_FAMILY} from './fonts';

export type Diagram={style:'flow'|'keys'|'compare';bars?:{name:string;value:string;ratio:number}[]};
type Labels=Extract<StoryBeat,{kind:'labels'}>;
const ink='#101f40';
const colors=['#325cf5','#7442ed','#007c78'];
const ramp=(t:number,d:number)=>interpolate(t,[0,d],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.18,.76,.18,1)});
const fit=(s:string,w:number,limit=52)=>Math.min(limit,Math.floor(w/[...s].reduce((n,c)=>n+(/[ -~]/.test(c)&&!/[MW@%]/.test(c)?.7:1),0)));
const glyph=(s:string)=>/键|Esc|Cmd|Ctrl/i.test(s)?'key':/语音|音频|说话|听|录音/.test(s)?'mic':/鼠标|点击|选中|指针/.test(s)?'pointer':/看|屏幕|画面|窗口/.test(s)?'screen':/文件|代码|脚本|文档/.test(s)?'doc':'layers';
const SymbolMark:React.FC<{text:string;age:number;index:number}>=({text,age,index})=>{
  const kind=glyph(text),c=colors[index],t=age/1000,p=ramp(age,385);
  const tap=Math.pow(Math.max(0,Math.sin((age-130)*.023)),3)*(age<580?1:0);
  return <svg width="160" height="148" viewBox="0 0 160 148" fill="none" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" stroke={c} style={{overflow:'visible'}}>
    {kind==='screen'?<>
      <rect x="16" y="22" width="128" height="88" rx="14" fill="#eaf3ff"/><path d="M80 110v16m-26 0h52"/>
      <rect x="29" y="36" width="102" height="60" rx="6" fill={c} stroke="none"/>
      <path d="M42 79l25-23 18 15 21-19 15 13" stroke="white" strokeWidth={4} pathLength={1} strokeDasharray={1} strokeDashoffset={1-p}/>
      <path d="M33 39h94" transform={'translate(0 '+(52*(.5-.5*Math.cos(t*5)))+')'} stroke="#7efbf5" strokeWidth={3}/>
    </>:kind==='pointer'?<g transform={'translate('+(1-p)*-22+' '+((1-p)*22+tap*7)+')'}>
      <circle cx="49" cy="39" r={10+35*p} opacity={1-p} strokeWidth={4}/>
      <path d="M44 29l88 59-40 4-15 38Z" fill={c} stroke="white" strokeWidth={5} style={{filter:'drop-shadow(0 6px 5px #4830bd44)'}}/>
      <path d="M44 9V0M23 19l-9-8m6 32H8" strokeWidth={5}/>
    </g>:kind==='key'?<>
      <rect x="16" y="41" width="128" height="82" rx="18" fill={c}/>
      <g transform={'translate(0 '+(tap*10)+')'}><rect x="16" y="28" width="128" height="81" rx="16" fill="white"/>
      {/Esc/i.test(text)?<text x="80" y="81" fontWeight={800} textAnchor="middle" fontSize={34} stroke="none" fill={c}>Esc</text>:
        Array.from({length:11},(_,i)=><rect key={i} x={30+i%5*21} y={44+Math.floor(i/5)*19} width={i===10?99:14} height="11" rx="3" fill={c} opacity={i===Math.floor(t*12)%10?.28:1} stroke="none"/>)}</g>
    </>:kind==='mic'?Array.from({length:11},(_,i)=>{
      const h=6+46*Math.sin((i+1)*Math.PI/12)*(.6+.4*Math.cos(t*12+i*1.4));
      return <path key={i} d={'M'+(14+i*13)+' '+(73-h)+'v'+(2*h)} strokeWidth={8}/>;
    }):kind==='doc'?<><path fill="white" d="M39 17h55l27 27v84H39zM94 17v27h27"/><path d="M56 65h46M56 85h26M56 105h38"/></>:
    [2,1,0].map(i=><path key={i} transform={'translate(0 '+(i*(12+14*p)+3*Math.sin(t*3+i))+')'} d="M18 47L80 16l62 31-62 31Z" stroke="white" strokeWidth={4} fill={c} fillOpacity={1-.2*i}/>)}
  </svg>;
};

const glass:React.CSSProperties={background:'linear-gradient(145deg,#ffffff,#ffffffde)',border:'2px solid #ffffff',boxShadow:'0 20px 42px #303f7920,0 3px 6px #21327412,inset 0 -4px 10px #31477b08'};
export const MotionDiagram:React.FC<{beat:Labels;frame:number;fps:number}>=({beat,frame,fps})=>{
  const {style,bars}=beat.diagram!, flow=style==='flow', keys=style==='keys';
  const ms=(f:number)=>f*1000/fps, age=ms(frame-beat.startFrame);
  const exit=ramp(ms(beat.endFrame-frame),170), count=beat.labels.length;
  const stride=count===3?278:384;
  return <AbsoluteFill style={{fontFamily:CAPTION_FONT_FAMILY,color:ink,overflow:'hidden',opacity:ramp(age+35,180)*exit,
    background:'radial-gradient(ellipse at 85% 12%,#dddfff,transparent 59%),radial-gradient(ellipse at 10% 87%,#c9eeff,transparent 57%),#f3f7ff'}}>
    <AbsoluteFill style={{backgroundImage:'radial-gradient(#5663a420 1.6px,transparent 1.8px)',backgroundSize:'29px 29px'}}/>
    <div style={{position:'absolute',inset:0,transform:'translateY('+(1-exit)*-18+'px)'}}>
      {beat.labels.map(({frame:start,text},i)=>{
        const a=ms(frame-start),p=ramp(a+25,310), c=colors[i];
        const x=506+(i-(count-1)/2)*stride;
        const active=i===count-1||frame<beat.labels[i+1].frame;
        const y=405+(i-(count-1)/2)*(keys?181:184);
        const bar=bars?.[i];
        if(a<0)return null;
        const base:React.CSSProperties={position:'absolute',opacity:p,display:'flex',alignItems:'center',boxSizing:'border-box',transform:'translateY('+((1-p)*32)+'px) scale('+(1-.09*(1-p))+')'};
        if(flow)return <React.Fragment key={i}>
          {i>0 && <div style={{position:'absolute',top:402,left:x-stride+108,width:stride-216,height:6,background:'#abbcec'}}>
            <div style={{width:p*100+'%',height:6,background:c}}/><div style={{position:'absolute',top:-5,left:p*(stride-216)-7,width:16,height:16,background:c,borderRadius:'50%',boxShadow:'0 0 22px '+c}}/>
          </div>}
          <div style={{...base,...glass,left:x-115,top:244,width:230,height:322,borderRadius:42,flexDirection:'column',justifyContent:'center',gap:13}}>
            <SymbolMark text={text} age={a} index={i}/>
            <div style={{width:196,textAlign:'center',wordBreak:'break-all',fontSize:Math.max(31,fit(text,190,48)),lineHeight:1.16,fontWeight:900}}>{text}</div>
          </div>
        </React.Fragment>;
        if(keys)return <div key={i} style={{...base,...glass,left:145,top:y-76,width:790,height:152,borderRadius:34,padding:'0 36px',gap:28,background:active?'linear-gradient(110deg,#172952,#26365f)':glass.background}}>
          <div style={{display:'flex',transform:'scale(.7)',width:150,justifyContent:'center',background:'#f0f6ff',borderRadius:36}}><SymbolMark text={text} age={a} index={i}/></div>
          <span style={{fontWeight:900,fontSize:fit(text,435,55),whiteSpace:'nowrap',color:active?'white':ink}}>{text}</span>
          <svg width={48} height={48} viewBox="0 0 48 48" style={{marginLeft:'auto'}}><path d="M8 24l11 11L40 13" stroke={active?'#74f6cf':c} pathLength={1} strokeDasharray={1} strokeDashoffset={1-ramp(a-180,200)} strokeLinecap="round" fill="none" strokeWidth={6}/></svg>
        </div>;
        if(!bar)return null;
        return <div key={i} style={{...base,...glass,left:96,width:816,top:y-77,height:154,borderRadius:30,padding:'0 38px 30px',justifyContent:'space-between',fontWeight:900}}>
          <span style={{fontSize:fit(bar.name,412)}}>{bar.name}</span><span style={{fontSize:fit(bar.value,335,62),color:c}}>{bar.value}</span>
          <div style={{position:'absolute',bottom:25,left:38,right:38,height:17,borderRadius:10,background:'#e7edf9'}}><div style={{height:'100%',width:100*bar.ratio*ramp(a,510)+'%',borderRadius:10,background:c}}/></div>
        </div>;
      })}
    </div>
  </AbsoluteFill>;
};
