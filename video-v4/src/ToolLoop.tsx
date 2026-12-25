import React from 'react';
import {P} from './palette';
import {appear,mix,smooth} from './motion';
import {Bubble,Check,CountBar,Database,Emphasis,Executor,GateRows,ModelCore,RequestPaper,Reveal,Route,Tag,Text} from './Objects';

export type Order={id:string;amount:number;item:string};
export const defaultOrders:Order[]=[{id:'A12',amount:99,item:'键盘配件'},{id:'A13',amount:129,item:'桌面支架'},{id:'A14',amount:88,item:'连接线'}];
type SceneProps={time:number;orders:Order[]};

export const Hook:React.FC<SceneProps>=({time,orders})=><>
 <Reveal time={time} at={.2}><Bubble x={540} y={155} lines={['帮我查一下昨天的订单']} w={865}/></Reveal>
 <g transform={`translate(0 ${mix(18,0,appear(time,.3))})`} opacity={appear(time,.3)}>
  <ModelCore x={292} y={580} s={.92} active={time>2&&time<5?1:0}/>
  <Database x={815} y={580} s={.83} count={orders.length}/>
 </g>
 <g opacity={appear(time,3)}><path d="M465 580 H652" stroke={P.line} strokeWidth="5" strokeDasharray="12 12"/><path d="M535 548 L575 612 M575 548 L535 612" stroke={P.red} strokeWidth="7" strokeLinecap="round"/></g>
 <Reveal time={time} at={4}><Tag x={540} y={895} text="只生成回复" color={P.gold} w={330}/></Reveal>
 <Reveal time={time} at={8}><Bubble x={540} y={1077} lines={['“查好了” ≠ 真的查过']} color={P.red} w={865}/></Reveal>
 </>;

export const Roles:React.FC<SceneProps>=({time})=><>
 <Text x={540} y={105} size={47} color={P.muted}>把同一个任务，拆开来看</Text>
 <Route a={[427,470]} b={[609,470]} c1={[490,470]} c2={[550,470]} p={smooth(time,12,2)} color={P.gold}/>
 <Route a={[805,672]} b={[630,912]} c1={[805,823]} c2={[630,790]} p={smooth(time,16,2)} color={P.blue}/>
 <Reveal time={time} at={.2}><ModelCore x={255} y={452} s={.93} active={time>2&&time<7?1:0}/></Reveal>
 <Reveal time={time} at={3}><Executor x={805} y={452} s={.93} active={time>7&&time<13?1:0} state={time>10?'run':'idle'}/></Reveal>
 <Reveal time={time} at={7}><Database x={540} y={1020} s={.91} active={time>13?1:0}/></Reveal>
 <g opacity={appear(time,2)}><Tag x={255} y={747} text="判断下一步" color={P.gold} w={320}/></g>
 <g opacity={appear(time,5)}><Tag x={805} y={747} text="检查并执行" color={P.blue} w={320}/></g>
 <g opacity={appear(time,10)}><Tag x={540} y={1225} text="保存真实记录" color={P.teal} w={350}/></g>
 </>;

export const Proposal:React.FC<SceneProps>=({time})=><>
 <Reveal time={time} at={0}><ModelCore x={540} y={230} s={.72} active={time<12?1:0}/></Reveal>
 <Route a={[540,450]} b={[540,517]} c1={[540,470]} c2={[540,500]} p={smooth(time,1.7,2.5)} color={P.gold} label="请求"/>
 <RequestPaper time={time}/>
 <Reveal time={time} at={11}><Tag x={540} y={1090} text="模型提出请求" color={P.gold} w={430}/></Reveal>
 <Reveal time={time} at={17}><Text x={540} y={1210} size={41} color={P.muted}>此时，还没有访问数据库</Text></Reveal>
 </>;

export const Validation:React.FC<SceneProps>=({time})=><>
 <Reveal time={time}><Executor x={540} y={238} s={.80} active={1} state={time>12?'pass':'run'}/></Reveal>
 <Route a={[540,465]} b={[540,551]} c1={[540,490]} c2={[540,525]} p={smooth(time,.5,2)} color={P.gold} label="请求"/>
 <GateRows time={time}/>
 <Route a={[540,970]} b={[540,1084]} c1={[540,990]} c2={[540,1040]} p={smooth(time,12,2)} color={P.blue} label="执行"/>
 <Reveal time={time} at={12}><Tag x={540} y={1160} text="检查通过，才执行" color={P.teal} w={590}/></Reveal>
 </>;

export const ReadOrders:React.FC<SceneProps>=({time,orders})=>{
 const visible=Math.min(orders.length,Math.max(0,Math.floor((time-3)/3)+1));
 const total=orders.slice(0,visible).reduce((sum,item)=>sum+item.amount,0);
 return <>
 <Reveal time={time}><Database x={540} y={190} s={.77} active={1} label={false}/></Reveal>
 <Text x={540} y={412} size={44}>查询结果</Text>
 <Text x={913} y={414} size={31} anchor="end" color={P.muted}>示意订单</Text>
 {orders.map((order,i)=><g key={order.id} opacity={appear(time,3+i*3,.65)} transform={`translate(${mix(130,0,smooth(time,3+i*3,.9))} ${mix(-35,0,smooth(time,3+i*3,.9))})`}>
  <rect x="140" y={475+i*170} width="800" height="139" rx="25" fill={P.surface} stroke="#AFD7C6" strokeWidth="2" filter="url(#soft-shadow)"/>
  <rect x="164" y={503+i*170} width="105" height="79" rx="19" fill={P.tealLight}/>
  <Text x={216} y={556+i*170} size={36} color={P.teal}>{order.id}</Text>
  <Text x={300} y={557+i*170} size={39} anchor="start">{order.item}</Text>
  <Text x={902} y={559+i*170} size={48} anchor="end" color={P.teal}>¥ {order.amount}</Text>
 </g>)}
 <Reveal time={time} at={3}><CountBar count={visible} total={total} y={1125}/></Reveal>
 <Reveal time={time} at={14}><Text x={540} y={1250} size={41} color={P.muted}>数字来自查询，仍需按任务校验</Text></Reveal>
 </>;
};

export const ReturnLoop:React.FC<SceneProps>=({time,orders})=>{
 const total=orders.reduce((n,o)=>n+o.amount,0);
 return <>
 <Route a={[790,887]} b={[790,684]} c1={[790,820]} c2={[790,760]} p={smooth(time,1,3)} color={P.teal} label="结果"/>
 <Route a={[610,470]} b={[427,470]} c1={[550,470]} c2={[490,470]} p={smooth(time,6,3)} color={P.teal} label="回填"/>
 <Route a={[255,682]} b={[255,907]} c1={[255,765]} c2={[255,830]} p={smooth(time,12,3)} color={P.blue} label="总结"/>
 <ModelCore x={255} y={450} s={.78} active={time>8&&time<15?1:0}/>
 <Executor x={790} y={450} s={.78} state={time>4?'pass':'run'} active={1}/>
 <Database x={790} y={1020} s={.78} count={orders.length}/>
 <g opacity={1-appear(time,14)}><Bubble x={255} y={1080} w={365} lines={['查昨天订单']} color={P.ink}/></g>
 <Reveal time={time} at={14}><Bubble x={255} y={1060} w={395} lines={[`昨天 ${orders.length} 单`,`合计 ${total} 元`]} color={P.blue}/></Reveal>
 <Reveal time={time} at={4}><Tag x={790} y={790} text="c01 对上了" color={P.teal} w={310}/></Reveal>
 <Reveal time={time} at={9}><Tag x={540} y={175} text="结果返回，模型再总结" color={P.teal} w={650}/></Reveal>
 </>;
};

export const Denied:React.FC<SceneProps>=({time,orders})=><>
 <Text x={540} y={94} size={44}>如果模型提出了删除请求？</Text>
 <Executor x={540} y={300} s={.75} active={1} state={time>10?'deny':'run'} label={false}/>
 <g transform="translate(0 -70)"><GateRows time={time} denied/></g>
 <Route a={[540,905]} b={[540,1002]} c1={[540,940]} c2={[540,965]} p={0} dashed/>
 <Database x={540} y={1138} s={.62} label={false} count={orders.length}/>
 <g opacity={appear(time,10)}><path d="M493 939 H587" stroke={P.red} strokeWidth="12" strokeLinecap="round"/><Tag x={790} y={979} text="权限不足" color={P.red} fill={P.redLight} w={285}/></g>
 <Reveal time={time} at={13}><Tag x={255} y={1128} text="记录未删除" color={P.teal} w={290}/></Reveal>
 </>;

export const Recap:React.FC<SceneProps>=({time})=><>
 <Reveal time={time}><Bubble x={540} y={159} w={870} lines={['谁真正访问订单数据库？']}/></Reveal>
 <ModelCore x={250} y={527} s={.64} active={0}/>
 <Executor x={805} y={527} s={.64} active={time>5?1:0} state={time>5?'pass':'idle'}/>
 <g opacity={appear(time,1)}>
 <rect x="125" y="768" width="270" height="111" rx="25" fill={P.surface} stroke={P.line} strokeWidth="3"/>
 <Text x={260} y={837} size={44}>A　模型</Text>
 <rect x="662" y="768" width="286" height="111" rx="25" fill={time>5?P.blue:P.surface} stroke={time>5?P.blue:P.line} strokeWidth="3"/>
 <Text x={805} y={837} size={44} color={time>5?'white':P.ink}>B　程序</Text>
 </g>
 {time>5&&<Check x={979} y={785} done/>}
 <Emphasis y={1027} time={time} at={6} color={P.blue}>模型判断，程序执行</Emphasis>
 <Reveal time={time} at={12}><Tag x={540} y={1194} text="下一期 · 词元切分" color={P.gold} w={640}/></Reveal>
 </>;

export const toolScenes={hook:Hook,roles:Roles,proposal:Proposal,validation:Validation,read:ReadOrders,return:ReturnLoop,denied:Denied,recap:Recap};
