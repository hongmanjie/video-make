// Persisted seed + beat index: visually random, identical in inspection and final render.
export const RIPPLE_SEED = 20260929;
// Deep-purple compositing desaturates pale colors. Separate hue channels while
// keeping the existing low animation opacity and protected text regions.
const WATER_PALETTE = [[192,108,229],[73,167,238],[48,207,172],[230,113,153]];
export function rippleColors(seconds:number, siteIndex:number) {
  const color=(offset:number)=>{
    const phase=((seconds/24+siteIndex*.83+offset)%WATER_PALETTE.length+WATER_PALETTE.length)%WATER_PALETTE.length;
    const index=Math.floor(phase), fraction=phase-index;
    const a=WATER_PALETTE[index], b=WATER_PALETTE[(index+1)%WATER_PALETTE.length];
    return `rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*fraction)).join(',')})`;
  };
  return {primary:color(0),secondary:color(.6)};
}
export function rippleSites(beatIndex:number, strength:number) {
  let state=(RIPPLE_SEED ^ Math.imul(beatIndex+1,0x9e3779b1)) >>> 0;
  const random=()=>{
    state=(Math.imul(state,1664525)+1013904223)>>>0;
    return state/4294967296;
  };
  const count=strength>=.85 && beatIndex%3===0 ? 4 : 3;
  const flip=random()>.5 ? 1 : 0;
  const sites: {x:number;y:number;radius:number;ratio:number;rotation:number;gain:number;delayMs:number}[]=[];
  for(let i=0;i<count;i++) {
    const lower=(i+flip)%2===1;
    let x=0, y=0;
    for(let trial=0;trial<20;trial++) {
      x=85+random()*910;
      y=lower ? 1010+random()*120 : 390+random()*150;
      if(sites.every(s=>Math.hypot(s.x-x,s.y-y)>220)) break;
    }
    sites.push({x,y,radius:115+random()*65,ratio:.72+random()*.20,
      rotation:-25+random()*50,gain:.72+random()*.28,delayMs:i===0 ? 0 : random()*35});
  }
  return sites;
}

export function rippleState(ageMs:number,strength:number,maxRadius:number) {
  if(ageMs<0 || ageMs>=540) return {radius:0,opacity:0};
  const p=ageMs/540;
  const radius=12+maxRadius*(1-Math.pow(1-p,1.7));
  const attack=Math.min(1,ageMs/75);
  const opacity=attack*Math.pow(1-p,1.35)*(.32+.12*strength);
  return {radius,opacity};
}
