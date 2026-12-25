import React,{useEffect,useState} from 'react';
import {AbsoluteFill,Audio,cancelRender,continueRender,delayRender,staticFile,useCurrentFrame,useVideoConfig} from 'remotion';
import {Accents} from './landscape/director/Accents';
import {Stage} from './landscape/director/Stage';
import type {Look} from './landscape/director/kit';
import {Desktop} from './landscape/studio/Desktop';
import {P} from './palette';
import {SolidStudyBackground} from './SolidStudyBackground';
import {DrawingDefs} from './Objects';
import {toolScenes} from './ToolLoop';
import {llmScenes} from './LanguageLesson';
const lessonScenes={...toolScenes,...llmScenes};
import {LabDrawing} from './LearningLab';
import {Lesson as LessonType} from './types';
import raw from './current-lesson.json';
import course from '../curriculum/course.json';
import {landscapeScenes} from './landscape';
import {ReferenceAsciiSurface} from './design-study/ReferenceAscii';
import {SeekBuddyAsciiSurface} from './design-study/SeekBuddyAscii';
import profile from './series-profile.json';
import {landscapeTiming,sceneTime} from './scene-time';

type AsciiMotion = 'reference2' | 'seekbuddy';

export const currentLesson=raw as LessonType;
// Keep the exact approved words while fitting captions cleanly along semantic boundaries.
const captionLayout=(text:string,wide=false,closeUp=false)=>{
 const chars=Array.from(text),units=(s:string)=>Array.from(s).reduce((n,c)=>n+(/[\u3400-\u9fff\uff00-\uffef]/.test(c)?1:.54),0);
 const maxSingle=wide?(closeUp?29:35):17.5;
 if(units(text)<=maxSingle)return {text,size:wide?(closeUp?54:45):50};
 const noSplit=/(?:二零零[零一二三四五六七八九]年|2018 年|Linux 的 epoll|epoll 模块|epoll 机制|没坏|不重发|秒开|干等|活着|扛不住|一连接一进程|事件驱动|负载均衡|反向代理|静态文件|业务程序|操作系统|服务器|配置文件|登录状态|数据库|上游服务|并发连接|FastAPI|OpenAPI|Swagger|Starlette|Pydantic|422 报错|类型标注|事件循环|流式输出|后台任务队列|C\+\+ 引擎|大模型)/g;
 const protectedCuts=new Set<number>();
 let m:RegExpExecArray|null;
 while((m=noSplit.exec(text))!==null){
  const start=Array.from(text.slice(0,m.index)).length;
  const len=Array.from(m[0]).length;
  for(let k=start+1;k<start+len;k++)protectedCuts.add(k);
 }
 let cut=1,score=Infinity;
 for(let i=1;i<chars.length;i++){
  if(/[A-Za-z0-9._/-]/.test(chars[i-1])&&/[A-Za-z0-9._/-]/.test(chars[i]))continue;
  if(/[“‘「（(《]/.test(chars[i-1])||/[”’」）)》]/.test(chars[i]))continue;
  if(chars[i-1]==='—'&&chars[i]==='—')continue;
  const a=chars.slice(0,i).join(''),b=chars.slice(i).join('');
  const punctAfter=/[，。！？：；、—]$/.test(a)?-5.5:0;
  const punctBefore=/^[，。！？：；、”’）)]/.test(b)?12:0;
  const splitPenalty=protectedCuts.has(i)?10:0;
  const orphan=(units(a)<4||units(b)<4)?9:0;
  const next=Math.max(units(a),units(b))+punctAfter+punctBefore+splitPenalty+orphan;
  if(next<score){score=next;cut=i;}
 }
 const a=chars.slice(0,cut).join('').replace(/\s+$/,''),b=chars.slice(cut).join('').replace(/^\s+/,'');
 return {text:a+'\n'+b,size:Math.min(wide?(closeUp?54:45):50,Math.floor((wide?1670:888)/Math.max(units(a),units(b))))};
};
export const Fonts:React.FC=()=>{
 const [handle]=useState(()=>delayRender('Local educational-video fonts'));
 useEffect(()=>{Promise.all([document.fonts.load('500 48px V4Noto'),document.fonts.load('100px V4Display')]).then(()=>continueRender(handle)).catch(e=>cancelRender(e));},[handle]);
 return <style>{`@font-face{font-family:V4Noto;src:url("${staticFile('fonts/NotoSansSC-VF.ttf')}")}@font-face{font-family:V4Display;src:url("${staticFile('fonts/SmileySans-Oblique.woff2')}")}`}</style>;
};
export const Paper:React.FC<{children:React.ReactNode;caption?:string;cinema?:boolean;closeUp?:boolean;look?:Look;desktop?:boolean;asciiMotion?:AsciiMotion}>=({children,caption,asciiMotion,desktop,cinema,look,closeUp})=>{const {width,height,fps}=useVideoConfig(),frame=useCurrentFrame(),wide=width>height;const cap=caption?captionLayout(caption,wide,closeUp):undefined;
 if(cinema&&wide)return <Stage closeUp={closeUp} caption={cap} look={look}><Fonts/>{children}</Stage>;
 if(desktop&&wide)return <Desktop time={frame/fps} caption={cap}><Fonts/>{children}</Desktop>;
 const Ascii = (asciiMotion??profile.asciiMotion)==='seekbuddy' ? SeekBuddyAsciiSurface : ReferenceAsciiSurface;
 return <AbsoluteFill style={{background:P.paper,color:P.ink,fontFamily:'V4Noto, sans-serif'}}>
 <Fonts/>
 {wide?<Ascii width={width} height={height} time={frame/fps} paper={profile.paper}/>:<SolidStudyBackground/>}
 <div style={{position:'absolute',left:wide?60:0,top:wide?184:295,width:wide?1800:1080,height:wide?700:1300}}>{children}</div>
 {cap&&<div data-key-text="narration" style={{position:'absolute',left:wide?105:86,right:wide?105:86,top:wide?933:1600,height:wide?122:140,display:'flex',alignItems:'center',justifyContent:'center',fontSize:cap.size,lineHeight:1.36,fontWeight:650,textAlign:'center',whiteSpace:'pre',letterSpacing:0}}>{cap.text}</div>}
 </AbsoluteFill>;};

export const LessonFilm:React.FC<{lesson?:LessonType;audioEnabled?:boolean;asciiMotion?:AsciiMotion}>=({lesson=currentLesson,audioEnabled=false,asciiMotion})=>{
 const frame=useCurrentFrame(),{fps,width,height}=useVideoConfig(),time=frame/fps,wide=width>height;
 const active=lesson.scenes.find(s=>time>=s.start&&time<s.end)??lesson.scenes[lesson.scenes.length-1];
 if(wide&&!Object.prototype.hasOwnProperty.call(landscapeScenes,active.kind))throw new Error(`Author a landscape mechanism for ${active.kind}; do not squeeze a portrait scene into the series layout.`);
 if(!wide&&!(active.kind in lessonScenes))throw new Error(`No portrait mechanism for ${active.kind}`);
 const Scene=wide?landscapeScenes[active.kind as keyof typeof landscapeScenes]:lessonScenes[active.kind as keyof typeof lessonScenes];
 const timing=wide?landscapeTiming(lesson,active,time):{time:sceneTime(active,time),motionCues:active.motionCues};
 const caption=[...lesson.narration].reverse().find(c=>time>=c.start&&c.visualAnchor===active.id)?.text;
 const episodeMeta=course.episodes.find(e=>e.lessonId===lesson.id);
 const preset=episodeMeta?.asciiMotion;
 const motion=asciiMotion??(preset==='reference2'||preset==='seekbuddy'?preset:undefined);
 return <Paper closeUp={lesson.closeUp} cinema={lesson.direction==='cinema'} look={active.kind==='time-lens'&&timing.time>=(timing.motionCues[6]?.at??Infinity)?'ink':active.shot?.look} desktop={lesson.stage==='desktop'} caption={caption} asciiMotion={motion}>
  <svg style={lesson.direction==='cinema'?{overflow:'visible'}:undefined} width={wide?1800:1080} height={wide?700:1300} viewBox={wide?'0 0 1800 700':'0 0 1080 1300'}>
   <DrawingDefs/>
   <g><Scene {...timing} orders={lesson.orders}/></g>
  </svg>
  {audioEnabled&&<Accents lesson={lesson}/>}
  {audioEnabled&&lesson.audio&&<Audio src={staticFile(lesson.audio.asset)}/>}
 </Paper>;
};

export const MechanismLab:React.FC<{kind?:'retrieval'|'recovery'}>=({kind='retrieval'})=>{
 const frame=useCurrentFrame(),{fps}=useVideoConfig();
 return <Paper><LabDrawing kind={kind} time={frame/fps}/></Paper>;
};
