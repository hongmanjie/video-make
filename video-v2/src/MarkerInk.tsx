import React from 'react';
import {emphasisStyle} from './annotation-geometry.cjs';

/** Flat Windows-style blue selection. The source glyphs remain untouched. */
export const MarkerInk:React.FC<{x:number;y:number;width:number;height:number;progress:number}> = ({x,y,width,height,progress}) => {
  if(progress<=0)return null;
  const shown=width*Math.max(0,Math.min(1,progress));
  return <rect data-emphasis-style={emphasisStyle.version} x={x} y={y}
    width={shown} height={height} rx={0} stroke="none"
    fill={emphasisStyle.highlightColor} fillOpacity={emphasisStyle.highlightOpacity}/>;
};
