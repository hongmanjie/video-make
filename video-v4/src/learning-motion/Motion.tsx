import React from 'react';
import raw from '../llm-motion-clock.json';
import {P} from '../palette';
import {Text} from '../Objects';
export {P,Text};
export const Navy='#243447',Mint='#9EDBC8',Gold='#E3BB69',Blue='#9ABCF4';
type Beat={start:number;end:number;text:string;normalized:string;chars:number[]};
type Clock={start:number;duration:number;beats:Record<string,Beat>};
const clocks=raw as Record<string,Clock>;
export const clock=(id:string)=>clocks[id];
export const clamp=(p:number)=>Math.max(0,Math.min(1,p));
export const ease=(p:number)=>{const v=clamp(p);return v*v*v*(v*(v*6-15)+10);};
export const move=(t:number,a:number,b:number)=>ease((t-a)/Math.max(.001,b-a));
export const lerp=(a:number,b:number,p:number)=>a+(b-a)*p;
export const q=(c:Clock,id:string,phrase?:string)=>{
 const b=c.beats[id];if(!b)throw new Error('Missing observed beat '+id);
 if(!phrase)return b.start;
 const key=phrase.toLowerCase().replace(/[^\u3400-\u9fffA-Za-z0-9]/g,'');const i=b.normalized.indexOf(key);
 if(i<0)throw new Error('Missing phrase '+id+' / '+phrase);return b.chars[i];
};
export const z=(c:Clock,id:string)=>c.beats[id].end;
export const during=(t:number,a:number,b:number,fade=.55)=>move(t,a,a+fade)*(1-move(t,b-fade,b));
export const progress=(t:number,c:Clock,id:string)=>move(t,q(c,id),z(c,id));
export const Head:React.FC<{children:React.ReactNode}>=({children})=><Text x={540} y={92} size={46}>{children}</Text>;
export const Note:React.FC<{children:React.ReactNode;y?:number}>=({children,y=1260})=><Text x={540} y={y} size={29} color={P.muted} weight={500}>{children}</Text>;
export const Card:React.FC<{x:number;y:number;w:number;h:number;dark?:boolean;color?:string;children?:React.ReactNode;opacity?:number}>=({x,y,w,h,dark=false,color=P.line,children,opacity=1})=><g opacity={opacity}><rect x={x} y={y} width={w} height={h} rx="26" fill={dark?Navy:P.surface} stroke={color} strokeWidth="2"/>{children}</g>;
export const Chip:React.FC<{x:number;y:number;w?:number;label:string;color?:string;dark?:boolean;opacity?:number;size?:number}>=({x,y,w=150,label,color=P.blue,dark=false,opacity=1,size=44})=><g transform={`translate(${x} ${y})`} opacity={opacity}><rect x={-w/2} y="-40" width={w} height="80" rx="18" fill={dark?Navy:P.surface} stroke={color} strokeWidth="2.5"/><Text x={0} y={16} size={size} color={dark?'#F3F1E7':color}>{label}</Text></g>;
export const Reveal:React.FC<{p:number;children:React.ReactNode;dy?:number}>=({p,children,dy=30})=><g opacity={p} transform={`translate(0 ${(1-p)*dy})`}>{children}</g>;
type Vec=[number,number];
export const point=(a:Vec,b:Vec,c:Vec,d:Vec,p:number):Vec=>{const u=1-p;return [u*u*u*a[0]+3*u*u*p*b[0]+3*u*p*p*c[0]+p*p*p*d[0],u*u*u*a[1]+3*u*u*p*b[1]+3*u*p*p*c[1]+p*p*p*d[1]];};
export const Flow:React.FC<{a:Vec;b:Vec;c?:Vec;d?:Vec;p:number;color?:string;label?:string;trace?:number;width?:number}>=({a,b,c=[a[0],b[1]],d=[b[0],a[1]],p,color=P.blue,label,trace=1,width=5})=>{
 const v=clamp(p),pos=point(a,c,d,b,v);return <g>
 <path d={`M${a} C${c} ${d} ${b}`} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1-clamp(trace)} opacity={.3+.45*clamp(trace)}/>
 {p>0&&p<1&&<g transform={`translate(${pos[0]} ${pos[1]})`}>{label?<><rect x={-Math.max(36,label.length*20)} y="-32" width={Math.max(72,label.length*40)} height="64" rx="14" fill={P.surface} stroke={color} strokeWidth="2"/><Text x={0} y={14} size={37} color={color}>{label}</Text></>:<><circle r="17" fill={color} opacity=".16"/><circle r="8" fill={color}/></>}</g>}
 </g>;
};
export const Draw:React.FC<{d:string;p:number;color?:string;width?:number}>=({d,p,color=P.blue,width=5})=><path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1-clamp(p)} opacity={clamp(p)*.85}/>;
export const Marker:React.FC<{x:number;y:number;w:number;p:number;color?:string}>=({x,y,w,p,color=P.gold})=><path d={`M${x} ${y} H${x+w*clamp(p)}`} stroke={color} strokeWidth="18" opacity=".25" strokeLinecap="round"/>;
export const Model:React.FC<{x:number;y:number;p:number;scale?:number;label?:string;locked?:boolean}>=({x,y,p,scale=1,label='模型计算',locked=false})=>{
 const phase=clamp(p)*3;
 return <g transform={`translate(${x} ${y}) scale(${scale})`}>
 <path d="M-295 -120 L-277 -142 H282 L302 -122 V133 L282 151 H-277 L-295 132Z" fill="#142635" opacity=".15"/>
 <rect x="-300" y="-150" width="600" height="285" rx="31" fill={Navy}/>
 {[0,1,2].map(col=>Array.from({length:5},(_,i)=>{const cx=-195+col*195,cy=-75+i*37;return <g key={col+'-'+i}>
 {col<2&&[0,1,2,3,4].map(j=><path key={j} d={`M${cx} ${cy} C${cx+90} ${cy} ${cx+95} ${-75+j*37} ${cx+195} ${-75+j*37}`} stroke={col<phase?Gold:'#506174'} strokeWidth={1.5} opacity={col<phase?.45:.25}/>)}
 <circle cx={cx} cy={cy} r={10} fill={col<phase?Gold:Blue}/>
 </g>;}))}
 {p>0&&p<1&&[0,1,2].map(i=>{const v=clamp((p-i*.12)/.73),pos=point([-195,-75+i*74],[-135,-75+i*74],[135,73-i*74],[195,73-i*74],v);return <g key={'calculation-'+i}><circle cx={pos[0]} cy={pos[1]} r="15" fill={Mint} opacity=".18"/><circle cx={pos[0]} cy={pos[1]} r="6" fill={Mint}/></g>;})}
 <Text x={0} y={107} size={39} color={Gold}>{label}</Text>
 {locked&&<g transform="translate(254 -127)"><rect x="-21" y="-3" width="42" height="37" rx="8" fill={Mint}/><path d="M-13 -3 V-19 Q0 -39 13 -19 V-3" fill="none" stroke={Mint} strokeWidth="6"/></g>}
 </g>;
};
export const Vector:React.FC<{x:number;y:number;w?:number;seed?:number;p?:number;color?:string}>=({x,y,w=530,seed=0,p=1,color=P.teal})=><g transform={`translate(${x} ${y})`}>{Array.from({length:12},(_,j)=>{const v=move(p,j/16,(j+4)/16);return <rect key={j} x={j*w/12} y={-15-(((j*7+seed*3)%8)/8)*15*v} width={w/12-8} height={(22+((j*13+seed*7)%29))*v} rx="5" fill={color} opacity={.35+((j*5+seed)%6)*.11}/>;})}</g>;
export const typed=(text:string,p:number)=>Array.from(text).slice(0,Math.floor(clamp(p)*Array.from(text).length)).join('');
