import type { RepoSpotlight } from "./types";
type Rect = { x: number; y: number; width: number; height: number };
export function fitRepoSpotlightTiming(
  plan: RepoSpotlight,
  sceneDurationMs: number,
  arrivalMs: number,
): RepoSpotlight;
export function repoSpotlightPose(
  plan: RepoSpotlight,
  sw: number,
  sh: number,
  width: number,
  height: number,
  elapsedMs: number,
): {
  page: Rect;
  source: Rect;
  card: Rect;
  pageScale: number;
  cardScale: number;
  tilt: number;
  lift: number;
  drag: number;
  rotateX: number;
  rotateY: number;
  rotateZ: number;
  dim: number;
  pressed: boolean;
  cursor: { x: number; y: number };
  cursorOpacity: number;
  selectionVisible: boolean;
  cardVisible: boolean;
  cardRotation: number;
  settled: boolean;
};
