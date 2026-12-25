import React from 'react';
import {DesktopChat,MailEditor} from './Apps';
import {mark,Word,Pointer,blue,ink,muted,ease,clamp} from './kit';
import type {ChatSpec} from '../studio/Chat';
import {roseCode} from '../studio/Results';

function petals(n:number,p:number){
 const points=[];
 for(let i=0;i<=Math.floor(p*480);i++){
  const a=i*Math.PI/480,r=213*Math.cos(n*a);
  points.push((i?'L':'M')+r*Math.cos(a)+' '+r*Math.sin(a));
 }
 return points.join(' ');
}
export const ChatOutput:React.FC<{chat:ChatSpec;time:number;times:number[]}>=({chat,time,times})=>{
 const [start,send,response,open=Infinity,change=Infinity]=times;
 const slide=ease((time-open)/.4),after=time-change,changed=ease(after/.35);
 const panel=chat.panel;
 const click=Math.sin(Math.PI*clamp((after+.11)/.23));
 const ready=ease((time-response-.88)/.27);
 const address=panel?.kind==='mail';
 const n=panel?.kind==='rose'?(after<0?panel.before:panel.after):3;
 return <g>
  {slide<1&&<g opacity={1-slide} transform={mark(-295*slide,0)}>
   <DesktopChat chat={chat} time={time} start={start} send={send} reply={response} leave={open}/>
   {panel&&<g opacity={ready}>
    <rect x={1046} y={336} width={516} height={94} rx={47} fill="#e5f1ff"/>
    <Word x={1304} y={400} size={50} c={blue}>{chat.action}　↗</Word>
    <g opacity={ease((time-open+.42)/.23)}><Pointer x={1484} y={374} down={Math.sin(Math.PI*clamp((time-open+.12)/.24))}/></g>
   </g>}
  </g>}
  {panel&&slide>0&&<g opacity={slide} transform={mark(196*(1-slide),0)} data-cover-unit="result">
   {address?<g>
    {after<.42&&<MailEditor spec={{to:panel.recipient,subject:panel.subject,body:panel.body,reply:chat.reply}} c={after+1.08}/>}
    <g opacity={changed}><Word x={900} y={275} size={64}>{panel.subject}</Word>
     <Word x={900} y={407} size={75} c="#008165">{chat.followup}</Word></g>
   </g>:<g>
    <rect x={81} y={-9} width={1638} height={712} rx={39} fill="white" stroke="#c1ccdd" strokeWidth={2} style={{filter:'drop-shadow(0 17px 21px #152a4920)'}}/>
    <Word x={182} y={87} size={52} align="start">{panel.kind==='rose'?'函数预览':panel.title}</Word>
    {panel.kind==='rose'?<>
     <rect x={132} y={151} width={917} height={504} rx={26} fill="#132030"/>
     {roseCode(n).map((s,i)=><Word x={178} y={255+104*i} size={52} c={i?'#e0eaff':'#ffbd71'} align="start" key={i} mono>{s}</Word>)}
     <path d={petals(n,clamp((after<0?time-open:after)/1.27))} fill="none" stroke={blue} strokeWidth={9} strokeLinecap="round" transform="translate(1357 402)"/>
    </>:<>
     <Word x={182} y={205} size={50} c={muted} align="start">{changed?panel.after:panel.before}</Word>
     {panel.rows.map(([label,first,last],i)=><g key={i} transform={mark(160,259+i*102)}>
      <path d="M0 0H1470" stroke="#e5e8ee" strokeWidth={2}/>
      <Word x={17} y={66} size={48} align="start">{label}</Word>
      <Word x={1403} y={66} align="end" size={50} c={changed?blue:ink}>{changed?last:first}</Word>
     </g>)}
    </>}
    <rect x={987} y={16} width={670} height={100} rx={50} fill={changed?'#008165':blue}/>
    <Word x={1322} y={83} size={48} c="white">{changed?chat.followup:chat.changeLabel}</Word>
    <g opacity={ease((after+.47)/.24)*(1-changed)}><Pointer x={1530} y={79} down={click}/></g>
   </g>}
  </g>}
 </g>;
};
