// Image switching only. Source annotations and focus have independent clocks.
const clamp = (x) => Math.min(1, Math.max(0, x));
const ease = (x) => {
  x = clamp(x);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
exports.containRect = (sourceWidth, sourceHeight, width, height) => {
  if (
    ![sourceWidth, sourceHeight, width, height].every(
      (x) => Number.isFinite(x) && x > 0,
    )
  )
    throw Error("Use actual positive source/stage dimensions");
  const scale = Math.min(width / sourceWidth, height / sourceHeight);
  return {
    x: (width - sourceWidth * scale) / 2,
    y: (height - sourceHeight * scale) / 2,
    width: sourceWidth * scale,
    height: sourceHeight * scale,
    scale,
  };
};
exports.coverUpPose = (elapsedMs, durationMs, height, first = false) => {
  const t = clamp(elapsedMs / Math.max(1, durationMs)),
    q = ease(t),
    p = first ? 0.22 + 0.78 * q : q;
  return {
    progress: p,
    complete: t >= 1,
    incomingClipTop: (1 - p) * height,
    incomingY: (1 - p) * height * 0.25,
    previousClipBottom: p * height,
    previousY: -p * height * 0.075,
    previousScale: 1 - p * 0.055,
  };
};
exports.isImageSwitch = (previous, current) =>
  previous?.kind === "image" &&
  current?.kind === "image" &&
  previous.asset !== current.asset;
