const {execFileSync}=require('child_process'),assert=require('assert'),crypto=require('crypto');
const {home,work,qa,input,voice,folder}=paths;
const ff=(args)=>execFileSync('ffmpeg',['-v','error','-y',...args],{windowsHide:true,maxBuffer:10e6});
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
let backdrops=new Map();
async function prep(s){
 cache.clear();imgs=await Promise.all((s.images||[]).map(f=>loadImage(input+'/'+f)));
 if(s.independent){
  const refs=[...new Set(s.sources.map(r=>r.file))];
  s.fileIndex=s.sources.map(r=>refs.indexOf(r.file));
  Object.defineProperty(s,'scopeImages',{value:await Promise.all(refs.map(f=>loadImage(input+'/'+f))),configurable:true})
 }
 if(N!==s.type)sceneKey=null;
 if(s.type<=2)Object.assign(P[1],{year:s.year,factor:s.factor});
 if(s.type===16)P[16].seconds=s.seconds;
 if(s.type===29)P[29].items=[s.word];
 if(s.items)P[s.type]={...P[s.type],items:s.items};
 if(s.values)P[s.type].values=s.values;
 if(s.type===4)P[4].factor=s.factor;
 if([7,25,26,27,28].includes(s.type)){
  let order=({7:[0,2,1,1],25:[0,1,0,0],26:[1,3,0,2],27:[0,2,0,1],28:[1,0,0,0]})[s.type];
  imgs=order.map(i=>imgs[i])
 }
}
function saveJ(file,cv=canvas){fs.writeFileSync(file,cv.toBuffer('image/jpeg',93))}
function galleryPlan(n){
 if(n>=38)return {...planner.json('animations.json')[n-1],start:0,frames:120};
 let x={type:n,at:'演示',start:0,frames:120},v=JSON.parse(fs.readFileSync('lib/params.json','utf8'))[n]||{};
 if(v.items)x.items=[...v.items];if(v.values)x.values=v.values;
 let count=({2:1,5:1,6:1,7:3,8:2,9:1,10:2,11:3,12:1,25:2,26:4,27:3,28:2,33:1,34:1,35:1,36:1,37:2})[n];
 if(count)x.images=Array.from({length:count},(_,i)=>i+'.png');
 if(n===1||n===2){x.year=2027;x.factor=10}
 if(n===4)x.factor=5;if(n===13)x.percent=27;if(n===16)x.seconds=[42,8.5];if(n===29)x.word='AI';
 if(n===30)x.items=['第一天','提出问题','第二天','验证方案','第三天','发布结果'];
 if(n===12||n===33)x.rect=[.039,.24,.80,.09];
 if(n===33)x.quote='同一条件下，比较三组任务完成率。';
 if(n===34||n===35){x.unit='完成率 (%)';x.rows=[['方案甲',30],['方案乙',50],['方案丙',80]]}
 if(n===36){x.xAxis='方案';x.yAxis='完成率 (%)';x.rect=[.65,.42,.25,.56]}
 if(n===37)x.items=['原始记录','关联材料'];
 return x
}
async function gallery(){
 project={plan:{title:['动画试制','测试图与示例数据']},caps:[]};
 let samples=[],result=[];
 const paper={};
 for(const n of ['mac-dots','mac-grid'])paper[n]=await wallSession.shot(n,83);
 for(let n=1;n<=44;n++){
 backgroundName=opts.includes('--grid')?'mac-grid':'mac-dots';wallImage=paper[backgroundName];let s=galleryPlan(n);samples.push(s);planner.validate(s,planner.files(home));await prep(s);
 project.plan.title[1]=two(n)+'  '+planner.types[n];
 let sheet=createCanvas(5*176,313),ctx=sheet.getContext('2d');
 for(let [idx,f] of [2,35,59,85,112].entries()){picture(s,f);ctx.drawImage(canvas,idx*176,0,176,313)}
 saveJ(qa+'/motion-'+two(n)+'.jpg',sheet);result.push(n)
 }
 planner.write(qa+'/samples.json',samples.map(({frames,start,at,...rest})=>rest));
 console.log('Checked 5 frames each',result.length)
}
async function go(){
 if(opts.includes('--gallery')){wallSession=await walls.open();try{return await gallery()}finally{await wallSession.close()}}
 avatar=await loadImage('shared/account-avatar.png');
 const choice=walls.choose(home,hash(input+'/script.txt').slice(0,10),project.plan,opts);
 backgroundName=choice.val;project.plan.backgroundMotion=backgroundName;
 planner.write(qa+'/timeline.json',project);
 console.log('Background',backgroundName);
 wallSession=await walls.open(opts.includes('--check')?1:2);
 try{await produce();choice.commit()}finally{await wallSession.close()}
}
go().catch(e=>{console.error(e);process.exitCode=1})
