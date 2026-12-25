import React from 'react';
import {P} from './palette';
import {appear,lift,pointOnCurve,smooth,Vec} from './motion';

export const DrawingDefs=()=> <defs>
 <linearGradient id="model-face" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#FFF9E2"/><stop offset=".6" stopColor="#FFE59D"/><stop offset="1" stopColor="#E8B740"/></linearGradient>
 <linearGradient id="database-face" x1="0" x2="1"><stop stopColor="#D6ECE6"/><stop offset=".38" stopColor="#F9FFFA"/><stop offset="1" stopColor="#A3D3C8"/></linearGradient>
 <linearGradient id="blue-face" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#6C94EA"/><stop offset="1" stopColor="#315DAD"/></linearGradient>
 <linearGradient id="glass-face" x1="0" x2="1"><stop stopColor="#FFFFFF"/><stop offset="1" stopColor="#FFF8DC"/></linearGradient>
 <filter id="soft-shadow" x="-30%" y="-30%" width="170%" height="180%"><feDropShadow dx="0" dy="18" stdDeviation="17" floodColor="#6C5521" floodOpacity=".12"/></filter>
 <filter id="tight-shadow" x="-20%" y="-20%" width="150%" height="160%"><feDropShadow dx="0" dy="9" stdDeviation="7" floodColor="#3D4139" floodOpacity=".16"/></filter>
 <pattern id="dot-grid" width="35" height="35" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1.3" fill="#AB8B3C" opacity=".17"/></pattern>
 <marker id="arrow-blue" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M1 1 L6 4 L1 7" fill="none" stroke={P.blue} strokeWidth="1.5"/></marker>
 <marker id="arrow-teal" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M1 1 L6 4 L1 7" fill="none" stroke={P.teal} strokeWidth="1.5"/></marker>
 </defs>;

type TextProps={x:number;y:number;children:React.ReactNode;size?:number;color?:string;weight?:number;anchor?:'middle'|'start'|'end';opacity?:number;mono?:boolean};
export const Text:React.FC<TextProps>=({x,y,children,size=44,color=P.ink,weight=650,anchor='middle',opacity=1,mono=false})=><text x={x} y={y} fill={color} fontSize={size} fontWeight={weight} textAnchor={anchor} opacity={opacity} fontFamily={mono?'Consolas, monospace':'V4Noto, sans-serif'}>{children}</text>;

export const Tag:React.FC<{x:number;y:number;text:string;color?:string;w?:number;fill?:string}>=({x,y,text,color=P.ink,w=270,fill=P.surface})=><g transform={`translate(${x} ${y})`}>
 <rect x={-w/2} y={-37} width={w} height={74} rx="37" fill={fill} stroke={color} strokeOpacity=".25" strokeWidth="2"/>
 <Text x={0} y={14} size={36} color={color}>{text}</Text>
 </g>;

const neural:Vec[]=[[-64,-70],[12,-89],[77,-61],[-96,-14],[-17,-27],[61,-9],[-69,44],[6,59],[89,40],[18,0]];
export const ModelCore:React.FC<{x:number;y:number;s?:number;active?:number;label?:boolean}>=({x,y,s=1,active=0,label=true})=><g transform={`translate(${x} ${y}) scale(${s})`}>
 <ellipse cx="8" cy="169" rx="168" ry="23" fill="#8C6F25" opacity=".10"/>
 <rect x="-152" y="-128" width="312" height="270" rx="61" fill="#C29431" stroke={P.ink} strokeWidth="3"/>
 <rect x="-163" y="-147" width="312" height="270" rx="61" fill="url(#model-face)" stroke={P.ink} strokeWidth="3"/>
 {[-95,-48,0,48,95].map(v=><g key={v} stroke="#9A771F" strokeWidth="7" strokeLinecap="round"><path d={`M${v} -147 v-22`}/><path d={`M${v} 123 v22`}/><path d={`M-163 ${v*.8} h-22`}/><path d={`M149 ${v*.8} h22`}/></g>)}
 <rect x="-127" y="-112" width="238" height="205" rx="34" fill="#FFFCF1" fillOpacity=".72" stroke="#D7B966" strokeWidth="2"/>
 <g opacity={.2+active*.35} stroke="#A97B15" strokeWidth="2.5">{neural.map((p,i)=><path key={i} d={`M${p[0]} ${p[1]} L${neural[(i+3)%neural.length][0]} ${neural[(i+3)%neural.length][1]}`}/>)}</g>
 {neural.map((p,i)=><circle key={i} cx={p[0]} cy={p[1]} r={i%3===0?7:5} fill={P.gold} opacity={.45+active*.45}/>)}
 <rect x="-78" y="-42" width="140" height="72" rx="22" fill="#FFFAE9"/>
 <Text x={-7} y={12} size={57} weight={800}>LLM</Text>
 <circle cx="114" cy="94" r="13" fill={active>.1?P.gold:P.line}/>
 {label&&<Text x={0} y={226} size={Math.max(50,44/s)}>模型</Text>}
 </g>;

export const Executor:React.FC<{x:number;y:number;s?:number;active?:number;state?:'idle'|'run'|'pass'|'deny';label?:boolean}>=({x,y,s=1,active=0,state='idle',label=true})=><g transform={`translate(${x} ${y}) scale(${s})`}>
 <ellipse cx="10" cy="154" rx="174" ry="23" fill="#465165" opacity=".10"/>
 <rect x="-166" y="-124" width="338" height="250" rx="36" fill="#284C8F" stroke={P.ink} strokeWidth="3"/>
 <rect x="-178" y="-143" width="338" height="250" rx="36" fill="url(#blue-face)" stroke={P.ink} strokeWidth="3"/>
 <rect x="-150" y="-105" width="281" height="176" rx="18" fill="#202D43"/>
 <g fill="#93ADDF">{[0,1,2].map(i=><circle key={i} cx={-128+i*17} cy={-83} r="4"/>)}</g>
 <path d="M-72 -39 L-103 -9 L-72 21 M54 -39 L85 -9 L54 21" fill="none" stroke="#B8D0FF" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round"/>
 {state==='pass'?<path d="M-39 -5 L-10 25 L34 -32" stroke="#8FE1C3" strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round"/>:state==='deny'?<g stroke="#FFAC94" strokeWidth="10" strokeLinecap="round"><path d="M-26 -29 L23 19 M23 -29 L-26 19"/></g>:<path d="M-21 -38 L-37 22 M-1 -38 L-17 22" stroke={active>.1?'#A7D4FF':'#788DAF'} strokeWidth="9" strokeLinecap="round"/>}
 <path d="M-95 48 H-35 M-20 48 H60" stroke="#6981AD" strokeWidth="6" strokeLinecap="round"/>
 <circle cx="130" cy="86" r="12" fill={state==='deny'?P.red:state==='pass'?P.teal:active>.1?'#B5D9FF':'#9DB4DE'}/>
 {label&&<Text x={0} y={217} size={Math.max(49,42/s)}>程序 / 执行器</Text>}
 </g>;

export const Database:React.FC<{x:number;y:number;s?:number;active?:number;label?:boolean;count?:number}>=({x,y,s=1,active=0,label=true,count})=><g transform={`translate(${x} ${y}) scale(${s})`}>
 <ellipse cx="9" cy="153" rx="154" ry="23" fill="#3D756C" opacity=".11"/>
 <path d="M-135 -84 C-135 -130 135 -130 135 -84 V100 C135 153 -135 153 -135 100 Z" fill="url(#database-face)" stroke={P.ink} strokeWidth="3"/>
 <ellipse cx="0" cy="-84" rx="135" ry="42" fill="#EBFFF3" stroke={P.ink} strokeWidth="3"/>
 <ellipse cx="0" cy="-84" rx="86" ry="22" fill="#9DC8BD" opacity=".65"/>
 <path d="M-135 -23 C-135 28 135 28 135 -23 M-135 38 C-135 89 135 89 135 38" fill="none" stroke="#74AA9B" strokeWidth="3"/>
 {[-8,53,111].map(v=><g key={v}><circle cx="-91" cy={v} r="5" fill={active>.1?P.teal:'#82AFA1'}/><path d={`M-72 ${v} h27`} stroke="#86B2A4" strokeWidth="5" strokeLinecap="round"/></g>)}
 {count!=null&&<g><rect x="37" y="49" width="72" height="58" rx="18" fill={P.teal}/><Text x={73} y={89} size={39} color="white">{count}</Text></g>}
 {label&&<Text x={0} y={220} size={Math.max(49,42/s)}>订单数据库</Text>}
 </g>;

export const Bubble:React.FC<{x:number;y:number;lines:string[];w?:number;color?:string;tag?:string}>=({x,y,lines,w=730,color=P.ink,tag})=>{
 const h=lines.length*67+60;
 return <g transform={`translate(${x} ${y})`} filter="url(#soft-shadow)">
 <path d={`M${-w/2+32} ${-h/2} H${w/2-32} Q${w/2} ${-h/2} ${w/2} ${-h/2+32} V${h/2-32} Q${w/2} ${h/2} ${w/2-32} ${h/2} H${-w/2+70} L${-w/2+30} ${h/2+28} V${h/2} Q${-w/2} ${h/2} ${-w/2} ${h/2-32} V${-h/2+32} Q${-w/2} ${-h/2} ${-w/2+32} ${-h/2} Z`} fill={P.surface} stroke={color} strokeOpacity=".25" strokeWidth="2"/>
 {lines.map((line,i)=><Text key={i} x={0} y={-h/2+66+i*67} size={48} color={color}>{line}</Text>)}
 {tag&&<Text x={w/2-35} y={h/2-18} size={29} anchor="end" color={P.muted}>{tag}</Text>}
 </g>;
};

export const Route:React.FC<{a:Vec;b:Vec;c1?:Vec;c2?:Vec;p?:number;color?:string;label?:string;dashed?:boolean}>=({a,b,c1=[a[0],b[1]],c2=[b[0],a[1]],p=0,color=P.blue,label,dashed=false})=>{
 const path=`M${a} C${c1} ${c2} ${b}`;const mid=pointOnCurve(a,c1,c2,b,Math.min(.99,Math.max(.01,p)));
 const vertical=Math.abs(b[1]-a[1])>Math.abs(b[0]-a[0])*1.1;
 return <g><path d={path} fill="none" stroke={P.line} strokeWidth="5" strokeDasharray={dashed?'10 11':undefined}/>
 {p>0&&<path d={path} fill="none" stroke={color} strokeWidth="6" pathLength={1} strokeDasharray="1" strokeDashoffset={1-p} strokeLinecap="round"/>}
 {p>0&&p<1&&<g transform={`translate(${mid})`} filter="url(#tight-shadow)"><rect x="-43" y="-27" width="86" height="54" rx="15" fill={color}/><path d="M-24 -10 L0 7 L24 -10" fill="none" stroke="white" strokeWidth="4" strokeLinecap="round"/>{label&&<Text x={vertical?Math.min(100,940-mid[0]):0} y={vertical?12:-43} size={34} color={color}>{label}</Text>}</g>}
 </g>;
};

export const Reveal:React.FC<{time:number;at?:number;children:React.ReactNode;dy?:number}>=({time,at=0,children,dy=35})=><g opacity={appear(time,at)} transform={`translate(0 ${lift(time,at,dy)})`}>{children}</g>;

export const Check:React.FC<{x:number;y:number;done:boolean;denied?:boolean}>=({x,y,done,denied=false})=><g transform={`translate(${x} ${y})`}>
 <circle r="27" fill={done?(denied?P.red:P.teal):'#E7E1CF'}/>
 {done&&(denied?<path d="M-9 -9 L9 9 M9 -9 L-9 9" stroke="white" fill="none" strokeWidth="5" strokeLinecap="round"/>:<path d="M-12 0 L-3 10 L14 -12" stroke="white" strokeWidth="5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>)}
 </g>;

export const RequestPaper:React.FC<{time:number;tool?:string;danger?:boolean}>=({time,tool='query_orders',danger=false})=><g transform={`translate(120 ${530+lift(time,1)})`} opacity={appear(time,1)} filter="url(#soft-shadow)">
 <rect width="840" height="440" rx="36" fill={P.surface} stroke={P.line} strokeWidth="2"/>
 <path d="M0 86 H840" stroke={P.line} strokeWidth="2"/>
 <circle cx="43" cy="44" r="9" fill={danger?P.red:P.gold}/>
 <Text x={75} y={60} anchor="start" size={39}>工具调用请求</Text>
 <Text x={790} y={58} size={29} anchor="end" color={P.muted}>示意结构</Text>
 {['工具名','参数','调用标识'].map((label,i)=><g key={label} opacity={appear(time,2+i*1.1)}>
 <Text x={43} y={151+i*106} anchor="start" size={34} color={P.muted}>{label}</Text>
 <rect x="238" y={109+i*106} width={Math.max(1,548*smooth(time,3+i*1.1,1))} height="64" rx="14" fill={danger?P.redLight:i===0?P.goldLight:i===1?P.blueLight:P.tealLight}/>
 <Text x={262} y={153+i*106} size={i===1?37:42} mono color={i===0&&danger?P.red:P.ink} anchor="start">{i===0?tool:i===1?'date: "昨天"':'c01'}</Text>
 </g>)}
 </g>;

export const GateRows:React.FC<{time:number;denied?:boolean}>=({time,denied=false})=>{
 const labels=['工具已注册','参数格式正确',denied?'没有删除权限':'具备只读权限'];
 return <g transform="translate(130 565)" filter="url(#soft-shadow)">
 <rect width="820" height="390" rx="35" fill={P.surface} stroke={P.line} strokeWidth="2"/>
 <path d="M88 80 V310" stroke={P.line} strokeWidth="4"/>
 {labels.map((label,i)=>{const done=time>4+i*3;return <g key={label} opacity={appear(time,.8+i*.3)}>
 <Check x={88} y={76+i*118} done={done} denied={denied&&i===2}/>
 <Text x={153} y={91+i*118} anchor="start" color={done&&i===2&&denied?P.red:P.ink} size={44}>{label}</Text>
 <path d={`M570 ${77+i*118} h124`} stroke={done?(denied&&i===2?P.red:P.teal):P.line} strokeWidth="6" strokeLinecap="round"/>
 </g>})}
 </g>;
};

export const CountBar:React.FC<{count:number;total:number;x?:number;y:number}>=({count,total,x=540,y})=><g transform={`translate(${x} ${y})`}>
 <rect x="-360" y="-65" width="720" height="130" rx="28" fill={P.ink}/>
 <Text x={-175} y={20} size={50} color="white">{count} 条记录</Text><path d="M0 -35 V35" stroke="#677077" strokeWidth="2"/>
 <Text x={174} y={20} size={50} color="#A9E6CF">¥ {total}</Text>
 </g>;

export const Emphasis:React.FC<{x?:number;y:number;children:React.ReactNode;color?:string;time:number;at?:number}>=({x=540,y,children,color=P.gold,time,at=0})=><g opacity={appear(time,at)}>
 <path d={`M${x-320} ${y+17} h${640*smooth(time,at+.3,1)}`} stroke={color} strokeWidth="23" strokeOpacity=".2" strokeLinecap="round"/>
 <Text x={x} y={y} size={55} weight={800}>{children}</Text>
 </g>;
