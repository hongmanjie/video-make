/** Programme time -> actual BGM position. Pauses use the declared insert windows. */
function musicClockAt(programMs, plan) {
  const windows = plan?.pauseWindows || [];
  let removed = 0;
  let paused = false;
  for (const region of windows) {
    const start = region.startMs, end = region.endMs;
    removed += Math.max(0, Math.min(programMs - start, end - start));
    if (programMs >= start && programMs < end) paused = true;
  }
  const offset = plan?.offsetMs ?? 0;
  const absoluteMusicMs = Math.max(0, programMs - removed) + offset;
  const duration = plan?.musicDurationMs ?? 60000;
  const musicTimeMs = ((absoluteMusicMs % duration) + duration) % duration;
  return { musicTimeMs, absoluteMusicMs, paused };
}
module.exports = { musicClockAt };
