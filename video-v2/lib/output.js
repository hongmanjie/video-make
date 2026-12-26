function soundPlan(){
 let rows=[],prior=-3;
 for(const [i,s] of project.plan.shots.entries()){
  const binding=planner.mapping.rules[s.type-1];let name=binding.sound;
  if(s.type===9)name=i===0?'opening-mouse-click':project.plan.shots[i-1]?.type===9?'reference-page-turn':name;
  if(!name||s.accent===false)continue;
  const take=planner.mapping.takes.find(z=>z.id===name);
  let time=(s.start+s.frames*(s.type===9?0:timing(s).target))/30;
  if(time-prior<1.2||rows.at(-1)?.name===name&&time-prior<3.5)continue;
  let start=max(s.start/30,time-(take?.anchorSec??0));prior=time;
  rows.push({shot:i+1,name,time,start,file:take?.file??'fx/'+name+'.wav',gain:take?.gain??null})
 }
 rows.push({name:'follow',start:project.body/30+1.50,file:'shared/follow-dingdong.wav',gain:.6});
 return rows
}
function audioMix(){
 const events=soundPlan();
 let args=['-i',voice],filters=['[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[base]'],terms=['[base]'];
 const seconds=project.total/30,mg=project.plan.bgm===false?0:.13488117506250114*10**(-2.5/20);
 if(mg){
 args.push('-stream_loop','-1','-i','shared/topic-bgm-60s.wav');
 filters.push('[1:a]volume='+mg+',afade=t=in:d=0.03,afade=t=out:st='+(seconds-.35)+':d=0.35[music]');terms.push('[music]')
 }
 events.forEach((e,i)=>{
 let ix=terms.length;args.push('-i',e.file);
 if(e.gain==null){
 const b=ff(['-i',e.file,'-ar','48000','-ac','2','-f','f32le','-']),x=new Float32Array(b.buffer,b.byteOffset,b.length/4);
 e.gain=min(.173/x.reduce((v,z)=>max(v,abs(z)),0),.04/sqrt(x.reduce((v,z)=>v+z*z,0)/x.length))
 }
 if(e.shot)e.gain*=10**((project.plan.shots[e.shot-1].soundDb??0)/20);
 filters.push('['+ix+':a]aresample=48000,volume='+e.gain+',adelay='+round(1000*e.start)+':all=1[s'+i+']');terms.push('[s'+i+']')
 });
 filters.push(terms.join('')+'amix=inputs='+terms.length+':normalize=0:duration=first[sum]');
 ff([...args,'-filter_complex',filters.join(';'),'-map','[sum]','-t',''+seconds,'-c:a','pcm_f32le',work+'/sum.wav']);
 let peak=-99;
 // Apply only constant headroom when the complete mix exceeds the ceiling.
 const res=require('child_process').spawnSync('ffmpeg',['-hide_banner','-nostats','-i',work+'/sum.wav','-af','ebur128=peak=true:framelog=verbose','-f','null','-'],{windowsHide:true,encoding:'utf8'});
 if(res.status!==0)throw Error(res.stderr);peak=Number(res.stderr.match(/Peak:\s*([-.\d]+) dBFS/)[1]);
 let trimDb=min(0,-1.6-peak);
 planner.write(qa+'/mix.json',{events,voiceGain:1,musicGain:mg,musicDeltaDb:mg?-2.5:null,trimDb,ducking:false});
 return trimDb
}
function checkEncoded(f){
 const info=JSON.parse(execFileSync('ffprobe',['-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration,r_frame_rate','-of','json',f],{windowsHide:true}));
 const [v,a]=info.streams;
 assert(v.width===1080&&v.height===1920&&v.codec_name==='h264'&&v.r_frame_rate==='30/1'&&+v.nb_frames===project.total&&a.codec_name==='aac'&&abs(+a.duration-project.total/30)<.055,'导出规格不匹配');
 const res=require('child_process').spawnSync('ffmpeg',['-hide_banner','-xerror','-nostats','-i',f,'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],{windowsHide:true,encoding:'utf8'});
 assert(res.status===0,res.stderr);
 const integrated=+res.stderr.match(/I:\s+([-.\d]+) LUFS/)[1],peak=+res.stderr.match(/Peak:\s*([-.\d]+) dBFS/)[1];
 assert(Number.isFinite(peak)&&peak<0&&Number.isFinite(integrated),'导出音频异常');
 return {...info,integrated,peak}
}
function subtitles(){
 function stamp(frame){return new Date(round(frame*1000/30)).toISOString().slice(11,23).replace('.',',')}
 fs.writeFileSync(qa+'/captions.srt',project.caps.map((c,i)=>[i+1,stamp(c.start)+' --> '+stamp(c.end),...c.lines,''].join('\n')).join('\n'))
}
async function produce(){
 const {plan}=project,check=opts.includes('--check');
 const stage=work+'/package';fs.mkdirSync(stage,{recursive:true});subtitles();
 const ident=hash(input+'/script.txt').slice(0,10);
 const name='final-ai-topic-'+ident+'.mp4';
 const nodes=plan.shots,album=[];
 let child,done,trim;
 if(!check){
 trim=audioMix();
 child=spawn('ffmpeg',['-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1080x1920','-r','30','-i','-','-i',work+'/sum.wav','-map','0:v','-map','1:a','-af','volume='+trim+'dB','-c:v','libx264','-threads','6','-preset','veryfast','-crf','18','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',stage+'/'+name],{windowsHide:true,stdio:['pipe','ignore','inherit']});
 done=once(child,'close')
 }
 async function push(){if(!child.stdin.write(canvas.data()))await once(child.stdin,'drain')}
 try{
 for(let [i,s] of nodes.entries()){
  await prep(s);
  let sheet=createCanvas(5*216,384),ctx=sheet.getContext('2d');
  for(let [idx,v] of [.11,.35,.56,.75,.93].entries()){
   await wallpaper(s.start+floor(s.frames*v));picture(s,floor(s.frames*v));ctx.drawImage(canvas,idx*216,0,216,384)
  }
  saveJ(qa+'/motion-'+(i+1)+'.jpg',sheet);
  await wallpaper(s.start+floor(s.frames*.84));picture(s,floor(s.frames*.84));saveJ(qa+'/shot-'+(i+1)+'.jpg');
  let proof=temp(552,512,()=>{
   g.drawImage(canvas,0,0,288,512);
   g.drawImage(canvas,51,0,978,1920,291,0,261,512);
  });
  saveJ(qa+'/crop-'+(i+1)+'.jpg',proof);
  album.push({index:i+1,name:planner.types[s.type],from:s.start,frames:s.frames});
  if(!check)for(let j=0;j<s.frames;j+=2){
  const batch=await Promise.all(Array.from({length:min(2,s.frames-j)},(_,k)=>wallSession.shot(backgroundName,s.start+j+k)));
  for(let k=0;k<batch.length;k++){wallImage=batch[k];picture(s,j+k);await push()}
 }
 }
 for(let j=0;j<108;j++){if(!check||j===55){await wallpaper(project.body+j);ending(j);if(j===55)saveJ(qa+'/ending.jpg');if(!check)await push()}}
 }finally{if(child)child.stdin.end()}
 if(child)assert((await done)[0]===0,'编码失败');
 const wide='cover-bilibili-4x3-'+ident+'.png',tall='cover-portrait-'+ident+'.png';
 const cover=await require('./cover.cjs').render(plan,input,qa+'/'+wide,qa+'/'+tall);
 planner.write(qa+'/inspection.json',{shots:album,cover,errors:project.errors,warnings:project.warnings,reviewed:false,voice,simulatedCropPerSide:51,horizontalMargin:88,backgroundMotion:backgroundName});
 console.log(project.warnings);
 if(check){if(project.errors.length)throw Error(project.errors.join('\n'));return}
 let out=stage;
 let measured=checkEncoded(stage+'/'+name);
 fs.copyFileSync(input+'/script.txt',stage+'/final-narration.txt');
 fs.writeFileSync(stage+'/douyin-copy.txt',[plan.douyinTitle||plan.title.join('，'),plan.copy].filter(Boolean).join('\n'));
 for(let f of [wide,tall])fs.copyFileSync(qa+'/'+f,stage+'/'+f);
 let names=[wide,tall,name,'final-narration.txt','douyin-copy.txt'];
 let audit={folder:out,cover,douyinTitle:plan.douyinTitle||plan.title.join('，'),backgroundMotion:backgroundName,bilibiliTitle:plan.bilibiliTitle||plan.title.join('，'),voice:planner.json(folder+'/voice.json'),measured,files:Object.fromEntries(names.map(f=>[f,hash(out+'/'+f)])),reviewed:false};
 require('./delivery.cjs').stage(home,audit,project);
 console.log(measured.integrated,'LUFS',measured.peak,'dBTP')
}
