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
      ...(s.endMs === undefined ? {} : {endMs:s.endMs * factor}),
    })),
  };
};
exports.readmeCameraPose = (plan, sw, sh, width, height, elapsedMs, refined = false, centeredEvidence = false, edgeToEdge = false) => {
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
  const fullWindow = ['x-full-to-post-v1', 'full-image-to-subject-v1'].includes(plan.preset);
  const centeredFront = centeredEvidence && !fullWindow && plan.cameraMode === 'front';
  const refinePush = fullWindow && refined || centeredFront;
  const progress = (elapsedMs - plan.cameraStartMs) / plan.cameraDurationMs;
  const p=clamp(progress);
  const t = plan.openingPost ? p*(.32+p*(2.36-1.68*p)) :
    fullWindow || centeredFront ? smooth(progress) : cameraEase(progress);
  const maxScale = edgeToEdge ? 2.0 : 1.25;
  const fillW = edgeToEdge ? 1 : refinePush ? .98 : .96;
  const fillH = edgeToEdge ? 1 : refinePush ? .98 : .96;
  const fromScale = fullWindow
    ? Math.min(width * fillW / sw, height * fillH / sh, maxScale)
    : centeredFront ? Math.min(width / sw, height / sh, maxScale) : Math.min(width * .96 / sw, height * .82 / sh);
  const fitBounds = Math.min(
    width * (edgeToEdge ? 1 : refinePush ? .98 : .94) / b.width,
    height * (edgeToEdge ? 1 : refinePush ? .96 : fullWindow ? .90 : .74) / b.height,
    maxScale,
  );
  const toScale = fullWindow || centeredFront ? Math.max(fromScale, fitBounds) : fitBounds;
  const centerY = height * (fullWindow || centeredFront ? .5 : .47);
  const scale = refinePush ? fromScale * (toScale / fromScale) ** t : lerp(fromScale, toScale, t);
  const from = {
    x: (width - sw * fromScale) / 2,
    y: centerY - (sh * fromScale) / 2,
  };
  const to = {
    x: width / 2 - (b.x + b.width / 2) * toScale,
    y: centerY - (b.y + b.height / 2) * toScale,
  };
  const side = plan.side === "left" ? -1 : 1;
  const turn = fullWindow || plan.cameraMode === 'front' ? 0 : t;
  // Interpolate the source point under the center of the frame, then zoom
  // around that point. Sliding screen offsets alone can look like a crop.
  const centerX = lerp(sw / 2, b.x + b.width / 2, t);
  const sourceCenterY = lerp(sh / 2, b.y + b.height / 2, t);
  const x = refinePush ? width / 2 - centerX * scale : lerp(from.x, to.x, t);
  const y = refinePush ? centerY - sourceCenterY * scale : lerp(from.y, to.y, t);
  const origin = (position, extent, size) =>
    size <= extent ? (extent-size)/2 : Math.max(extent-size, Math.min(0, position));
  return {
    x: centeredFront ? origin(x, width, sw*scale) : x,
    y: centeredFront ? origin(y, height, sh*scale) : y,
    scale,
    rotateX: 3.5 * turn,
    rotateY: side * 9 * turn,
    rotateZ: side * 3.7 * turn,
    progress: t,
  };
};
exports.textDragState = (row, elapsedMs) => {
  const {bounds:b,startMs,durationMs}=row;
  const approach=smooth((elapsedMs-(startMs-340))/280);
  const progress=clamp((elapsedMs-startMs)/(durationMs*.66));
  const draw=smooth(progress);
  return {draw,pressed:elapsedMs>=startMs&&progress<1,opacity:approach,
    cursor:{x:b.x+b.width*draw+(1-approach)*55,y:b.y+b.height*.78+(1-approach)*70}};
};
exports.readmeSelectionState = (plan, elapsedMs, quickDrag=false) => {
  const active = plan.selections
    .map((s, i) => ({ ...s, index: i }))
    .filter((s) => elapsedMs >= s.startMs - (s.treatment==='lift' ? 0 : 340))
    .at(-1);
  if (!active || (active.endMs !== undefined && elapsedMs >= active.endMs)) return null;
  const b = active.bounds;
  if (quickDrag && (!active.treatment || active.treatment==='selection')) {
    const drag=exports.textDragState(active,elapsedMs);
    return {...drag,id:active.id,bounds:b,lift:0,liftElapsedMs:0,finished:elapsedMs>=active.startMs+active.durationMs};
  }
  const approach = smooth((elapsedMs - (active.startMs - 340)) / 280);
  const progress = clamp((elapsedMs - active.startMs) / active.durationMs);
  const isLift = active.treatment === 'lift';
  const combined = active.treatment === 'select-lift';
  const dragEnd = combined ? .56 : 1; // LIFT_FRACTION in scripts/text_selection.py.
  const drag = isLift ? 0 : smooth(progress/dragEnd);
  const lift = isLift ? smooth(progress) : combined ? smooth((progress-dragEnd)/(1-dragEnd)) : 0;
  return {
    id: active.id,
    bounds: b,
    draw: drag,
    lift,
    liftElapsedMs: Math.max(0, elapsedMs - active.startMs - (combined ? active.durationMs * dragEnd : 0)),
    pressed: !isLift && elapsedMs >= active.startMs && progress < dragEnd,
    cursor: {
      x: b.x + b.width * drag + (1 - approach) * 55,
      y: b.y + b.height * 0.78 + (1 - approach) * 70,
    },
    opacity: isLift ? 0 : approach*(1-lift),
    finished: progress >= 1,
  };
};
