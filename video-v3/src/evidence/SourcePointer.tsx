import React from "react";
import { useVideoConfig } from "remotion";
import { POINTER_STYLE, pointerLayout } from "./source-pointer-style.cjs";

/** Codex browser cursor artwork; visual tip stays on the exact source coordinate. */
export const SourcePointer: React.FC<{
  x: number;
  y: number;
  width: number;
  height: number;
  pressed: boolean;
  pressProgress: number;
}> = ({ x, y, width, height, pressed, pressProgress }) => {
  const { width: outputWidth } = useVideoConfig();
  const layout = pointerLayout({ x, y, width, height, outputWidth, pressed });
  const radius = 18 + Math.max(0, Math.min(1, pressProgress)) * 7;
  // Video-only hold feedback. It does not move the pointer or selection coordinates.
  const haloX = Math.max(radius + 3, Math.min(width - radius - 3, x));
  const haloY = Math.max(radius + 3, Math.min(height - radius - 3, y));
  const glowFilter = `drop-shadow(0 0 ${POINTER_STYLE.glowNear / layout.scale}px rgba(51,156,255,.9)) drop-shadow(0 0 ${POINTER_STYLE.glowFar / layout.scale}px rgba(51,156,255,.48))`;
  return (
    <>
      {pressed ? (
        <g opacity={0.82}>
          <circle
            cx={haloX}
            cy={haloY}
            r={radius}
            fill={POINTER_STYLE.selectionFill}
            stroke="white"
            strokeWidth={5.5}
          />
          <circle
            cx={haloX}
            cy={haloY}
            r={radius}
            fill="none"
            stroke={POINTER_STYLE.glow}
            strokeWidth={2.5}
          />
        </g>
      ) : null}
      <g
        transform={`translate(${layout.x} ${layout.y}) scale(${layout.scale * layout.flipX} ${layout.scale * layout.flipY})`}
      >
        <image
          href={POINTER_STYLE.assetDataUrl}
          x={layout.imageX}
          y={layout.imageY}
          width={POINTER_STYLE.imageWidth}
          height={POINTER_STYLE.imageHeight}
          preserveAspectRatio="xMidYMid meet"
          style={{ filter: glowFilter }}
        />
      </g>
    </>
  );
};
