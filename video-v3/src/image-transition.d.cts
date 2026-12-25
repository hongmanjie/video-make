export function containRect(
  sourceWidth: number,
  sourceHeight: number,
  width: number,
  height: number,
): { x: number; y: number; width: number; height: number; scale: number };
export function coverUpPose(
  elapsedMs: number,
  durationMs: number,
  height: number,
  first?: boolean,
): {
  progress: number;
  complete: boolean;
  incomingClipTop: number;
  incomingY: number;
  previousClipBottom: number;
  previousY: number;
  previousScale: number;
};
export function isImageSwitch(
  previous?: { kind: string; asset: string },
  current?: { kind: string; asset: string },
): boolean;
