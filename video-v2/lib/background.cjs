const fs=require('fs'),path=require('path'),{chromium}=require('playwright-core'),{loadImage,createCanvas}=require('@napi-rs/canvas');
const {json,write}=require('./plan.cjs');
const names={'mac-dots':'薄荷点阵','mac-grid':'蓝图方格','mac-blue':'冰川蓝','mac-coast':'晨光山海','mac-orbit':'霓彩丝带',silk:'蓝紫流线','purple-code-rhythm':'深紫字符','rhythmic-dots':'节拍点阵',aurora:'旧版极光',static:'旧版静态'};
const defaultPair=['mac-dots','mac-grid'];
function choose(home,id,plan,opts){
 const stateFile=home+'/work/background.json',info=fs.existsSync(stateFile)?json(stateFile):{};
 const explicit=plan.backgroundMotion||(opts.includes('--grid')?'mac-grid':null);
 let val=explicit||info.entries?.[id],prev=null;
 if(!val){
  let seq=[];
  if(home==='.')seq=Object.values(info.entries||{});
  if(home.startsWith('episodes/')){
   const cmp=(a,b)=>a.localeCompare(b,'en',{numeric:true});
   const dirs=fs.readdirSync('episodes').filter(x=>!x.startsWith('qa-')&&cmp(x,path.basename(home))<0).sort(cmp);
   for(let dir of dirs){let f='episodes/'+dir+'/work/background.json';if(fs.existsSync(f))seq.push(json(f).active)}
  }
  prev=seq.reverse().find(s=>defaultPair.includes(s));
  val=prev==='mac-dots'?'mac-grid':'mac-dots'
 }
 if(!Object.hasOwn(names,val))throw Error('不支持的背景 '+val);
 return {val,commit(){write(stateFile,{active:val,entries:{...info.entries,[id]:val},title:names[val]})}}
}
async function open(count=1){
 fs.mkdirSync('work',{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:json('runtime.paths.json').chromeExecutable,args:['--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--force-color-profile=srgb','--disable-background-networking'],env:{...process.env,TEMP:path.resolve('work'),TMP:path.resolve('work')}});
 try{
 const ctx=await browser.newContext({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 const pages=await Promise.all(Array.from({length:count},async()=>{
 const p=await ctx.newPage();let err;
 p.on('pageerror',e=>err=e);
 await p.setContent('<!DOCTYPE html><body style="margin:0;overflow:hidden"><div id="stage"></div>');
 await p.addScriptTag({path:path.resolve('wallpaper/background.js')});const cdp=await ctx.newCDPSession(p);
 return async(name,j)=>{
 await p.evaluate(([name,j])=>window.paper(name,j),[name,j]);
 if(err)throw err;
 const {data}=await cdp.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true,fromSurface:true});
 return loadImage(Buffer.from(data,'base64'))
 }
 }));
 return {shot:(name,j)=>pages[j%count](name,j),close:()=>browser.close()}
 }catch(e){await browser.close();throw e}
}
async function preview(){
 const cv=createCanvas(1120,880),g=cv.getContext('2d'),session=await open();
 g.fillStyle='#111827';g.fillRect(0,0,1120,880);g.fillStyle='#ffffff';g.textAlign='center';g.font='bold 18px "Microsoft YaHei"';
 try{
 for(let [i,[n,name]] of Object.entries(names).entries()){
 const a=await session.shot(n,32),b=await session.shot(n,182);
 let x=12+i%5*222,y=12+Math.floor(i/5)*435;
 g.drawImage(a,x,y,208,370);g.fillText(name,x+104,y+400);
 const small=createCanvas(270,480),ctx=small.getContext('2d');ctx.drawImage(a,0,0,270,480);const before=small.toBuffer('image/png');ctx.drawImage(b,0,0,270,480);
 const changed=!before.equals(small.toBuffer('image/png'));if(!changed&&i<8)throw Error('No motion '+n);
 console.log(n,changed?'motion':'static')
 }
 fs.mkdirSync('tests',{recursive:true});
 fs.writeFileSync('tests/backgrounds.png',cv.toBuffer('image/png'))
 }finally{await session.close()}
}
module.exports={names,open,choose};
if(require.main===module)preview().catch(e=>{console.error(e);process.exitCode=1})
