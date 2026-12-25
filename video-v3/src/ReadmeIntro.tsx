import React from "react";
import { Img, staticFile } from "remotion";
import { Media } from "./types";
import { readmeCameraPose, readmeSelectionState } from "./readme-intro.cjs";
import { POINTER_STYLE } from "./evidence/source-pointer-style.cjs";
import { SourceTranslationOverlay } from "./evidence/SourceTranslationOverlay";
import { SourceMarks } from "./SourceMarks";

/** Whole-page camera choreography and horizontal text dragging. No ROI lift or box-focus. */
export const ReadmeIntro: React.FC<{
  media: Media;
  width: number;
  height: number;
  elapsedMs: number;
}> = ({ media, width, height, elapsedMs }) => {
  const plan = media.readmeIntro!,
    sw = media.imageWidth!,
    sh = media.imageHeight!;
  const p = readmeCameraPose(plan, sw, sh, width, height, elapsedMs),
    s = readmeSelectionState(plan, elapsedMs);
  const source = (selected = false) => (
    <div
      style={{
        position: "absolute",
        inset: 0,
        width: sw,
        height: sh,
        filter: selected
          ? "grayscale(1) invert(1) contrast(3) brightness(1.2)"
          : undefined,
      }}
    >
      <Img
        src={staticFile(media.asset)}
        style={{
          position: "absolute",
          inset: 0,
          width: sw,
          height: sh,
          maxWidth: "none",
        }}
      />
      <SourceTranslationOverlay
        treatment={media.translationOverlay}
        sourceWidth={sw}
        sourceHeight={sh}
      />
    </div>
  );
  const cursorScale = 70 / 36;
  return (
    <div
      data-readme-intro="readme-text-drag-v1"
      style={{ position: "relative", width, height, perspective: 1850 }}
    >
      <div
        data-camera-side={plan.side}
        style={{
          position: "absolute",
          inset: 0,
          transformOrigin: "50% 50%",
          transform: `rotateX(${p.rotateX}deg) rotateY(${p.rotateY}deg) rotateZ(${p.rotateZ}deg)`,
        }}
      >
        <div
          style={{
            position: "absolute",
            left: p.x,
            top: p.y,
            width: sw,
            height: sh,
            scale: p.scale,
            transformOrigin: "0 0",
            borderRadius: 20 / p.scale,
            background: "white",
            boxShadow: `0 ${28 / p.scale}px ${70 / p.scale}px #17443027`,
            outline: `${1 / p.scale}px solid #B1C7B4`,
            overflow: "hidden",
          }}
        >
          {source()}
          <SourceMarks
            annotations={media.annotations ?? []}
            elapsedMs={elapsedMs}
            width={sw}
            height={sh}
            scale={p.scale}
          />
          {s && s.draw > 0 ? (
            <div
              data-browser-text-selection={s.id}
              style={{
                position: "absolute",
                left: s.bounds.x,
                top: s.bounds.y,
                width: s.bounds.width * s.draw,
                height: s.bounds.height,
                overflow: "hidden",
                background: "#245DC7",
              }}
            >
              <div
                style={{
                  position: "absolute",
                  left: -s.bounds.x,
                  top: -s.bounds.y,
                  width: sw,
                  height: sh,
                  mixBlendMode: "screen",
                }}
              >
                {source(true)}
              </div>
            </div>
          ) : null}
        </div>
        {s ? (
          <svg
            width={width}
            height={height}
            data-text-drag-pressed={s.pressed}
            style={{
              position: "absolute",
              inset: 0,
              overflow: "visible",
              opacity: s.opacity,
            }}
          >
            <g
              transform={`translate(${p.x + s.cursor.x * p.scale} ${p.y + s.cursor.y * p.scale}) scale(${cursorScale})`}
            >
              <image
                href={POINTER_STYLE.assetDataUrl}
                x={-POINTER_STYLE.hotspotX}
                y={-POINTER_STYLE.hotspotY}
                width={POINTER_STYLE.imageWidth}
                height={POINTER_STYLE.imageHeight}
                style={{ filter: "drop-shadow(0 2px 3px #102A3450)" }}
              />
            </g>
          </svg>
        ) : null}
      </div>
    </div>
  );
};
