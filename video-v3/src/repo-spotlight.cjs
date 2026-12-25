const clamp = (x) => Math.max(0, Math.min(1, x));
const ease = (x) => {
  x = clamp(x);
  return x * x * (3 - 2 * x);
};
const lerp = (a, b, t) => a + (b - a) * t;
exports.fitRepoSpotlightTiming = (plan, sceneDurationMs, arrivalMs) => {
  const startMs = Math.max(
    arrivalMs + 80,
    Math.min(plan.startMs, sceneDurationMs * 0.3),
  );
  return {
    ...plan,
    startMs,
    durationMs: Math.max(
      160,
      Math.min(plan.durationMs, sceneDurationMs - startMs - 450),
    ),
  };
};
exports.repoSpotlightPose = (plan, sw, sh, width, height, elapsedMs) => {
  const b = plan.bounds;
  if (
    ![sw, sh, width, height, b.width, b.height, plan.durationMs].every(
      (v) => Number.isFinite(v) && v > 0,
    ) ||
    b.x < 0 ||
    b.y < 0 ||
    b.x + b.width > sw ||
    b.y + b.height > sh
  )
    throw Error("Repository spotlight requires actual in-bounds source pixels");
  const q = (elapsedMs - plan.startMs) / plan.durationMs;
  const phase = (a, z) => ease((q - a) / (z - a));
  const tilt = phase(0, 0.18),
    approach = phase(0.12, 0.3),
    drag = phase(0.32, 0.56),
    lift = phase(0.62, 1);
  const pageScale = Math.min((width * 0.86) / sw, (height * 0.77) / sh);
  const page = {
    x: (width - sw * pageScale) / 2,
    y: (height - sh * pageScale) / 2,
    width: sw * pageScale,
    height: sh * pageScale,
  };
  const source = {
    x: page.x + b.x * pageScale,
    y: page.y + b.y * pageScale,
    width: b.width * pageScale,
    height: b.height * pageScale,
  };
  // The source strip has its own fit. Long names keep all pixels; nothing is clipped to fill.
  const targetScale = Math.min(
    (width * 0.84) / b.width,
    (height * 0.3) / b.height,
  );
  const target = {
    x: (width - b.width * targetScale) / 2,
    y: height * 0.51 - (b.height * targetScale) / 2,
    width: b.width * targetScale,
    height: b.height * targetScale,
  };
  const card = Object.fromEntries(
    ["x", "y", "width", "height"].map((k) => [
      k,
      lerp(source[k], target[k], lift),
    ]),
  );
  const cursorStart = {
    x: source.x + Math.min(150, width * 0.15),
    y: source.y + source.height + 100,
  };
  const cursor = {
    x: lerp(
      lerp(cursorStart.x, source.x, approach) + source.width * drag,
      card.x + card.width * 0.41,
      lift,
    ),
    y: lerp(
      lerp(cursorStart.y, source.y, approach) + source.height * drag,
      card.y + card.height * 0.86,
      lift,
    ),
  };
  return {
    page,
    source,
    card,
    pageScale,
    cardScale: card.width / b.width,
    tilt,
    lift,
    drag,
    rotateX: 5 * tilt,
    rotateY: -12 * tilt,
    rotateZ: -3.8 * tilt,
    dim: 0.42 * phase(0.4, 0.82),
    pressed: q >= 0.3 && q < 0.6,
    cursor,
    cursorOpacity: phase(0.08, 0.15) * (1 - 0.15 * phase(0.95, 1)),
    selectionVisible: q >= 0.32 && q < 0.66,
    cardVisible: q >= 0.6,
    cardRotation: 1 - lift,
    settled: q >= 1,
  };
};
