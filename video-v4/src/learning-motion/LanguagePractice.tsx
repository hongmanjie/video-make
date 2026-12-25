import React from 'react';
import {P,Text,Navy,Gold,Mint,Blue,clock,q,z,move,lerp,Head,Note,Card,Chip,Flow,Draw,Marker,Model,Vector,typed} from './Motion';
type Props={time:number};

// The two paths retain their first chosen token. Later words grow out of it.
export const Sampling:React.FC<Props>=({time:t})=>{
 const c=clock('sampling'),first=q(c,'sampling-02','穿'),second=q(c,'sampling-03','多'),branch=q(c,'sampling-05');
 const a=move(t,first,first+1),b=move(t,second,second+1),pull=move(t,q(c,'sampling-01','重新生成'),z(c,'sampling-01')-.2);
 const tails=[{a:first+.6,b:z(c,'sampling-02')-.2,text:'上外套',y:675},{a:q(c,'sampling-04'),b:z(c,'sampling-04')-.2,text:'穿一件',y:1055}];
 return <><Head>同一个问题，也可能走向不同的续写</Head>
  <Card x={100} y={170} w={880} h={190} color={P.blue}><Text x={150} y={230} size={33} color={P.muted} anchor="start">同样的输入</Text><Text x={540} y={310} size={57}>天冷了，出门记得……</Text></Card>
  <g transform={`translate(540 ${427+5*Math.sin(Math.PI*pull)})`}><rect x="-170" y="-36" width="340" height="74" rx="37" fill={pull>.85?Navy:P.surface} stroke={P.blue} strokeWidth="2"/><Draw d="M-119 -8 A18 18 0 1 1 -116 17 M-132 -10 L-119 -8 L-116 -23" p={pull} color={pull>.85?Blue:P.blue} width={4}/><Text x={30} y={14} size={36} color={pull>.85?Blue:P.blue}>重新生成</Text></g>
  <Draw d="M540 477 C540 555 250 529 250 600 M540 477 C540 843 250 829 250 980" p={move(t,q(c,'sampling-02'),second+.6)} color={P.blue}/>
  {[{y:675,p:a,word:'穿',at:first,color:P.teal},{y:1055,p:b,word:'多',at:second,color:P.blue}].map((r,i)=><g key={r.word}>
   <Text x={125} y={r.y-100} size={37} anchor="start" color={r.color}>第{i+1}次 · 按概率抽样</Text>
   <Card x={100} y={r.y-62} w={880} h={142} color={r.color}>
    <g opacity={1-move(t,r.at-.4,r.at+.3)}>
     {[.6,.2,.1,.1].map((v,j,all)=>{const left=160+all.slice(0,j).reduce((a,b)=>a+b,0)*760;return <g key={j}><rect x={left} y={r.y-24} width={v*760} height="48" fill={[P.teal,P.blue,P.gold,P.muted][j]}/><Text x={left+v*380} y={r.y+9} size={j>1?21:29} color="#FFFFFF">{['穿','带','注意','其他'][j]}</Text></g>;})}
     <path d={`M${160+760*lerp(.16,i===0?.36:.96,move(t,i===0?q(c,'sampling-01'):q(c,'sampling-03'),r.at))} ${r.y-40} l-10 -13 h20Z`} fill={P.ink}/>
    </g>
    <g transform={`translate(${lerp(540,220,r.p)} ${r.y})`} opacity={r.p}><rect x="-62" y="-44" width="124" height="92" rx="17" fill={r.color}/><Text x={0} y={21} size={60} color={P.surface}>{r.word}</Text></g>
    <Text x={315} y={r.y+20} size={59} color={r.color} anchor="start">{typed(tails[i].text,move(t,tails[i].a,tails[i].b))}</Text>
   </Card>
   {t>r.at&&t<r.at+1&&<Flow a={[540,477]} b={[220,r.y]} c={[840,r.y-100]} d={[470,r.y]} p={r.p} color={r.color} label={r.word}/>}
   <Draw d={`M165 ${r.y+110} H${165+640*move(t,tails[i].a,tails[i].b)}`} p={r.p} color={r.color} width={6}/>
  </g>)}
  <g opacity={move(t,branch,branch+.5)}><Marker x={145} y={785} w={147} p={move(t,branch,branch+1)} color={P.gold}/><Marker x={145} y={1165} w={147} p={move(t,branch+.5,branch+1.5)} color={P.gold}/><Text x={540} y={1230} size={40} color={P.gold}>{typed('第一步不同，后面的上下文就分叉了',move(t,branch+.5,z(c,'sampling-05')-.5))}</Text></g>
  <Note y={1290}>仅示意启用抽样时的两条可能路径；并非每次都会改变</Note>
 </>;
};

// This same final parameter state is reused, unchanged, during inference.
const cellValue=(i:number,stage:number)=>((i*17+11+stage*(i%3+1)*7)%89+10)/100;
const Weights:React.FC<{x:number;y:number;stage:number;p?:number;locked?:boolean;scale?:number}>=({x,y,stage,p=1,locked=false,scale=1})=><g transform={`translate(${x} ${y}) scale(${scale})`}>
 <rect x="-180" y="-178" width="360" height="365" rx="27" fill={Navy}/>
 {Array.from({length:36},(_,i)=>{const v=lerp(cellValue(i,Math.max(0,stage-1)),cellValue(i,stage),p);return <rect key={i} x={-145+(i%6)*50} y={-143+Math.floor(i/6)*45} width="39" height="33" rx="7" fill={i%3===0?Gold:i%3===1?Blue:Mint} opacity={.15+v*.8}/>;})}
 <Text x={0} y={153} size={39} color={Gold}>模型参数</Text>
 {locked&&<g transform="translate(145 -170)"><circle r="40" fill={P.teal}/><rect x="-19" y="-3" width="38" height="31" rx="7" fill="#FFFFFF"/><path d="M-12 -3 V-14 Q0 -35 12 -14 V-3" stroke="#FFFFFF" strokeWidth="6" fill="none"/></g>}
 </g>;

export const Training:React.FC<Props>=({time:t})=>{
 const c=clock('training'),data=q(c,'training-03'),predict=q(c,'training-04'),compare=q(c,'training-04','真实的文本'),adjust=q(c,'training-04','调整'),repeat=q(c,'training-05'),pre=q(c,'training-06'),fine=q(c,'training-07'),end=q(c,'training-08');
 const updates=[{a:adjust,b:adjust+1.15,stage:1},{a:repeat+.25,b:repeat+1.3,stage:2},{a:repeat+1.75,b:repeat+2.8,stage:3},{a:repeat+3.25,b:repeat+4.3,stage:4},{a:fine+.45,b:fine+1.75,stage:5}];
 const update=[...updates].reverse().find(e=>t>=e.a),stage=update?.stage??0,up=update?move(t,update.a,update.b):1;
 const pair=stage<2?['天冷了，出门记得','穿']:stage===2?['太阳很晒，出门记得','防晒']:stage===3?['下雨了，出门记得','带伞']:stage===4?['下雪了，出门记得','保暖']:['请用一句话解释','简答'];
 const candidates=stage<2?['穿','带','注意']:stage===2?['防晒','外套','打伞']:stage===3?['带伞','外套','防晒']:stage===4?['保暖','防晒','玩水']:['简答','长答','跑题'];
 const compact=move(t,end,end+.9),offset=110*compact,show=move(t,q(c,'training-02'),data+.4),ref=move(t,compare,compare+.8);
 return <><Head>{t>=fine?'通用能力之后，再学习如何遵循指令':'生成能力，来自训练时的反复调整'}</Head>
  <g opacity={1-show}><Chip x={265} y={330} w={320} label="天冷" color={P.blue} size={68}/><Flow a={[440,330]} b={[655,330]} p={move(t,.6,3.2)} color={P.teal}/><Chip x={825} y={330} w={310} label="外套" color={P.teal} size={68}/><Text x={540} y={455} size={47} color={P.gold}>{typed('这个关联，是怎样学来的？',move(t,1.3,z(c,'training-01')-.3))}</Text></g>
  <g opacity={show} transform={`translate(0 ${-offset})`}>
   <g transform={`translate(0 ${20*(1-show)})`}>
    {[2,1,0].map(i=><rect key={i} x={100+i*13} y={174-i*14} width="880" height="179" rx="22" fill={i===0?P.surface:'#DEDCCD'} stroke={P.line} strokeWidth="2"/>)}
    <Text x={145} y={229} size={33} anchor="start" color={P.muted}>{t>=fine?'指令与回答样本':'训练文本中的一个片段'}</Text>
    <Text x={145} y={314} size={49} anchor="start" color={P.blue}>{typed(pair[0],move(t,stage>=2?(update?.a??data):data,stage>=2?(update?.a??data)+.7:data+1.4))}</Text>
    <Chip x={890} y={295} w={150} label={t>=compare?pair[1]:'?'} color={P.teal} size={43}/>
   </g>
   <Flow a={[340,371]} b={[340,493]} p={move(t,data+.6,predict)} color={P.blue} trace={show}/>
   <Weights x={340} y={705} stage={stage} p={up} locked={compact>.8}/>
   <g opacity={move(t,predict,predict+.7)}>
    <Text x={755} y={510} size={35} color={P.muted}>预测分布</Text>
    {candidates.map((word,i)=><g key={word} transform={`translate(610 ${563+i*87})`}><Text x={0} y={30} anchor="start" size={37}>{word}</Text><rect x="100" y="-8" width="215" height="44" rx="10" fill={P.line}/><rect x="100" y="-8" width={([.38,.29,.21][i]*215+(i===0?stage*9:-stage*3))*move(t,predict+i*.3,predict+1.1+i*.3)} height="44" rx="10" fill={i===0?P.teal:P.blue}/></g>)}
    <Flow a={[525,630]} b={[595,630]} p={move(t,predict-.2,predict+.65)} color={P.gold}/>
   </g>
   <g opacity={ref}><Card x={605} y={862} w={345} h={126} color={P.teal}><Text x={775} y={909} size={32} color={P.muted}>样本里的真实词元</Text><Text x={775} y={969} size={46} color={P.teal}>{pair[1]}</Text></Card><Flow a={[891,354]} b={[920,851]} c={[1030,500]} d={[1030,750]} p={move(t,compare,compare+1.15)} color={P.teal}/></g>
   <g opacity={move(t,adjust,adjust+.5)}>
    <Draw d="M605 937 H345 V909 M332 923 L345 909 L358 923" p={move(t,adjust,adjust+.85)} color={P.red} width={7}/>
    {update&&<Flow a={[610,937]} b={[340,811]} c={[430,1050]} d={[340,1050]} p={up} color={P.red} label="误差" trace={up}/>}
    <Text x={330} y={1043} size={40} color={P.red}>对照真实词元，再调整参数</Text>
   </g>
   <g opacity={move(t,repeat,repeat+.5)}><Text x={540} y={1160} size={44} color={P.gold}>{t<pre?'换一个样本，继续同一个训练循环':t<fine?'从大量数据学习通用能力：预训练':'针对指令与回答继续调整：微调'}</Text><Draw d="M105 1200 H975" p={move(t,repeat,z(c,'training-07')-.4)} color={P.gold} width={8}/></g>
  </g>
  <g opacity={compact}><Text x={540} y={1190} size={48} color={P.teal}>{typed('能力体现在参数里',move(t,end,end+2.2))}</Text><Text x={540} y={1245} size={35} color={P.muted}>不等于逐题保存一份预写答案</Text></g>
  <Note y={1290}>参数量、训练次数依模型而异；每次更新也不保证所有问题都变好</Note>
 </>;
};

export const Inference:React.FC<Props>=({time:t})=>{
 const c=clock('inference'),infer=q(c,'inference-01','推理'),grow=q(c,'inference-03','变长'),fixed=q(c,'inference-03','模型的参数'),contrast=q(c,'inference-04'),remember=q(c,'inference-05'),deny=q(c,'inference-06');
 const change=move(t,contrast,contrast+.7);
 const words=['穿','上','外套','。'],xs=[180,330,510,690],input=q(c,'inference-01','一句话'),appendAt=[q(c,'inference-01','输出'),q(c,'inference-02')+.2,q(c,'inference-02')+2,grow+.15];
 return <><Head>生成时继续计算，参数通常保持不变</Head>
  <Card x={95} y={170} w={890} h={286} color={P.blue}><Text x={140} y={227} anchor="start" size={34} color={P.muted}>当前上下文 · 临时可参考的信息</Text><Text x={140} y={306} anchor="start" size={49} color={P.blue}>{typed('天冷了，出门记得',move(t,input,input+1.15))}</Text>
   {words.map((word,i)=><g key={i} opacity={move(t,appendAt[i]+.7,appendAt[i]+1)}><Chip x={xs[i]} y={390} w={word.length>1?165:110} label={word} color={P.teal} size={49}/></g>)}
   <Draw d="M125 438 H950" p={move(t,grow,fixed)} color={P.teal} width={7}/>
  </Card>
  <Flow a={[540,472]} b={[540,565]} p={move(t,input+.6,infer)} color={P.blue} trace={move(t,input+.6,infer)}/>
  <Weights x={540} y={775} stage={5} locked/>
  {words.map((word,i)=>t>=appendAt[i]&&t<appendAt[i]+.9?<Flow key={word} a={[540,963]} b={[xs[i],390]} c={[1040,1000]} d={[1000,390]} p={move(t,appendAt[i],appendAt[i]+.9)} color={P.teal} label={word}/>:null)}
  <Text x={540} y={1040} size={45} color={P.teal}>{t<infer?'读取已经训练好的参数':'使用这些参数计算输出：推理'}</Text>
  <g opacity={move(t,fixed,fixed+.6)}><Draw d="M284 596 H244 V961 H284 M796 596 H836 V961 H796" p={move(t,fixed,fixed+1)} color={P.teal} width={7}/><Text x={540} y={1130} size={49} color={P.teal}>参数保持同一份</Text></g>
  <g opacity={change}>
   <Flow a={[934,382]} b={[835,776]} c={[1010,460]} d={[1040,720]} p={move(t,contrast,contrast+1.3)} color={P.red} label="写入"/>
   <Draw d="M849 731 L893 775 M893 731 L849 775" p={move(t,contrast+1.05,contrast+1.65)} color={P.red} width={9}/>
   <Text x={540} y={1212} size={39} color={t>=remember?P.blue:P.red}>{t>=remember?'对话中继续参考 ≠ 永久训练进参数':'把词接回上下文 ≠ 更新参数'}</Text>
  </g>
  {t>=remember&&t<deny&&<Flow a={[273,421]} b={[540,565]} c={[273,505]} d={[540,490]} p={move(t,remember,z(c,'inference-05')-.25)} color={P.teal} label="再次参考"/>}
  {t>=deny&&<Marker x={345} y={1157} w={390} p={move(t,deny,z(c,'inference-06')-.2)} color={P.teal}/>}
  <Note y={1290}>只比较上下文与参数；实际产品可能另外提供记忆、检索等机制</Note>
 </>;
};

export const Verify:React.FC<Props>=({time:t})=>{
 const c=clock('verify'),example=q(c,'verify-02'),answer=q(c,'verify-02','报出一个时间'),check=q(c,'verify-03'),hallucination=q(c,'verify-04'),tools=q(c,'verify-06'),agent=q(c,'verify-08');
 const expand=move(t,tools,tools+.85),inspect=move(t,check,check+1.2),risk=move(t,hallucination,z(c,'verify-04')-.5),h=lerp(560,430,expand);
 return <><Head>{expand>.5?'要回答最新事实，需要引入外部依据':'说得顺畅，不能证明事实正确'}</Head>
  <Card x={100} y={170} w={880} h={h} color={risk>.6?P.red:P.blue}>
   <Text x={145} y={232} size={33} color={P.muted} anchor="start">问题</Text><Text x={145} y={313} size={50} anchor="start" color={P.blue}>{t<example?'请给我一个准确的回答':typed('今天博物馆几点闭馆？',move(t,example,answer-.4))}</Text>
   <path d="M140 353 H940" stroke={P.line} strokeWidth="2"/>
   <Text x={145} y={420} size={33} color={P.muted} anchor="start">模型生成的回答（虚构例句）</Text><Text x={145} y={499} size={54} anchor="start">{t<example?typed('这段回答，说得很顺。',move(t,.2,q(c,'verify-01','绝不代表'))):typed('今天十八点闭馆。',move(t,answer,z(c,'verify-02')-.2))}</Text>
   <Marker x={145} y={523} w={480} p={inspect} color={P.red}/>
   <g opacity={1-expand}><Text x={145} y={607} size={34} color={P.muted} anchor="start">今天的官方公告</Text><Text x={940} y={607} size={40} color={P.red} anchor="end">{inspect>.5?'尚未核实':'—'}</Text><Draw d="M140 643 H940" p={inspect} color={P.red} width={5}/></g>
  </Card>
  <g opacity={1-expand}>
   <g transform={`translate(${lerp(870,820,inspect)} ${lerp(548,500,inspect)})`} opacity={inspect}><circle r="62" fill={P.surface} fillOpacity=".1" stroke={P.red} strokeWidth="7"/><path d="M44 44 L83 83" stroke={P.red} strokeWidth="14" strokeLinecap="round"/></g>
   <Text x={540} y={854} size={52} color={P.red}>{typed('流畅 ≠ 已经查证',move(t,q(c,'verify-01','绝不代表'),z(c,'verify-01')-.1))}</Text>
   <g opacity={inspect*(1-risk)}><Text x={540} y={1026} size={43} color={P.muted}>{typed('生成了时间，不代表查到了公告',move(t,check+.9,z(c,'verify-03')-.25))}</Text><Draw d="M180 1080 H900" p={move(t,check+1.1,z(c,'verify-03')-.1)} color={P.red}/></g>
   <g opacity={risk}><Card x={120} y={937} w={840} h={203} color={P.red}><Text x={540} y={1010} size={44} color={P.red}>{typed('编造事实或依据',move(t,hallucination,hallucination+2))}</Text><Text x={540} y={1090} size={50} color={P.red}>{typed('这种情况，通常称为模型幻觉',move(t,hallucination+2,z(c,'verify-04')-.3))}</Text></Card></g>
  </g>
  <g opacity={expand}>
   <Card x={100} y={690} w={880} h={260} dark color={P.teal}>
    <Text x={145} y={751} anchor="start" size={33} color={Mint}>外部资料与工具 · 教学示意</Text>
    <rect x="145" y="798" width="320" height="100" rx="17" fill="#3D5162"/><Text x={305} y={862} size={42} color={Blue}>查询官方公告</Text>
    <rect x="560" y="798" width="365" height="100" rx="17" fill="#344F4D"/><Text x={742} y={862} size={42} color={Mint}>核对日期与内容</Text>
   </Card>
   <Flow a={[465,846]} b={[560,846]} p={move(t,q(c,'verify-07'),z(c,'verify-07')-.3)} color={P.teal} trace={expand}/>
   <Flow a={[742,688]} b={[742,550]} p={move(t,agent,agent+1.4)} color={P.teal} trace={expand}/>
   <g opacity={move(t,agent+1.1,agent+1.8)}><Chip x={780} y={548} w={300} label="依据返回" color={P.teal} size={39}/></g>
   <Text x={540} y={1090} size={47} color={P.teal}>{typed('让模型结合资料、调用工具',move(t,agent+.5,z(c,'verify-08')-1.1))}</Text>
   <Text x={540} y={1180} size={53} color={P.blue}>{typed('从模型 → Agent',move(t,agent+1.5,z(c,'verify-08')-.25))}</Text>
  </g>
  <Note y={1290}>未核验本身不等于幻觉；画面中的馆名、时间和公告均非实际信息</Note>
 </>;
};

export const Recall:React.FC<Props>=({time:t})=>{
 const c=clock('recall'),token=q(c,'recall-01','分词器'),embed=q(c,'recall-01','嵌入层'),model=q(c,'recall-02'),pick=q(c,'recall-03'),loop=q(c,'recall-04'),boundary=q(c,'recall-05'),next=q(c,'recall-07'),final=q(c,'recall-10');
 const repeat=q(c,'recall-06'),toNext=move(t,next,next+1.1),split=move(t,token,embed-.2),ids=move(t,embed-.5,embed+.5),vector=move(t,embed,z(c,'recall-01')-.2),calc=move(t,model,z(c,'recall-02')-.2),choice=move(t,pick,z(c,'recall-03')-.8),go=move(t,loop,loop+1.4),x=[280,440,600,760];
 return <><Head>{toNext>.5?'下一期，亲手拆开文字看一看':'把同一份输入，完整走过一遍'}</Head>
  <g opacity={1-toNext}>
   <Text x={540} y={196} size={50} color={P.blue}>天冷了，出门记得</Text>
   {['天冷了','，','出门','记得'].map((s,i)=><g key={s}>
    <Chip x={lerp(390+i*97,x[i],split)} y={lerp(290,335,split)} w={i===1?90:145} label={s} color={P.blue} size={i===0?37:41}/>
    <g opacity={ids}><Text x={x[i]} y={464} size={39} color={P.blue} mono>{[310,25,902,147][i]}</Text><Draw d={`M${x[i]} 384 V416`} p={ids} color={P.blue}/></g>
    <g opacity={vector}><Vector x={x[i]-65} y={543} w={140} seed={i} p={vector}/></g>
   </g>)}
   <Flow a={[540,580]} b={[540,652]} p={calc} trace={calc} color={P.teal}/>
   <Model x={540} y={765} scale={.66} p={t>=repeat?move(t,repeat,repeat+.9):calc} label="上下文 → 候选概率"/>
   <g opacity={calc}>{(t>=repeat?['上','件','点']:['穿','带','注意']).map((s,i)=><g key={s}><Chip x={250+i*290} y={1012} w={200} label={s} color={i===0?P.teal:P.blue} size={48}/><rect x={160+i*290} y="1070" width={([180,70,35][i])*calc} height="12" rx="6" fill={i===0?P.teal:P.blue}/></g>)}</g>
   <Marker x={155} y={1110} w={190} p={choice} color={P.teal}/>
   <Flow a={[250,973]} b={[892,196]} c={[1050,1100]} d={[1060,196]} p={go} trace={go} color={P.teal} label="穿"/>
   <Text x={920} y={214} size={51} color={P.teal} opacity={go}>穿</Text>
   {t>=repeat&&<><Flow a={[250,973]} b={[976,196]} c={[1010,1100]} d={[1030,196]} p={move(t,repeat+1,z(c,'recall-06')-.4)} color={P.teal} label="上"/><Text x={976} y={214} size={51} color={P.teal} opacity={move(t,z(c,'recall-06')-.5,z(c,'recall-06')-.25)}>上</Text></>}
   <g opacity={move(t,boundary,boundary+.5)}>{[{s:'训练赋能力',color:P.gold},{s:'推理用能力',color:P.blue},{s:'事实要核验',color:P.red}].map((v,i)=><g key={v.s}><Chip x={220+i*320} y={1195} w={280} label={v.s} color={v.color} size={36} opacity={move(t,boundary+i*1.1,boundary+.75+i*1.1)}/></g>)}</g>
  </g>
  <g opacity={toNext}>
   <Card x={100} y={195} w={880} h={475} color={P.blue}><Text x={145} y={262} size={35} color={P.muted} anchor="start">下一期 · 词元切分</Text><Text x={540} y={376} size={70} color={P.blue}>{typed('文字 ≠ 词元',move(t,next,next+2))}</Text>
    <Text x={540} y={478} size={53}>{typed('你好，Token！',move(t,q(c,'recall-08'),q(c,'recall-08')+1.6))}</Text>
    <Draw d="M220 520 V560 H860 V520 M390 520 V560 M590 520 V560 M725 520 V560" p={move(t,q(c,'recall-08')+1.7,z(c,'recall-08')-.3)} color={P.teal} width={5}/>
    <Text x={540} y={625} size={40} color={P.teal}>{typed('真实分词器里，究竟会切成几块？',move(t,q(c,'recall-09'),z(c,'recall-09')+.4))}</Text>
   </Card>
   <Text x={540} y={801} size={37} color={P.muted}>沿着原理，一步步走向应用工程</Text>
   {['语言','视觉','图像','视频','Agent'].map((s,i)=>{const p=move(t,next+1.4+i*.6,next+2.2+i*.6),y=960+(i%2)*122,x=160+i*190;return <g key={s} opacity={p} transform={`translate(0 ${24*(1-p)})`}>
    {i>0&&<Draw d={`M${x-130} ${960+((i-1)%2)*122} C${x-90} ${960+((i-1)%2)*122} ${x-100} ${y} ${x-68} ${y}`} p={p} color={P.teal} width={5}/>}
    <Chip x={x} y={y} w={i===4?167:140} label={s} color={i===0?P.teal:P.blue} size={i===4?36:42}/>
   </g>;})}
   <Text x={540} y={1222} size={49} color={P.teal}>{typed('从模型到 Agent · 继续一起学',move(t,final,z(c,'recall-10')-.25))}</Text>
  </g>
  <Note y={1290}>切分、编号、概率与路线图均为教学示意</Note>
 </>;
};
