// Kept independent of CDP so clipping failures can be tested without a browser.
export function completeModuleClip(measurement, documentSize, padding = 12) {
  if (measurement?.count !== 1) throw new Error('Selector must identify exactly one complete evidence module');
  if (!measurement.visible || measurement.width <= 0 || measurement.height <= 0) throw new Error('Evidence module is hidden or empty');
  if (measurement.clipped?.length) throw new Error(`Source content is already clipped: ${measurement.clipped.join('; ')}`);
  const x = Math.max(0, Math.floor(measurement.x - padding));
  const y = Math.max(0, Math.floor(measurement.y - padding));
  const right = Math.min(documentSize.width, Math.ceil(measurement.x + measurement.width + padding));
  const bottom = Math.min(documentSize.height, Math.ceil(measurement.y + measurement.height + padding));
  if (x > measurement.x || y > measurement.y || right < measurement.x + measurement.width - 0.5 || bottom < measurement.y + measurement.height - 0.5) {
    throw new Error('Evidence module extends beyond the captured document');
  }
  return {x, y, width: right - x, height: bottom - y, scale: 1};
}

export function checkRasterBudget(clip, dpr) {
  if (!Number.isFinite(dpr) || dpr < 2 || dpr > 4) throw new Error('Capture scale must be between 2 and 4; never enlarge a finished screenshot');
  const width = Math.round(clip.width * dpr);
  const height = Math.round(clip.height * dpr);
  if (width > 32766 || height > 32766 || width * height > 60_000_000) {
    throw new Error('Capture exceeds the native raster budget. Select one complete module; do not shrink the whole page.');
  }
}
