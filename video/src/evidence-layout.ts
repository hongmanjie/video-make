import layout from "./visual-layout.json";

export const evidenceFit = (width: number, height: number) => {
  const imageWidth = width > 0 ? width : layout.evidenceContentWidth;
  const imageHeight = height > 0 ? height : layout.evidenceContentHeight;
  const scale = Math.min(layout.evidenceContentWidth / imageWidth, layout.evidenceContentHeight / imageHeight);
  return {width: imageWidth * scale, height: imageHeight * scale, scale};
};
