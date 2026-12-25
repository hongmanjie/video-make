import {Definitions,MacWindow,Type,Spark,blue,grey,ease,mix,out,ramp} from './Kit';
import {Cup} from './Cup';

export type ExchangeSpec={
 client:string; service:string; item:'coffee'|'receipt';
 events:{label:string;key:string;receipt:string;lost:boolean}[];
};
type Props={closeUp?:boolean;time:number;motionCues:{at:number}[];exchange?:ExchangeSpec};
const green='#027862',red='#d24221';
export const Exchange=({exchange,time,motionCues,closeUp}:Props)=>{
 if(!exchange)throw Error('mac-exchange needs scene.exchange');
 const {client,service,events,item}=exchange;
 const index=motionCues.filter(c=>c.at<=time).length-1;
 const current=events[Math.max(0,index)];
 const t=time-motionCues[Math.max(index,0)].at;
 const sent=ease(ramp(t,0,.82)),back=ease(ramp(t,1.22,current.lost?.45:.83));
 const accepted=events.slice(0,Math.max(0,index+(sent===1?1:0)));
 const receipts=accepted.filter((e,i)=>accepted.findIndex(a=>a.receipt===e.receipt)===i);
 const hit=receipts.length<accepted.length&&accepted.slice(0,-1).some(e=>e.receipt===current.receipt);
 const second=receipts[1]?out(ramp(time,motionCues[events.indexOf(receipts[1])].at+.82,.48)):0;
 const returned=back===1;
 const color=!returned?blue:current.lost?red:green;
 return <g>
  <Definitions/>
  {closeUp&&<style>{'g[data-exchange] text{font-size:48px}'}</style>}
  <g data-exchange={closeUp?'true':undefined}>
  <g transform="translate(22 35)" data-cover-unit="client"><MacWindow w={568} title={client}>
   <g transform="translate(46 126) scale(1.25)"><Spark x={0} y={0}/></g>
   <Type x={136} y={172} size={35} weight={700}>{current.label}</Type>
   {events.map((e,i)=>i>index?null:<g key={i} transform={`translate(44 ${246+i*108})`} opacity={i===index?ramp(t,0,.24):.66}>
    <rect width={480} height={84} rx="18" fill="#eaf1fb"/>
    <Type x={23} y={54} mono weight={700} color={blue}>{e.key}</Type>
    <Type x={closeUp?185:182} y={58} size={29} color={i===index?color:grey}>{i===index&&!returned?'等待回执':e.lost?'等待超时':'收到 '+e.receipt}</Type>
   </g>)}
  </MacWindow></g>
  <g transform="translate(1210 35)" data-cover-unit="service"><MacWindow w={568} title={service}>
   {item==='coffee'&&Array.from({length:10},(_,i)=><path key={i} transform={`translate(${i*56.8} 77)`} d="M0 0H56.8V24a28.4 26 0 0 1 -56.8 0Z" fill={i%2?'#ffd5a0':'#fff3dc'}/>)}
   {!receipts.length&&<Type center x={284} y={345} color={grey}>等待请求</Type>}
   {receipts.map((r,i)=>{
    const a=out(ramp(time,motionCues[events.indexOf(r)].at+.82,.47)),x=i?405:284-121*second;
    return <g key={r.receipt} transform={`translate(${x} 455) scale(${a*(1-.12*second)}) translate(-112 -306)`}>
     {item==='coffee'?<Cup i={i}/>:<g>
      <rect x="15" y="20" width="194" height="254" rx="20" fill="white" stroke="#9bb5e1" strokeWidth="3"/>
      <path d="M55 72H168M55 110H145M55 148H165" stroke="#c2d3e8" strokeWidth="11" strokeLinecap="round"/>
      <path d="M85 209L108 231L151 186" stroke={green} strokeWidth="12" fill="none" strokeLinecap="round"/>
     </g>}
     {!closeUp&&<Type x={112} y={357} center size={35} weight={720}>{r.receipt}</Type>}
    </g>;
   })}
   {closeUp&&receipts.map((row,k)=><Type key={k} x={k?405:284-121*second} y={520} center weight={640}>{row.receipt}</Type>)}
   {sent===1&&<Type x={284} y={600} center size={32} weight={670} color={hit?green:blue}>{hit?'复用已有记录':'新建记录'}　{current.receipt}</Type>}
  </MacWindow></g>
  <path d="M595 257H1205M1205 437H595" stroke="#84a4d0" strokeWidth="4" strokeDasharray="10 10"/>
  <Type x={900} y={170} center color={grey}>请求 →</Type>
  <Type x={900} y={365} center weight={730} size={37}>{Math.max(0,index+1)} 次请求　{receipts.length} 条记录</Type>
  <Type x={900} y={545} center color={returned?color:grey}>{returned&&current.lost?'回执丢失':'← 回执'}</Type>
  <g transform={`translate(${mix(661,1139,sent)} 257)`} opacity={ramp(t,0,.13)*(1-ramp(t,.82,.18))}>
   <rect x="-93" y="-36" width="186" height="72" fill="url(#studio-blue)" rx="24"/>
   <Type x={0} y={12} center color="white" weight={700}>{current.key}</Type>
  </g>
  <g transform={`translate(${mix(1125,current.lost?900:675,back)} 437)`} opacity={ramp(t,1.22,.12)*(current.lost?1:1-ramp(t,2.04,.2))}>
   {returned&&current.lost?<g><circle r="36" fill={red}/><path d="M-13 -13L13 13M-13 13L13 -13" stroke="white" strokeWidth="7" strokeLinecap="round"/></g>:<g>
    <rect x="-93" y="-36" width="186" height="72" rx="24" fill={green}/>
    <Type x={0} y={11} color="white" center weight={700}>{current.receipt}</Type>
   </g>}
  </g>
 </g></g>;
};
