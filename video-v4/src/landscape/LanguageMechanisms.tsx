import React from 'react';
import {a,clock,q,z,lerp,P,Gold,Mint,txt,Head,Note,Box,Token,Draw,Flight,ReturnFlight,Machine,Vector} from './Stage';
type Props={time:number};

export const Context:React.FC<Props>=({time:t})=>{
 const c=clock('context'),warmAt=q(c,'context-06'),preview=a(t,q(c,'context-02','太阳很晒'))*(1-a(t,q(c,'context-03'))),warm=Math.max(preview,a(t,warmAt)),focus=a(t,q(c,'context-03')),joined=a(t,q(c,'context-05'));
 const xs=[165,395,625,845],words=[warm>.5?'太阳很晒':'天冷了','，','出门','记得'];
 return <><Head>相关的前文，怎样影响当前这一步？</Head>
  {words.map((s,i)=>{const p=a(t,q(c,'context-04')+i*.75,.65);return <g key={i}>
   <Vector x={xs[i]-78} y={160} w={155} seed={i+(warm>.5&&i===0?8:0)} p={a(t,i*.25)} color={i===0&&warm>.5?P.gold:P.blue}/>
   <Token x={xs[i]} y={275} label={s} w={i===0?230:i===1?100:170} color={i===0&&warm>.5?P.gold:P.blue} size={43}/>
   <path d={`M${xs[i]} 330 C${xs[i]} 540 1020 560 1090 390`} fill="none" stroke={i===0&&warm>.5?P.gold:P.blue} strokeWidth={[12,3,6,8][i]} opacity={focus*(i===0?.65:.3)}/>
   <Flight route={[xs[i],330,xs[i],540,1020,560,1090,390]} p={p} color={i===0&&warm>.5?P.gold:P.blue} trace={false}/>
  </g>;})}
  <Box x={1010} y={240} w={440} h={240} dark color={P.gold}>{txt(1230,305,'当前生成位置',34,Mint)}{txt(1230,389,'出门记得…',51,Gold)}</Box>
  <g opacity={focus}>{txt(1230,175,'注意力机制',48,P.gold)}<Draw d="M1020 196 H1440" p={focus} color={P.gold}/>{txt(450,560,'相关信息汇入当前位置',39,P.blue)}</g>
  <Flight route={[1465,360,1515,360,1520,360,1570,360]} p={joined} color={P.teal}/>
  <g opacity={joined}><Vector x={1505} y={445} w={235} seed={warm>.5?9:2} p={joined}/>{txt(1620,552,warm>.5?'防晒':'外套',60,warm>.5?P.gold:P.blue)}</g>
  {t>=warmAt&&<><Flight route={[xs[0],330,165,540,1020,560,1090,390]} p={a(t,warmAt+.6,.7)} color={P.gold} trace={false}/><Flight route={[1465,360,1515,360,1520,360,1570,360]} p={a(t,warmAt+1.8,.6)} color={P.gold}/><Draw d="M1490 591 H1750" p={a(t,warmAt+2.6)} color={P.gold} width={6}/></>}
  <Note>关联强弱与向量为示意；注意力只是模型多层计算的一部分</Note>
 </>;
};

export const Candidate:React.FC<Props>=({time:t})=>{
 const c=clock('candidate'),choose=q(c,'candidate-06'),compact=a(t,choose),normalize=a(t,q(c,'candidate-03'),.9),sampleAt=q(c,'candidate-08'),sampling=a(t,sampleAt),values=[60,20,10,10],words=['穿','带','注意','其他'],colors=[P.teal,P.blue,P.gold,P.muted];
 const reveal=[q(c,'candidate-04','穿'),q(c,'candidate-04','带'),q(c,'candidate-05','注意'),z(c,'candidate-05')-.5];
 const trials=[{at:sampleAt,target:.28,i:0},{at:q(c,'candidate-09')+.4,target:.43,i:0},{at:q(c,'candidate-10')+.3,target:.72,i:1},{at:q(c,'candidate-11')+.2,target:.22,i:0}];
 const trial=[...trials].reverse().find(v=>t>=v.at)??trials[0],trialIndex=trials.indexOf(trial),pick=a(t,trial.at,.75),pos=lerp(trialIndex>0?trials[trialIndex-1].target:.93,trial.target,pick);
 return <><Head>模型计算概率，生成程序决定怎样选择</Head>
  <Box x={70} y={115} w={790} h={525} color={P.line}>
   {txt(465,180,normalize>.5?'下一词元的概率分布':'整个词表都要得到候选分数',38,P.muted)}
   {words.map((s,i)=>{const score=a(t,q(c,'candidate-02')+i*.4),labelOpacity=a(t,reveal[i]);return <g key={s}>
    {txt(145,274+i*100,s,47,P.ink)}<rect x="255" y={229+i*100} width="455" height="61" rx="15" fill="#DFE1D9"/>
    <rect x="255" y={229+i*100} width={lerp([390,295,210,154][i]*score,values[i]*4.55,normalize)} height="61" rx="15" fill={colors[i]}/>
    <g opacity={labelOpacity}>{txt(803,274+i*100,`${values[i]}%`,43,colors[i],'end')}</g>
   </g>;})}
  </Box>
  <g opacity={1-compact}><Machine x={1310} y={320} p={a(t,.15,1.1)} label="计算候选分数" scale={1.25}/><Flight route={[1020,320,970,320,950,320,900,320]} p={a(t,q(c,'candidate-02'),.7)} color={P.gold}/>{txt(1320,560,'从分数，变成可选择的分布',38,P.muted)}</g>
  <g opacity={compact}>
   {txt(1335,180,sampling>.5?'按照概率抽样':'直接选择最大概率',48,sampling>.5?P.blue:P.teal)}
   <g opacity={1-sampling}><Token x={1330} y={380} label="穿" w={250} color={P.teal} filled size={87} p={a(t,q(c,'candidate-07'))}/><Draw d="M1210 470 H1450" p={a(t,q(c,'candidate-07')+.3)} color={P.teal} width={7}/></g>
   <g opacity={sampling}>
    {[.6,.2,.1,.1].map((v,i,all)=>{const x=975+all.slice(0,i).reduce((s,n)=>s+n,0)*770;return <g key={i}><rect x={x} y="298" width={v*770} height="87" fill={colors[i]}/>{txt(x+v*385,354,words[i],i>1?28:43,P.surface)}</g>;})}
    <path d={`M${975+pos*770-16} 267 L${975+pos*770} 295 L${975+pos*770+16} 267Z`} fill={P.ink}/>
    <Token x={1360} y={535} w={250} label={pick>.83?words[trial.i]:'…'} color={colors[trial.i]} filled size={79}/>
    <Flight route={[975+trial.target*770,399,975+trial.target*770,463,1360,452,1360,487]} p={a(t,trial.at+.6,.55)} color={colors[trial.i]}/>
    {txt(1360,625,t>=q(c,'candidate-11')?'选择可以变化，仍受概率约束':'高概率更容易被选中',36,P.muted)}
   </g>
  </g>
  <Note>60%＋20%＋10%＋10%＝100%；概率、分数和抽样路径均为教学示意</Note>
 </>;
};

export const Grow:React.FC<Props>=({time:t})=>{
 const c=clock('grow'),second=q(c,'grow-05','挑中了上'),third=q(c,'grow-06','挑中了外套');
 const events=[{pick:q(c,'grow-01')+.2,back:q(c,'grow-03'),word:'穿',x:210},{pick:second,back:second+.55,word:'上',x:365},{pick:third,back:third+.5,word:'外套',x:535}];
 const chosen=events.filter(e=>t>=e.pick+.5).length,returned=events.filter(e=>t>=e.back+.8).length,event=[...events].reverse().find(e=>t>=e.pick)??events[0];
 const phase=t>=third?third-.75:t>=q(c,'grow-05')?q(c,'grow-05'):0,calc=a(t,phase,.75),stop=a(t,q(c,'grow-10','结束标记'));
 return <><Head>{stop>.5?'遇到结束条件，生成才停止':'同一个词元：给你看，再接回上下文'}</Head>
  <Box x={65} y={170} w={620} h={340} color={P.blue}>{txt(110,232,'当前上下文',35,P.muted,'start')}{txt(375,321,'天冷了，出门记得',50,P.blue)}
   {events.map((v,i)=><Token key={v.word} x={v.x} y={426} label={returned>i?v.word:''} w={v.word.length>1?180:120} p={returned>i?1:0} color={P.teal}/>)}
  </Box>
  <Flight route={[700,310,755,310,760,310,815,310]} p={calc} color={P.blue}/><Machine x={1010} y={313} p={calc*(1-stop)} label={stop>.5?'达到停止条件':'结合新上下文'} scale={.88}/>
  <Flight route={[1215,310,1260,310,1275,310,1310,310]} p={a(t,event.pick,.5)} color={P.teal}/>
  <g data-cover-unit="generated-output"><Box x={1320} y={150} w={420} h={266} color={P.teal}>{txt(1530,216,'选中的词元',36,P.muted)}<Token x={1530} y={325} w={240} label={stop>.5?'结束标记':event.word} color={P.teal} filled size={stop>.5?43:77}/></Box>
   <Box x={1230} y={500} w={510} h={131} color={P.teal}>{txt(1490,547,'观众看到的输出',30,P.muted)}{txt(1490,605,['','穿','穿上','穿上外套'][Math.min(chosen,3)],53,P.teal)}</Box></g>
  <path d="M1742 325 Q1755 325 1755 360 V615 Q1755 650 1720 650 H410 Q375 650 375 615 V530" stroke={P.teal} strokeWidth="3" fill="none" opacity={a(t,q(c,'grow-03'))*.35*(1-stop)}/>
  {events.map(v=><ReturnFlight key={v.word} toX={v.x} p={a(t,v.back,.8)} label={v.word}/>) }
  <g opacity={a(t,q(c,'grow-08'))}>{txt(855,596,'接回去，继续预测',39,P.teal)}</g>
  <g opacity={a(t,q(c,'grow-09'))}><Box x={745} y={135} w={520} h={82} color={P.teal}>{txt(1005,190,'自回归生成',47,P.teal)}</Box></g>
  <g opacity={stop}><Draw d="M1325 445 H1735" p={stop} color={P.red} width={6}/>{txt(1000,540,'结束标记 / 长度限制',37,P.red)}</g>
  <Note>切分与流程为示意；实际推理可以复用缓存，不必每步从头计算全部历史</Note>
 </>;
};
