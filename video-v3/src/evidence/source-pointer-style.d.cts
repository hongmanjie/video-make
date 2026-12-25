export const POINTER_STYLE: Readonly<{
  fill: string;
  outline: string;
  shadow: string;
  glow: string;
  glowNear: number;
  glowFar: number;
  baseWidth: number;
  baseHeight: number;
  height: number;
  maximumHeight: number;
  pressedScale: number;
  outlineWidth: number;
  path: string;
  imageWidth: number;
  imageHeight: number;
  hotspotX: number;
  hotspotY: number;
  opaqueBounds: Readonly<{
    left: number;
    top: number;
    right: number;
    bottom: number;
  }>;
  assetSha256: string;
  assetDataUrl: string;
  selectionFill: string;
  selectionStroke: string;
}>;
export function pointerLayout(input: {
  x: number;
  y: number;
  width: number;
  height: number;
  outputWidth: number;
  pressed?: boolean;
}): {
  x: number;
  y: number;
  scale: number;
  flipX: number;
  flipY: number;
  bodyWidth: number;
  bodyHeight: number;
  imageX: number;
  imageY: number;
  bounds: { left: number; top: number; right: number; bottom: number };
};
