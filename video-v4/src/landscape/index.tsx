import React from 'react';
import {useVideoConfig} from 'remotion';
import {Weather,Encode} from './LanguageIntro';
import {Context,Candidate,Grow} from './LanguageMechanisms';
import {Sampling,Training,Inference,Verify,Recall} from './LanguagePractice';
import {TokenCompare,TokenDecode,TokenTest} from './Tokenizer';
import {landscapeTiming} from '../scene-time';
import {Fonts} from '../Lesson';
import type {Lesson} from '../types';
import {P} from '../palette';
import {MacChat} from './studio/Chat';
import {Exchange} from './studio/Exchange';
import {AvCompare} from './AvCompare';
import {AvAudio} from './AvAudio';
import {AvVideo} from './AvVideo';
import {AvSync} from './AvSync';
import {AvExperiment} from './AvExperiment';
import {TimeLens} from './director/TimeLens';
import {PhotoFocus,Terminal,LayerModel} from './director/Workbench';
import {Dispatch} from './director/Dispatch';
import {SourcePlate} from './director/Source';
import {NginxIntro} from './nginx/NginxIntro';
import {NginxOrigin} from './nginx/NginxOrigin';
import {NginxProxy} from './nginx/NginxProxy';
import {NginxBalance} from './nginx/NginxBalance';
import {NginxConcurrency} from './nginx/NginxConcurrency';
import {NginxReload} from './nginx/NginxReload';
import {FastApiIntro} from './fastapi/FastApiIntro';
import {FastApiOrigin} from './fastapi/FastApiOrigin';
import {FastApiTypes} from './fastapi/FastApiTypes';
import {FastApiAsync} from './fastapi/FastApiAsync';
import {FastApiAi} from './fastapi/FastApiAi';
import {FastApiBoundary} from './fastapi/FastApiBoundary';
export const landscapeScenes={
 'source-plate':SourcePlate,
 'mail-route':Dispatch,
 'photo-focus':PhotoFocus,'terminal-run':Terminal,'layer-model':LayerModel,
 'time-lens':TimeLens,
 'mac-exchange':Exchange,
 'mac-chat':MacChat,
 'llm-weather':Weather,'llm-encode':Encode,'llm-context':Context,
 'llm-candidate':Candidate,'llm-sampling':Sampling,'llm-grow':Grow,
 'llm-training':Training,'llm-inference':Inference,'llm-verify':Verify,'llm-recall':Recall,
 'token-compare':TokenCompare,'token-decode':TokenDecode,'token-test':TokenTest,
 'av-compare':AvCompare,'av-audio':AvAudio,'av-video':AvVideo,'av-sync':AvSync,'av-experiment':AvExperiment,
 'nginx-intro':NginxIntro,'nginx-origin':NginxOrigin,'nginx-proxy':NginxProxy,'nginx-balance':NginxBalance,'nginx-concurrency':NginxConcurrency,'nginx-reload':NginxReload,
 'fastapi-intro':FastApiIntro,'fastapi-origin':FastApiOrigin,'fastapi-types':FastApiTypes,'fastapi-async':FastApiAsync,'fastapi-ai':FastApiAi,'fastapi-boundary':FastApiBoundary,
};
export const MechanismStill:React.FC<{lesson:Lesson;time:number;crop:number[];unit?:string}>=({lesson,time,crop,unit})=>{
 const {width,height}=useVideoConfig(),scene=lesson.scenes.find(s=>time>=s.start&&time<s.end)??lesson.scenes[0];
 const Scene=landscapeScenes[scene.kind as keyof typeof landscapeScenes];
 const scale=Math.min(width/crop[2],height/crop[3]),w=crop[2]*scale,h=crop[3]*scale;
 if(unit&&!/^[a-z0-9-]+$/.test(unit))throw new Error('Choose a named mechanism unit');
 const bg=scene.shot?.look==='ink'?'#09111f':scene.shot?.look==='paper'?'#f4efe4':P.surface;
 return <><Fonts/><svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{background:bg}}>
  {unit&&<style>{`.unit-capture > * {visibility:hidden} .unit-capture [data-cover-unit="${unit}"], .unit-capture [data-cover-unit="${unit}"] * {visibility:visible}`}</style>}
  <svg x={(width-w)/2} y={(height-h)/2} width={w} height={h} viewBox={crop.join(' ')} overflow="hidden"><g className={unit?'unit-capture':undefined}><Scene {...landscapeTiming(lesson,scene,time)}/></g></svg>
 </svg></>;
};
