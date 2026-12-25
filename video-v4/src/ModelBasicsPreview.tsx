import React from 'react';
import {useCurrentFrame,useVideoConfig} from 'remotion';
import {Paper} from './Lesson';
import {Bubble,DrawingDefs,ModelCore,Route,Tag,Text} from './Objects';
import {appear,mix,smooth} from './motion';
import {P} from './palette';

// Hand-authored explanatory drawings, not actual tokenizer results, feature
// values, diffusion samples or generated-video benchmarks.
const Cup:React.FC<{x:number;y:number;s?:number;blue?:boolean}>=({x,y,s=1,blue=false})=><g transform={`translate(${x} ${y}) scale(${s})`}>
 <ellipse cx="2" cy="84" rx="100" ry="16" fill="#31404A" opacity=".12"/>
 <path d="M64 -53 C150 -65 145 55 66 43" fill="none" stroke={blue?'#315A95':'#973F34'} strokeWidth="21"/>
 <path d="M64 -53 C131 -62 132 39 67 29" fill="none" stroke={blue?'#789ACE':'#E98063'} strokeWidth="11"/>
 <path d="M-75 -73 Q-79 -88 -60 -90 H61 Q78 -88 75 -73 L66 58 Q61 87 0 88 Q-62 87 -66 58 Z" fill={blue?'#5D81BB':'url(#ceramic)'} stroke={blue?'#315A95':'#953E32'} strokeWidth="3"/>
 <ellipse cy="-76" rx="75" ry="18" fill={blue?'#97B2D8':'#F9B19A'} stroke={blue?'#315A95':'#953E32'} strokeWidth="3"/>
 <ellipse cy="-76" rx="61" ry="11" fill="#633F35"/>
 <path d="M-46 -47 L-42 37" stroke="#FFE4D5" strokeWidth="11" strokeLinecap="round" opacity=".70"/>
</g>;

const TableScene=()=><>
 <rect width="500" height="300" fill="#E8EEEA"/>
 <path d="M0 230 H500 V300 H0Z" fill="#D6C6AB"/>
 <rect x="307" y="184" width="145" height="56" rx="6" fill="#5F82C8" stroke="#315C9A" strokeWidth="2"/>
 <path d="M318 227 H443" stroke="#E4E8EA" strokeWidth="9"/>
 <Cup x={164} y={181} s={.65}/>
</>;

const Topic:React.FC<{name:string;note:string}>=({name,note})=><>
 <Tag x={540} y={60} w={700} text={name}/>
 <Text x={540} y={138} size={32} color={P.muted}>{note}</Text>
</>;

const Language:React.FC<{t:number}>=({t})=>{
 const parts=['穿','上','外套','。'];
 const round=Math.min(3,Math.max(0,Math.floor((t-3)/2.6)));
 const local=Math.max(0,t-(3+round*2.6));
 const arrived=t>=3&&local>=1.65;
 const count=t<3?0:round+(arrived?1:0);
 const choices=[['穿','带','注意'],['上','好','一件'],['外套','衣服','围巾'],['。','，','哦']][round];
 const sentence='天冷了，记得'+parts.slice(0,count).join('');
 const flight=smooth(local,.85,.8);
 return <>
  <Topic name="LLM · 语言生成" note="候选和分块仅作示意"/>
  <Bubble x={540} y={265} w={880} lines={[sentence+(count?'':'……')]}/>
  <Route a={[540,363]} b={[540,420]} p={smooth(t,.5,.9)} color={P.gold}/>
  <ModelCore x={540} y={555} s={.68} label={false} active={1}/>
  <Text x={540} y={770} size={37} color={P.muted}>接下来，哪一段更合适？</Text>
  {choices.map((word,i)=><g key={i} opacity={appear(t,1.1+i*.1)}>
   <rect x={120+i*288} y="814" width="264" height="122" rx="24" fill={i===0&&local>.55?P.goldLight:P.surface} stroke={i===0&&local>.55?P.gold:P.line} strokeWidth={i===0&&local>.55?4:2}/>
   <Text x={252+i*288} y={891} size={53} color={i===0&&local>.55?'#775718':P.muted}>{word}</Text>
  </g>)}
  <g opacity={appear(t,2.6)}>
   <path d="M965 1115 C1040 1100 1035 550 713 550" fill="none" stroke={P.blue} strokeWidth="4" strokeDasharray="8 9"/>
   <path d="M728 537 L709 550 L728 563" fill="none" stroke={P.blue} strokeWidth="5" strokeLinecap="round"/>
   <Text x={835} y={1020} size={36} color={P.blue}>带上刚生成的内容</Text>
   <rect x="100" y="1080" width="880" height="134" rx="29" fill={P.ink}/>
   <Text x={137} y={1166} size={49} anchor="start" color="white">{sentence}</Text>
  </g>
  {t>=3&&!arrived&&local>.85&&<g transform={`translate(${mix(252,137+(6+parts.slice(0,round).join('').length)*49+parts[round].length*24.5,flight)} ${mix(875,1148,flight)})`}>
   <rect x="-58" y="-39" width="116" height="78" rx="17" fill={P.goldLight} stroke={P.gold} strokeWidth="2"/>
   <Text x={0} y={17} size={42}>{parts[round]}</Text>
  </g>}
 </>;
};

const Vision:React.FC<{t:number}>=({t})=>{
 const split=smooth(t,1.6,2.7),encode=smooth(t,4.5,1.5);
 const changed=t>=11;
 return <>
  <Topic name="VLM · 视觉理解" note="图文连接架构示意；分块数与数值为教学示意"/>
  <Bubble x={540} y={250} w={880} lines={[changed?'杯子是什么颜色？':'红杯子在书的哪边？']}/>
  <g opacity={appear(t,3.8,1)} transform="translate(320 350) scale(.88)"><TableScene/></g>
  {Array.from({length:12},(_,i)=>{
   const c=i%4,r=Math.floor(i/4);
   const x=mix(160+c*190,130+i*66,split),y=mix(350+r*152,752,split),w=mix(190,58,split),h=mix(152,46.4,split);
   return <g key={i} transform={`translate(${x} ${y})`}>
    <svg width={w} height={h} viewBox={`${c*125} ${r*100} 125 100`} overflow="hidden" opacity={1-encode}>
     <TableScene/>
    </svg>
    <rect x="1" y="1" width={w-2} height={h-2} rx={mix(0,5,split)} fill="none" stroke={encode?P.blue:'white'} strokeWidth={mix(.1,2,split)}/>
    <g opacity={encode}>
     <rect width="58" height="46.4" rx="5" fill={i===4||i===5?P.redLight:i===7||i===11?P.blueLight:P.surface}/>
     {Array.from({length:6},(_,j)=><rect key={j} x={6+j*8} y={8+(i*7+j*11)%15} width="5" height={13+(i*13+j*7)%17} rx="1.5" fill={i===4||i===5?P.red:P.blue} opacity={.35+(j%3)*.22}/>)}
    </g>
    <text x={w/2} y={h+24} textAnchor="middle" fill={P.muted} fontSize={21} fontFamily="Consolas,monospace" opacity={split}>{String(i+1).padStart(2,'0')}</text>
   </g>;
  })}
  <Text x={540} y={686} size={37} color={P.blue} opacity={appear(t,3.6)}>每块变成一组数，也保留位置信息</Text>
  <Route a={[540,850]} b={[540,883]} p={smooth(t,6.4,.75)} color={P.blue}/>
  <Route a={[962,250]} b={[698,1003]} c1={[1035,260]} c2={[1035,1003]} p={smooth(t,6.2,1.5)} color={P.gold}/>
  <ModelCore x={540} y={1018} s={.58} label={false} active={t>7?1:0}/>
  <g opacity={appear(t,8)}>
   <rect x="180" y="1170" width="720" height="92" rx="25" fill={P.tealLight} stroke={P.teal} strokeWidth="2"/>
   <Text x={540} y={1229} size={43} color={P.teal}>{changed?(t>12?'红色。':'……'):'杯子在书的左边。'}</Text>
  </g>
 </>;
};

const noise=(i:number)=>{let n=Math.imul(i+19,0x45d9f3b);n=Math.imul(n^(n>>>16),0x45d9f3b);return ((n^(n>>>16))>>>0)/4294967295;};

// This field visualizes decreasing uncertainty only. It is not an actual
// latent tensor or a mathematically faithful denoiser. The decoder is separate.
const SamplingField:React.FC<{stage:number;x:number;y:number;size:number}>=({stage,x,y,size})=><g transform={`translate(${x} ${y})`}>
 {Array.from({length:400},(_,i)=>{
  const c=i%20,r=Math.floor(i/20),u=c/19,v=r/19;
  const cup=u>.30&&u<.67&&v>.29&&v<.77;
  const target=cup?[199,94,74]:v>.8?[213,194,161]:[218,229,220];
  const strength=[1,.76,.46,.20][stage];
  const rgb=target.map((channel,j)=>Math.round(mix(channel,noise(i*3+j+47)*255,strength)));
  return <rect key={i} x={c*size/20} y={r*size/20} width={size/20+.25} height={size/20+.25} fill={`rgb(${rgb.join(',')})`}/>;
 })}
</g>;

const ImageSampling:React.FC<{t:number}>=({t})=>{
 const step=Math.min(3,Math.max(0,Math.floor((t-1.8)/2.3)));
 const local=Math.max(0,t-(1.8+step*2.3));
 const decoded=smooth(t,11.8,1.0),closeLoop=1-smooth(t,11,.7);
 const panelX=mix(100,190,decoded),panelY=384,panelW=mix(502,700,decoded),panelH=mix(500,608,decoded);
 return <>
  <Topic name="图像模型 · 逐步采样" note="采样关系示意，非模型真实中间结果"/>
  <Bubble x={540} y={250} w={880} lines={['一只放在桌上的红杯子']}/>
  <rect x={panelX} y={panelY} width={panelW} height={panelH} rx="28" fill={P.surface} stroke={P.line} strokeWidth="2" filter="url(#soft-shadow)"/>
  <clipPath id="v4-sampling-panel"><rect x={panelX+3} y={panelY+3} width={panelW-6} height={panelH-6} rx="25"/></clipPath>
  <g clipPath="url(#v4-sampling-panel)">
   <g opacity={1-decoded}><SamplingField stage={step} x={panelX+22} y={panelY+22} size={panelW-44}/></g>
   <g opacity={decoded} transform={`translate(${panelX} ${panelY})`}>
    <rect width={panelW} height={panelH} fill="#E8EEEA"/>
    <path d={`M0 ${panelH*.70} H${panelW} V${panelH} H0Z`} fill="#D6C6AB"/>
    <Cup x={panelW/2-35} y={panelH*.59} s={1.55}/>
   </g>
  </g>
  <Text x={panelX+panelW/2} y={mix(945,1109,decoded)} size={mix(37,43,decoded)} color={decoded>.5?P.teal:P.ink}>{decoded>.5?'解码，得到可见图像':step===0?'从随机噪声开始':`第 ${step} 次更新后的状态`}</Text>
  <g opacity={closeLoop}>
   <g transform="translate(685 485)">
    <rect width="290" height="185" rx="26" fill="#253B50" stroke="#597F9E" strokeWidth="2"/>
    <path d="M27 45 H259 M27 139 H259" stroke="#8BB7CB" strokeWidth="2" opacity=".5"/>
    <Text x={145} y={107} size={42} color="#F1F8F7">去噪模型</Text>
   </g>
   <Route a={[605,567]} b={[682,567]} c1={[625,567]} c2={[660,567]} p={smooth(local,.05,.6)} color={P.blue}/>
   <Route a={[831,675]} b={[604,785]} c1={[831,800]} c2={[720,785]} p={smooth(local,.75,.75)} color={P.teal}/>
   <Route a={[540,337]} b={[831,480]} c1={[540,363]} c2={[831,370]} p={smooth(t,.3,1.2)} color={P.gold}/>
   <Text x={830} y={858} size={36} color={P.teal}>预测 → 按规则更新</Text>
   <Text x={540} y={1035} size={37} color={P.muted}>更新后的状态，继续送回模型</Text>
   <path d="M185 1110 H900" stroke={P.line} strokeWidth="6"/>
   {[0,1,2,3].map(i=><g key={i} transform={`translate(${185+i*238} 1110)`}>
    <circle r="15" fill={i<=step?P.teal:P.line}/>
    <Text x={0} y={64} size={33} color={i===step?P.teal:P.muted}>{['噪声','更新1','更新2','更新3'][i]}</Text>
   </g>)}
  </g>
 </>;
};

const VideoSpace:React.FC<{t:number}>=({t})=>{
 const settle=smooth(t,1.4,1.7),consistent=t>=8.4;
 return <>
  <Topic name="视频模型 · 时间联系" note="连续性与失败情况均为教学示意"/>
  <Bubble x={540} y={250} w={880} lines={['让红杯子从书后经过']}/>
  {[0,1,2,3].map(i=>{
   const column=[0,1,1,0][i];
   const x=mix(95+column*475+(column?35:-35),95+column*475,settle);
   const y=375+Math.floor(i/2)*430;
   return <g key={i} transform={`translate(${x} ${y}) scale(1.13)`}>
    <rect width="360" height="280" rx="21" fill={P.surface} stroke={i===2&&!consistent?P.red:P.blue} strokeWidth={i===2&&!consistent?4:2} filter="url(#tight-shadow)"/>
    <Text x={25} y={45} size={31} color={P.blue} anchor="start">{String(i+1).padStart(2,'0')}</Text>
    <path d="M18 232 H342" stroke="#CEC4AF" strokeWidth="3"/>
    <Cup x={80+i*64} y={185} s={.45} blue={i===2&&!consistent}/>
    <rect x="165" y="99" width="48" height="137" rx="5" fill="#547AAE" stroke="#2C4B7F" strokeWidth="2"/>
    <path d="M173 111 V220" stroke="#D4E1EB" strokeWidth="4"/>
    {i===2&&!consistent&&<g stroke={P.red} strokeWidth="5" strokeLinecap="round"><path d="M295 28 L320 53 M320 28 L295 53"/></g>}
    <circle cx={80+i*64} cy={185} r="59" fill="none" stroke={P.teal} strokeWidth="2.5" strokeDasharray="5 6" opacity={appear(t,8.4)}/>
   </g>;
  })}
  <g opacity={appear(t,3.2)}>
   <path d="M490 535 H561 M775 702 V793 M566 965 H492" fill="none" stroke={consistent?P.teal:P.line} strokeWidth="5" strokeLinecap="round"/>
   <path d="M546 523 L561 535 L546 547 M763 778 L775 793 L787 778 M507 953 L492 965 L507 977" fill="none" stroke={consistent?P.teal:P.line} strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"/>
  </g>
  <Tag x={540} y={1230} text={consistent?'位置会变，被挡住的仍是同一只杯子':'只顾每一帧，杯子可能突然变样'} w={900} color={consistent?P.teal:P.red}/>
 </>;
};

const captions=[
 ['天冷了，记得……你会怎么接？','模型会结合前文，算出下一段的候选。','选出的内容接回去，再算下一段。','一段回答，就是这样逐步生成的。'],
 ['这张图里，杯子在书的哪边？','图片先变成一组组模型能处理的数。','模型既要看图，也得知道你在问什么。','图片没换，换个问题，回答也会变。'],
 ['红杯子还没出现，起点是一份随机噪声。','文字提供条件，模型预测该怎样调整。','按规则更新，再把新状态送回去。','多次更新后，解码成我们看见的图。'],
 ['每一帧都有杯子，就算连贯了吗？','你看，这一帧连杯子的颜色都变了。','画面之间得有关联，才能保住同一个主体。','被书挡住，再出现，还是那只红杯子。']
];

export const ModelBasicsPreview:React.FC=()=>{
 const frame=useCurrentFrame(),{fps}=useVideoConfig();const time=frame/fps;
 const part=Math.min(3,Math.floor(time/15)),t=time-part*15;
 const scenes=[Language,Vision,ImageSampling,VideoSpace];const Scene=scenes[part];
 return <Paper caption={captions[part][Math.min(3,Math.floor(t/4))]}>
  <svg width="1080" height="1300" viewBox="0 0 1080 1300"><DrawingDefs/>
   <defs><linearGradient id="ceramic" x1="0" x2="1"><stop stopColor="#D9654E"/><stop offset=".40" stopColor="#EB8A67"/><stop offset="1" stopColor="#A64234"/></linearGradient></defs>
   <Scene t={t}/>
  </svg>
 </Paper>;
};
