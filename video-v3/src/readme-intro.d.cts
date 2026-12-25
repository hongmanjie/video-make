import type { ReadmeIntro } from "./types";
export function fitReadmeTiming(
  plan: ReadmeIntro,
  sceneDurationMs: number,
): ReadmeIntro;
export function readmeCameraPose(
  plan: ReadmeIntro,
  sw: number,
  sh: number,
  width: number,
  height: number,
  elapsedMs: number,
): {
  x: number;
  y: number;
  scale: number;
  rotateX: number;
  rotateY: number;
  rotateZ: number;
  progress: number;
};
export function readmeSelectionState(
  plan: ReadmeIntro,
  elapsedMs: number,
): null | {
  id: string;
  bounds: { x: number; y: number; width: number; height: number };
  draw: number;
  pressed: boolean;
  cursor: { x: number; y: number };
  opacity: number;
  finished: boolean;
};
