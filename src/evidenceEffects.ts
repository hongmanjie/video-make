import type {MediaCallout} from './types';

/** Deterministic visual timing; explicit marks hold until the shot ends. */
export const emphasisTiming = (mark: MediaCallout, frame: number, fps: number) => {
  const elapsed = frame / fps * 1000 - (mark.startMs ?? 0);
  const p = Math.max(0, Math.min(1, elapsed / Math.max(1, mark.drawMs ?? 420)));
  return {progress: p * p * (3 - 2 * p), opacity: Math.max(0, Math.min(1, elapsed / 100))};
};
