import {MailDemo} from './Apps';
import React from 'react';
import {Props,ink,blue,muted,mix,mark,clamp,ease,Defs,Word,FloatRect,Pointer,Lights} from './kit';

const action=(t:number,start=.08,length=.52)=>ease((t-start)/length);
const curve=(a:number,b:number,u:number,h:number)=>mix(a,b,u)-4*u*(1-u)*h;
const PostalMark=({value}:{value:string})=><g transform="rotate(-13)">
 <rect x={-113} y={-51} width={226} height={102} rx={12} fill="#fff7f2" stroke="#eb5339" strokeWidth={7}/>
 <rect x={-103} y={-41} width={206} height={82} rx={6} fill="none" stroke="#eb5339" strokeWidth={2}/>
 <Word x={0} y={23} size={62} c="#e3412b" w={860}>{value}</Word>
</g>;

const Server=({ok}:{ok:number})=><g>
 {[1,0].map(j=><g key={j} transform={mark(0,j*67)}>
  <rect x={-135} y={-25} width={270} height={66} rx={18} fill="#526981"/>
  <rect x={-135} y={-33} width={270} height={62} rx={16} fill="url(#steel)" stroke="#a4b8ca" strokeWidth={2}/>
  {Array.from({length:9},(_,i)=><rect key={i} x={-108+i*17} y={-16} width={8} height={28} rx={4} fill="#314059"/>)}
  <circle cx={94} cy={-2} r={11} fill={ok?'#00ae80':'#8390a7'}/>
  <circle cx={94} cy={-2} r={6} fill={ok?'#7bffaf':'#b5c4d4'}/>
 </g>)}
</g>;

const Tray=({color}:{color:string})=><g>
 <path d="M-154 56l39-115q5-18 26-18h178q21 0 26 18l39 115v44h-308Z" fill={color}/>
 <path d="M-142 59l40-116q2-4 9-4h186q7 0 9 4l40 116Z" fill="#081b408c"/>
 <path d="M-154 54h86l22 27h92l22-27h86v51q0 24-24 24h-260q-24 0-24-24Z" fill={color} stroke="#ffffff89" strokeWidth={3}/>
</g>;

const Envelope=({fold}:{fold:number})=><g>
 <rect x={-208} y={-115} width={416} height={256} rx={19} fill="#153fac"/>
 <path opacity={1-fold} d="M-200 -108L-16 -239Q0 -251 16 -239L200 -108" fill="#194ac0"/>
 <g transform={mark(0,fold*101)}>
  <rect x={-184} y={-210} width={368} height={241} fill="#fcfcff" rx={13}/>
  {[206,300,252].map((w,i)=><rect key={i} x={-147} y={-171+43*i} width={w} height={19} rx={8} fill={i?'#bdcae0':'#4679ef'}/>)}
 </g>
 <path d="M-208 -104L0 22L208 -104V115Q208 141 182 141H-182Q-208 141-208 115Z" fill="url(#lapel)"/>
 <path d="M-203 132L-28 -7Q0 -23 28 -7L203 132Q200 141 182 141H-182Q-200 141-203 132" fill="url(#pocket)"/>
 <path transform={'translate(0 -108) scale(1 '+(fold*2-1)+')'} d="M-205 0H205L18 130Q0 144 -18 130Z" fill="#92ddff" stroke="#d7f4ff" strokeWidth={3}/>
</g>;

export const Dispatch:React.FC<Props>=p=>{
 const spec=p.shot?.mail;
 if(!spec)throw Error('mail-route needs shot.mail');
 const [a,b,c,d,e]=p.motionCues!.map(x=>p.time-x.at);
 const send=action(a,0,.44),letter=action(b,0,.69),stamp=action(b,.65,.21),shrink=p.closeUp?action(c,1.23,.53):action(c,.55,.65);
 const close=action(c,p.closeUp?1.65:1.05,.48),move=action(d,0,.94),travel=action(e,0,1.04);
 const drop=action(e,.91,.39),take=action(d,.93,.24);
 const y0=mix(293,90,letter);
 const x0=mix(900,480,letter);
 const chat='“'+spec.reply+'”';
 const mx=action(b,-.62,.64),press=Math.sin(Math.PI*clamp((b+.09)/.24));
 const ix=curve(400,900,move,0)+travel*500;
 const iy=curve(307,240,move,77)-travel*26-225*travel*(1-travel)+drop*210;
 const status=travel>.97?'已送达':take>.1?'服务已受理':p.closeUp?'正在提交':'待提交';
 return <g><Defs/><defs>
  <linearGradient id="steel" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#e2edf6"/><stop offset="1" stopColor="#92a4bc"/></linearGradient>
  <linearGradient id="lapel" x1=".1" y1="0" x2=".9" y2=".65"><stop stopColor="#4199ff"/><stop offset="1" stopColor="#1654ed"/></linearGradient>
  <linearGradient id="pocket" x1="0" y1="0" x2=".3" y2="1"><stop stopColor="#76c8ff"/><stop offset="1" stopColor="#2365fc"/></linearGradient>
 </defs>
 {p.closeUp&&<MailDemo spec={spec} a={a} b={b} c={c} e={e}/>}
 {!p.closeUp&&shrink<1&&<g opacity={1-shrink} data-cover-unit="draft">
  <g transform={mark(x0, y0+(1-send)*39,.89+send*.11-.28*letter)}>
   <rect x={-489} y={-107} width={978} height={214} rx={75} fill="#1671ff" filter="url(#d-shadow)"/>
   <path d="M-461 53Q-465 106 -506 124Q-454 127 -394 91Z" fill="#1671ff"/>
   <Word x={0} y={27} size={72} w={740} c="white">{chat}</Word>
  </g>
  {letter<1&&<g opacity={1-letter} transform={mark(900,514,1-.07*press)}>
   <FloatRect x={-180} y={-54} w={360} h={108} r={54}/>
   <Word x={0} y={14} size={40} c={blue}>打开邮箱　↗</Word>
   <Pointer x={mix(503,119,mx)} y={mix(95,16,mx)} down={press}/>
  </g>}
  {letter>0&&<g transform={mark(900+304*(1-letter)-510*shrink,420+116*(1-letter)-113*shrink,.74+.26*letter-.77*shrink)} opacity={letter}>
    <FloatRect x={-577} y={-238} w={1154} h={492} r={32}/>
    <Lights x={-528} y={-188}/><Word x={0} y={-176} c={muted} size={32}>邮件</Word>
    <path d="M-577 -139H577 M-530 -27H530" stroke="#e1e6ef" strokeWidth={3}/>
    <Word x={-505} y={-67} size={38} c={muted} align="start">收件人</Word>
    <Word x={-321} y={-67} size={40} align="start">{spec.to}</Word>
    <Word x={-505} y={77} size={51} align="start">{spec.subject}</Word>
    <rect x={-500} y={143} width={579} height={21} rx={8} fill="#e1e6ef"/>
    <rect x={-500} y={192} width={377} height={21} rx={8} fill="#e1e6ef"/>
    <g opacity={action(b,.95,.35)*(1-action(c,.47,.17))}>
     <g transform={mark(362,-81,1-.12*Math.sin(Math.PI*clamp((c-.33)/.27)))}>
      <rect x={-122} y={-40} width={244} height={80} rx={39} fill={blue}/>
      <Word x={0} y={14} size={39} c="white">发送　↗</Word>
     </g>
     <g opacity={action(c,-.31,.23)}><Pointer x={620-203*action(c,-.19,.64)} y={-213+147*action(c,-.19,.64)}/></g>
    </g>
    <g transform={mark(365,94,1.79-.79*stamp)} opacity={stamp}><PostalMark value="草稿"/></g>
  </g>}
 </g>}
 {shrink>0&&<g opacity={shrink*(p.closeUp?1-action(e,1.46,.39):1)} data-cover-unit="transfer">
   <g transform={mark(900,8)} opacity={close}>
    <Word x={0} y={24} size={52} c={travel>.97?'#008766':ink}>{spec.to}　/　{status}</Word>
   </g>
   {[[399,900,move],[900,1401,travel]].map(([x,u,pct])=><g key={x}>
    <path d={'M'+x+' 438H'+u} stroke="#bccadd" strokeDasharray="6 14" strokeWidth={6} strokeLinecap="round"/>
    <path d={'M'+x+' 438H'+mix(x,u,pct)} stroke={blue} strokeWidth={7} strokeLinecap="round"/>
   </g>)}
   <g transform={mark(400,420)}><Tray color="#7f94ae"/></g>
   <g transform={mark(900,392)}><Server ok={take}/></g>
   <g transform={mark(1400,420)}><Tray color={drop>.5?'#049b79':'#7f94ae'}/></g>
   <g transform={mark(ix,iy,(.45+.1*shrink)*(1-.75*drop))+' rotate('+(-17*Math.sin(move*Math.PI)-17*Math.sin(travel*Math.PI))+')'} opacity={1-drop}>
    <Envelope fold={close}/>
   </g>
   <g opacity={drop} transform={mark(1400,320,.72+drop*.28)}>
    <circle r={60} fill="#00a47e"/><path d="M-28 0l20 20 38-42" stroke="white" strokeWidth={13} fill="none" strokeLinecap="round" strokeLinejoin="round"/>
   </g>
   {['发件端','邮件服务',spec.to+'的邮箱'].map((label,i)=><Word key={i} x={400+500*i} y={647} size={52} c={i===2&&drop>.5?'#008766':ink}>{label}</Word>)}
 </g>}
 </g>;
};
