import React from 'react';

export const blue='#1266ed', ink='#142641', grey='#566780';
export const ramp=(t:number,a:number,d:number)=>Math.max(0,Math.min(1,(t-a)/d));
export const ease=(u:number)=>u*u*(3-2*u);
export const out=(u:number)=>1-(1-u)**3;
export const mix=(a:number,b:number,u:number)=>a+(b-a)*u;
export const textWidth=(s:string)=>Array.from(s).reduce((a,c)=>a+(/[\x00-\x7F]/.test(c)?.59:1),0);
export const Type:React.FC<{x:number;y:number;children:React.ReactNode;size?:number;color?:string;weight?:number;center?:boolean;mono?:boolean}>=
({x,y,children,size=31,color=ink,weight=520,center,mono})=><text x={x} y={y} fill={color} fontFamily={mono?'Consolas, monospace':'V4Noto, sans-serif'} fontSize={size} fontWeight={weight} textAnchor={center?'middle':'start'}>{children}</text>;
export const Definitions=()=> <defs>
 <linearGradient id="studio-blue" x2="1" y2="1"><stop stopColor="#48b5ff"/><stop offset=".57" stopColor="#1264f6"/><stop offset="1" stopColor="#473be2"/></linearGradient>
 <linearGradient id="studio-pane" x2="0" y2="1"><stop stopColor="#ffffff"/><stop offset="1" stopColor="#f7faff"/></linearGradient>
 <filter id="studio-shadow" x="-25%" y="-25%" width="150%" height="170%" colorInterpolationFilters="sRGB"><feDropShadow dx="0" dy="12" stdDeviation="14" floodColor="#123364" floodOpacity=".17"/></filter>
 <filter id="studio-lift" x="-45%" y="-45%" width="190%" height="200%"><feDropShadow dx="0" dy="3" stdDeviation="4" floodColor="#142742" floodOpacity=".28"/></filter>
</defs>;

export const MacWindow:React.FC<{w:number;title:string;dark?:boolean;children:React.ReactNode}>=({w,title,dark,children})=><g>
 <rect width={w} height="630" rx="32" fill={dark?'#101929':'url(#studio-pane)'} stroke={dark?'#455168':'#c1cfe1'} strokeWidth="1.6" filter="url(#studio-shadow)"/>
 <path d={`M0 32Q0 0 32 0H${w-32}Q${w} 0 ${w} 32V76H0Z`} fill={dark?'#1e283b':'#f3f6facc'}/>
 <path d={`M0 76H${w}`} stroke={dark?'#35425b':'#dce3ef'} strokeWidth="2"/>
 {['#ff6059','#ffbd44','#28c841'].map((c,i)=><circle key={c} cx={38+i*33} cy="39" r="10.8" fill={c} stroke="#0001"/>)}
 <Type x={w/2} y={49} center size={27} weight={650} color={dark?'#e7efff':ink}>{title}</Type>
 {[0,1,2].map(i=><circle key={i} cx={w-69+i*14} cy="39" r="4" fill={dark?'#dbe3f6':'#61718c'}/>)}
 {children}
</g>;

export const Pointer=({x,y,press,opacity=1}:{x:number;y:number;press:number;opacity?:number})=><g transform={`translate(${x} ${y})`} opacity={opacity}>
 <circle r={10+press*41} stroke="#3185ff" strokeWidth={5*(1-press)} fill="none" opacity={Math.sin(press*Math.PI)}/>
 <path d="M0 0L6 50L18 37L28 58L38 53L28 33L46 31Z" fill="#101522" stroke="white" strokeLinejoin="round" strokeWidth="4.2" transform={`scale(${1-.16*Math.sin(press*Math.PI)})`} filter="url(#studio-lift)"/>
</g>;

export const Spark=({x,y}:{x:number;y:number})=><g transform={`translate(${x} ${y})`}>
 <rect width="51" height="51" rx="16" fill="url(#studio-blue)"/>
 <path d="M24 6Q25 24 42 26Q25 27 24 45Q22 27 6 26Q22 24 24 6M38 4Q39 11 46 12Q39 13 38 20Q37 13 30 12Q37 11 38 4" fill="white"/>
</g>;
