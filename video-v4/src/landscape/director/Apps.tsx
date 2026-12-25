import React from 'react';
import {Word,Pointer,mark,ink,muted,mix,ease,clamp} from './kit';
import type {ChatSpec} from '../studio/Chat';
import type {Shot} from './kit';

const tint='#087afe',black='#16171b';
const glyphs={
 side:'M3 4h18v16H3z M9 4v16',
 plus:'M12 4v16M4 12h16',
 share:'M7 10H4v11h16V10h-3M12 15V2M7 7l5-5 5 5',
 compose:'M12 4H4v16h16V12M10 11l9-9 3 3-9 9-4 1Z',
 mic:'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0ZM5 11a7 7 0 0 0 14 0M12 18v4',
 up:'M12 20V4m-7 7 7-7 7 7',
 wave:'M4 9v6M8 5v14M12 2v20M16 7v10M20 9v6',
 plane:'M2 4L22 12 2 20 5 12Z M5 12H21',
 down:'M5 9l7 7 7-7',
 inbox:'M2 13l3-9h14l3 9v7H2z M2 13h6l2 3h4l2-3h6',
 draft:'M5 2h9l5 5v15H5Z M13 2v6h6 M9 13h6M9 17h6',
 trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7',
 search:'M16 16l6 6 M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
 reply:'M10 5l-8 7 8 7v-5q9 0 12 6 0-12-12-11Z',
 folder:'M2 5h7l2 2h11v13H2Z',
 clip:'M20 11l-9 9a6 6 0 0 1-8-8l9-9a4 4 0 0 1 6 6l-9 9a2 2 0 0 1-3-3l8-8',
 copy:'M3 3h13v4M7 16H3V3 M8 8h13v13H8Z',
 like:'M7 10v11H3V10zM7 10l5-8q4 0 2 7h6q3 0 1 6l-2 6H7',
 speak:'M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q7 7 0 14',
 refresh:'M20 6v6h-6M4 18v-6h6M20 12a8 8 0 0 0-15-4M4 12a8 8 0 0 0 15 4',
 flag:'M5 22V3h14l-3 5 3 6H5'
};
type Name=keyof typeof glyphs;
const Icon=({name,x,y,c=black,size=43,flip=false}:{name:Name;x:number;y:number;c?:string;size?:number;flip?:boolean})=>
 <path d={glyphs[name]} transform={mark(x,y,size/24)+' scale(1 '+(flip?-1:1)+') translate(-12 -12)'} fill="none" stroke={c} strokeWidth={1.8} strokeLinejoin="round" strokeLinecap="round"/>;
const Lights=({x=137,y=55}:{x?:number;y?:number})=><g>{['#ff5f58','#ffbd2f','#27c840'].map((c,i)=><circle key={c} cx={x+i*40} cy={y} r={13} fill={c} stroke="#0002"/>)}</g>;
const Divider=({x=84,y,w=1632}:{x?:number;y:number;w?:number})=><path d={'M'+x+' '+y+'h'+w} stroke="#dfe3eb" strokeWidth={2}/>;
const Capsule=({x,y,w,children}:{x:number;y:number;w:number;children:React.ReactNode})=><g>
 <rect x={x} y={y-39} width={w} height={78} rx={39} stroke="#e3e5e9" strokeWidth={2} fill="#fff" style={{filter:'drop-shadow(0 3px 4px #1f324411)'}}/>{children}</g>;
const Frame=({children}:{children:React.ReactNode})=><g>
 <rect x={82} y={-11} width={1636} height={718} rx={54} fill="white" stroke="#bdc7d6" strokeWidth={1.7} style={{filter:'drop-shadow(0 17px 21px #152a4936)'}}/>
 {children}
</g>;
const advance=(n:number,t:number)=>Math.min(n,Math.max(0,Math.floor(t*n)));
const units=(s:string)=>Array.from(s).reduce((v,c)=>v+(/[^\x00-\xff]/.test(c)?1:.58),0);
const Text=({x,y,children,size=52,c=black,w=520}:{x:number;y:number;children:string;size?:number;c?:string;w?:number})=><Word x={x} y={y} size={size} c={c} w={w} align="start">{children}</Word>;
export const DesktopChat=({chat,time,start,send,reply,leave=Infinity}:{chat:ChatSpec;time:number;start:number;send:number;reply:number;leave?:number})=>{
 const letters=Array.from(chat.prompt),answer=Array.from(chat.reply);
 const typed=letters.slice(0,advance(letters.length,(time-start)/(.82*(send-start)))).join('');
 const shown=answer.slice(0,advance(answer.length,(time-reply)/Math.min(.93,(leave-reply)*.62))).join('');
 const sent=ease((time-send)/.37),click=Math.sin(Math.PI*clamp((time-send+.1)/.23));
 const sweep=ease((time-send+.51)/.48);
 const w=Math.min(1430,Math.max(255,units(chat.prompt)*55+91));
 const loading=time>=send&&shown.length===0,answered=shown===chat.reply;
 const hl=chat.highlight,emphasis=hl&&answered?ease((time-reply-.89)/.25):0;
 const toSwitch=ease((time-leave+.53)/.32);
 return <g data-cover-unit="chat"><Frame>
  <Lights/><Icon x={307} y={55} name="side"/>
  <Text x={372} y={74} size={51} w={670}>{chat.model}</Text>
  <Icon name="down" x={405+units(chat.model)*52} y={53} size={33} c="#797a80"/>
  <Icon x={1481} y={55} name="share"/><Icon x={1572} y={55} name="compose"/>
  {[0,1,2].map(i=><circle key={i} cx={1640+i*15} cy={55} r={4.7} fill={ink}/>)}
  {sent<1&&<g opacity={1-ease((time-send+.045)/.138)} transform={mark(0,-20*sent)}><Word x={900} y={266} size={76} w={610} c={black}>今天想聊什么？</Word></g>}
  {sent>0&&<g transform={mark(1618-w,mix(316,133,sent))} opacity={ease((time-send-.11)/.23)}>
   <rect width={w} height={108} rx={49} fill="#f0f0f3"/>
   <Word x={w/2} y={73} w={510} size={54} c={black}>{chat.prompt}</Word>
  </g>}
  <g opacity={sent}>
   {loading?<circle cx={229} cy={318} r={14+4*Math.cos(16*time)} fill={black}/>:<>
    {hl&&emphasis>0&&<rect x={209+units(chat.reply.split(hl)[0])*56} y={276} rx={10} width={(units(hl)*56+9)*emphasis} height={74} fill="#b2d9ff"/>}
    <Text x={214} y={334} size={56}>{shown}</Text>
    {answered&&<g>{(['copy','like','like','speak','refresh','share'] as const).map((name,i)=><Icon key={i} x={235+81*i} y={407} name={name} size={38} c="#65676d" flip={i===2}/>)}</g>}
   </>}
  </g>
  <g transform={mark(0,139*sent)}>
   <rect x={184} y={314} width={1432} height={206} rx={63} stroke="#d8d8df" strokeWidth={2.3} fill="white" style={{filter:'drop-shadow(0 6px 14px #10162214)'}}/>
   <Text x={240} y={395} size={54} c={time<send?black:'#82838b'}>{time<send?typed:'询问任何问题'}</Text>
   {time<send&&<rect x={240+units(typed)*54} y={344} width={4} height={61} rx={2} fill={tint}/>}
   <Icon name="plus" x={256} y={465} size={50}/><Icon name="mic" x={1426} y={465}/>
   <circle cx={1541} cy={465} r={44-click*6} fill="#101114"/>
   {loading?<rect x={1525} y={449} width={32} height={32} rx={5} fill="white"/>:<Icon name={time<send?'up':'wave'} size={47} x={1541} y={465} c="white"/>}
  </g>
  <g opacity={(1-ease((time-send-.08)/.23))*(1-toSwitch)}><Pointer x={mix(1190,1535,sweep)} y={mix(490,461,sweep)} down={click}/></g>
 </Frame></g>;
};

type Note=NonNullable<Shot['mail']>;
const Mailbox=({spec,b,arrived}:{spec:Note;b:number;arrived:boolean})=>{
 const choose=arrived?1:ease((b-.93)/.17);
 const highlight=choose>0;
 const names=['收件箱','草稿','已发送','废纸篓'];
 const active=arrived?0:highlight?1:0;
 return <Frame>
  <path d="M136 -10H525V706H136Q83 706 83 654V43Q83 -10 136 -10" fill="#ebeff7"/>
  <Lights/><Icon x={435} y={56} name="side"/>
  <path d="M525 -9V705M1045 -9V705" stroke="#dce1eb" strokeWidth={2}/>
  <Text x={137} y={187} size={49} c="#626e80" w={620}>个人收藏</Text>
  {names.map((label,i)=>{
   const on=i===active,y=278+i*111;
   return <g key={label}>
    {on&&<rect x={106} y={y-49} rx={24} width={394} height={96} fill={tint}/>}
    <Icon name={(['inbox','draft','plane','trash'] as const)[i]} x={160} y={y} size={49} c={on?'white':tint}/>
    <Text x={217} y={y+17} size={50} c={on?'white':ink} w={on?650:520}>{label}</Text>
    {i===1&&!arrived&&<Word x={456} y={y+17} size={48} c={on?'white':muted}>1</Word>}
   </g>;
  })}
  <Text x={563} y={76} w={690} size={55}>{names[active]}</Text>
  <Capsule x={835} y={56} w={169}><Icon name="compose" x={881} y={56}/><Icon name="search" x={958} y={56}/></Capsule>
  <Capsule x={1092} y={56} w={256}><Icon name="reply" x={1150} y={56}/><Icon name="trash" x={1221} y={56}/><Icon name="folder" x={1296} y={56}/></Capsule>
  <Capsule x={1390} y={56} w={270}><Icon name="search" x={1445} y={56} c={muted}/><Text x={1498} y={73} size={48} c={muted}>搜索</Text></Capsule>
  <Divider x={526} w={1188} y={123}/>
  {!highlight&&<g>
    <Text x={576} y={226} w={650} size={50}>日历</Text>
    <Text x={576} y={302} c={muted} size={48}>今日安排</Text>
    <Divider x={570} y={354} w={429}/>
    <Word x={1372} y={417} c={muted} size={51}>未选择邮件</Word>
   </g>}
  {highlight&&<g opacity={choose}>
   <rect x={546} y={151} width={476} height={223} fill={tint} rx={29}/>
   <Text x={581} y={225} size={53} c="white" w={700}>{arrived?(spec.sender||'发件人'):spec.to}</Text>
   <Text x={581} y={313} size={50} c="white">{spec.subject}</Text>
   <g transform={mark(0,19*(1-choose))}>
    <circle cx={1140} cy={221} r={51} fill="#7795bd"/>
    <Word x={1140} y={238} size={48} w={620} c="white">{(arrived?(spec.sender||'发件人'):'我').slice(-1)}</Word>
    <Text x={1222} y={206} w={660}>{arrived?(spec.sender||'发件人'):'我'}</Text>
    <Text x={1222} y={276} c={muted} size={48}>{'收件人  '+spec.to}</Text>
    <Text x={1097} y={390} size={58} w={690}>{spec.subject}</Text>
    <Divider x={1097} y={449} w={564}/>
    <Text x={1097} y={560} size={51}>{spec.body||'请准时参加。'}</Text>
   </g>
  </g>}
 </Frame>;
};
export const MailEditor=({spec,c}:{spec:Note;c:number})=>{
 const fly=ease((c-1.23)/.38),hover=ease((c-.43)/.54),press=Math.sin(Math.PI*clamp((c-.95)/.27));
 return <g opacity={1-fly} transform={mark(0,-96*fly)}>
  <FloatSheet/>
  <Lights x={307} y={69}/>
  <Capsule x={486} y={69} w={198}><circle cx={546} cy={69} r={36-press*6} fill="#e6f2ff" opacity={hover}/><Icon name="plane" x={544} y={69} c={tint} size={56}/><Icon name="down" x={639} y={69} size={38}/></Capsule>
  <Icon name="clip" x={1365} y={69} size={46}/><Icon name="folder" x={1460} y={69} size={46}/>
  <Divider x={248} y={140} w={1304}/>
  <Text x={302} y={226} c={muted}>收件人</Text><rect x={520} y={165} width={Math.max(197,62+spec.to.length*52)} height={87} rx={23} fill="#dfedff"/>
  <Text x={548} y={226} c="#1156a9">{spec.to}</Text>
  <Divider x={300} y={275} w={1184}/>
  <Text x={302} y={360} c={muted}>主题</Text><Text x={531} y={360} w={620}>{spec.subject}</Text>
  <Divider x={300} y={407} w={1184}/>
  <Text x={300} y={536} size={58}>{spec.body||'请准时参加。'}</Text>
  <Pointer x={mix(852,542,hover)} y={mix(327,71,hover)} down={press}/>
 </g>;
};
const FloatSheet=()=><rect x={246} y={-5} width={1308} height={701} rx={48} fill="white" stroke="#c7cdd6" strokeWidth={2} style={{filter:'drop-shadow(0 14px 29px #121c3940)'}}/>;
export const MailDemo=({spec,a,b,c,e}:{spec:Note;a:number;b:number;c:number;e:number})=>{
 const sw=ease(b/.43),open=ease(c/.43),select=ease((b-.42)/.54),hit=ease((c+.67)/.57);
 const end=ease((e-1.47)/.43);
 const press=Math.sin(Math.PI*clamp((b-.84)/.23))+Math.sin(Math.PI*clamp((c+.13)/.23));
 const total=a-b;
 return <g data-cover-unit="draft">
  {sw<1&&<g opacity={1-sw} transform={mark(-250*sw,0)}>
   <DesktopChat chat={{model:'ChatGPT',prompt:spec.prompt||('发邮件给'+spec.to+'，'+spec.subject+'。'),reply:spec.reply}} time={a} start={0} send={total*.38} reply={total*.54} leave={total}/>
  </g>}
  {sw>0&&c<1.71&&<g opacity={sw*(1-ease((c-1.21)/.48))} transform={mark(226*(1-sw),0)}>
   <g opacity={1-.71*open} style={{filter:open?'blur('+open*7+'px)':'none'}}><Mailbox spec={spec} b={b} arrived={false}/></g>
   {open===0&&<Pointer x={mix(mix(839,326,select),833,hit)} y={mix(mix(553,391,select),302,hit)} down={press}/>}
   {open>0&&<g transform={mark(0,52*(1-open))} opacity={open}><MailEditor spec={spec} c={c}/></g>}
  </g>}
  {end>0&&<g data-cover-unit="inbox" opacity={end} transform={mark(0,50*(1-end))}><Mailbox spec={spec} b={0} arrived/></g>}
 </g>;
};

