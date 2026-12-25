export type SourceTransitionBinding = {
  preset: "source-slide";
  fromCueId: string;
  fromSourceId: string;
  fromAsset: string;
  durationMs: number;
  distancePx: number;
  exitFraction: number;
};

export type SourceTransitionCue = {
  id: string;
  startMs: number;
  endMs: number;
  sourceIds?: string[];
  visualLayout?: string;
  evidence?: {asset: string; sourceId?: string; contentKind?: string};
  videoMedia?: unknown;
  motion?: {startMs: number; transition?: SourceTransitionBinding};
};

/** Read the baked source binding; a caption/cue change must not restart it. */
export const sourceTransitionState = <T extends SourceTransitionCue>(
  cues: T[], current: T, currentMs: number, enabled: boolean,
) => {
  const binding = current.motion?.transition;
  if (!enabled || !binding || binding.preset !== "source-slide" ||
      !current.evidence || current.videoMedia || !current.motion) return null;
  const previous = cues.find(c => c.id === binding.fromCueId);
  if ([current, previous].some(c => ["chart", "table"].indexOf(c?.evidence?.contentKind ?? "") >= 0)) return null;
  const startMs = current.motion.startMs;
  const sourceId = previous?.evidence?.sourceId ?? previous?.sourceIds?.[0];
  if (!previous?.evidence || previous.videoMedia ||
      previous.evidence.asset !== binding.fromAsset || sourceId !== binding.fromSourceId ||
      previous.evidence.asset === current.evidence.asset || previous.endMs !== startMs ||
      (previous.visualLayout ?? "split") !== (current.visualLayout ?? "split") ||
      !Number.isFinite(binding.durationMs) || binding.durationMs <= 0 ||
      !Number.isFinite(binding.distancePx) || binding.distancePx < 0 ||
      !Number.isFinite(binding.exitFraction) || binding.exitFraction <= 0 || binding.exitFraction >= 1 ||
      currentMs < startMs || currentMs >= startMs + binding.durationMs) return null;
  const progress = (currentMs - startMs) / binding.durationMs;
  // Text screenshots must not dissolve over one another: their ink never overlaps.
  const exit = Math.min(1, progress / binding.exitFraction);
  const enter = Math.max(0, (progress - binding.exitFraction) / (1 - binding.exitFraction));
  const incoming = 1 - Math.pow(1 - enter, 3);
  const outgoing = exit * exit;
  return {
    previous,
    previousMs: startMs - 1,
    incoming: {x: binding.distancePx * (1 - incoming), opacity: incoming},
    outgoing: {x: -binding.distancePx * outgoing, opacity: 1 - outgoing},
  };
};
