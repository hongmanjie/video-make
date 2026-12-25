export const emphasisStyle: {
  version: string; highlightColor: string; highlightOpacity: number;
  underlineGapRatio: number; underlineMinGapPx: number;
  underlineStrokeRatio: number; underlineMinStrokePx: number; underlineMaxStrokePx: number;
};
export function underlineGeometry(rect: {x:number;y:number;width:number;height:number}): {
  x1:number;x2:number;y:number;strokeWidth:number;
};
