const clamp = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => {
  x = clamp(x);
  return x * x * (3 - 2 * x);
};
const cameraEase = (x) => 1 - Math.pow(1 - clamp(x), 3);
const lerp = (a, b, t) => a + (b - a) * t;
exports.fitReadmeTiming = (plan, sceneDurationMs) => {
  const end = Math.max(
    plan.cameraStartMs + plan.cameraDurationMs,
    ...plan.selections.map((s) => s.startMs + s.durationMs),
  );
  const factor = Math.min(
    1,
    Math.max(0.01, (sceneDurationMs - 400) / Math.max(1, end)),
  );
  return {
    ...plan,
    cameraStartMs: plan.cameraStartMs * factor,
    cameraDurationMs: plan.cameraDurationMs * factor,
    selections: plan.selections.map((s) => ({
      ...s,
      startMs: s.startMs * factor,
      durationMs: s.durationMs * factor,
    })),
  };
};
exports.readmeCameraPose = (plan, sw, sh, width, height, elapsedMs) => {
  const b = plan.cameraBounds;
  if (
    ![sw, sh, width, height, b.width, b.height].every(
      (v) => Number.isFinite(v) && v > 0,
    ) ||
    b.x < 0 ||
    b.y < 0 ||
    b.x + b.width > sw ||
    b.y + b.height > sh
  )
    throw Error("README camera needs actual source coordinates");
  const t = cameraEase(
    (elapsedMs - plan.cameraStartMs) / plan.cameraDurationMs,
  );
  const fromScale = Math.min((width * 0.96) / sw, (height * 0.82) / sh);
  // A source pixel is never magnified more than 1.25 output pixels. Get a sharper source instead.
  const toScale = Math.min(
    (width * 0.94) / b.width,
    (height * 0.74) / b.height,
    1.25,
  );
  const scale = lerp(fromScale, toScale, t);
  const from = {
    x: (width - sw * fromScale) / 2,
    y: height * 0.47 - (sh * fromScale) / 2,
  };
  const to = {
    x: width / 2 - (b.x + b.width / 2) * toScale,
    y: height * 0.47 - (b.y + b.height / 2) * toScale,
  };
  const side = plan.side === "left" ? -1 : 1;
  return {
    x: lerp(from.x, to.x, t),
    y: lerp(from.y, to.y, t),
    scale,
    rotateX: 3.5 * t,
    rotateY: side * 9 * t,
    rotateZ: side * 3.7 * t,
    progress: t,
  };
};
exports.readmeSelectionState = (plan, elapsedMs) => {
  const active = plan.selections
    .map((s, i) => ({ ...s, index: i }))
    .filter((s) => elapsedMs >= s.startMs - 340)
    .at(-1);
  if (!active) return null;
  const b = active.bounds;
  const approach = smooth((elapsedMs - (active.startMs - 340)) / 280);
  const progress = clamp((elapsedMs - active.startMs) / active.durationMs);
  const drag = smooth(progress);
  return {
    id: active.id,
    bounds: b,
    draw: drag,
    pressed: elapsedMs >= active.startMs && progress < 1,
    cursor: {
      x: b.x + b.width * drag + (1 - approach) * 55,
      y: b.y + b.height * 0.78 + (1 - approach) * 70,
    },
    opacity: approach,
    finished: progress >= 1,
  };
};
