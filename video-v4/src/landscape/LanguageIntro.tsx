import React from 'react';
import {a,clock,q,lerp,P,Navy,Gold,Blue,Mint,txt,Head,Note,Box,Token,Draw,Flight,Machine,Vector,written,tokenWords,tokenIds} from './Stage';
type Props={time:number};
const Coat:React.FC<{x:number;y:number;p:number}>=({x,y,p})=><g transform={`translate(${x} ${y})`} opacity={p}><path d={`M-40 -75 L${-85-35*p} -33 L-95 55 L-63 27 V114 H63 V27 L95 55 L${85+35*p} -33 L40 -75 L0 -43Z`} fill="#547DA2" stroke="#375D80" strokeWidth="4" strokeLinejoin="round"/><path d="M-40 -75 L0 -43 L40 -75 M0 -43 V114" stroke={Gold} strokeWidth="5" fill="none"/>{[0,1,2].map(i=><circle key={i} cx="16" cy={5+i*30} r="4" fill={Gold}/>)}</g>;
const Sun:React.FC<{x:number;y:number;p:number}>=({x,y,p})=><g transform={`translate(${x} ${y})`} opacity={p}><circle r="50" fill={Gold}/>{Array.from({length:8},(_,i)=>{const s=Math.sin(i*Math.PI/4),c=Math.cos(i*Math.PI/4);return <path key={i} d={`M${s*64} ${c*64} L${s*(64+22*p)} ${c*(64+22*p)}`} stroke={P.gold} strokeWidth="5" strokeLinecap="round"/>;})}</g>;

export const Weather:React.FC<Props>=({time:t})=>{
 const c=clock('weather'),agentIn=a(t,q(c,'weather-02')),agentOut=a(t,q(c,'weather-04')),agent=agentIn*(1-agentOut),missing=a(t,q(c,'weather-02','抛开'),1.1)*(1-agentOut);
 const exAt=q(c,'weather-06'),ex=a(t,exAt),coldAt=q(c,'weather-07','天冷了'),coatAt=q(c,'weather-08'),sunAt=q(c,'weather-09','外面太阳很晒'),warm=a(t,sunAt),context=a(t,q(c,'weather-13'));
 const introStart=t>q(c,'weather-04')+1?q(c,'weather-04')+1:.8,words=['穿','上','外套'],xs=[1350,1510,1690];
 return <><Head>{ex>.5?'前面的条件变了，后续也会改变':'大模型的回答，怎样逐步长出来？'}</Head>
 <g opacity={1-ex}>
  <g opacity={1-agent}>
   <Box x={60} y={200} w={550} h={210} color={P.blue}>{txt(110,260,'输入',32,P.muted,'start')}{txt(335,344,'天冷了，出门记得',49,P.blue)}</Box>
   <Flight route={[625,304,700,304,710,325,785,325]} p={a(t,introStart-.35)} color={P.blue}/>
   <Machine x={1010} y={323} p={a(t,introStart)} label="结合前文计算"/>
   {words.map((s,i)=>{const p=a(t,introStart+.65+i*.65);return <g key={s}><Token x={xs[i]} y={335} w={s.length>1?188:132} label={s} color={P.teal} p={p}/><Flight route={[1230,322,1290,322,xs[i],240,xs[i],290]} p={p} label={s}/></g>;})}
   {txt(1510,455,'选出片段，再接回去',37,P.teal)}
   <Draw d="M1500 402 C1500 585 335 585 335 433" p={a(t,introStart+2.85,.8)} color={P.teal} width={5}/>
   {txt(900,616,'一轮接一轮，继续生成',36,P.teal)}
  </g>
  <g opacity={agent}>
   <Box x={660} y={145} w={510} h={128} dark color={P.blue}>{txt(915,231,'Agent',78,Blue)}</Box>
   <Draw d="M715 292 V439 M1115 292 V439 M700 444 H1130" p={agentIn*(1-missing)} color={P.gold} width={7}/>
   <g opacity={1-missing} transform={`translate(0 ${34*missing})`}><Machine x={915} y={505} p={0} label="底层大模型"/></g>
   {txt(915,355,missing>.5?'失去底层能力支撑':'建立在模型能力之上',42,missing>.5?P.red:P.muted)}
  </g>
 </g>
 <g opacity={ex}>
  <Box x={65} y={165} w={760} h={176} color={P.blue}>{txt(110,220,t<coldAt?written('如果我说…',a(t,q(c,'weather-07'),.6)):written('天冷了',a(t,coldAt,.65)),56,P.blue,'start')}{txt(110,300,written('出门记得……',a(t,q(c,'weather-07','出门记得'),.9)),53,P.ink,'start')}</Box>
  <Flight route={[845,255,945,255,1000,255,1090,255]} p={a(t,q(c,'weather-08'))} color={P.blue}/>
  <Coat x={1230} y={228} p={a(t,coatAt)}/><g opacity={a(t,coatAt+.2)}>{txt(1510,280,'穿件外套',58,P.blue)}</g>
  <g opacity={warm} transform={`translate(0 ${20*(1-warm)})`}>
   <Box x={65} y={412} w={760} h={176} color={P.gold}>{txt(110,470,written('外面太阳很晒',a(t,sunAt,.8)),56,P.gold,'start')}{txt(110,548,'出门记得……',53,P.ink,'start')}</Box>
   <Flight route={[845,500,945,500,1000,500,1090,500]} p={a(t,q(c,'weather-10','做好防晒'))} color={P.gold}/>
   <Sun x={1230} y={492} p={a(t,q(c,'weather-10','做好防晒'))}/><g opacity={a(t,q(c,'weather-10','做好防晒')+.2)}>{txt(1510,523,'做好防晒',58,P.gold)}</g>
  </g>
  <Draw d="M108 232 H290 M108 482 H480" p={a(t,q(c,'weather-11'))} color={P.gold} width={7}/>
  <g opacity={context}><Draw d="M48 150 H25 V610 H48" p={context} color={P.teal} width={6}/>{txt(440,649,'当前可参考的信息，就是上下文',42,P.teal)}</g>
 </g><Note>天气例子、生成流程与图形均为教学示意</Note></>;
};

export const Encode:React.FC<Props>=({time:t})=>{
 const c=clock('encode'),step=q(c,'encode-04'),intro=1-a(t,step),numeric=q(c,'encode-02','数学'),steps=q(c,'encode-03'),term=q(c,'encode-06','词元'),cutAt=q(c,'encode-06'),split=a(t,cutAt,.7),lookup=q(c,'encode-10','嵌入层')+.2,compact=a(t,q(c,'encode-09'),.7);
 const xs=[520,780,1010,1260].map((x,i)=>lerp(x,[165,355,550,755][i],compact)),rowY=lerp(333,318,compact),idY=lerp(477,465,compact);
 const example=a(t,q(c,'encode-07'))*(1-a(t,q(c,'encode-08')-.1)),table=a(t,q(c,'encode-09')+.45);
 const active=Math.min(3,Math.max(0,Math.floor((t-lookup)/1.55))),lp=a(t,lookup+active*1.55,.85);
 return <><Head>分词器切块编号，嵌入层按编号查表</Head>
 <g opacity={intro}>
  <Token x={330} y={320} w={420} label="天冷了，出门记得" size={43}/>
  <Flight route={[560,320,670,320,710,320,805,320]} p={a(t,.65,.7)} label="转换" color={P.gold}/>
  <Box x={850} y={185} w={820} h={300} dark color={P.teal}>{txt(1260,264,'模型使用数值表示',52,Gold)}
   <g opacity={1-a(t,numeric)}><Vector x={935} y={363} w={650} p={a(t,1.6,.8)} color={Mint}/></g>
   {['0.12','−0.36','0.08'].map((value,i)=><Token key={i} x={1030+i*230} y={350} w={190} label={value} color={P.blue} filled size={43} p={a(t,numeric+i*.25)}/>)}
   <g opacity={1-a(t,steps)}>{txt(1260,440,'文字，先变成计算用的数',37,Mint)}</g>
   <Token x={1080} y={440} w={330} label="① 切块编号" color={P.blue} filled size={36} p={a(t,steps)}/>
   <Token x={1450} y={440} w={360} label="② 查表取向量" color={P.teal} filled size={36} p={a(t,steps+.5)}/>
  </Box>
  <Draw d="M900 518 H1605" p={a(t,q(c,'encode-02'))} color={P.teal}/>{txt(900,605,'先让文字进入计算，再讨论模型怎样理解',38,P.muted)}
 </g>
 <g opacity={1-intro}>
  <g transform={`translate(${lerp(900,450,compact)} 165)`}>
   {[2,1,0].map(i=><g key={i} transform={`translate(0 ${i*12})`}><path d="M-116 -38 L-12 -87 L117 -35 L11 18Z" fill={i===0?P.surface:'#CAD9DE'} stroke={P.blue} strokeWidth="2"/><path d="M-116 -38 L11 18 V35 L-116 -20Z" fill={P.blue}/><path d="M11 18 L117 -35 V-17 L11 35Z" fill={Navy}/></g>)}
   {txt(0,95,'分词器 Tokenizer',36,P.blue)}
  </g>
  {tokenWords.map((s,i)=>{const p=a(t,cutAt+i*.14,.55),id=a(t,q(c,'encode-08')+i*.18);return <g key={i}>
   <Token x={lerp([670,825,930,1070][i],xs[i],p)} y={rowY} label={s} w={i===0?220:i===1?92:170} size={46} color={i%2?P.teal:P.blue}/>
   <Draw d={`M${xs[i]} ${rowY+55} V${idY-52}`} p={id} color={P.blue}/><Token x={xs[i]} y={idY} label={String(tokenIds[i])} w={i===1?92:160} color={Navy} filled size={43} p={id}/>
  </g>;})}
  <g opacity={a(t,q(c,'encode-05'))*(1-split)}>{[780,875,1005].map((x,i)=><Draw key={i} d={`M${x} 270 V386`} p={a(t,q(c,'encode-05')+.55+i*.35)} color={P.red} width={5}/>)}</g>
  <g opacity={a(t,term)*(1-a(t,q(c,'encode-08')))}><Draw d="M410 395 V418 H1380 V395" p={a(t,term-.4)} color={P.teal} width={5}/>{txt(900,486,'这些片段，叫词元 Token',43,P.teal)}</g>
  <g opacity={example}><Box x={315} y={540} w={1170} h={112} color={P.blue}>{txt(465,610,'你',53,P.blue)}{txt(760,610,'出门',53,P.teal)}{txt(1160,610,written('un · believ · able',a(t,q(c,'encode-07','英文里'),.65)),45,P.blue)}</Box></g>
  <g opacity={table}>
   <Box x={1010} y={135} w={740} h={485} color={P.teal}>{txt(1380,203,'嵌入层 · 按编号查表',43,P.teal)}
    {[0,1,2,3].map(i=>{const v=a(t,lookup+i*1.55+.3,.55);return <g key={i}><rect x="1030" y={235+i*83} width="700" height="72" rx="13" fill={P.teal} opacity={i===active?.11:.035}/>{txt(1095,281+i*83,tokenIds[i],36,P.muted)}<Vector x={1180} y={265+i*83} w={510} seed={i} p={v}/></g>;})}
   </Box>
   {t>=lookup&&t<lookup+6.2&&<Flight route={[xs[active],idY+49,xs[active],630,970,635,1095,267+active*83]} p={lp} label={String(tokenIds[active])}/>} 
  </g>
  <g opacity={a(t,q(c,'encode-11'))}>{txt(475,603,'向量，是后续计算的起点',40,P.teal)}<Draw d="M1060 643 H1700" p={a(t,q(c,'encode-12'),.8)} color={P.teal} width={6}/></g>
 </g><Note>分块、编号和向量均为教学示意，不是特定分词器实测</Note></>;
};
