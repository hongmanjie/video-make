export type MusicBeat = { timeMs: number; strength: number };
export const CODE_WAVE_TIMING = {
  // Only wave propagation/decay is 1.2x. Song, beat times and pulse stay at 1x.
  lifetimeMs: 4700 / 1.2,
  waveSpeed: 1.2,
  phraseBeatStep: 4,
  pulseLifetimeMs: 430,
} as const;

/** Use the existing measured song times verbatim; no inferred BPM or looping. */
export function codeMusicState(
  musicMs: number,
  beats: MusicBeat[],
  durationMs: number,
) {
  if (musicMs < 0 || musicMs >= durationMs) return { pulse: 0, events: [] };
  let pulse = 0;
  for (const beat of beats) {
    const age = musicMs - beat.timeMs;
    if (age < 0 || age > CODE_WAVE_TIMING.pulseLifetimeMs) continue;
    const p = age / CODE_WAVE_TIMING.pulseLifetimeMs;
    const attack = Math.min(1, age / 55);
    pulse = Math.max(
      pulse,
      attack * (1 - p) ** 1.5 * (0.72 + beat.strength * 0.28),
    );
  }
  const fadeAtEnd = Math.min(1, (durationMs - musicMs) / 300);
  const events: {
    index: number;
    phraseIndex: number;
    ageMs: number;
    progress: number;
    strength: number;
    fadeAtEnd: number;
  }[] = [];
  beats.forEach((beat, index) => {
    const ageMs = musicMs - beat.timeMs;
    if (
      index % CODE_WAVE_TIMING.phraseBeatStep ||
      ageMs < 0 ||
      ageMs >= CODE_WAVE_TIMING.lifetimeMs
    )
      return;
    events.push({
      index,
      phraseIndex: index / CODE_WAVE_TIMING.phraseBeatStep,
      ageMs,
      progress: ageMs / CODE_WAVE_TIMING.lifetimeMs,
      strength: beat.strength,
      fadeAtEnd,
    });
  });
  return { pulse: pulse * fadeAtEnd, events };
}
