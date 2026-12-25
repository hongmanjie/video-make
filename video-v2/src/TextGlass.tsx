import React from 'react';
import {LiquidLens} from './LiquidLens';
import {LayoutContext} from './VisualV5';

type Rect = {x:number;y:number;width:number;height:number};
export const IN_PLACE_GROWTH = .36;

export const TextGlass: React.FC<{
  id?:string;
  bounds:Rect;
  source:React.ReactNode;
  pixelScale:number;
  growth:number;
  originX?:number;
  clearance?:{left:number;right:number};
  lift:number;
  elapsedMs:number;
  refined?:boolean;
}> = ({id,bounds,source,pixelScale,growth,originX,clearance,lift,elapsedMs,refined}) => {
  const {safeReading}=React.useContext(LayoutContext);
  if (lift <= 0) return null;
  if (safeReading) return <LiquidLens {...{id,bounds,source,pixelScale,growth,originX,clearance,lift,elapsedMs}}/>;
  const {x,y,width,height}=bounds;
  const scale=1+lift*growth;
  const pixel=1/pixelScale;
  const anchored = originX !== undefined;
  const rise=anchored ? Math.min(3*pixel,height*(scale-1)*.18)
    : Math.min((refined ? 9 : 7)*pixel,height*(scale-1)*(refined ? .55 : .35));
  const edge=(anchored ? 3+2*lift : 4+3*lift)*pixel;
  const sweep=Math.min(1,Math.max(0,elapsedMs)/520);
  const light=-20+140*sweep;
  const extension = width*(scale-1);
  const anchor = originX ?? .5;
  const rim:React.CSSProperties={position:'absolute',inset:-edge,borderRadius:edge+3*pixel,
    ...(clearance ? {
      left:-Math.max(0,Math.min(edge,(clearance.left-extension*anchor)/scale)),
      right:-Math.max(0,Math.min(edge,(clearance.right-extension*(1-anchor))/scale)),
    } : {}),
  };
  return <div data-text-lift={id} style={{position:'absolute',left:x,top:y,width,height,scale,
    transformOrigin:anchored ? `${originX*100}% 18%` : undefined,
    translate:`0 ${-rise}px`,pointerEvents:'none'}}>
    <div style={{...rim,opacity:lift,backdropFilter:`blur(${7*pixel}px) saturate(1.18)`,
      background:'linear-gradient(151deg,#f9fcffe8 2%,#deedff73 44%,#c7c9ee88 76%,#ecf8ffbf 100%)',
      boxShadow:[
        `0 ${9*pixel}px ${25*pixel}px #190f3647`,
        `0 ${2*pixel}px ${5*pixel}px #211b4133`,
        `inset 0 0 0 ${pixel}px #4c66934a`,
        `inset 0 ${2*pixel}px ${3*pixel}px #ffffffed`,
        `inset 0 ${-2*pixel}px ${3*pixel}px #6878b44f`,
      ].join(', '),
    }}/>
    <div style={{position:'absolute',inset:0,overflow:'hidden'}}>
      <div style={{position:'absolute',left:-x,top:-y}}>{source}</div>
    </div>
    {anchored && growth < .12 && <div aria-hidden style={{
      position:'absolute',inset:0,borderRadius:3*pixel,
      background:'linear-gradient(145deg,#f0f7ff,#dce9ff)',
      boxShadow:`inset 0 0 0 ${pixel}px #849bc994`,
      mixBlendMode:'multiply',opacity:lift*(1-growth/.12),
    }}/>}
    {sweep < 1 && <div data-glass-sweep style={{...rim,opacity:lift*Math.sin(Math.PI*sweep),
      padding:2.4*pixel,mask:'linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0)',maskComposite:'exclude',
      background:`linear-gradient(117deg,transparent ${light-17}%,#9bdcff99 ${light-9}%,#fff ${light}%,#ddd6ffcc ${light+5}%,transparent ${light+15}%)`,
    }}/>}
  </div>;
};
