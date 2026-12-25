export const clamp=(v:number)=>Math.max(0,Math.min(1,v));
export const phase=(time:number,start:number,duration:number)=>clamp((time-start)/Math.max(.001,duration));
export const smooth=(time:number,start:number,duration:number)=>{const p=phase(time,start,duration);return p*p*(3-2*p);};
export const mix=(a:number,b:number,p:number)=>a+(b-a)*p;
export const appear=(time:number,start=0,duration=.65)=>smooth(time,start,duration);
export const lift=(time:number,start=0,distance=36)=>mix(distance,0,appear(time,start));
export type Vec=[number,number];
export const pointOnCurve=(a:Vec,c1:Vec,c2:Vec,b:Vec,t:number):Vec=>{
 const s=1-t;return [s*s*s*a[0]+3*s*s*t*c1[0]+3*s*t*t*c2[0]+t*t*t*b[0],s*s*s*a[1]+3*s*s*t*c1[1]+3*s*t*t*c2[1]+t*t*t*b[1]];
};
