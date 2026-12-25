import React from 'react';
import {P,Text,Gold,Mint,Blue,clock,q,z,move,lerp,clamp,Head,Note,Card,Chip,Flow,Draw,Marker,Model,Vector,typed} from './Motion';
type Props={time:number};

const WeatherIcon:React.FC<{warm:boolean;p:number;x:number;y:number}>=({warm,p,x,y})=><g transform={`translate(${x} ${y})`}>
 <circle r={60*move(p,0,.35)} fill={warm?'#F3DDAA':'#DEECF6'}/>
 {Array.from({length:8},(_,i)=><Draw key={i} d={`M${Math.sin(i*Math.PI/4)*75} ${Math.cos(i*Math.PI/4)*75} L${Math.sin(i*Math.PI/4)*98} ${Math.cos(i*Math.PI/4)*98}`} p={move(p,i*.07,.4+i*.07)} color={warm?P.gold:P.blue}/>)}
 <circle r="39" fill={warm?Gold:Blue} opacity={p}/>
</g>;
const Coat:React.FC<{p:number}>=({p})=><g>
 <g transform={`translate(${-90*(1-p)} 0)`} opacity={p}><path d="M-42 -91 L-111 -49 L-155 44 L-101 72 L-65 12" fill="#6A8CB6" stroke="#365979" strokeWidth="5" strokeLinejoin="round"/></g>
 <g transform={`translate(${90*(1-p)} 0)`} opacity={p}><path d="M42 -91 L111 -49 L155 44 L101 72 L65 12" fill="#6A8CB6" stroke="#365979" strokeWidth="5" strokeLinejoin="round"/></g>
 <path d="M-42 -91 L0 -50 L42 -91 L65 -3 V129 H-65 V-3Z" fill="#4C749D" opacity={p}/>
 <Draw d="M-42 -91 L0 -50 L42 -91 M0 -50 V129 M-42 50 H-18 M18 50 H42" p={p} color="#EEDBA7"/>
 {[0,1,2].map(i=><circle key={i} cx="15" cy={7+i*35} r={4*move(p,.2+i*.12,.45+i*.12)} fill="#F7E5B3"/>)}
</g>;

export const Weather:React.FC<Props>=({time:t})=>{
 const c=clock('weather'),agentIn=move(t,q(c,'weather-02'),q(c,'weather-02')+.8),agentOut=move(t,q(c,'weather-04'),q(c,'weather-04')+1.2),agent=agentIn*(1-agentOut);
 const missing=move(t,q(c,'weather-02','抛开'),z(c,'weather-02'))*(1-agentOut);
 const example=move(t,q(c,'weather-06'),q(c,'weather-06')+.7),restart=t>q(c,'weather-04')+.9;
 const genStart=restart?q(c,'weather-04')+.9:1.45,step=restart?1.15:.59;
 const words=restart?['看前文','算候选','选一个','接回去','继续写']:['一段','回答','，','逐步','生成','。'];
 const xs=words.map((_,i)=>restart?190+i*175:190+i*140);
 const round=Math.min(words.length-1,Math.max(0,Math.floor((t-genStart)/step))),roundP=move(t,genStart+round*step,genStart+(round+1)*step);
 const sunAt=q(c,'weather-09','外面太阳很晒'),warm=move(t,sunAt,sunAt+1.2),coat=move(t,q(c,'weather-08'),z(c,'weather-08'));
 const protect=move(t,q(c,'weather-10','做好防晒'),z(c,'weather-10'));
 const compare=move(t,q(c,'weather-11'),q(c,'weather-11')+1),context=move(t,q(c,'weather-12'),q(c,'weather-12')+.9);
 return <><Head>{context>.5?'把当前能参考的信息，放在一起':example>.5?'前面的条件，怎样改变后面的回答？':'一段回答，怎样逐步生成？'}</Head>
 <g opacity={1-example}>
  <g opacity={1-agent}>
   <Card x={100} y={205} w={880} h={145} color={P.blue}><Text x={540} y={297} size={54}>{restart?'回答怎样继续往下写？':'大模型怎样生成回答？'}</Text></Card>
   <Flow a={[540,370]} b={[540,495]} p={move(t,restart?genStart-.1:.7,restart?genStart+.6:1.5)} color={P.blue}/>
   {words.map((word,i)=>{const b=genStart+i*step,p=move(t,b,b+step*.85);return <g key={String(restart)+i}>
    {t>=b&&t<b+step*.85&&<Flow a={[540,805]} b={[xs[i],1050]} c={[540,900]} d={[xs[i],920]} p={p} color={P.teal} label={word} trace={p}/>}
    <Chip x={xs[i]} y={1050+(1-p)*22} label={p>.97?word:''} w={restart?156:125} color={P.teal} size={restart?39:45} opacity={p}/>
   </g>;})}
   <Draw d="M145 1134 H935" p={clamp((t-genStart)/(step*words.length))} color={P.teal} width={8}/>
   <Text x={540} y={1205} size={35} color={P.muted}>计算候选 → 选出片段 → 继续生成</Text>
  </g>
  <g opacity={agent} transform={`translate(0 ${28*missing}) rotate(${3*missing} 540 360)`}>
   <Card x={230} y={245} w={620} h={170} dark color={P.blue}><Text x={540} y={352} size={85} color={Blue}>Agent</Text></Card>
   <Draw d="M295 435 V735 M785 435 V735" p={agentIn*(1-missing)} color={P.blue} width={7}/>
   <Draw d="M268 745 H812" p={agentIn*(1-missing)} color={P.gold} width={12}/>
   <Text x={540} y={560} size={45} color={missing>.5?P.red:P.muted}>{missing>.5?'失去模型这一层':'建立在模型能力之上'}</Text>
  </g>
  <g opacity={1-missing} transform={`translate(0 ${30*missing})`}><Model x={540} y={650+230*agent} p={agent>.5?0:roundP} scale={.94} label={agent>.5?'底层大模型':'结合输入，计算后续候选'}/></g>
 </g>
 <g opacity={example}>
  <Card x={100} y={185} w={880} h={285} color={warm>.5?P.gold:P.blue}>
   <g opacity={1-warm}><Text x={540} y={282} size={62} color={P.blue}>天冷了</Text></g>
   <g opacity={warm} transform={`translate(${45*(1-warm)} 0)`}><Text x={540} y={282} size={61} color={P.gold}>{typed('外面太阳很晒',move(t,sunAt,sunAt+1.2))}</Text></g>
   <Text x={540} y={386} size={59}>{typed('出门记得……',move(t,q(c,'weather-06')+.65,q(c,'weather-07','出门记得')+.9))}</Text>
   <Marker x={320} y={409} w={440} p={move(t,q(c,'weather-07','第一反应'),z(c,'weather-07'))} color={P.blue}/>
  </Card>
  <g opacity={1-compare}>
   <Flow a={[540,486]} b={[540,680]} p={move(t,q(c,'weather-08')-.3,q(c,'weather-08')+.4)} color={P.blue}/>
   <g transform={`translate(540 ${817+35*(1-coat)}) scale(1.55)`} opacity={1-warm}><Coat p={coat}/></g>
   <g opacity={warm} transform="translate(-230 -560) scale(1.55)"><WeatherIcon x={470} y={850} warm p={protect}/><g transform={`translate(640 ${960+35*(1-protect)})`}><rect x="-42" y="-75" width="84" height="129" rx="14" fill={P.surface} stroke={P.gold} strokeWidth="4" opacity={protect}/><rect x="-29" y="-95" width="58" height="25" rx="7" fill={P.gold} opacity={protect}/><Text x={0} y={6} size={27} color={P.gold} opacity={protect}>防晒</Text></g></g>
   <Text x={540} y={1094} size={62} color={warm>.5?P.gold:P.blue} opacity={warm>.5?protect:coat}>{warm>.5?'做好防晒':'穿件外套'}</Text>
   <Marker x={342} y={1124} w={396} p={warm>.5?protect:coat} color={warm>.5?P.gold:P.blue}/>
  </g>
  <g opacity={compare}>
   <Chip x={280} y={650} w={310} label="天冷了" color={P.blue}/><Chip x={800} y={650} w={310} label="太阳很晒" color={P.gold}/>
   <Flow a={[280,700]} b={[280,942]} p={move(t,q(c,'weather-11')+.5,q(c,'weather-11')+1.8)} color={P.blue} label="前文"/>
   <Flow a={[800,700]} b={[800,942]} p={move(t,q(c,'weather-11')+1.4,z(c,'weather-11'))} color={P.gold} label="前文"/>
   <Text x={280} y={1026} size={52} color={P.blue}>穿件外套</Text><Text x={800} y={1026} size={52} color={P.gold}>做好防晒</Text>
   <g opacity={context}><Draw d="M125 555 H85 V1090 H125 M955 555 H995 V1090 H955" p={progressLocal(t,q(c,'weather-12'),z(c,'weather-13'))} color={P.teal} width={7}/><Text x={540} y={1176} size={45} color={P.teal}>{typed('当前可参考的信息 = 上下文',move(t,q(c,'weather-13'),z(c,'weather-13')-.5))}</Text></g>
  </g>
 </g>
 <Note>流程、切分与形状均为教学示意</Note></>;
};
const progressLocal=(t:number,a:number,b:number)=>move(t,a,b);

export const Encode:React.FC<Props>=({time:t})=>{
 const c=clock('encode'),start=q(c,'encode-04'),intro=1-move(t,start,start+.7),words=['天冷了','，','出门','记得'],xs=[210,420,640,860],origin=[396,492,564,660],ws=[220,110,170,190],ids=[310,25,902,147];
 const lookup=q(c,'encode-10','嵌入层'),summary=q(c,'encode-12'),scan=Math.max(0,Math.min(3.999,(t-lookup)/1.5)),active=Math.min(3,Math.floor(scan)),indexProgress=move(t,lookup+active*1.5,lookup+active*1.5+1.35);
 return <><Head>让文字，变成可以计算的表示</Head>
 <g opacity={intro}>
  <Chip x={270} y={330} w={340} label="天冷了" color={P.blue} size={59}/>
  <Flow a={[450,330]} b={[650,330]} c={[500,270]} d={[600,270]} p={move(t,.5,2.4)} color={P.gold} label="转换"/>
  <Card x={680} y={235} w={300} h={190} dark><Text x={830} y={308} size={39} color={Gold}>数值表示</Text><Vector x={715} y={369} w={240} p={move(t,1.7,3.4)} color={Mint}/></Card>
  <RevealLocal p={move(t,q(c,'encode-02'),z(c,'encode-02'))}><Model x={540} y={830} scale={.92} p={move(t,q(c,'encode-02'),z(c,'encode-02'))} label="模型内部做数值运算"/></RevealLocal>
  <Text x={540} y={1140} size={47} color={P.teal}>{t>q(c,'encode-03')?'① 切分编号     ② 查表取向量':'先取得文字的数值表示'}</Text>
 </g>
 <g opacity={1-intro}>
  {words.map((word,i)=>{
   const split=move(t,q(c,'encode-06')+i*.6,q(c,'encode-06')+1.4+i*.6),id=move(t,q(c,'encode-08')+i*.65,q(c,'encode-08')+.8+i*.65);
   return <g key={word}>
    <g transform={`translate(${lerp(origin[i],xs[i],split)} ${lerp(350,493,split)})`}><rect x={-ws[i]/2} y="-45" width={ws[i]} height="90" rx="17" fill={P.surface} stroke={i%2?P.teal:P.blue} strokeWidth="2" opacity={split}/><Text x={0} y={18} size={48} color={P.blue}>{word}</Text></g>
    {i<3&&<Draw d={`M${[468,516,612][i]} 303 V397`} p={move(t,q(c,'encode-05')+.5+i*.65,q(c,'encode-05')+1.1+i*.65)*(1-split)} color={P.red} width={5}/>}
    <g opacity={id}><Flow a={[xs[i],549]} b={[xs[i],675]} p={id} trace={id} label={word} color={P.blue}/><Chip x={xs[i]} y={725} w={ws[i]} label={String(ids[i])} dark size={43} color={P.blue}/></g>
   </g>;
  })}
  <Chip x={540} y={210} w={710} label="分词器 Tokenizer · 切分与编号" color={P.blue} size={39} opacity={move(t,q(c,'encode-05'),q(c,'encode-05')+.65)}/>
  <g opacity={move(t,q(c,'encode-09'),q(c,'encode-09')+.7)}><Chip x={540} y={846} w={690} label="嵌入层 · 按编号查表" color={P.teal} size={39}/><rect x="110" y="902" width="870" height="242" rx="25" fill={P.surface} stroke={P.teal} strokeWidth="2"/>
   <rect x="128" y={919+active*55} width="832" height="48" rx="11" fill={P.teal} opacity={.08+.12*(1-indexProgress)}/>
   {t>lookup&&t<lookup+6&&<Flow a={[xs[active],770]} b={[185,940+active*55]} c={[xs[active],850]} d={[185,835]} p={indexProgress} color={P.teal} label={String(ids[active])}/>}
  </g>
  <g opacity={move(t,q(c,'encode-07'),q(c,'encode-07')+.55)*(1-move(t,q(c,'encode-08'),q(c,'encode-08')+.55))}>
   <Card x={115} y={840} w={850} h={330} color={P.blue}>
    <Text x={540} y={905} size={35} color={P.muted}>词元的长度，并不固定</Text>
    <Chip x={290} y={990} w={160} label="你" color={P.blue} size={59} opacity={move(t,q(c,'encode-07','一个字'),q(c,'encode-07','一个字')+.65)}/>
    <Chip x={700} y={990} w={220} label="出门" color={P.teal} size={59} opacity={move(t,q(c,'encode-07','几个字'),q(c,'encode-07','几个字')+.65)}/>
    {['un','believ','able'].map((s,i)=>{const cut=move(t,q(c,'encode-07','英文里'),z(c,'encode-07')-.25);return <g key={s} transform={`translate(${lerp([352,480,650][i],[250,515,795][i],cut)} 1100)`}><Text x={0} y={24} size={46} color={P.blue}>{s}</Text>{i<2&&<Draw d={`M${[63,90,75][i]} -35 V39`} p={cut} color={P.red}/>}</g>;})}
   </Card>
  </g>
  {words.map((word,i)=>{const vec=move(t,lookup+i*1.5+.55,lookup+i*1.5+1.45);return <g key={'vector-'+word} opacity={vec}><Text x={185} y={956+i*55} size={33} color={P.muted} mono>{ids[i]}</Text><Vector x={300} y={938+i*55} w={640} seed={i} p={vec} color={P.teal}/></g>;})}
  <g opacity={move(t,q(c,'encode-11'),z(c,'encode-11'))}><Draw d="M105 1192 H975" p={move(t,q(c,'encode-11'),z(c,'encode-11'))} color={P.teal} width={8}/><Text x={540} y={1231} size={36} color={P.teal}>向量，是后续计算的起点</Text></g>
  {t>summary&&<><Draw d="M104 278 H975" p={move(t,summary,summary+1.5)} color={P.blue} width={8}/><Flow a={[975,308]} b={[975,1125]} c={[1020,600]} d={[1020,1000]} p={move(t,summary+1.5,z(c,'encode-12')-.3)} color={P.teal}/></>}
 </g>
 <Note>分块、编号与向量均为示意，不是特定分词器实测</Note></>;
};
const RevealLocal:React.FC<{p:number;children:React.ReactNode}>=({p,children})=><g opacity={p} transform={`translate(0 ${(1-p)*28})`}>{children}</g>;
