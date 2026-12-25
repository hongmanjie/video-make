// Geometry is measured in the same physical source pixels as the retained crop.
const clamp = (x) => Math.min(1, Math.max(0, x));
const ease = (x) => {
  x = clamp(x);
  return x * x * x * (x * (x * 6 - 15) + 10);
};
const view = (bounds, width, height) => {
  const scale = Math.min(width / bounds.width, height / bounds.height);
  const mask = {
    x: (width - bounds.width * scale) / 2,
    y: (height - bounds.height * scale) / 2,
    width: bounds.width * scale,
    height: bounds.height * scale,
  };
  return {
    scale,
    x: mask.x - bounds.x * scale,
    y: mask.y - bounds.y * scale,
    mask,
  };
};
exports.sourceFocusGeometry = (plan, width, height, progress) => {
  const hold =
    plan.preset === "pointer-select-focus-v2"
      ? (plan.selectionEndProgress ?? 0.42)
      : 0;
  const from = view(plan.fromBounds, width, height),
    to = view(plan.toBounds, width, height),
    t = ease((progress - hold) / (1 - hold)),
    mix = (a, b) => a + (b - a) * t;
  return {
    scale: mix(from.scale, to.scale),
    x: mix(from.x, to.x),
    y: mix(from.y, to.y),
    mask: Object.fromEntries(
      ["x", "y", "width", "height"].map((k) => [
        k,
        mix(from.mask[k], to.mask[k]),
      ]),
    ),
  };
};
exports.sourceSelectionGeometry = (plan, width, height, progress) => {
  if (plan.preset !== "pointer-select-focus-v2") return null;
  const pose = view(plan.fromBounds, width, height),
    b = plan.toBounds,
    p = clamp(progress),
    hold = plan.selectionEndProgress ?? 0.42;
  const approach = ease(p / 0.12),
    draw = ease((p - 0.17) / (hold - 0.17)),
    fade = 1 - clamp((p - hold) / 0.12);
  const rect = {
    x: pose.x + b.x * pose.scale,
    y: pose.y + b.y * pose.scale,
    width: b.width * pose.scale,
    height: b.height * pose.scale,
  };
  return {
    rect: { ...rect, width: rect.width * draw, height: rect.height * draw },
    cursor: {
      x: rect.x - 26 * (1 - approach) + rect.width * draw,
      y: rect.y - 20 * (1 - approach) + rect.height * draw,
    },
    pressed: p >= 0.12 && p <= hold,
    opacity: fade,
    draw,
    pressProgress: clamp((p - 0.12) / 0.06),
  };
};
