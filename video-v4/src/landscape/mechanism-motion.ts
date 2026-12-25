export type Point = {x: number; y: number};

export const lerp = (from: number, to: number, progress: number) => from + (to - from) * progress;

// Evaluate a physical action in local seconds. The cue can change with alignment, its duration stays in seconds.
export function cueProgress(time: number, start: number, duration = .65) {
  const t = Math.min(1, Math.max(0, (time - start) / duration));
  return t * t * (3 - 2 * t);
}

export function travel(from: Point, to: Point, progress: number, bend = 0): Point {
  return {
    x: lerp(from.x, to.x, progress),
    y: lerp(from.y, to.y, progress) - bend * 4 * progress * (1 - progress),
  };
}
