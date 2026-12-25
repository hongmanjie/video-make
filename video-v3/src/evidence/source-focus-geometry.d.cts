export type PixelBounds = {
  x: number;
  y: number;
  width: number;
  height: number;
};
export type SourceFocusPlan = {
  id: string;
  previousId: string;
  startMs: number;
  durationMs: number;
  sourceAsset: string;
  sourceSha256: string;
  sourceWidth: number;
  sourceHeight: number;
  fromBounds: PixelBounds;
  toBounds: PixelBounds;
  preset: string;
  selectionEndProgress?: number;
  pointerRole?: string;
  translationOverlay?: import("./SourceTranslationOverlay").SourceOverlayTreatment;
};
export function sourceFocusGeometry(
  plan: SourceFocusPlan,
  width: number,
  height: number,
  progress: number,
): { scale: number; x: number; y: number; mask: PixelBounds };
export function sourceSelectionGeometry(
  plan: SourceFocusPlan,
  width: number,
  height: number,
  progress: number,
): {
  rect: PixelBounds;
  cursor: { x: number; y: number };
  pressed: boolean;
  opacity: number;
  draw: number;
  pressProgress: number;
} | null;
