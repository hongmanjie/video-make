import React from 'react';
import {Img,staticFile} from 'remotion';
import {Props,ink,muted,blue,amber,anchor,mark,mix,clamp,ease,Defs,FloatRect,Word,Lights,Pointer} from './kit';

const font=(s:string,max:number,width:number)=>Math.min(max,width/Array.from(s).reduce((a,c)=>a+(c.charCodeAt(0)>255?1:.59),0));
const write=(s:string,p:number)=>Array.from(s).slice(0,Math.floor(clamp(p)*Array.from(s).length)).join('');

// Keep the full source in view until a specific area has been indicated.
// focus uses the source image's own normalized coordinates, never CSS pixels.
export const PhotoFocus:React.FC<Props>=p=>{
 const items=p.shot?.photos;
 if(!items?.length)throw Error('photo-focus needs shot.photos');
 const dark=p.shot?.look==='ink';
 return <g data-cover-unit="evidence"><Defs/>{items.map((pic,i)=>{
   const a=anchor(p,i*2),b=anchor(p,i*2+1),leave=ease(anchor(p,i*2+2)/.64);
   if((a<0&&i>0)||leave===1)return null;
   const inP=ease(a/.64),rect=ease(b/.41),zoom=ease((b-.48)/.76);
   const [fx,fy,fw,fh]=pic.focus??[0,0,1,1];
   const w0=Math.min(1640,666*pic.aspect),h0=w0/pic.aspect;
   const sc=Math.min(1550/(fw*w0),653/(fh*h0));
   const scale=mix(1,sc,zoom),w=w0*scale,h=h0*scale;
   const x=mix(900-w0/2,900-(fx+fw/2)*w0*sc,zoom),y=mix(302-h0/2,302-(fy+fh/2)*h0*sc,zoom);
   const rx=x+w*fx,ry=y+h*fy,rw=w*fw,rh=h*fh;
   const cw=mix(w0,w0*fw*sc,zoom),ch=mix(h0,h0*fh*sc,zoom),cx=900-cw/2,cy=302-ch/2;
   return <g key={pic.src+i} opacity={i===0?1:inP} transform={mark((i===0?0:1-inP)*1880-leave*1880,0)}>
    <g transform={'rotate('+((1-inP)*-3+leave*3)+' 900 315)'}>
     <FloatRect x={cx-12} y={cy-12} w={cw+24} h={ch+24} r={24}/>
     <foreignObject x={cx} y={cy} width={cw} height={ch}>
      <div style={{width:cw,height:ch,overflow:'hidden',borderRadius:13,position:'relative'}}>
       <Img src={staticFile(pic.src)} style={{position:'absolute',left:x-cx,top:y-cy,width:w,height:h}}/>
      </div>
     </foreignObject>
     <g opacity={ease(b/.15)*(1-ease((b-1.44)/.48))}>
      <rect x={rx} y={ry} width={rw*rect} height={rh*rect} fill="#277dff0c" stroke={blue} strokeWidth={5} rx={13}/>
      <g opacity={1-zoom}><Pointer x={rx+rw*rect} y={ry+rh*rect} down={1-zoom}/></g>
     </g>
    </g>
    {pic.label&&<Word x={900} y={711} w={660} size={font(pic.label,50,1590)} c={dark?'white':ink}>{pic.label}</Word>}
   </g>;
  })}</g>;
};

// A transcript supplied by the author. Text is illustrated and never executed.
export const Terminal:React.FC<Props>=p=>{
 const data=p.shot?.shell;if(!data)throw Error('terminal-run needs shot.shell');
 const [a,b,c,d]=[0,1,2,3].map(i=>anchor(p,i));
 const print=ease(b/.52),select=ease((b-.48)/.47),edit=ease(c/.48),send=ease(d/.3);
 const {name,command,output,highlight,changed,result}=data;
 const grow=ease(a/.45),pos=245+highlight*68;
 const dur=(p.motionCues![1].at-p.motionCues![0].at)*.8;
 const fix=(p.motionCues![3].at-p.motionCues![2].at)*.78;
 const typed=write(command,a/dur),rerun=write(changed,c/fix);
 const recolor=p.shot?.look==='ink'?'#b2d7ff':'#456782';
 return <g data-cover-unit="terminal"><Defs/>
  <g transform={mark(900,334+44*(1-grow),.943+grow*.057)}>
   <g transform="translate(-740 -339)">
    <FloatRect x={0} y={0} w={1480} h={678} r={31} fill="#101927"/>
    <rect x={0} y={0} width={1480} height={678} rx={31} stroke="#a7ccff66" fill="none" strokeWidth={2}/>
    <Lights x={52} y={43}/><Word x={740} y={56} size={54} c="#c6d0e3">{name}</Word>
    <path d="M1 87h1478" stroke="#384258" strokeWidth={2}/>
    {[typed,rerun].map((str,i)=>{
     const y=i?527:175,isActive=i?d<0:b<0;
     return (i===0||c>=0)&&<g key={i}>
      <Word x={54} y={y} size={52} c="#68e5bc" align="start" mono>❯</Word>
      <Word x={119} y={y} size={font(i?changed:command,52,1280)} c="white" mono align="start" w={560}>{str}{isActive?'▎':''}</Word>
     </g>;
    })}
    <rect x={96} y={pos-51} rx={11} width={1314*select} height={69} fill="#ff784c" opacity={.17*(1-edit)}/>
    {output.map((row,i)=><g key={i} opacity={clamp(print*1.5-i*.14)} transform={mark(0,(1-print)*20)}>
     <Word x={119} y={245+i*68} size={font(row,50,1270)} c={i===highlight?'#ffad79':'#a4bad7'} mono align="start" w={500}>{row}</Word>
    </g>)}
    <g opacity={send} transform={mark(0,21*(1-send))}>
     <Word x={119} y={613} size={font(result,52,1270)} c="#65e8c1" mono align="start">{result}</Word>
    </g>
   </g>
  </g>
  {!p.closeUp&&<Word x={900} y={728} size={27} c={recolor} w={570}>终端演示</Word>}
 </g>;
};

const layerPath='M-314 -13L-22 -127Q0 -135 22 -127L314 -13Q346 0 314 13L22 127Q0 135 -22 127L-314 13Q-346 0 -314 -13Z';
export const LayerModel:React.FC<Props>=p=>{
 const s=p.shot?.stack;if(!s)throw Error('layer-model needs shot.stack');
 const [a,b,c,d]=[0,1,2,3].map(i=>anchor(p,i));
 const dark=p.shot?.look==='ink',fg=dark?'#edf6ff':ink;
 const split=ease(b/.75),out=ease(c/.63),back=ease(d/.75);
 const distance=335/(s.layers.length-1);
 const y=(i:number)=>332+(i-(s.layers.length-1)/2)*mix(38,distance,split*(1-back));
 const side=mix(900,548,split*(1-back));
 return <g data-cover-unit="layers">
  <defs>
   <linearGradient id="glacier" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#d9fcff"/><stop offset=".56" stopColor="#6bb9ff"/><stop offset="1" stopColor="#3676ff"/></linearGradient>
   <linearGradient id="tangerine" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#ffedac"/><stop offset=".64" stopColor="#ff9647"/><stop offset="1" stopColor="#fa562b"/></linearGradient>
   <radialGradient id="ground"><stop stopColor="#0057c5" stopOpacity=".4"/><stop offset="1" stopColor="#0057c5" stopOpacity="0"/></radialGradient>
  </defs>
  <ellipse cx={side} cy={y(s.layers.length-1)+150} rx={442} ry={94} fill="url(#ground)"/>
  <g opacity={1-split+back}><Word x={900} y={34} size={55} c={fg}>{s.title}</Word></g>
  {[...s.layers].reverse().map((label,j)=>{
   const i=s.layers.length-1-j,arrive=ease((a-j*.075)/.51);
   const hot=s.active===i,pluck=out*(1-back),dx=(hot?237:-58)*pluck,opacity=1-(hot?0:.54)*pluck;
   const x=side+dx,cy=y(i)-123*(1-arrive);
   const ly=127+411/(s.layers.length-1)*i;
   return <g key={i} opacity={opacity}>
    <g transform={mark(x,cy,.87+arrive*.13)} opacity={.42+.58*arrive}>
     <path d="M-330 0v33Q-330 42 -314 48L-22 162Q0 170 22 162L314 48Q330 41 330 33V0Z" fill={hot?'#e6641d':'#1471d8'}/>
     <path d="M0 133V166L314 48Q330 41 330 33V0Z" fill="#081c5554"/>
     <path d={layerPath} fill={hot?'url(#tangerine)':'url(#glacier)'} stroke="#ffffffb0" strokeWidth={3}/>
     <path d={layerPath} transform="scale(.86)" fill="none" stroke="#ffffff6e" strokeWidth={2.5}/>
     <g transform="matrix(1 .38 -1 .38 0 0)">
      {Array.from({length:4},(_,k)=><rect key={k} x={-88} y={-71+k*38} width={[148,104,178,129][k]} height={19} rx={9} fill={hot?'#a93010':'#0049bc'} opacity=".58"/>)}
     </g>
    </g>
    <g opacity={split*(1-back)}>
     <path d={'M'+(x+294)+' '+cy+' L1142 '+ly+' H1200'} fill="none" stroke={hot?amber:'#83a6cd'} strokeWidth={3}/>
     <circle cx={x+294} cy={cy} r={7} fill={hot?amber:blue} stroke="#fff" strokeWidth={3}/>
     <Word x={1233} y={ly+15} align="start" c={hot?(dark?'#ff9c5b':'#cb4809'):fg} size={font(label,52,517)}>{label}</Word>
     {hot&&<g opacity={pluck}><Word x={1235} y={ly+79} size={font(s.detail,49,510)} c={dark?'#f0f6ff':muted} align="start">{s.detail}</Word></g>}
    </g>
   </g>;
  })}
 </g>;
};
