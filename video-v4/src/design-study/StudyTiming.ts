import {Easing} from 'remotion';
export const bound=(v:number)=>Math.max(0,Math.min(1,v));
const settle=Easing.bezier(.22,.05,.12,1);
export const action=(t:number,start:number,duration=.54)=>settle(bound((t-start)/duration));
export const mix=(a:number,b:number,p:number)=>a+(b-a)*p;
// One shared motion vocabulary for the four studies. No elastic bounce or idle zoom.
export const cadence={reveal:.44,rearrange:.68,trace:.38,lookup:.52,stagger:.075};
