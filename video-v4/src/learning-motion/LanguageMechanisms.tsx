import React from 'react';
import {P,Text,Mint,Blue,clock,q,z,move,lerp,Head,Note,Card,Chip,Flow,Draw,Marker,Model,Vector} from './Motion';
type Props={time:number};

export const Context:React.FC<Props>=({time:t})=>{
 const c=clock('context'),xs=[190,420,650,870],warmAt=q(c,'context-06'),preview=move(t,q(c,'context-02','太阳很晒'),q(c,'context-02','太阳很晒')+.7)*(1-move(t,q(c,'context-03'),q(c,'context-03')+.6)),warm=Math.max(preview,move(t,warmAt,warmAt+.9));
 const focus=move(t,q(c,'context-03'),z(c,'context-03')),joined=move(t,q(c,'context-05'),z(c,'context-05'));
 const labels=[warm>.5?'太阳很晒':'天冷了','，','出门','记得'];
 return <><Head>哪些前文，正在影响下一步？</Head>
  {labels.map((word,i)=><g key={i}>
   <Vector x={xs[i]-76} y={202} w={160} seed={i} p={move(t,i*.45,1.5+i*.45)} color={i===0&&warm>.5?P.gold:P.blue}/>
   <Chip x={xs[i]} y={326+(1-move(t,i*.35,.8+i*.35))*25} w={i===0?225:i===1?95:165} label={word} color={i===0&&warm>.5?P.gold:P.blue} size={44}/>
   <Flow a={[xs[i],374]} b={[540,690]} c={[xs[i],490]} d={[540+(i-1.5)*45,550]} p={move(t,q(c,'context-04')+i*.95,q(c,'context-04')+1.4+i*.95)} trace={focus} width={[11,3,6,7][i]} color={i===0&&warm>.5?P.gold:P.blue}/>
  </g>)}
  <Marker x={90} y={400} w={900} p={move(t,q(c,'context-02'),z(c,'context-02'))} color={P.gold}/>
  <Card x={220} y={640} w={640} h={180} color={P.gold}><Text x={540} y={706} size={35} color={P.muted}>当前要继续的位置</Text><Text x={540} y={779} size={59}>出门记得……</Text></Card>
  <g opacity={focus}><rect x="160" y="465" width="760" height="82" rx="20" fill={P.paper}/><Text x={540} y={522} size={44} color={P.gold}>注意力：把相关信息结合进来</Text><Draw d="M92 260 V215 H140 M985 260 V215 H940" p={focus} color={P.gold} width={7}/></g>
  <Flow a={[540,834]} b={[540,981]} p={joined} trace={joined} color={P.teal}/>
  <g opacity={joined}><Vector x={270} y={1025} w={550} p={joined} seed={warm>.5?9:2}/><Text x={540} y={1140} size={51} color={warm>.5?P.gold:P.blue}>{warm>.5?'更可能关联到防晒':'更可能关联到外套'}</Text></g>
  {t>warmAt&&<>
   <Flow a={[190,374]} b={[540,690]} c={[190,500]} d={[540,520]} p={move(t,warmAt+.7,warmAt+2.4)} color={P.gold}/>
   <Flow a={[540,834]} b={[540,981]} p={move(t,warmAt+2.3,z(c,'context-06')-.4)} color={P.gold}/>
   <Marker x={260} y={1171} w={560} p={move(t,warmAt+2.4,z(c,'context-06'))} color={P.gold}/>
  </>}
  <Note>关联强弱、分块和向量是示意；注意力只是多层计算的一部分</Note>
 </>;
};

export const Candidate:React.FC<Props>=({time:t})=>{
 const c=clock('candidate'),choose=q(c,'candidate-06'),compact=move(t,choose,choose+.9),normalize=move(t,q(c,'candidate-03'),z(c,'candidate-03'));
 const revealAt=[q(c,'candidate-04','穿'),q(c,'candidate-04','带'),q(c,'candidate-05','注意'),z(c,'candidate-05')-.6];
 const values=[60,20,10,10],labels=['穿','带','注意','其他'],cols=[P.teal,P.blue,P.gold,P.muted],rawW=[510,345,240,170];
 const sample=q(c,'candidate-08'),mode=move(t,sample,sample+.7);
 const trials=[{a:sample,b:q(c,'candidate-09')+1.3,target:.28,word:'穿',i:0},{a:q(c,'candidate-09')+1.6,b:z(c,'candidate-09')-.15,target:.43,word:'穿',i:0},{a:q(c,'candidate-10')+.4,b:z(c,'candidate-10')-.3,target:.72,word:'带',i:1},{a:q(c,'candidate-11'),b:z(c,'candidate-11')-.5,target:.22,word:'穿',i:0}];
 const trial=[...trials].reverse().find(d=>t>=d.a)??trials[0],pick=move(t,trial.a,trial.b),pointer=lerp(.93,trial.target,pick);
 return <><Head>先计算候选，再决定怎么选</Head>
  <g opacity={1-compact} transform={`translate(0 ${-140*compact})`}><Model x={540} y={268} scale={.62} p={move(t,.1,q(c,'candidate-02'))} label="计算下一词元的表示"/></g>
  {labels.map((word,i)=>{const reveal=move(t,revealAt[i],revealAt[i]+.75),score=move(t,q(c,'candidate-02')+i*.7,q(c,'candidate-02')+1.2+i*.7),y=lerp(512,245,compact)+i*132;
   return <g key={word} transform={`translate(110 ${y})`}>
    <Text x={5} y={50} anchor="start" size={48}>{word}</Text><rect x="150" width="590" height="66" rx="18" fill="#D4D7D4"/>
    <rect x="150" width={lerp(rawW[i]*score,values[i]*5.9,normalize)} height="66" rx="18" fill={cols[i]}/>
    <Text x={865} y={50} size={45} anchor="end" color={cols[i]} opacity={reveal}>{Math.round(values[i]*reveal)}%</Text>
    <Draw d="M150 84 H740" p={i===trial.i&&mode>.5?move(t,trial.b-.4,trial.b):0} color={cols[i]} width={5}/>
   </g>;
  })}
  <Text x={540} y={lerp(436,175,compact)} size={38} color={P.muted}>{normalize>.8?'下一词元的概率分布（教学示意）':'整个词表，都要得到候选分数'}</Text>
  <g opacity={compact}>
   <Text x={540} y={820} size={48} color={mode>.5?P.blue:P.teal}>{mode>.5?'按照概率抽样':'直接选择概率最高的候选'}</Text>
   <g opacity={1-mode}><Marker x={260} y={854} w={560} p={move(t,q(c,'candidate-07'),z(c,'candidate-07'))} color={P.teal}/><Flow a={[450,324]} b={[540,1090]} c={[1020,390]} d={[1010,1020]} p={move(t,q(c,'candidate-07'),z(c,'candidate-07'))} color={P.teal} label="穿"/><Chip x={540} y={1120} label="穿" color={P.teal} opacity={move(t,q(c,'candidate-07')+.4,z(c,'candidate-07'))}/></g>
   <g opacity={mode}>
    {[.6,.2,.1,.1].map((v,i,a)=>{const x=120+a.slice(0,i).reduce((n,j)=>n+j,0)*840;return <g key={i}><rect x={x} y="911" width={v*840} height="71" fill={cols[i]}/><Text x={x+v*420} y={958} size={i>1?28:39} color="#FFFFFF">{labels[i]}</Text></g>;})}
    <path d={`M${120+pointer*840-15} 888 L${120+pointer*840} 909 L${120+pointer*840+15} 888Z`} fill={P.ink}/>
    <Chip x={540} y={1115} label={pick>.8?trial.word:'…'} w={210} color={cols[trial.i]}/>
    <Flow a={[120+trial.target*840,998]} b={[540,1070]} c={[120+trial.target*840,1040]} d={[540,1030]} p={move(t,trial.b-.45,trial.b+.35)} color={cols[trial.i]}/>
    <Text x={540} y={1202} size={35} color={P.muted}>{t>=q(c,'candidate-11')?'可以变化，但受到同一组概率约束':'一次一次地选择，高概率更容易被选中'}</Text>
   </g>
  </g>
  <Note>60% / 20% / 10% / 10% 合计100%；抽样路径与分数均为示意</Note>
 </>;
};

export const Grow:React.FC<Props>=({time:t})=>{
 const c=clock('grow'),second=q(c,'grow-05','挑中了上'),third=q(c,'grow-06','挑中了外套');
 const events=[{a:q(c,'grow-03'),b:q(c,'grow-03')+1.4,word:'穿',x:167},{a:second,b:second+1.1,word:'上',x:221},{a:third,b:third+1.1,word:'外套',x:302}];
 const event=[...events].reverse().find(e=>t>=e.a)??events[0],flight=move(t,event.a,event.b),count=events.filter(e=>t>=e.b).length;
 const picked=t>=third?'外套':t>=second?'上':'穿',candidates=t>=third?['外套','帽子','鞋子']:t>=second?['上','件','点']:['穿','带','注意'];
 const active=0,computeStart=t>=q(c,'grow-06')?q(c,'grow-06'):t>=q(c,'grow-05')?q(c,'grow-05'):0,computeEnd=t>=q(c,'grow-06')?third:t>=q(c,'grow-05')?second:q(c,'grow-01')+1.6;
 const calc=move(t,computeStart,computeEnd),end=q(c,'grow-10'),stopped=move(t,q(c,'grow-10','结束标记'),q(c,'grow-10','结束标记')+.7);
 const completed=['','穿','穿上','穿上外套'][Math.min(3,count)];
 return <><Head>{stopped>.5?'出现结束条件，才停止这个循环':'同一个词元：输出，再接回上下文'}</Head>
  <Card x={95} y={172} w={890} h={267} color={P.blue}><Text x={140} y={233} size={34} anchor="start" color={P.muted}>当前上下文</Text><Text x={140} y={306} size={52} anchor="start">天冷了，出门记得</Text><Text x={140} y={392} size={54} color={P.teal} anchor="start">{completed}</Text>
   <Marker x={140} y={414} w={Math.max(54,completed.length*54)} p={move(t,q(c,'grow-04'),z(c,'grow-04'))} color={P.teal}/>
  </Card>
  <Flow a={[540,456]} b={[540,544]} p={calc} color={P.blue} trace={calc}/>
  <Model x={540} y={670} scale={.69} p={calc*(1-stopped)} label="计算下一步候选"/>
  {candidates.map((word,i)=><g key={i}><Flow a={[540,783]} b={[220+i*320,916]} c={[540,840]} d={[220+i*320,835]} p={move(t,computeEnd-.6+i*.08,computeEnd+.3+i*.08)} color={i===active?P.teal:P.blue}/><Chip x={220+i*320} y={947} w={220} label={word} color={word===picked?P.teal:P.blue} opacity={move(t,computeStart+.3,computeEnd+.2)}/></g>)}
  <Card x={330} y={1050} w={420} h={144} color={P.teal} dark><Text x={540} y={1101} size={33} color={Blue}>生成程序选出 / 对外输出</Text><Text x={540} y={1163} size={54} color={Mint}>{stopped>.5?'〈结束〉':picked}</Text></Card>
  <Marker x={458} y={1178} w={164} p={move(t,q(c,'grow-02'),z(c,'grow-02'))} color={P.teal}/>
  <g opacity={move(t,q(c,'grow-02','出现在回答'),z(c,'grow-02'))}>
   <Text x={190} y={1080} size={31} color={P.muted}>给你看的回答</Text>
   <Text x={190} y={1170} size={55} color={P.teal}>{completed||'穿'}</Text>
  </g>
  {t>=q(c,'grow-02','出现在回答')&&t<z(c,'grow-02')&&<Flow a={[335,1138]} b={[190,1146]} p={move(t,q(c,'grow-02','出现在回答'),z(c,'grow-02')-.1)} color={P.teal} label="穿"/>}
  <Draw d="M765 1126 C1040 1126 1060 377 925 377 H398 M411 363 L398 377 L411 391" p={move(t,events[0].a,events[0].b)} color={P.teal}/>
  {t>=event.a&&t<event.b&&<Flow a={[540,1143]} b={[event.x,376]} c={[1005,1126]} d={[1005,376]} p={flight} color={P.teal} label={event.word} trace={flight}/>}
  {t>=q(c,'grow-07')&&t<end&&<>
   <Flow a={[340,421]} b={[540,544]} c={[340,497]} d={[540,477]} p={move(t,q(c,'grow-07'),z(c,'grow-07'))} color={P.teal} label="新上下文"/>
   <Flow a={[340,421]} b={[540,544]} c={[340,497]} d={[540,477]} p={move(t,q(c,'grow-08'),z(c,'grow-08'))} color={P.teal}/>
   <Marker x={246} y={1215} w={588} p={move(t,q(c,'grow-09'),z(c,'grow-09'))} color={P.gold}/>
  </>}
  <g opacity={stopped}><Draw d="M925 820 H1010" p={stopped} color={P.red} width={8}/><Text x={540} y={1240} size={36} color={P.red}>{t>q(c,'grow-10','或者')?'结束标记，或达到长度限制':'结束标记'}</Text></g>
  <Note y={1288}>词元切分与计算流程为示意；通常可复用已有计算缓存</Note>
 </>;
};
