export type NormalizedRect = {
  x: number;
  y: number;
  width: number;
  height: number;
};

/**
 * Returns the actual image rectangle when an image is rendered with
 * object-fit: contain inside a normalized 1 x 1 container.
 */
export const normalizedContainRect = (
  imageWidth: number,
  imageHeight: number,
  containerWidth: number,
  containerHeight: number,
): NormalizedRect => {
  if (
    !(imageWidth > 0) ||
    !(imageHeight > 0) ||
    !(containerWidth > 0) ||
    !(containerHeight > 0)
  ) {
    return { x: 0, y: 0, width: 1, height: 1 };
  }

  const scale = Math.min(
    containerWidth / imageWidth,
    containerHeight / imageHeight,
  );
  const width = (imageWidth * scale) / containerWidth;
  const height = (imageHeight * scale) / containerHeight;
  return {
    x: (1 - width) / 2,
    y: (1 - height) / 2,
    width,
    height,
  };
};

/**
 * Maps a normalized rectangle in the source image into the displayed
 * object-fit: contain rectangle. Coordinates are intentionally kept
 * normalized so the result remains correct at every Remotion resolution.
 */
export const mapSourceRectToContain = (
  sourceRect: NormalizedRect,
  imageWidth: number,
  imageHeight: number,
  containerWidth: number,
  containerHeight: number,
): NormalizedRect => {
  const imageRect = normalizedContainRect(
    imageWidth,
    imageHeight,
    containerWidth,
    containerHeight,
  );
  return {
    x: imageRect.x + sourceRect.x * imageRect.width,
    y: imageRect.y + sourceRect.y * imageRect.height,
    width: sourceRect.width * imageRect.width,
    height: sourceRect.height * imageRect.height,
  };
};

export const hasImageDimensions = (
  imageWidth: number | undefined,
  imageHeight: number | undefined,
): boolean =>
  imageWidth != null &&
  imageHeight != null &&
  Number.isFinite(imageWidth) &&
  Number.isFinite(imageHeight) &&
  imageWidth > 0 &&
  imageHeight > 0;

/** Reject invalid coordinates instead of clamping a wrong mark onto evidence. */
export const safeSourceRect = (rect: NormalizedRect): boolean =>
  [rect.x, rect.y, rect.width, rect.height].every(Number.isFinite) &&
  rect.x >= 0 &&
  rect.y >= 0 &&
  rect.width > 0 &&
  rect.height > 0 &&
  rect.x + rect.width <= 1 &&
  rect.y + rect.height <= 1;
