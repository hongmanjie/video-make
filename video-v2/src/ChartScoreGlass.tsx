import React from 'react';
import {Easing, Img, interpolate, staticFile} from 'remotion';
import {CAPTION_FONT_FAMILY} from './fonts';
import {LayoutContext} from './VisualV5';
import {LiquidLens} from './LiquidLens';
import {IN_PLACE_GROWTH} from './TextGlass';

type PixelRect = {x: number; y: number; width: number; height: number};
export type ChartScoreTarget = {
  asset: string;
  sourceWidth: number;
  sourceHeight: number;
  model: string;
  score: number;
  bar: PixelRect;
  number: PixelRect;
};

export const ChartScoreGlass: React.FC<{
  target: ChartScoreTarget;
  width: number;
  height: number;
  elapsedMs: number;
  remainingMs: number;
  inPlace?: boolean;
}> = ({target, width, height, elapsedMs, remainingMs, inPlace}) => {
  const {safeReading}=React.useContext(LayoutContext);
  const {bar, number, asset, sourceWidth, sourceHeight} = target;
  const contain = Math.min(width / sourceWidth, height / sourceHeight);
  const left = (width - sourceWidth * contain) / 2 + bar.x * contain;
  const top = (height - sourceHeight * contain) / 2 + bar.y * contain;
  const w = bar.width * contain;
  const h = bar.height * contain;
  const x = (number.x - bar.x + number.width / 2) * contain;
  const y = (number.y - bar.y + number.height / 2) * contain;
  const safeZoom = Math.max(1, Math.min(inPlace ? 1 + IN_PLACE_GROWTH : 1.75,
    (2 * Math.min(x, w - x) - 4) / (number.width * contain),
    (2 * Math.min(y, h - y) - 4) / (number.height * contain)));
  const options = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const rise = interpolate(elapsedMs, [0, 215], [0, 1], {...options, easing: Easing.bezier(.18,.78,.24,1)});
  const release = interpolate(remainingMs, [0, 150], [0, 1], options);
  const progress = rise * release;
  const zoom = 1 + (safeZoom - 1) * progress;
  const band = number.height * contain * 1.34 + 3;
  const sweep = interpolate(elapsedMs, [60, 465], [0, 1], options);
  const radius = Math.min(9, w * .22);
  const topGutter = (height - sourceHeight * contain) / 2;
  const readoutWidth = 395;
  const readoutX = Math.min(width - readoutWidth - 22, Math.max(22, left+w/2-readoutWidth/2));
  if (safeReading && inPlace) {
    return <div data-aa-score-glass={target.model} style={{position:'absolute',
      left:(width-sourceWidth*contain)/2,top:topGutter,width:sourceWidth,height:sourceHeight,scale:contain,transformOrigin:'0 0'}}>
      <LiquidLens bounds={number} pixelScale={contain} growth={safeZoom-1} lift={progress} elapsedMs={elapsedMs}
        clearance={{left:number.x-bar.x,right:bar.x+bar.width-number.x-number.width}}
        source={<Img src={staticFile(asset)} style={{position:'absolute',left:0,top:0,width:sourceWidth,height:sourceHeight,maxWidth:'none'}}/>}/>
    </div>;
  }
  return <>
  {!inPlace && topGutter >= 106 && <div data-score-readout aria-hidden style={{
    position:'absolute', top:(topGutter-82)/2, left:readoutX, width:readoutWidth, height:82,
    alignItems:'center', display:'flex', justifyContent:'space-between', gap:14, padding:'0 23px',
    boxSizing:'border-box', borderRadius:18, fontFamily:CAPTION_FONT_FAMILY, color:'#1c2944',
    background:'linear-gradient(135deg,#f3fbff,#eef1ff 62%,#f8f4fe)',
    border:'1px solid #cad6ef', boxShadow:'inset 0 1px 1px #fff, 0 7px 19px #435b9c26',
    opacity:progress, translate:`0 ${(1-progress)*10}px`,
  }}>
    <div style={{fontSize:26, fontWeight:750, lineHeight:1.06, overflowWrap:'anywhere'}}>{target.model}</div>
    <div style={{fontSize:47, fontWeight:900, color:'#252859', fontVariantNumeric:'tabular-nums'}}>{target.score}</div>
  </div>}
  <div data-aa-score-glass={target.model} aria-hidden style={{
    position: 'absolute', left, top, width: w, height: h, pointerEvents: 'none',
    clipPath: 'inset(-13px -5px 0 -5px)',
  }}>
    {/* The source chart stays in place. Only the glass over the number magnifies its pixels. */}
    {safeZoom > 1 && <div style={{
      position: 'absolute', inset: 0, overflow: 'hidden', borderRadius: `${radius}px ${radius}px 0 0`,
      maskImage: `linear-gradient(to bottom,transparent ${y-band}px,black ${y-band*.72}px,black ${y+band*.72}px,transparent ${y+band}px)`,
    }}>
      <Img src={staticFile(asset)} style={{
        position: 'absolute', left: -bar.x * contain, top: -bar.y * contain,
        width: sourceWidth * contain, height: sourceHeight * contain, maxWidth: 'none',
        transform: `scale(${zoom})`, transformOrigin: `${(bar.x * contain) + x}px ${(bar.y * contain) + y}px`,
      }} />
    </div>}
    <div style={{
      position: 'absolute', inset: '-2px -2px 0', borderRadius: `${radius+2}px ${radius+2}px 2px 2px`,
      border: '1.6px solid #d9e8ff', borderBottomWidth: 0, boxSizing: 'border-box',
      boxShadow: '0 -3px 9px #5672bd62, inset 0 2px 5px #ffffffa8, inset 2px 0 3px #9bd9fb6b, inset -2px 0 3px #b297fa64',
      background: 'linear-gradient(115deg,#d5f4ff29 0%,transparent 32%,transparent 73%,#bba7ff20 100%)',
      opacity: progress,
    }}/>
    {sweep < 1 && <div style={{
      position: 'absolute', inset: '-1px -1px 0', borderRadius: `${radius+1}px ${radius+1}px 1px 1px`,
      background: `linear-gradient(145deg,transparent ${100*sweep-12}%,#dff9ff68 ${100*sweep}%,transparent ${100*sweep+10}%)`,
      opacity: Math.sin(sweep*Math.PI)*progress,
    }}/>}
  </div>
  </>;
};
