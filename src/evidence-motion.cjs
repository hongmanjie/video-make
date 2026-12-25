// Shared deterministic timing. Evidence never overshoots or drifts while reading.
const clamp = value => Math.max(0, Math.min(1, value));
const smooth = value => {const t=clamp(value); return t*t*t*(t*(t*6-15)+10);};
exports.markerMotion = (elapsedMs, startMs=520, durationMs=560, fromScale=.965) => {
  const progress=smooth((elapsedMs-startMs)/durationMs);
  return {progress, scale:fromScale+(1-fromScale)*progress};
};
exports.deckMotion = (elapsedMs, durationMs=460) => {
  const progress=smooth(elapsedMs/durationMs);
  return {progress, x:16*(1-progress), y:8*(1-progress), rotate:-.65*(1-progress),
    backOpacity:Math.sin(Math.PI*clamp(elapsedMs/durationMs))*.35};
};
