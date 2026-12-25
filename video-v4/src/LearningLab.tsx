import React from 'react';
import {P} from './palette';
import {appear,mix,smooth} from './motion';
import {Check,DrawingDefs,Emphasis,Reveal,Route,Tag,Text} from './Objects';

export const RetrievalLens:React.FC<{time:number}>=({time})=>{
 const docs=[{title:'请假安排',line:'年假申请流程',rel:false},{title:'报销制度',line:'单次上限 800 元',rel:true},{title:'会议记录',line:'产品周会纪要',rel:false}];
 const chosen=time>10;const focused=smooth(time,10,1.1);
 return <>
 <Reveal time={time}><Tag x={540} y={140} text="报销上限是多少？" w={740} color={P.blue}/></Reveal>
 <Route a={[540,194]} b={[540,337]} c1={[540,230]} c2={[540,292]} p={smooth(time,2,3)} color={P.blue} label="检索"/>
 <g opacity={appear(time,3)}>{docs.map((d,i)=>{
  const x=mix(92+i*310,d.rel?180:92+i*310,focused);const y=mix(388,510,focused);const w=mix(280,d.rel?720:280,focused);
  return <g key={d.title} transform={`translate(${x} ${y+mix(45,0,appear(time,3+i*.55))})`} opacity={d.rel?1:1-focused}>
   <rect width={w} height={mix(370,d.rel?340:370,focused)} rx="25" fill={d.rel&&chosen?P.surface:'#F8F5E9'} stroke={d.rel&&chosen?P.teal:P.line} strokeWidth={d.rel&&chosen?4:2} filter="url(#soft-shadow)"/>
   <path d={`M30 72 H${w-30}`} stroke={P.line} strokeWidth="2"/>
   <Text x={w/2} y={51} size={34} color={d.rel&&chosen?P.teal:P.ink}>{d.title}</Text>
   {[0,1,2,3].map(j=><path key={j} d={`M30 ${115+j*48} H${w-30-(j%2)*38}`} stroke={P.line} strokeWidth="6" strokeLinecap="round" opacity={1-focused}/>)}
   {d.rel&&<Text x={w/2} y={mix(250,200,focused)} size={mix(24,54,focused)} opacity={focused}>{d.line}</Text>}
   {d.rel&&chosen&&<g opacity={appear(time,12)}><Tag x={w/2} y={285} text="来源 S1" w={260} color={P.teal}/></g>}
  </g>;
 })}</g>
 <g opacity={appear(time,6)*(1-focused)}>
 <path d={`M${mix(95,987,smooth(time,6,3.5))} 382 V780`} stroke={P.gold} strokeWidth="10" strokeLinecap="round"/>
 </g>
 <Route a={[540,863]} b={[540,1012]} c1={[540,916]} c2={[540,965]} p={smooth(time,14,3)} color={P.teal} label="带来源"/>
 <Reveal time={time} at={17}><Tag x={540} y={1090} text="上限 800 元 [S1]" w={780} color={P.teal}/></Reveal>
 <Reveal time={time} at={22}><Text x={540} y={1245} size={38} color={P.muted}>检索提供材料，回答仍需核对证据</Text></Reveal>
 <Text x={945} y={78} size={29} anchor="end" color={P.muted}>虚构制度 · 动画示意</Text>
 </>;
};

export const StateRecovery:React.FC<{time:number}>=({time})=>{
 const stopped=time>=10&&time<17;const resumed=time>=17;
 const steps=[{name:'准备任务',x:200,y:400},{name:'查询资料',x:540,y:400},{name:'生成草稿',x:850,y:400},{name:'人工确认',x:540,y:970}];
 return <>
 <Text x={540} y={102} size={48}>中断之后，从哪里继续？</Text>
 <Route a={[270,400]} b={[464,400]} c1={[332,400]} c2={[403,400]} p={smooth(time,1.5,2)} color={P.blue}/>
 <Route a={[614,400]} b={[774,400]} c1={[660,400]} c2={[720,400]} p={smooth(time,5,2)} color={P.blue}/>
 <Route a={[850,475]} b={[610,970]} c1={[850,780]} c2={[710,970]} p={resumed?smooth(time,18,3):0} color={P.teal}/>
 {resumed&&<Route a={[780,726]} b={[850,400]} c1={[1020,726]} c2={[1050,300]} p={smooth(time,17,1.2)} color={P.teal}/>}
 {steps.map((s,i)=><g key={s.name} opacity={appear(time,i*.3)}>
 <circle cx={s.x} cy={s.y} r="75" fill={i===2&&stopped?P.redLight:i===3?P.surface:P.blueLight} stroke={i===2&&stopped?P.red:P.blue} strokeWidth="3"/>
 <Text x={s.x} y={s.y+17} size={44} color={i===2&&stopped?P.red:P.blue}>{i===3?'?':String(i+1).padStart(2,'0')}</Text>
 <Text x={s.x} y={s.y+134} size={39}>{s.name}</Text>
 </g>)}
 <Reveal time={time} at={6}><g transform="translate(300 654)" filter="url(#soft-shadow)">
 <rect width="480" height="146" rx="28" fill={P.ink}/><Text x={240} y={59} size={40} color="white">检查点已保存</Text><Text x={240} y={111} size={33} color="#A6D6BF">任务状态 + 已知结果</Text>
 </g></Reveal>
 {stopped&&<Tag x={850} y={684} text="进程中断" color={P.red} w={270}/>}
 {resumed&&<g><Text x={850} y={600} size={34} color={P.teal}>恢复</Text><Check x={600} y={938} done={time>22}/></g>}
 <Emphasis y={1230} time={time} at={23} color={P.red}>恢复状态 ≠ 撤销外部动作</Emphasis>
 </>;
};

export const LabDrawing:React.FC<{kind:'retrieval'|'recovery';time:number}>=({kind,time})=><svg viewBox="0 0 1080 1300" width="1080" height="1300"><DrawingDefs/>{kind==='retrieval'?<RetrievalLens time={time}/>:<StateRecovery time={time}/>}</svg>;
