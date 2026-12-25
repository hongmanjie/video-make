import React from 'react';
import {AbsoluteFill,Easing,interpolate} from 'remotion';
import {CAPTION_FONT_FAMILY} from './fonts';
import type {StoryBeat} from './StoryBeats';

type Beat=Extract<StoryBeat,{kind:'labels'}>;
const blue='#2364ec',ink='#151c2b';
const ease=(ms:number,duration=270)=>interpolate(ms,[0,duration],[0,1],{
  easing:Easing.bezier(.19,.85,.25,1),extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const fit=(s:string,w:number,max:number)=>Math.min(max,Math.floor(w/[...s].reduce((n,c)=>n+(/[ -~]/.test(c)&&!/[WM@%]/.test(c)?.7:1),0)));
const center:React.CSSProperties={display:'flex',alignItems:'center',justifyContent:'center'};
const sheet:React.CSSProperties={background:'linear-gradient(140deg,#fff,#fcfdff)',border:'1.6px solid #cbd4e1',
  boxShadow:'0 24px 52px -14px #25416c36,0 5px 12px #1b3c6910,inset 0 2px white',boxSizing:'border-box',borderRadius:39};
const floating:React.CSSProperties={...center,...sheet,position:'absolute',borderRadius:80,boxShadow:'0 10px 26px #2037681b,inset 0 3px #fff'};
const Toolbar:React.FC<{title:string}>=({title})=>
  <div style={{...center,height:95,position:'relative',background:'linear-gradient(#f9fafc,#edf1f6)',borderBottom:'2px solid #dce2eb'}}>
    <div style={{display:'flex',gap:12,position:'absolute',left:32}}>{['#ff6059','#ffbd43','#2ac741'].map(c=>
      <span key={c} style={{width:21,height:21,borderRadius:22,background:c,boxShadow:'inset 0 0 2px #24242d66'}}/>)}</div>
    <span style={{fontSize:36,fontWeight:800,letterSpacing:1}}>{title}</span>
    <svg width="68" height="38" viewBox="0 0 68 38" style={{position:'absolute',right:55}}>
      {[15,34,53].map(x=><circle key={x} cx={x} cy={19} r={4.4} fill="#8b97aa"/>)}
    </svg>
  </div>;

const Cursor:React.FC<{x:number;y:number;tap:number}>=({x,y,tap})=>
 <svg width="82" height="94" viewBox="0 0 82 94" style={{position:'absolute',left:x,top:y,overflow:'visible',
   transform:'scale('+(1-.15*tap)+')',transformOrigin:'8px 8px',filter:'drop-shadow(0 5px 5px #11264955)'}}>
   <circle cx={9} cy={9} r={40-20*tap} opacity={tap*.8} stroke="#61a5ff" strokeWidth={5} fill="none"/>
   <path d="M8 13Q6 4 15 8L70 43Q79 50 68 53L43 56 32 79Q26 90 22 78Z" strokeWidth={6} strokeLinejoin="round" stroke="white" fill="#10121a"/>
 </svg>;

const Wave:React.FC<{ms:number;light?:boolean}>=({ms,light})=>
  <svg width="84" height="58" viewBox="0 0 84 58">
    {Array.from({length:13},(_,i)=>{
      const h=3+Math.sin(Math.PI*(i+1)/14)*(12+10*Math.sin(ms*.012+i*1.7));
      return <path key={i} d={'M'+(6+6*i)+' '+(29-h)+'v'+(2*h)} stroke={light?'white':blue} strokeWidth="4" strokeLinecap="round"/>;
    })}
  </svg>;

const icon=(s:string)=>/键|Esc|Ctrl|Cmd/i.test(s)?'keys':/语音|音频|录音|说话/.test(s)?'voice':
  /鼠标|点击|选择/.test(s)?'mouse':/屏幕|画面|窗口/.test(s)?'screen':/代码|测试|脚本/.test(s)?'code':'file';
const Icon:React.FC<{text:string;ms:number;lit:boolean}>=({text,ms,lit})=>{
  const type=icon(text);
  if(type==='voice')return <Wave ms={ms} light={lit}/>;
  return <svg width="84" height="76" viewBox="0 0 84 76" stroke={lit?'#fff':blue} fill="none" strokeWidth="4.5" strokeLinecap="round" strokeLinejoin="round">
    {type==='screen'?<><rect x="7" y="11" width="70" height="44" rx="7"/><path d="M42 55v10m-14 0h28"/>
      <path d="M18 23h48" transform={'translate(0 '+(10-10*Math.cos(ms*.01))+')'} opacity=".7"/></>:
     type==='mouse'?<><path d="M23 14L68 43 46 46 36 65Z" fill="currentColor"/><path d="M9 24l-5 2M12 10L7 6M31 5l2-4"/></>:
     type==='keys'?<><rect x="4" y="15" width="76" height="47" rx="9"/>{[0,1,2,3,4,5,6,7,8,9].map(i=>
       <path key={i} d={'M'+(15+i%5*13)+' '+(27+Math.floor(i/5)*11)+'h2'} opacity={i===Math.floor(ms/76)%10?.25:1}/>)}<path d="M26 50h32"/></>:
     type==='code'?<path d="M25 22L7 38l18 16m35-32 17 16-17 16M48 12L36 64"/>:
     <><path d="M20 7h30l15 16v45H20Z M49 8v17h15M31 38h22M31 50h16"/></>}
  </svg>;
};

const Cloud:React.FC<{ms:number}>=({ms})=>
 <svg width="380" height="196" viewBox="0 0 380 196" style={{position:'absolute',top:23,left:350,overflow:'visible',filter:'drop-shadow(0 9px 10px #263e7614)'}}>
   <path fill="white" stroke="#d1dbe8" strokeWidth={2} d="M78 180a60 60 0 0 1 2-120Q91 60 101 63C132-13 239-18 277 59Q310 49 326 82A51 51 0 0 1 304 180Z"/>
   <g transform={'translate(191 100) rotate('+ms*.025+')'}>
     {Array.from({length:6},(_,i)=><ellipse key={i} rx={18} ry={30} cx="0" cy="-22" fill="none"
       transform={'rotate('+i*60+')'} stroke={['#1755dc','#3d75ff','#37a5fa','#29b9ef','#595ce3','#394ac8'][i]} opacity=".94" strokeWidth={5.5}/>)}
   </g>
 </svg>;

export const MacDiagram:React.FC<{beat:Beat;frame:number;fps:number}>=({beat,frame,fps})=>{
 const {style,bars}=beat.diagram!,flow=style==='flow',keys=style==='keys';
 const labels=beat.labels,n=labels.length;
 const time=(f:number)=>1000*(frame-f)/fps;
 const t=time(beat.startFrame),age=labels.map(l=>time(l.frame));
 const active=Math.max(0,age.filter(a=>a>=0).length-1),a=age[active];
 const enter=ease(t+32,235),leave=ease(-time(beat.endFrame),165);
 const select=age.slice(1).reduce((sum,v)=>sum+ease(v,235),0);
 const step=flow?(n===2?322:248):keys?137:150;
 const point=(i:number)=>540+(i-(n-1)/2)*step;
 const tap=Math.exp(-Math.pow((a-155)/65,2));
 const winTop=flow?326:keys?161:Math.round((810-149-n*step)/2);
 const winH=flow?406:149+n*step;
 const current=labels[active].text;
 const typed=[...current].slice(0,Math.max(0,Math.ceil((a+25)/165*[...current].length))).join('');
 const doubleEsc=keys && /(?:两下|两次|双击|连按).*esc/i.test(current);
 const keyDown=Math.max(tap,doubleEsc?Math.exp(-Math.pow((a-354)/50,2)):0);
 return <AbsoluteFill style={{overflow:'hidden',fontFamily:CAPTION_FONT_FAMILY,color:ink,fontWeight:750,opacity:enter*leave,
    background:'radial-gradient(ellipse at 50% 46%,#ffffff 5%,#f5f9ff 78%)'}}>
   <AbsoluteFill style={{transform:'translateY('+((1-enter)*36-(1-leave)*12)+'px)'}}>
    {flow && <>
     <svg width={1080} height={420} style={{position:'absolute',left:0,top:0}}>
      {['M420 138C245 138 209 327 379 377','M661 138C835 138 871 327 701 377'].map((d,i)=><g key={i} fill="none" strokeLinecap="round">
       <path d={d} stroke="#ccd9e9" strokeWidth={4}/><path d={d} stroke="#3076fa" strokeWidth={7} pathLength={1}
        strokeDasharray=".18 .82" strokeDashoffset={(i?-1:1)*t/1020}/>
      </g>)}
     </svg>
     <Cloud ms={t}/>
     <div style={{...floating,top:217,left:'50%',transform:'translateX(-50%) scale('+(1-.06*(1-ease(a)))+')',
       color:'#5141b8',background:'#efedff',borderColor:'#dedbfc',padding:'7px 29px 11px',fontFamily:'Consolas,'+CAPTION_FONT_FAMILY,
       whiteSpace:'nowrap',minWidth:184,fontSize:fit(current,410,37)}}>{typed}<span style={{height:36,width:4,background:'#6257c0',marginLeft:6,opacity:.55+.4*Math.sin(a/100)}}/></div>
    </>}
    {keys && <div style={{...floating,top:30,left:382,width:316,height:96,gap:16}}>
      <Wave ms={t}/><span style={{fontSize:34}}>操作演示</span>
    </div>}
    <div style={{...sheet,position:'absolute',overflow:'hidden',left:100,width:880,top:winTop,height:winH}}>
      <Toolbar title={flow?'操作流程':keys?'控制方式':'数据对比'}/>
      {labels.map(({text},i)=>age[i]<0 && <div key={i} style={{position:'absolute',opacity:.65}}>
        {flow?<div style={{position:'absolute',left:point(i)-164,top:44,width:125,height:112,borderRadius:30,
          background:'#f4f7fb',border:'2px dashed #d4dfed',...center}}>
          <div style={{width:17,height:17,borderRadius:40,background:'#d0dced'}}/>
        </div>:keys?<div style={{position:'absolute',top:25+step*i,left:52,height:125,display:'flex',alignItems:'center',gap:27}}>
          <div style={{width:78,height:66,borderRadius:20,background:'#e8eef7'}}/>
          <div style={{width:Math.min(360,68+text.length*36),height:25,borderRadius:25,background:'#e8eef7'}}/>
        </div>:<div style={{position:'absolute',top:115+step*i,left:59,width:686,height:24,borderRadius:20,background:'#e8edf5'}}/>}
      </div>)}
      {flow && labels.map(({text},i)=>{
        const p=ease(age[i]+25),on=i===active;
        return <div key={i} style={{...center,position:'absolute',left:point(i)-100-114,top:141,width:228,flexDirection:'column',gap:17,
          opacity:p,transform:'translateY('+((1-p)*15)+'px)'}}>
          <div style={{...center,width:128,height:116,borderRadius:30,color:on?'#fff':blue,
            transform:'scale('+(on?1-tap*.08:.92)+')',
            background:on?'linear-gradient(#518cff,#1754dc)':'#edf3ff',
            boxShadow:on?'0 10px 19px #2863e239,inset 0 2px #ffffff59,inset 0 -3px #1637a52e':'inset 0 0 0 2px #dce9ff'}}>
            <Icon text={text} ms={age[i]} lit={on}/>
          </div>
          <span style={{fontSize:Math.max(30,fit(text,198,44)),width:200,lineHeight:1.16,textAlign:'center',wordBreak:'break-all'}}>{text}</span>
        </div>;
      })}
      {keys && <div style={{background:'linear-gradient(105deg,#2465eb,#357cff)',borderRadius:25,position:'absolute',
        left:27,right:27,top:122+select*step,height:step-9,boxShadow:'0 6px 14px #1853e627'}}/>}
      {!flow && labels.map(({text},i)=>{
        const p=ease(age[i]+28),on=Math.abs(select-i)<.48,bar=bars?.[i];
        return <div key={i} style={{position:'absolute',left:54,right:62,top:122+i*step,height:step-10,display:'flex',alignItems:'center',opacity:p,
          transform:'translateX('+((1-p)*-20)+'px)',gap:26,color:keys&&on?'white':ink}}>
         {keys?<><Icon text={text} ms={age[i]} lit={on}/>
          <span style={{fontSize:fit(text,429,47),whiteSpace:'nowrap'}}>{text}</span>
          {/esc/i.test(text)?<div style={{...center,position:'absolute',right:94,width:103,height:66,background:'#fff',color:ink,fontSize:34,borderRadius:16,
             transform:'translateY('+(7*(i===active?keyDown:0))+'px)',boxShadow:'0 6px #adbbd6,0 10px 11px #1a3b6d30'}}>esc</div>:null}
         </>:bar?<><div style={{position:'absolute',left:5,top:2,width:686,display:'flex',alignItems:'baseline',justifyContent:'space-between'}}>
           <span style={{fontSize:fit(bar.name,368,45)}}>{bar.name}</span>
           <span style={{fontSize:fit(bar.value,289,52),color:blue,fontVariantNumeric:'tabular-nums'}}>{bar.value}</span></div>
           <div style={{position:'absolute',left:5,top:90,width:686,height:24,borderRadius:18,background:'#e8edf5',boxShadow:'inset 0 2px 3px #45628912'}}>
            <div style={{height:'100%',width:100*bar.ratio*ease(age[i],545)+'%',background:'linear-gradient(90deg,#235ae2,#44a6ff)',borderRadius:18,boxShadow:'inset 0 2px #ffffff66'}}/>
           </div></>:null}
        </div>;
      })}
    </div>
    {flow && <Cursor x={point(select)+36} y={winTop+184-16*Math.abs(Math.sin(select*Math.PI))} tap={tap}/>}
    {keys && <Cursor x={801-20*Math.sin(select*Math.PI)} y={winTop+194+step*select} tap={keyDown}/>}
   </AbsoluteFill>
 </AbsoluteFill>;
};
