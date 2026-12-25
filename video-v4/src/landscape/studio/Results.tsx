import {blue,ink,grey,Type,MacWindow,ease,mix,ramp} from './Kit';

export type Result =
 | {kind:'mail';subject:string;recipient:string;body:string}
 | {kind:'rose';before:number;after:number}
 | {kind:'inspect';title:string;rows:[string,string,string][];before:string;after:string};

export const roseCode=(n:number)=>['const n = '+n+';', 'const r = Math.cos(n * t);','x = r * Math.cos(t);','y = r * Math.sin(t);'];
const points=(n:number,fraction:number)=>{
 const path=[];
 for(let i=0;i<=Math.round(600*fraction);i++){
  const a=i*Math.PI/600,r=201*Math.cos(n*a);
  path.push((i?'L':'M')+(r*Math.cos(a)).toFixed(2)+' '+(r*Math.sin(a)).toFixed(2));
 }
 return path.join('');
};
const Rose=({data,age,change}:{data:Extract<Result,{kind:'rose'}>;age:number;change:number})=>{
 const k=ramp(change,0,1.32),n=change<0?data.before:data.after;
 const path=points(n,change<0?ramp(age,.06,1.4):k);
 return <MacWindow title="Canvas   /   rose.js" w={808} dark>
  <g transform="translate(404 330)">
   {[49,98,147,201].map(r=><circle key={r} r={r} fill="none" stroke="#35415d" strokeDasharray="4 6"/>)}
   <path d="M-327 0H327M0 -212V212" stroke="#425778"/>
   {change>=0&&<path d={points(data.before,1)} stroke="#8ec7ff" fill="none" strokeWidth="3" opacity={.4*(1-k)}/>}
   {[18,8,3].map((s,i)=><path key={s} d={path} fill={i===2?'#4593ff24':'none'} stroke={['#4c63ff','#2eaaff','#aeffff'][i]} opacity={[.16,.65,1][i]} strokeLinejoin="round" strokeLinecap="round" strokeWidth={s}/>)}
  </g>
  <Type center x={404} y={590} color="#bceaff" size={32} weight={650}>n = {n}{(change<0?age>1.46:k===1)?'　·　'+n+' 片花瓣':''}</Type>
 </MacWindow>;
};

const Mail=({data,change}:{data:Extract<Result,{kind:'mail'}>;change:number})=>{
 const p=ease(ramp(change,.08,.72)),sent=change>=.8;
 return <MacWindow title="邮件" w={808}>
  {[['草稿箱',1-Number(sent)],['已发送',Number(sent)]].map(([label,count],i)=><g key={i} transform={`translate(${40+i*372} 106)`}>
   <rect width="356" height="68" rx="17" fill={i===Number(sent)?'#deebff':'#edf1f7'}/>
   <Type x={28} y={46} color={i===Number(sent)?blue:grey} weight={690}>{label}</Type>
   <Type x={308} y={46} center color={i===Number(sent)?blue:grey}>{count}</Type>
  </g>)}
  <g opacity={1-.72*Math.sin(Math.PI*p)} transform={`translate(0 ${-15*Math.sin(Math.PI*p)})`}>
   <rect x={40} y={203} width="728" height="365" rx="22" stroke="#dce5ee" fill="white"/>
   <circle cx="105" cy="270" r="35" fill="#e6f0ff"/>
   <Type x={105} y={281} center weight={700} color={blue}>{Array.from(data.recipient).slice(-1)}</Type>
   <Type x={167} y={280} size={30}>收件人　{data.recipient}</Type>
   <path d="M75 328H727" stroke="#e2eaf3" strokeWidth="2"/>
   <Type x={78} y={395} weight={740} size={39}>{data.subject}</Type>
   <Type x={78} y={456} color={grey}>{data.body}</Type>
   <Type x={78} y={531} size={27} weight={650} color={sent?'#008669':'#c45320'}>{sent?'已提交发送 · 尚未确认送达':'仅保存草稿 · 尚未发送'}</Type>
  </g>
  {p>0&&p<1&&<g transform={`translate(${mix(210,590,p)} ${300-142*p-90*Math.sin(p*Math.PI)}) rotate(${-16+26*p})`}>
   <rect x="-51" y="-36" width="102" height="72" rx="15" fill="url(#studio-blue)" filter="url(#studio-lift)"/>
   <path d="M-44 -24L0 9L44 -24" fill="none" stroke="white" strokeWidth="5"/>
  </g>}
 </MacWindow>;
};

export const ResultPane=({data,age,change}:{data:Result;age:number;change:number})=>{
 if(data.kind==='mail')return <Mail data={data} change={change}/>;
 if(data.kind==='rose')return <Rose data={data} age={age} change={change}/>;
 const p=ease(ramp(change,0,.4));
 return <MacWindow w={808} title={data.title}>
  {data.rows.map(([name,a,b],i)=><g key={i} transform={`translate(45 ${126+i*105})`} opacity={ease(ramp(age,.1*i,.33))}>
   <rect width={718} height={84} rx={17} fill="#eaf1fb"/>
   <Type x={26} y={54} color={grey} size={29}>{name}</Type>
   <Type x={296} y={54-13*p} color={ink} size={29} weight={680}><tspan opacity={1-p}>{a}</tspan></Type>
   <Type x={296} y={54+13*(1-p)} color={b===a?ink:blue} size={29} weight={680}><tspan opacity={p}>{b}</tspan></Type>
  </g>)}
  <Type x={404} y={570} center weight={730} size={34} color={blue}>{p>.5?data.after:data.before}</Type>
 </MacWindow>;
};
