import React from 'react';
import {Img,staticFile} from 'remotion';
import {anchor,clamp,ease,mark,mix,Pointer,Props,Word} from './kit';

export type Crop=[number,number,number,number];
export type Plate={
 still?:boolean;labelPlace?:'right';src:string;aspect:number;source:string;credit:string;use:string;
 from:Crop;to:Crop;points:[number,number][];label?:string;minGlyph?:number;
};
const W=1640,H=710;
const center=(crop:Crop,index:0|1)=>crop[index]+crop[index+2]/2;
function view(c:Crop,ar:number){
 const height=Math.min(W/(c[2]*ar),H/c[3]);
 return [W/2-height*ar*center(c,0),H/2-height*center(c,1),height];
}
// Source pixels, cursor tips and marker rings share one camera.
// A study may use real product photography or a sequence of real application states.
export const SourcePlate:React.FC<Props>=p=>{
 const plates=p.shot?.plates;
 if(!plates?.length)throw Error('Need a source image and a region of interest');
 const app=p.shot?.capture===true;
 return <g data-cover-unit="source">{plates.map((row,i)=>{
   const a=anchor(p,2*i),b=anchor(p,2*i+1),next=anchor(p,2*i+2);
   if((a<0&&i!==0)||next>.51)return null;
   const inP=i===0||row.still?1:ease(a/.46),out=(row.still||plates[i+1]?.still)?Number(next>=0):ease(next/.48);
   const z=ease((b+.13)/.83),[x1,y1,h1]=view(row.from,row.aspect),[x2,y2,h2]=view(row.to,row.aspect);
   const x=mix(x1,x2,z),y=mix(y1,y2,z),h=mix(h1,h2,z),w=h*row.aspect;
   // A cropped software view must not reveal unrelated panes or private data in the margins.
   const clipX=app?Math.max(0,mix(x1+h1*row.aspect*row.from[0],x2+h2*row.aspect*row.to[0],z)):0;
   const clipY=app?Math.max(0,mix(y1+h1*row.from[1],y2+h2*row.to[1],z)):0;
   const travel=ease((b+.54)/.55),expand=ease((b+.01)/.25);
   const spot=row.points[0],px=spot?x+w*spot[0]:0,py=spot?y+h*spot[1]:0;
   const onRight=row.labelPlace==='right';
   const labelY=onRight?356:py<425?599:82;
   return <g key={i} opacity={inP*(1-out)} transform={mark(80+(app?0:78)*(1-inP-out),-8)}>
    <rect width={W} height={H} rx={42} fill={app?'#fff':'#fafafa'} stroke="#ced8e4" strokeWidth={2} style={{filter:'drop-shadow(0 14px 19px #0f1c3e20)'}}/>
    <foreignObject x={0} y={0} width={W} height={H}>
     <div style={{position:'relative',clipPath:app?'inset('+clipY+'px '+clipX+'px round 26px)':undefined,borderRadius:42,width:W,height:H,overflow:'hidden'}}>
      <Img src={staticFile(row.src)} style={{position:'absolute',left:x,top:y,width:w,height:h}}/>
     </div>
    </foreignObject>
    {row.points.map(([u,v],j)=>{
     const q=ease((b-j*.095)/.33),radius=38+16*z;
     const stretch=!app&&row.points.length>1?Math.max(1,(h*.046+15)/radius):1;
     return <g key={j} transform={mark(x+u*w,y+v*h)+' scale(1 '+stretch+')'} opacity={q}>
      <circle r={radius} fill="none" stroke="#fff9" strokeWidth={12} vectorEffect="non-scaling-stroke"/>
      <circle r={radius} fill="none" stroke="#006ff4" strokeWidth={7} strokeDasharray={Math.PI*2*radius} strokeDashoffset={Math.PI*2*radius*(1-q)} transform="rotate(-92)"/>
      <circle r={radius+75*expand} stroke="#0681ff" fill="none" strokeWidth={4} opacity={1-expand}/>
     </g>;
    })}
    {app&&spot&&<g opacity={1-ease((b-.31)/.32)}>
     <Pointer x={mix(W*.64,px,travel)} y={mix(H*.68,py,travel)} down={Math.sin(Math.PI*clamp((b+.07)/.19))}/>
    </g>}
    {row.label&&<g opacity={ease((b-.44)/.28)} transform={mark(onRight?1230:W/2,labelY)}>
     <rect x={onRight?-303:-365} y={-56} width={onRight?606:730} height={112} rx={56} fill="#142335f5"/>
     <Word x={0} y={20} size={56} w={650} c="white">{row.label}</Word>
    </g>}
   </g>;
  })}</g>;
};
