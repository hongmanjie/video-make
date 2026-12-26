const groups='数字冲击 图片出场 推文证据 数据演示 逻辑演示 智能体 空间转场 概念演示'.split(' ');
const names=[
['机械翻牌','2027 年，AI 会加速十倍吗？',3.5],
['卡片掉落','翻开这条预测的出处。',3.5],
['数字滚动','从一千次，跑到一万次。',3.5],
['倍数爆发','同样的时间，完成十倍工作。',3.5],
['空间落入','从一枚芯片，看到算力的起点。',3.5],
['弹性展开','一张缩略图，展开整座机房。',3.5],
['照片堆叠','算力、感知，再到行动。',4],
['立体翻转','从数字世界，翻到物理世界。',3.5],
['原帖展开','这条预测来自 Elad Gil 的文章。',3.5],
['回复接入','原帖让出位置，接着看回复。',4.5],
['多帖组合','把原帖和回复放在一起看。',3.5],
['原句划亮','他说，“听起来差不多是这样。”',3.5],
['百人比例','一百个人里，有一个先出发。',4],
['动态柱状图','同一项任务，三组结果。',4],
['曲线生长','两种增长速度，差距逐渐拉大。',4],
['数字差距','用时从十二秒降到三秒。',3.5],
['递进台阶','每上一级，接手一项新任务。',5],
['流程连接','文件进来，报告出去。',4],
['树状分支','一个问题，拆成四项子任务。',4],
['循环迭代','写完就测，测完再改。',4.5],
['智能体集群','一个目标，多个智能体协作。',4.5],
['模型进化','从单一模块到多层网络。',4],
['任务分发','把不同任务交给不同的助手。',4.5],
['模型对决','两款模型，谁先完成任务？',4.5],
['卡片散落','画面散开，露出下一幕。',3.5],
['共享元素过渡','同一张图，从相册走到眼前。',4],
['层叠切换','依次翻看三张科技图片。',4],
['景深推进','穿过机房，靠近芯片。',4],
['粒子聚合','分散的信号，汇成一个整体。',4],
['时间轴','从第一次实验到正式上线。',4.5],
['规模扩张','每一轮，规模都扩大四倍。',4],
['攻防演示','请求不断涌入，防线逐层拦截。',5]
];
let start=0;module.exports=names.map(([name,caption,duration],i)=>{let scene={n:i+1,group:groups[i>>2],name,caption,duration,start};start+=duration;return scene})

const sceneParams=require('./params.json');
for (let scene of module.exports){
 const m=sceneParams[scene.n];if(!m||typeof m.caption!=='string'||!m.caption.trim()||m.caption.length>32||!m.title||m.title.length>12)throw Error('标题或字幕长度错误 '+scene.n);
 scene.caption=m.caption;scene.name=m.title;
 let count={3:2,11:2,13:2,14:4,15:2,16:2,29:1,31:1,17:4,18:3,19:5,20:4,21:3,22:3,23:3,24:5,30:6,32:3}[scene.n];
 if(count&&(!Array.isArray(m.items)||m.items.length!==count||m.items.some(x=>typeof x!=='string'||!x.trim()||x.length>12)))throw Error('标签数量或长度错误 '+scene.n)
 scene.items=m.items;
}

const P=sceneParams;
const int=(n,l,h)=>Number.isInteger(n)&&n>=l&&n<=h;
if(!int(P[1].year,1000,9999)||!int(P[1].factor,1,99)||!int(P[4].factor,2,20))throw Error('年份或倍数超出模板范围');
if(P[3].values.length!==2||!P[3].values.every(x=>int(x,0,99999))||P[3].values[0]>=P[3].values[1])throw Error('滚动数字须是递增整数');
if(P[14].values.length!==3||!P[14].values.every(x=>int(x,0,100)))throw Error('完成率须为 3 个整数百分比');
if(P[16].seconds.length!==2||!P[16].seconds.every(x=>Number.isFinite(x)&&x>=.1&&x<=9999&&x*10===Math.round(x*10))||P[16].seconds[0]<=P[16].seconds[1])throw Error('前后秒数须递减，最多一位小数');
if(!/^[A-Za-z0-9]{1,4}$/.test(P[29].items[0]))throw Error('粒子模板仅支持 1–4 位字母或数字');
