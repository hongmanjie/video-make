import React from 'react';
import {Props,Track,ink,muted,amber,blue,mix,ease,mark,anchor,clamp,Defs,FloatRect,Lights,Photo,Pointer,Word} from './kit';

const sec=(n:number)=>Number(n.toFixed(3)).toString()+' s';
const at=(s:Track,t:number)=>s.frames[Math.round(clamp((t-s.start)/(s.end-s.start))*(s.frames.length-1))];
const clip=(s:Track,t:number)=>t>=s.start&&t<=s.end;

const Bar:React.FC<{track:Track;pos:number;select:number}>=({track:s,pos,select})=>{
 const x=(t:number)=>-535+1070*t/s.duration;
 return <g transform="translate(0 264)">
  <rect x={-535} y={-5} width={1070} height={10} rx={5} fill="#e1e6ef"/>
  <rect x={-535} y={-5} width={535+x(pos)} height={10} rx={5} fill={blue}/>
  {Array.from({length:41},(_,i)=><path key={i} d={'M'+x(i*s.duration/40)+' 16 v'+(i%10===0?18:9)} stroke="#8291a6" strokeWidth={i%10===0?3:2}/>)}
  <g opacity={select}>
   <rect x={x(s.start)} y={-17} width={x(s.end)-x(s.start)} height={34} rx={8} fill={amber}/>
   <path d={'M'+x(s.start)+' -17v33 M'+x(s.end)+' -17v33'} stroke="#9c3109" strokeWidth={3}/>
  </g>
  <circle cx={x(pos)} r={13} fill="white" stroke={clip(s,pos)?amber:blue} strokeWidth={6}/>
  <Word x={-534} y={83} size={54} mono align="start">{pos.toFixed(2)} s</Word>
  <Word x={535} y={83} size={54} mono align="end" c={muted}>{s.duration.toFixed(2)} s</Word>
 </g>;
};

const Player:React.FC<{s:Track;a:number;b:number;c:number;d:number;e:number}>=({s,a,b,c,d,e})=>{
 const sh=ease(c/.65),enter=ease((c-.15)/.49),out=ease((e+.58)/.58);
 const slow=(b+.16)/3.22,replay=ease((b-3.34)/.45);
 const shown=b<-.16?Math.min(s.start,a*s.start/1.8):mix(mix(s.start,s.end,clamp(slow)),(s.start+s.end)/2,replay);
 const pos=mix(shown,s.after,ease((c-1.99)/.46));
 const move=ease((b-.08)/.62)*(1-ease((c+.28)/.7));
 const lock=ease((c-1.94)/.16),off=ease((d-.65)/.17);
 const mx=ease((c-.83)/1.17),my=ease((d+.15)/.84),press=Math.sin(Math.PI*clamp((c-1.87)/.26))+Math.sin(Math.PI*clamp((d-.57)/.26));
 const x=mix(0,-373,sh)-154*move;
 return <g opacity={1-out} transform={mark(900,333-24*out)}>
  <g data-cover-unit="player" transform={mark(x+24*(1-ease(a/.55)),8+32*(1-ease(a/.54)),.94+.06*ease(a/.54)-.22*sh)}>
   <FloatRect x={-586} y={-393} w={1172} h={762} r={36}/>
   <Lights x={-536} y={-350}/>
   <g opacity={1-ease(sh/.12)}><Word x={0} y={-332} size={54} w={580}>{s.subject}.mov</Word></g>
   <path d="M499 -350h36m-18 -18v36" stroke="#8190a0" strokeWidth={3}/>
   <Photo src={at(s,pos)} x={-564} y={-312} w={1128} h={540} r={17} zoom={1.01+.145*move} fx={.47} fy={.5}/>
   <g opacity={1-ease(sh/.12)}><Bar track={s} pos={pos} select={move+sh}/></g>
   <g transform="translate(0 56)">
    <g opacity={1-move}>{b>3.22?<path d="M-12 226 L17 247 -12 268 Z" fill={ink}/>:<path d="M-10 231v31M10 231v31" stroke={ink} strokeWidth={10} strokeLinecap="round"/>}</g>
    <g opacity={move*(1-ease(sh/.12))}><Word x={0} y={295} size={54} c={amber}>慢放</Word></g>
   </g>
  </g>
  {b>-.2&&move>0&&<g opacity={move} transform={mark(520+95*(1-move),-34)}>
   <path d="M-46 -94v189" stroke={amber} strokeWidth={6} strokeLinecap="round"/>
   <Word x={-12} y={-54} align="start" size={54} c={muted}>{sec(s.start)} — {sec(s.end)}</Word>
   <Word x={-19} y={81} size={124} align="start" c={amber} w={840}>{sec(s.end-s.start)}</Word>
  </g>}
  {enter>0&&<g transform={mark(464+98*(1-enter),-2)} opacity={enter} data-cover-unit="settings">
   <FloatRect x={-352} y={-231} w={704} h={462} r={37}/>
   <Lights x={-306} y={-179}/><Word x={0} y={-160} size={54}>采样设置</Word>
   <path d="M-351 -130H351M-300 35H300" stroke="#e8ecf0" strokeWidth={2}/>
   <Word x={-290} y={-34} align="start" size={54}>采样间隔</Word>
   <rect x={23} y={-99} rx={20} width={278} height={86} fill={lock?'#edf4ff':'#f0f2f6'} stroke={lock?blue:'none'} strokeWidth={3}/>
   <Word x={131} y={-40} c={lock?blue:ink} size={49}>{lock?'每秒一帧':'自动'}</Word>
   <path d="M254 -62l10 11 10-11" fill="none" stroke={lock?blue:ink} strokeWidth={4} strokeLinecap="round"/>
   <Word x={-290} y={146} size={54} align="start">允许回看</Word>
   <rect x={165} y={93} width={121} height={67} rx={36} fill="#d2d4da"/>
   <rect x={165} y={93} width={121} height={67} rx={36} fill="#35c960" opacity={1-off}/>
   <circle cx={252-53*off} cy={126} r={29} fill="#fff" style={{filter:'drop-shadow(0 2px 3px #0003)'}}/>
   <g opacity={ease((c-.62)/.28)*(1-ease((d-1.25)/.32))}>
    <Pointer x={-192+377*mx+48*my} y={256-301*mx+163*my} down={press}/>
   </g>
  </g>}
 </g>;
};

const Missing:React.FC<{s:Track;t:number;gap:number;audio:number}>=({s,t,gap,audio})=>{
 const split=ease(gap/.62),reveal=ease((gap-.36)/.53),drop=ease((gap-1.82)/.76),night=ease((audio+.33)/.6);
 const center=(s.start+s.end)/2;
 return <g transform="translate(900 330)" opacity={1-night}>
  <g data-cover-unit="pair">
  {[s.before,s.after].map((point,i)=>{
   const u=ease((t+.39-2.12*i)/.58),sign=i?1:-1;
   return u>0&&<g key={i} transform={mark(sign*((i?0:-1)*(1-ease((t-1.48)/.59))*389+411+split*174+night*148),-39+69*(1-u),(.96+.04*u)*(1-.27*split))} opacity={u}>
    <FloatRect x={-382} y={-244} w={764} h={488} r={28}/>
    <Photo src={at(s,point)} x={-370} y={-232} w={740} h={464} r={18}/>
    <Word x={0} y={330} size={73} mono>{sec(point)}</Word>
   </g>
  })}
  </g>
  {reveal>0&&<g transform={mark(0,-39+455*drop,.82+.18*reveal-.4*drop)} opacity={reveal*(1-drop)}>
    <rect x={-262} y={-171} width={524} height={342} rx={26} stroke={amber} fill="#ffffff" strokeWidth={5} strokeDasharray="14 9"/>
    <Photo src={at(s,center)} x={-246} y={-155} w={492} h={310} r={14}/>
    <g opacity={1-ease(drop/.09)}><Word x={0} y={259} size={64} c={amber}>{sec(s.end-s.start)}</Word></g>
  </g>}
  <g opacity={drop}><path d="M-168 -38H168" stroke={amber} strokeWidth={5} strokeDasharray="8 14"/>
   <Word x={0} y={-91} size={50} c={amber}>漏采</Word>
  </g>
 </g>;
};

const Wave:React.FC<{s:Track;t:number;open:number;fan:number}>=({s,t,open,fan})=>{
 const sweep=ease((t+.23)/1.56),peak=clamp((t-.46)/.38),expand=ease((open-.35)/1.28);
 const [from,to]=s.review??[s.start,s.end];
 const mid=(s.end+s.start)/2,wx=780*(s.end-s.start)/(s.after-s.before);
 const pos=1560*(mid-s.before)/(s.after-s.before)-780;
 const xs=mix(pos,1290*(mid-from)/(to-from)-645,expand),span=mix(wx,645*(s.end-s.start)/(to-from),expand);
 return <g data-cover-unit="audio" opacity={ease((t+.34)/.53)*(1-ease((fan-.11)/.55))} transform={mark(900,344+132*ease((fan+.35)/.89))}>
   <g transform={mark(xs,0)}>
    <rect x={-span} width={span*2} y={-201} height={402} rx={20} fill="#ff8647" opacity={.06+.13*peak}/>
    {[-1,1].map(k=><path key={k} d={'M'+k*span+' -202v404'} stroke="#ff8e5a" strokeWidth={3} strokeDasharray="8 8"/>)}
    <Word x={0} y={-250} c="#ff9056" size={56}>{sec(s.end-s.start)}</Word>
   </g>
   {Array.from({length:171},(_,i)=>{
    const x=(i-85)*9.15,u=(x-xs)/span;
    const energy=(.44+.56*Math.abs(Math.sin(i*3.678)))*Math.exp(-Math.abs(u+.18)*(u<-.18?17:2.85));
    const h=(5+Math.abs(Math.sin(i*6.74)*Math.cos(i*2.13))*17+185*energy)*(.38+.62*ease((t+.31)/.51));
    return <rect key={i} x={x-2.85} y={-h} width={5.7} height={2*h} rx={3} fill={i/170>sweep?'#394969':Math.abs(u)<1?'#ff945a':'#72dcfa'}/>;
   })}
   <path d={'M'+(sweep*1560-780)+' -206v412'} opacity={1-ease((t-1.32)/.23)} stroke="white" strokeWidth={3}/>
   <g opacity={1-ease(expand/.48)}>
    {[s.before,s.after].map((v,i)=><Word key={i} x={i?754:-754} y={278} mono c="#bcd2ed" size={50}>{sec(v)}</Word>)}
    <Word x={0} y={280} size={50} c="#fff">{open<.14?'声音示意':'回看这一段'}</Word>
   </g>
   <g opacity={ease((expand-.51)/.49)}><Word x={0} y={284} c="#fff" size={50}>{sec(from)} — {sec(to)}</Word></g>
 </g>;
};

const Burst:React.FC<{s:Track;t:number}>=({s,t})=>{
 const focus=ease((t-2.02)/.7),play=clamp((t-2.66)/2.05),toPeak=ease((t-4.71)/.56);
 const source=mix(mix(s.start,s.end,play),(s.start+s.end)/2,toPeak);
 const order=[0,4,1,3,2];
 return <g data-cover-unit="burst" transform="translate(900 327)">
  {order.map(i=>{
    const k=i-2,enter=ease((t-.09*i)/.54),spread=ease((t-.53)/.82),active=i===2;
    const [from,to]=s.review??[s.start,s.end];
    const moment=active&&t>2.66?source:mix(from,to,i/4);
    const scale=mix(.6-.046*Math.abs(k)+.122*(1-spread),active?1.64:.56,focus);
    const dx=k*(185+175*spread+142*focus);
    return <g key={i} opacity={enter*(active?1:1-focus)} transform={mark(dx,94*(1-enter)-29+17*Math.abs(k)*(1-spread),scale)+' rotate('+(k*(7-7*spread))+')'}>
     <rect x={-319} y={-204} width={638} height={408} rx={23} fill={active?'#ff7738':'#edf3f9'} style={{filter:'drop-shadow(0 18px 21px #030a1d80)'}}/>
     <Photo src={at(s,moment)} x={-308} y={-193} w={616} h={386} r={15}/>
     <Word x={0} y={296-focus*56} size={51/scale} c={active?'#ff9764':'#c0cde3'} mono>{sec(moment)}</Word>
    </g>;
  })}
  <g opacity={ease((t-.78)/.33)*(1-focus)}>
    <Word x={0} y={-272} size={60} c="white">{s.hint}</Word>
    <path d="M-713 230H713" stroke="#758299" strokeWidth={3}/>
    {[-2,-1,0,1,2].map(k=><circle key={k} cx={k*356} cy={230} r={k===0?13:8} fill={k===0?'#ff8246':'#fff'}/>)}
  </g>
 </g>;
};

// Each cue resolves against the actual voice. Local actions keep their physical
// duration while the held states can stretch with pauses.
export const TimeLens:React.FC<Props>=p=>{
 const s=p.shot?.track;if(!s)throw new Error('time-lens requires shot.track');
 const [a,b,c,d,e,f,g,h,i]=Array.from({length:9},(_,k)=>anchor(p,k));
 return <g><Defs/>
  <defs><radialGradient id="lens-space" cx=".5" cy=".42" r=".66"><stop stopColor="#203957"/><stop offset="1" stopColor="#080e1b"/></radialGradient></defs>
  <rect x={-60} y={-190} width={1920} height={1130} fill="url(#lens-space)" opacity={ease((g+.33)/.57)}/>
  {e<0&&<Player s={s} a={a} b={b} c={c} d={d} e={e}/>}
  {e>=-.4&&g<.35&&<Missing s={s} t={e} gap={f} audio={g}/>}
  {g>=-.36&&i<.66&&<Wave s={s} t={g} open={h} fan={i}/>}
  {i>=0&&<Burst s={s} t={i}/>}
 </g>;
};

