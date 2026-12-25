import React from 'react';
import {a,clock,q,P,Navy,Gold,Mint,txt,Head,Note,Box,Token,Draw,Flight,ReturnFlight,Machine,Weights,Vector,written} from './Stage';
type Props={time:number};

export const Sampling:React.FC<Props>=({time:t})=>{
 const c=clock('sampling'),first=q(c,'sampling-02','穿'),second=q(c,'sampling-03','多'),branch=q(c,'sampling-05');
 const rows=[{y:220,start:first,word:'穿',tail:'上外套',tailAt:q(c,'sampling-02','接着'),color:P.teal},{y:530,start:second,word:'多',tail:'穿一件',tailAt:q(c,'sampling-04'),color:P.blue}];
 return <><Head>第一步的选择不同，后面的上下文就会分叉</Head>
  <Box x={60} y={260} w={560} h={180} color={P.blue}>{txt(340,318,'同样的输入',34,P.muted)}{txt(340,398,'天冷了，出门记得…',47,P.blue)}</Box>
  <g transform="translate(835 350)"><circle r="86" fill={Navy}/>{txt(0,15,'抽样',47,Gold)}<Draw d="M-48 -113 A123 123 0 1 1 -115 47" p={a(t,q(c,'sampling-01')+.6,1)} color={P.blue} width={5}/></g>
  <Flight route={[635,350,680,350,700,350,735,350]} p={a(t,.8)} color={P.blue}/>
  <Draw d="M105 468 H572" p={a(t,q(c,'sampling-01','重新生成'))} color={P.blue} width={5}/>
  <Draw d="M930 350 C1010 350 1030 220 1090 220 M930 350 C1010 350 1030 530 1090 530" p={a(t,q(c,'sampling-01','措辞'))} color={P.teal}/>
  {rows.map((r,i)=>{const p=a(t,r.start,.7),tail=a(t,r.tailAt,1.5);return <g key={i}>
   <Flight route={[930,350,1000,350,1000,r.y,1125,r.y]} p={p} label={r.word} color={r.color} trace={t>=r.start-.5}/>
   <Box x={1120} y={r.y-95} w={620} h={190} color={r.color} p={a(t,r.start-.4)}>{txt(1170,r.y-38,`第 ${i+1} 次生成`,33,P.muted,'start')}<Token x={1220} y={r.y+27} label={p>.9?r.word:''} w={123} color={r.color} filled size={63}/>{txt(1330,r.y+46,written(r.tail,tail),58,r.color,'start')}</Box>
   <Draw d={`M1170 ${r.y+120} H1690`} p={a(t,branch+i*.55)} color={r.color} width={6}/>
  </g>;})}
  <Note>示意启用抽样时的两条可能路径；重新生成并不保证每次都不同</Note>
 </>;
};

export const Training:React.FC<Props>=({time:t})=>{
 const c=clock('training'),data=q(c,'training-03'),predict=q(c,'training-04'),compare=q(c,'training-04','真实的文本'),adjust=q(c,'training-04','调整'),repeat=q(c,'training-05'),fine=q(c,'training-07');
 const updates=[{at:adjust,stage:1},{at:repeat+.25,stage:2},{at:repeat+1.75,stage:3},{at:repeat+3.25,stage:4},{at:fine+.5,stage:5}],u=[...updates].reverse().find(e=>t>=e.at),stage=u?.stage??0,p=u?a(t,u.at,.7):1;
 const pair=stage<2?['天冷了，出门记得','穿']:stage===2?['太阳很晒，出门记得','防晒']:stage===3?['下雨了，出门记得','带伞']:stage===4?['下雪了，出门记得','保暖']:['请用一句话解释','简答'];
 const show=a(t,q(c,'training-02')),ref=a(t,compare),end=a(t,q(c,'training-08'));
 return <><Head>{t>=fine?'在通用能力之上，继续学习遵循指令':'先预测，再对照样本，最后调整参数'}</Head>
  <g opacity={1-show}><Token x={410} y={330} label="天冷" w={350} size={76}/><Flight route={[610,330,760,330,1010,330,1160,330]} p={a(t,.5,1)} color={P.teal}/><Token x={1390} y={330} label="外套" w={350} size={76} color={P.teal}/>{txt(900,535,'这种关联，是怎样学来的？',50,P.gold)}</g>
  <g opacity={show}>
   {[2,1,0].map(i=><rect key={i} x={70+i*10} y={165-i*14} width="520" height="210" rx="24" fill={i? '#E0DFD3':P.surface} stroke={P.line} strokeWidth="2"/>)}
   {txt(112,224,t>=fine?'指令与回答样本':'训练文本中的一个片段',33,P.muted,'start')}{txt(330,311,written(pair[0],a(t,u?.at??data,.7)),43,P.blue)}
   <Token x={330} y={478} label={t>=compare?pair[1]:'?'} color={P.teal} w={200} size={56}/>{txt(330,576,'样本中的真实词元',32,P.muted)}
   <Flight route={[610,280,675,280,690,315,755,315]} p={a(t,data+.4,.7)} color={P.blue}/>
   <Weights x={950} y={339} stage={stage} p={p} locked={end>.8}/>
   <g opacity={a(t,predict)}>
    {txt(1480,172,'预测分布',38,P.muted)}
    {(stage===5?['简答','长答','跑题']:stage===2?['防晒','外套','打伞']:stage===3?['带伞','外套','防晒']:stage===4?['保暖','防晒','玩水']:['穿','带','注意']).map((s,i)=><g key={i}>{txt(1305,255+i*94,s,42,P.ink,'start')}<rect x="1430" y={217+i*94} width="280" height="51" rx="13" fill={P.line}/><rect x="1430" y={217+i*94} width={([.38,.29,.21][i]*280+(i===0?stage*14:-stage*4))*a(t,predict+i*.2)} height="51" rx="13" fill={i===0?P.teal:P.blue}/></g>)}
   </g>
   <Flight route={[1145,315,1190,315,1200,315,1240,315]} p={a(t,predict-.2)} color={P.gold}/>
   <g opacity={ref}><Box x={1290} y={515} w={420} h={107} color={P.teal}>{txt(1500,582,`对照真实词元：${pair[1]}`,39,P.teal)}</Box></g>
   <Flight route={[1280,569,1190,650,950,650,950,532]} p={u?p:0} label="误差" color={P.red} trace={t>=adjust}/>
   <g opacity={a(t,adjust)}>{txt(950,607,'误差返回，参数实际更新',36,P.red)}</g>
   <g opacity={a(t,q(c,'training-06'))}>{txt(370,648,t>=fine?'继续学习指令与回答：微调':'大量数据中的通用学习：预训练',36,P.gold)}</g>
  </g><Note>参数量、训练次数和分数为示意；训练会更新参数，而不是逐题存一份答案</Note></>;
};

export const Inference:React.FC<Props>=({time:t})=>{
 const c=clock('inference'),input=q(c,'inference-01','一句话'),infer=q(c,'inference-01','推理'),grow=q(c,'inference-03','变长'),fixed=q(c,'inference-03','模型的参数'),contrast=q(c,'inference-04'),remember=q(c,'inference-05'),deny=q(c,'inference-06');
 const ats=[q(c,'inference-01','输出'),q(c,'inference-02')+.2,q(c,'inference-02')+2,grow+.15],words=['穿','上','外套','。'];
 return <><Head>上下文继续增长，使用的参数仍是同一份</Head>
  <Box x={65} y={170} w={620} h={350} color={P.blue}>{txt(110,233,'当前上下文 · 临时信息',34,P.muted,'start')}{txt(375,325,written('天冷了，出门记得',a(t,input,.9)),49,P.blue)}{words.map((s,i)=><Token key={i} x={[185,325,490,620][i]} y={433} w={s.length>1?170:i===3?86:100} label={s} p={a(t,ats[i]+.6,.35)} color={P.teal} size={44}/>)}</Box>
  <Flight route={[705,310,760,310,780,310,835,310]} p={a(t,input+.6)} color={P.blue}/><Weights x={1040} y={335} stage={5} locked/>
  <Flight route={[1240,310,1290,310,1300,310,1360,310]} p={a(t,infer-.6)} color={P.teal}/>
  <Box x={1400} y={215} w={340} h={245} color={P.teal}>{txt(1570,282,'推理',53,P.teal)}{txt(1570,379,words.filter((_,i)=>t>=ats[i]+.2).join(''),54,P.teal)}</Box>
  <path d="M1742 380 Q1748 380 1748 415 V615 Q1748 650 1713 650 H220 Q185 650 185 615 V530" stroke={P.teal} strokeWidth="3" fill="none" opacity={a(t,ats[0])*.3}/>
  {words.map((s,i)=><ReturnFlight key={i} toX={[185,325,490,620][i]} startY={380} p={a(t,ats[i],.6)} label={s}/>) }
  <g opacity={a(t,fixed)}>{txt(1040,579,'参数通常保持不变',41,P.teal)}<Draw d="M825 542 H1255" p={a(t,fixed)} color={P.teal} width={5}/></g>
  <g opacity={a(t,contrast)}><Draw d="M1200 175 L1242 217 M1242 175 L1200 217" p={a(t,contrast+.2)} color={P.red} width={8}/>{txt(1450,138,'追加上下文 ≠ 训练更新',35,P.red)}</g>
  <g opacity={a(t,remember)}>{txt(375,616,'能在对话里参考，不等于永久学进参数',33,P.blue)}</g>
  <Flight route={[390,518,390,590,920,590,920,531]} p={a(t,remember+1,.8)} label="继续参考" color={P.teal} trace={false}/>
  <Draw d="M835 537 H1247" p={a(t,deny)} color={P.teal} width={7}/>
  <Note>这里只比较上下文与参数；实际产品可能额外提供记忆、检索等机制</Note>
 </>;
};

export const Verify:React.FC<Props>=({time:t})=>{
 const c=clock('verify'),ex=q(c,'verify-02'),answer=q(c,'verify-02','报出一个时间'),check=q(c,'verify-03'),risk=q(c,'verify-04'),missing=q(c,'verify-04','缺少依据'),name=q(c,'verify-04','模型幻觉'),tools=q(c,'verify-06'),agent=q(c,'verify-08'),expand=a(t,tools);
 return <><Head>回答流畅，不代表已经核验事实</Head>
  <Box x={65} y={135} w={780} h={482} color={P.blue}>
   {txt(110,201,'问题',32,P.muted,'start')}{txt(110,278,t<ex?'请给我一个准确的回答':written('今天博物馆几点闭馆？',a(t,ex,1)),47,P.blue,'start')}
   <path d="M110 314 H800" stroke={P.line} strokeWidth="2"/>{txt(110,377,'模型生成的回答（虚构例句）',31,P.muted,'start')}{txt(110,459,t<ex?written('这段回答，说得很顺。',a(t,.1,1)):written('今天十八点闭馆。',a(t,answer,1)),49,P.ink,'start')}
   <Draw d="M110 490 H650" p={a(t,check)} color={P.red} width={6}/>{txt(460,568,t>=check?'这句话来自生成，尚未核实':'生成一段顺畅的文字',37,t>=check?P.red:P.muted)}
  </Box>
  <g opacity={1-expand}>
   <Box x={1000} y={195} w={700} h={335} color={P.red}>{txt(1350,292,'今天的官方公告',44,P.muted)}<Draw d="M1070 337 H1630" p={a(t,check)} color={P.red}/>
    <g opacity={1-a(t,check+1.8)}>{txt(1350,423,t>=check?'尚未核实':'有没有查过？',53,P.red)}</g>
    {['来源？','日期？','依据？'].map((value,i)=><Token key={i} x={1140+i*210} y={391} w={185} label={value} filled color={P.gold} size={37} p={a(t,[check+1.8,risk+.1,missing][i])}/>)}
    <g opacity={a(t,name)}>{txt(1350,493,'错误事实或虚构依据：模型幻觉',32,P.red)}</g>
   </Box>
   <Draw d="M1080 547 H1620" p={a(t,q(c,'verify-05'))} color={P.teal} width={6}/>
   <g opacity={a(t,q(c,'verify-01','绝不代表'))}>{txt(1340,610,'生成 ≠ 查证',57,P.red)}</g>
  </g>
  <g opacity={expand}>
   <Box x={1000} y={150} w={700} h={390} dark color={P.teal}>{txt(1350,224,'外部资料与工具',47,Mint)}
    <Token x={1350} y={325} w={540} label="查询当天官方公告" color={P.blue} size={42}/><Token x={1350} y={452} w={540} label="核对日期和内容" color={P.teal} size={42}/>
   </Box>
   <Flight route={[1350,369,1350,382,1350,390,1350,406]} p={a(t,q(c,'verify-07'))} color={P.teal}/>
   <Flight route={[990,440,920,440,920,550,810,550]} p={a(t,agent,.8)} label="依据" color={P.teal}/>
   {txt(1340,620,written('从模型 → Agent',a(t,agent+.6,1)),55,P.teal)}
  </g><Note>问题、时间和公告均为虚构教学示意；尚未核验本身不等于幻觉</Note>
 </>;
};

export const Recall:React.FC<Props>=({time:t})=>{
 const c=clock('recall'),split=q(c,'recall-01','分词器'),embed=q(c,'recall-01','嵌入层'),model=q(c,'recall-02'),pick=q(c,'recall-03'),loop=q(c,'recall-03','接回上下文'),boundary=q(c,'recall-05'),repeat=q(c,'recall-04')+.4,finish=q(c,'recall-06'),next=q(c,'recall-07'),final=q(c,'recall-10'),toNext=a(t,next,.7);
 return <><Head>{toNext>.5?'下一期，亲手拆开文字看一看':'让同一份输入，完整走过一遍'}</Head>
  <g opacity={1-toNext}>
   <Box x={60} y={175} w={520} h={405} color={P.blue}>{txt(320,239,'文字 → 编号 → 向量',37,P.blue)}
    <Token x={320} y={334} w={445} label="天冷了，出门记得" size={37} p={1-a(t,split)}/>
    {['天冷了','出门','记得'].map((s,i)=><g key={s}><Token x={165+i*155} y={325} w={i===0?150:125} label={s} size={35} color={P.blue} p={a(t,split+i*.15)}/><g opacity={a(t,embed-.3+i*.1)}>{txt(165+i*155,421,[310,902,147][i],34,P.muted)}</g><Vector x={100+i*155} y={458} w={135} seed={i} p={a(t,embed+i*.12)}/></g>)}
    <g opacity={a(t,loop+.8,.15)}>{txt(120,539,'新增',30,P.muted)}<Token x={230} y={525} label="穿" w={100} color={P.teal} size={39}/></g>
    <Token x={365} y={525} label="上" w={100} color={P.teal} size={39} p={a(t,repeat+1.4,.15)}/>
    <Token x={510} y={525} label="外套" w={120} color={P.teal} size={37} p={a(t,finish+1.4,.15)}/>
   </Box>
   <Flight route={[595,330,665,330,680,330,745,330]} p={a(t,model)} color={P.teal}/><Machine x={960} y={333} p={t>=finish?a(t,finish):t>=repeat?a(t,repeat):a(t,model)} label="计算候选"/>
   <g opacity={a(t,model)}>{['穿','带','注意'].map((s,i)=><g key={s}><Token x={1355+i*155} y={320} label={i===0?(t>=finish?'外套':t>=repeat?'上':s):s} w={i===2?160:125} color={i===0?P.teal:P.blue} size={43}/><rect x={1290+i*155} y="390" width={[125,48,25][i]} height="13" rx="6" fill={i===0?P.teal:P.blue}/></g>)}</g>
   <Draw d="M1287 427 H1422" p={a(t,pick)} color={P.teal} width={6}/>
   <Flight route={[1360,433,1360,550,230,550,230,525]} p={a(t,loop,.8)} label="穿" color={P.teal} trace={false}/>
   <Flight route={[1360,433,1360,550,365,550,365,525]} p={a(t,repeat+.6,.8)} label="上" color={P.teal} trace={false}/>
   <Flight route={[1360,433,1360,550,510,550,510,525]} p={a(t,finish+.6,.8)} label="外套" color={P.teal} trace={false}/>
   <g opacity={a(t,boundary)}>{['训练赋能力','推理用能力','事实要核验'].map((s,i)=><Token key={s} x={400+i*500} y={628} label={s} w={365} color={[P.gold,P.blue,P.red][i]} p={a(t,boundary+i*.85)} size={39}/>)}</g>
  </g>
  <g opacity={toNext}>
   <Box x={75} y={150} w={880} h={410} color={P.blue}>{txt(515,238,'下一期 · 词元切分',57,P.blue)}{txt(515,354,written('你好，Token！',a(t,q(c,'recall-08'),.8)),73,P.ink)}<Draw d="M220 393 V441 H815 V393 M382 393 V441 M540 393 V441 M737 393 V441" p={a(t,q(c,'recall-08')+1.25,.75)} color={P.teal}/>{txt(515,513,written('字数，为什么常常对不上词元数？',a(t,q(c,'recall-09'),.7)),38,P.teal)}</Box>
   <g transform="translate(1020 185)">{txt(345,70,'从模型到 Agent',58,P.teal)}{['语言','视觉','图像','视频','Agent'].map((s,i)=>{const p=a(t,next+1+i*.4);return <g key={s} opacity={p}>{i>0&&<Draw d={`M${80+(i-1)*130} ${200+(i-1)%2*100} L${80+i*130} ${200+i%2*100}`} p={p} color={P.teal}/>}<circle cx={80+i*130} cy={200+i%2*100} r="48" fill={i===0?P.teal:Navy}/>{txt(80+i*130,215+i%2*100,s,i===4?23:31,P.surface)}</g>;})}</g>
   <g opacity={a(t,final)}>{txt(1320,603,'关注系列，接着一起学',43,P.teal)}</g>
  </g><Note>回顾的切分、编号与路线均为示意；下一期再用真实分词器验证</Note>
 </>;
};
