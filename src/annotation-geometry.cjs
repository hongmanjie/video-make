const style = require('../references/emphasis-style.json');

// Pixel coordinates after the source image has been mapped into its container.
// The rectangle describes the actual text row, never a guessed stroke position.
function underlineGeometry(rect) {
  const strokeWidth = Math.max(style.underlineMinStrokePx,
    Math.min(style.underlineMaxStrokePx, rect.height * style.underlineStrokeRatio));
  const gap = Math.max(style.underlineMinGapPx, rect.height * style.underlineGapRatio);
  return {x1: rect.x, x2: rect.x + rect.width,
    y: rect.y + rect.height + gap + strokeWidth / 2, strokeWidth};
}

module.exports = {emphasisStyle: style, underlineGeometry};
