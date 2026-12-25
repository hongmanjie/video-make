import {ChatOutput} from '../director/ChatOutput';
import React from 'react';
import {Definitions,MacWindow,Pointer,Type,Spark,blue,grey,ease,mix,out,ramp,textWidth} from './Kit';
import {ResultPane,roseCode} from './Results';
import type {Result} from './Results';

export type ChatSpec={
 model:string; prompt:string; reply:string; highlight?:string;
 panel?:Result; action?:string; changeLabel?:string; followup?:string;
};
type Props={closeUp?:boolean;time:number;motionCues:{at:number;beatId:string}[];chat?:ChatSpec};
const letters=(s:string,p:number)=>Array.from(s).slice(0,Math.floor(Array.from(s).length*p)).join('');
export const MacChat:React.FC<Props>=({time:t,motionCues,chat,closeUp})=>{
 if(!chat)throw Error('mac-chat needs scene.chat');
 const {model,prompt,reply,panel,highlight}=chat;
 const [start,send,response,open=Infinity,change=Infinity]=motionCues.map(c=>c.at);
 if(closeUp)return <ChatOutput chat={chat} time={t} times={motionCues.map(c=>c.at)}/>;
 const typed=letters(prompt,ramp(t,start,(send-start)*.83));
 const sent=out(ramp(t,send,Math.min(.45,(response-send)*.9)));
 const stream=ramp(t,response,Math.min(1.45,(open-response)*.52));
 const answer=letters(reply,stream);
 const age=t-open,delta=t-change;
 const split=panel?ease(ramp(age,0,.67)):0;
 const w=mix(1260,880,split),left=mix(270,24,split);
 const cardW=Math.max(170,Math.min(w-125,textWidth(prompt)*34+62)),right=w-51;
 const click=ramp(t,send,.33),next=ramp(t,open,.34),last=ramp(t,change,.34);
 const travel=ease(ramp(t,send-(send-start)*.42,(send-start)*.4));
 const toAction=ease(ramp(t,open-.57,.55)),toChange=ease(ramp(t,change-.55,.54));
 const code=panel?.kind==='rose';
 const pointerX=mix(mix(mix(w*.62,w-90,travel),343,toAction),370,toChange);
 const pointerY=mix(mix(mix(470,552,travel),code?460:433,toAction),547,toChange);
 
 const mark=highlight?reply.indexOf(highlight):-1;
 const measured=mark<0?0:textWidth(reply.slice(0,mark))*34;
 const codeLines=code?roseCode(delta<0?panel.before:panel.after):[];
 const showNext=delta>=0;
 const toolY=code?451:421;
 const welcome=1-ease(ramp(t,send,.21));
 return <g>
  <Definitions/>
  <g transform={`translate(${left} 35)`} data-cover-unit="chat">
   <MacWindow w={w} title={model}>
    {welcome>0&&<g opacity={welcome} transform={`translate(${w/2} ${260-14*(1-welcome)})`}>
     <g transform={`translate(0 ${-9*Math.sin((t-start)*2.2)}) scale(1.48)`}><Spark x={-25.5} y={-32}/></g>
     <Type x={0} y={105} center weight={670} size={42}>有什么可以帮你？</Type>
    </g>}
    <g transform={`translate(${right-cardW} ${mix(470,110,sent)})`} opacity={Math.min(1,sent*3)}>
     <rect width={cardW} height={76} rx={32} fill="#e3efff"/>
     <Type x={cardW/2} y={50} center size={34}>{prompt}</Type>
    </g>
    <g opacity={ease(ramp(t,send+.14,.23))}>
     <Spark x={45} y={219}/>
     {t<response?<g>{[0,1,2].map(i=><circle key={i} cx={129+25*i} cy={247+4*Math.sin(10*t-i*1.4)} r={6.8} fill="#6b88ad"/>)}</g>:<>
      {mark>=0&&<rect x={116+measured} y={215} width={(textWidth(highlight!)*34+9)*ease(ramp(stream,.78,.22))} height={53} rx={8} fill="#b4f1df"/>}
      <Type x={120} y={255} size={34} weight={580}>{answer}<tspan opacity={Number(stream<1)} fill={blue}>▍</tspan></Type>
     </>}
    </g>
    {code&&<g transform="translate(116 270)" opacity={ease(ramp(stream,.15,.35))}>
     <rect width={w-175} height={146} rx={19} fill="#172237"/>
     {showNext&&<rect x="15" y="7" width="213" height="31" rx="6" fill="#2c6ec6" opacity={.86*(1-ramp(delta,.8,.8))}/>}
     {codeLines.map((line,i)=><Type key={i} x={24} y={32+i*32} mono size={26} color={i===0?'#9ee9ff':'#e5eafa'}>{letters(line,ramp(t,response+.31+i*.23,.3))}</Type>)}
    </g>}
    {!panel&&stream>=1&&<g transform="translate(124 303)" fill="none" stroke="#71819c" strokeWidth="3.2" strokeLinejoin="round">
     <rect x="6" y="6" width="24" height="26" rx="5"/><path d="M1 25H-2V-3H21V0 M58 17L67 26L86 4"/>
    </g>}
    {panel&&<g transform={`translate(117 ${toolY-21})`} opacity={ease(ramp(stream,.54,.34))}>
     {!code&&<g transform="translate(0 -82)">
      <path d="M4 16l-11 10 11 10M21 16l11 10-11 10" transform="translate(9)" fill="none" stroke="#7586a1" strokeWidth="3" strokeLinecap="round"/>
      <Type x={62} y={36} size={27} color={grey} mono>{panel.kind==='mail'?(delta>=.8?'send_mail()  →  accepted':'save_draft()  →  saved'):'inspect()'}</Type>
     </g>}
     <g transform={`translate(141 30) scale(${1-.06*Math.sin(Math.PI*next)}) translate(-141 -30)`}>
      <rect width={282} height={60} rx={20} fill={age>=0?'#e7effb':'#e4eeff'}/>
      <Type x={141} y={41} center size={27} color={blue} weight={650}>{chat.action}　↗</Type>
     </g>
    </g>}
    <g transform="translate(40 500)">
     <rect width={w-80} height={95} rx={36} fill="white" stroke={t<send?'#408bfa':'#d8e1ee'} strokeWidth={t<send?3:2}/>
     <path d="M28 48H57M42.5 33V63" stroke="#637087" strokeWidth="4" strokeLinecap="round"/>
     <Type x={85} y={59} size={32} color={t<send?'#142641':'#78889c'}>{t<send?typed:(chat.changeLabel&&age>.8?'':'发送消息')}{t<send&&<tspan fill={blue}>│</tspan>}</Type>
     <circle cx={w-128} cy={48} r={32-3*Math.sin(Math.PI*click)} fill={t>=start&&t<send+.2?blue:'#c7d2e0'}/>
     <path transform={`translate(${w-128} 48)`} d="M0 15V-14M-12 -2L0 -14L12 -2" stroke="white" strokeWidth="4.5" strokeLinecap="round" strokeLinejoin="round" fill="none"/>
     {chat.changeLabel&&<g opacity={ease(ramp(age,.8,.35))}>
      <rect x={72} y={12} width={345} height={71} rx={25} fill={showNext?'#d7f5e9':'#1266ed'}/>
      <Type x={244} y={59} center color={showNext?'#046654':'white'} size={29} weight={660}>{showNext?chat.followup:chat.changeLabel}</Type>
     </g>}
    </g>
   </MacWindow>
   <Pointer x={pointerX} y={pointerY} press={t>=change?last:t>=open?next:click} opacity={1-ramp(t,(Number.isFinite(change)?change:Number.isFinite(open)?open:response)+.38,.4)}/>
  </g>
  {panel&&split>0&&<g data-cover-unit="result" opacity={Math.min(1,split*2)} transform={`translate(${mix(1160,966,split)} ${mix(85,35,split)}) scale(${mix(.86,1,split)})`}>
   <ResultPane data={panel} age={age} change={delta}/>
  </g>}
 </g>;
};
