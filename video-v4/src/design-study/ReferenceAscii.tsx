import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import fieldInfo from './ascii-reference-field.json';
import profile from '../series-profile.json';

// Reference 2, ordinary monochrome layer. The raster does NOT slide around.
// Geometry now comes from the WHOLE supplied reference, rather than sparse
// synthetic noise fitted to its darkest opening. The chromatic illumination is
// normalized away before sampling; app UI is excluded from the scalar asset.
const alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
const clamp=(v:number)=>Math.max(0,Math.min(1,v));
const smooth=(v:number)=>{const a=clamp(v);return a*a*(3-2*a);};
const lerp=(a:number,b:number,p:number)=>a+(b-a)*p;
const hash=(x:number,y:number,z=0)=>{
 let n=Math.imul(x,374761393)^Math.imul(y,668265263)^Math.imul(z,1442695041);
 n=Math.imul(n^(n>>>13),1274126177);return ((n^(n>>>16))>>>0)/4294967295;
};
let fieldTask:Promise<Uint8Array>|undefined;
const fetchField=()=>fieldTask??=(async()=>{
 const response=await fetch(staticFile(fieldInfo.asset));if(!response.ok)throw new Error('Missing ASCII reference geometry');
 const data=new Uint8Array(await response.arrayBuffer());
 if(data.length!==fieldInfo.bytes)throw new Error('ASCII field has an incorrect size');
 return data;
})();
const mod=(v:number,n:number)=>(v%n+n)%n;
const cubic=(a:number,b:number,c:number,d:number,t:number)=>clamp(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))));
const spatial=(data:Uint8Array,frame:number,x:number,y:number)=>{
 const px=clamp(x/1730)*(fieldInfo.cols-1),py=clamp(y/1468)*(fieldInfo.rows-1);
 const ix=Math.floor(px),iy=Math.floor(py),fx=px-ix,fy=py-iy;
 const get=(xx:number,yy:number)=>data[frame*fieldInfo.rows*fieldInfo.cols+Math.min(fieldInfo.rows-1,yy)*fieldInfo.cols+Math.min(fieldInfo.cols-1,xx)]/255;
 return lerp(lerp(get(ix,iy),get(ix+1,iy),fx),lerp(get(ix,iy+1),get(ix+1,iy+1),fx),fy);
};
const atSourceTime=(data:Uint8Array,x:number,y:number,t:number)=>{
 const f=Math.max(0,Math.min(fieldInfo.frames-1,t*fieldInfo.fps)),i=Math.floor(f),p=f-i;
 const get=(k:number)=>spatial(data,Math.max(0,Math.min(fieldInfo.frames-1,k)),x,y);
 return cubic(get(i-1),get(i),get(i+1),get(i+2),p);
};
export const asciiDensity=(data:Uint8Array,x:number,y:number,t:number)=>{
 const overlap=fieldInfo.loopCrossfadeSeconds,duration=(fieldInfo.frames-1)/fieldInfo.fps,period=duration-overlap;
 const phase=mod(t*profile.asciiSpeed+1.8,period);
 if(phase<overlap)return lerp(atSourceTime(data,x,y,period+phase),atSourceTime(data,x,y,phase),smooth(phase/overlap));
 return atSourceTime(data,x,y,phase);
};
const portraitDensity=(data:Uint8Array,x:number,y:number,t:number)=>{
 // Overlapping native-proportion fields extend the portrait canvas without
 // vertically stretching the reference's arcs and loops into different shapes.
 const overlap=200,period=1468-overlap,tile=Math.floor(y/period),local=y-tile*period;
 if(local<overlap)return lerp(asciiDensity(data,x,period+local,t+tile*.9),asciiDensity(data,x,local,t+(tile+1)*.9),smooth(local/overlap));
 return asciiDensity(data,x,local,t+(tile+1)*.9);
};

export const ReferenceAsciiSurface:React.FC<{
 width:number;height:number;time:number;monochrome?:boolean;paper?:string;readingMask?:boolean;
}>=({width,height,time,monochrome=false,paper='#EFE9DC',readingMask=true})=>{
 const canvas=useRef<HTMLCanvasElement>(null);
 const atlas=useRef<{canvas:HTMLCanvasElement;cellW:number;cellH:number;baseline:number;key:string}|null>(null);
 const [data,setData]=useState<Uint8Array|null>(null);
 const [loadHandle]=useState(()=>delayRender('Loading reference-derived ASCII geometry'));
 useEffect(()=>{fetchField().then(field=>{setData(field);continueRender(loadHandle);}).catch(cancelRender);},[loadHandle]);
 useLayoutEffect(()=>{
  const ctx=canvas.current?.getContext('2d');if(!ctx)return;
  ctx.fillStyle=monochrome?'#171717':paper;ctx.fillRect(0,0,width,height);
  if(!data)return;
  // The visible conversation area in the supplied reference is 1730×1468.
  // It uses ~18.5px horizontal / 35px vertical character pitch and ~25px type.
  const scale=width/1730,sx=18.5*scale,sy=35*scale,font=25*scale;
  const cols=Math.ceil(width/sx)+1,rows=Math.ceil(height/sy)+1;
  ctx.font=`400 ${font}px Consolas, "Courier New", monospace`;ctx.textBaseline='alphabetic';
  ctx.fillStyle=monochrome?'#D2D2D2':'#494949';
  const atlasKey=`${font}-${monochrome}`;
  if(atlas.current?.key!==atlasKey){
   const cellW=Math.ceil(sx+4),cellH=Math.ceil(sy+5),baseline=Math.ceil(font*1.04),off=document.createElement('canvas');off.width=cellW*alphabet.length;off.height=cellH;
   const ink=off.getContext('2d');if(!ink)throw new Error('Cannot create ASCII glyph atlas');ink.font=ctx.font;ink.textBaseline='alphabetic';ink.fillStyle=ctx.fillStyle;
   for(let i=0;i<alphabet.length;i++)ink.fillText(alphabet[i],i*cellW+1,baseline);
   atlas.current={canvas:off,cellW,cellH,baseline,key:atlasKey};
  }
  const sheet=atlas.current;
  const drawGlyph=(index:number,x:number,y:number)=>ctx.drawImage(sheet.canvas,index*sheet.cellW,0,sheet.cellW,sheet.cellH,x-1,y-sheet.baseline,sheet.cellW,sheet.cellH);
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
   const x=c*sx+2*scale,y=r*sy+22*scale;
   const density=height/scale>1470?portraitDensity(data,x/scale,y/scale,time):asciiDensity(data,x/scale,y/scale+(1468-height/scale)/2,time);
   const grain=.91+.09*hash(c,r,17);
   // A visible low floor plus broad connected interiors. No high threshold that
   // erases most of the shapes, and no bright moving illumination gain.
   let opacity=(monochrome?.018+.22*Math.pow(density,.85):.012+.18*Math.pow(density,.85))*grain;
   if(readingMask){
    const yy=y/height;
    opacity*=.48+.52*smooth((yy-.17)/.075)*(1-smooth((yy-.83)/.075));
   }
   if(opacity<.003)continue;
   const phase=hash(c,r,31),rate=(1.65+hash(c,r,47)*1.85)*profile.asciiSpeed/1.35;
   const tick=time*rate+phase*11,index=Math.floor(tick),p=tick-index;
   const ch=(k:number)=>Math.floor(hash(c,r,k+111)*alphabet.length);
   const current=ch(index),next=ch(index+1),fade=smooth((p-.84)/.16);
   ctx.globalAlpha=opacity*(1-fade);drawGlyph(current,x,y);
   if(fade>0){ctx.globalAlpha=opacity*fade;drawGlyph(next,x,y);}
  }
  ctx.globalAlpha=1;
 },[width,height,time,monochrome,paper,readingMask,data]);
 return <canvas ref={canvas} width={width} height={height} style={{position:'absolute',inset:0,width,height,pointerEvents:'none'}} aria-hidden="true"/>;
};

export const AsciiReferenceReplica:React.FC=()=>{
 const frame=useCurrentFrame(),{width,height,fps}=useVideoConfig();
 return <ReferenceAsciiSurface width={width} height={height} time={frame/fps} monochrome readingMask={false}/>;
};
