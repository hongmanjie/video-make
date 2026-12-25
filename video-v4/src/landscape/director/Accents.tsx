import React from 'react';
import {Audio,Sequence,staticFile,useVideoConfig} from 'remotion';
import type {Lesson,LessonScene} from '../../types';
import events from './accents.json';
import {landscapeTiming} from '../../scene-time';

export type SoundCue={cue:number;offset:number;src:string;gain:number};
const bank=(name:string)=>'models/foley/'+name+'.wav';

function score(s:LessonScene,starts:number[],modern:boolean){
 const shot=s.shot;
 if(shot?.sound===false)return [];
 if(shot?.sfx)return shot.sfx;
 const result:SoundCue[]=[];
 const add=(cue:number,offset:number,name:string,gain=.54)=>result.push({cue,offset,src:bank(name),gain});
 const type=(i:number,dur:number,text:string)=>{
  const keys=['key-low','key-high','key-mid','key-low','key-mid','key-high','key-low'];
  const length=Math.min(Math.max(1,Math.floor(dur/.088)),Array.from(text).length);
  for(let n=0;n<length;n++)add(i,(n+.81)*dur/length,keys[n%keys.length],.29+.09*Math.cos(1.17*n));
 };
 if(modern){
  if(s.kind==='mail-route'){
   const mail=shot!.mail!,d=starts[1]-starts[0],submit=d*.38;
   type(0,submit*.82,mail.prompt||'发邮件给'+mail.to+'，'+mail.subject+'。');
   add(0,submit,'mouse');add(0,submit+.04,'send',.3);
   add(1,0,'window',.38);add(1,.94,'mouse');add(1,Math.max(1.18,starts[2]-starts[1]-.138),'double',.45);
   add(2,1.06,'mouse');add(2,1.19,'send',.48);add(2,1.67,'paper',.35);
   add(3,.05,'slide',.32);add(3,.94,'lock-in',.58);add(4,.21,'slide',.27);add(4,1.12,'arrival',.37);
   return result;
  }
  if(s.kind==='mac-chat'){
   type(0,(starts[1]-starts[0])*.82,s.chat!.prompt);add(1,0,'mouse');add(1,.04,'send',.32);
   if(starts.length>3){add(3,0,'window',.45);add(4,.02,'mouse');}
   return result;
  }
  if(s.kind==='source-plate'||s.kind==='photo-focus'){
   starts.forEach((_,i)=>{
    if(i%2===0){if(i)add(i,.02,'slide',.38);}
    else if(s.shot?.capture||s.kind==='photo-focus')add(i,0,'mouse');
    else if(s.shot?.plates?.[Math.floor(i/2)]?.points.length)add(i,.045,'focus',.32);
   });
   return result;
  }
  if(s.kind==='time-lens'){
   for(const [cue,offset] of [[1,.85],[6,.81],[8,3.32]]){
    result.push({cue,offset,src:'models/desk-audio/cup.wav',gain:.84});
   }
   add(2,1.96,'mouse',.45);add(3,.68,'lock-in',.36);
   add(4,.04,'focus',.23);add(4,2.06,'focus',.23);
   add(5,1.97,'paper',.24);add(7,.37,'mouse',.36);
   add(8,.05,'slide',.35);add(8,2.36,'focus',.28);
   return result;
  }
  if(s.kind==='terminal-run'){
   type(0,.8*(starts[1]-starts[0]),shot!.shell!.command);add(1,0,'lock-in');
   type(2,.78*(starts[3]-starts[2]),shot!.shell!.changed);add(3,0,'mouse');add(3,.08,'arrival',.29);
   return result;
  }
  if(s.kind==='layer-model'){add(0,.32,'lock-in');add(1,.03,'slide',.32);add(2,.1,'focus',.29);add(3,.51,'lock-in');return result;}
  if(s.kind==='mac-exchange'){starts.forEach((_,i)=>{add(i,.08,'send',.32);add(i,.8,'lock-in');});return result;}
  if(s.kind==='nginx-intro'){
   add(0,.10,'window',.52);add(1,.02,'focus',.58);add(2,.04,'arrival',.62);add(4,.04,'slide',.58);add(5,.06,'lock-in',.56);
   return result;
  }
  if(s.kind==='nginx-origin'){
   add(0,.06,'paper',.56);add(1,.05,'focus',.52);add(2,.03,'slide',.62);add(3,.08,'lock-in',.60);add(4,.05,'window',.58);add(5,.06,'arrival',.56);
   return result;
  }
  if(s.kind==='nginx-concurrency'){
   add(0,.05,'slide',.60);add(1,.06,'window',.54);add(3,.04,'focus',.56);add(4,.06,'send',.50);add(5,.05,'arrival',.58);
   return result;
  }
  if(s.kind==='nginx-proxy'){
   add(0,.08,'window',.52);add(1,.05,'send',.52);add(2,.04,'slide',.60);add(3,.05,'focus',.54);add(5,.04,'lock-in',.64);
   return result;
  }
  if(s.kind==='nginx-balance'){
   add(0,.06,'window',.54);add(1,.04,'slide',.58);add(3,.05,'lock-in',.64);add(4,.06,'arrival',.58);
   return result;
  }
  if(s.kind==='nginx-reload'){
   type(1,1.35,'nginx -t && nginx -s reload');add(2,.04,'arrival',.60);add(3,.06,'slide',.56);add(4,.05,'window',.56);add(5,.05,'lock-in',.60);add(6,.05,'focus',.56);add(7,.06,'arrival',.62);
   return result;
  }
  if(s.kind==='fastapi-intro'){
   add(0,.12,'window',.44);add(1,.05,'focus',.46);add(2,.06,'slide',.44);add(3,.05,'lock-in',.46);add(4,.06,'arrival',.48);
   return result;
  }
  if(s.kind==='fastapi-origin'){
   add(0,.08,'paper',.42);add(1,.05,'slide',.42);add(2,.05,'focus',.42);add(3,.06,'lock-in',.44);add(4,.06,'window',.46);add(5,.05,'slide',.44);add(6,.05,'arrival',.48);
   return result;
  }
  if(s.kind==='fastapi-types'){
   add(0,.08,'window',.44);add(1,.05,'focus',.46);add(2,.05,'send',.42);add(3,.04,'lock-in',.52);add(4,.06,'slide',.44);add(5,.05,'window',.46);add(6,1.24,'mouse',.48);add(6,1.46,'arrival',.48);
   return result;
  }
  if(s.kind==='fastapi-async'){
   add(0,.08,'window',.44);add(1,.05,'lock-in',.44);add(2,.05,'slide',.46);add(3,.05,'send',.44);add(4,.05,'arrival',.48);
   return result;
  }
  if(s.kind==='fastapi-ai'){
   add(0,.08,'window',.44);add(1,.05,'focus',.44);add(2,.05,'lock-in',.46);add(3,.06,'send',.44);add(4,.05,'arrival',.46);
   return result;
  }
  if(s.kind==='fastapi-boundary'){
   add(0,.08,'window',.44);add(1,.05,'lock-in',.46);add(2,.06,'slide',.46);add(3,.06,'focus',.44);add(4,.06,'arrival',.48);
   return result;
  }
 }
 if(!shot?.sound&&!modern)return [];
 const list=Object.prototype.hasOwnProperty.call(events,s.kind)?events[s.kind as keyof typeof events] as [number,number,string][]:[];
 return list.map(([cue,offset,name])=>({cue,offset,src:'models/desk-audio/'+name+'.wav',gain:modern?.75:1}));
}

// Attach accents to observed speech. Separate wave files keep the narration unchanged.
export const Accents:React.FC<{lesson:Lesson}>=({lesson})=>{
 const {fps}=useVideoConfig();
 return <>{lesson.scenes.map(scene=>{
   if(!lesson.closeUp&&!scene.shot?.sound&&!scene.shot?.sfx)return null;
   const cues=landscapeTiming(lesson,scene,scene.start).motionCues.map(x=>x.at);
   const list=score(scene,cues,Boolean(lesson.closeUp));
   return list.map(({cue,offset,src,gain},i)=>{
    if(cues[cue]===undefined)return null;
    const at=scene.start+cues[cue]+offset;
    if(at>=scene.end||at>=scene.start+(cues[cue+1]??Infinity))return null;
    const from=Math.round(at*fps);
    const duration=Math.min(Math.ceil(fps*2),Math.round(scene.end*fps)-from);
    if(duration<1)return null;
    return <Sequence key={scene.id+'-fx-'+i} layout="none" from={from} durationInFrames={duration}>
     <Audio src={staticFile(src)} volume={gain}/>
    </Sequence>;
   });
 })}</>;
};
