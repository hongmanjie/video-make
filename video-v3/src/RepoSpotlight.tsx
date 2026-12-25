import React from "react";
import { Img, staticFile } from "remotion";
import { Media } from "./types";
import { repoSpotlightPose } from "./repo-spotlight.cjs";
import { SourcePointer } from "./evidence/SourcePointer";
import {
  SourceTranslationOverlay,
  SourceTranslationLabel,
} from "./evidence/SourceTranslationOverlay";
import { SourceMarks } from "./SourceMarks";

/** A selected piece of the real page lifts out. No reconstructed GitHub text or UI. */
export const RepoSpotlight: React.FC<{
  media: Media;
  width: number;
  height: number;
  elapsedMs: number;
}> = ({ media, width, height, elapsedMs }) => {
  const plan = media.repoSpotlight!,
    sw = media.imageWidth!,
    sh = media.imageHeight!,
    b = plan.bounds;
  const p = repoSpotlightPose(plan, sw, sh, width, height, elapsedMs);
  const turn = (factor = 1) =>
    `rotateX(${p.rotateX * factor}deg) rotateY(${p.rotateY * factor}deg) rotateZ(${p.rotateZ * factor}deg)`;
  const layer: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    transformOrigin: "50% 50%",
  };
  const pixels = (scale: number, left = 0, top = 0) => (
    <div
      style={{
        position: "absolute",
        left,
        top,
        width: sw,
        height: sh,
        scale,
        transformOrigin: "0 0",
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
      <SourceMarks
        annotations={media.annotations ?? []}
        elapsedMs={elapsedMs}
        width={sw}
        height={sh}
        scale={scale}
      />
    </div>
  );
  return (
    <div
      data-repo-intro="repo-select-lift-v1"
      style={{ position: "relative", width, height, perspective: 1800 }}
    >
      <div style={{ ...layer, transform: turn() }}>
        <div
          style={{
            position: "absolute",
            left: p.page.x,
            top: p.page.y,
            width: p.page.width,
            height: p.page.height,
            overflow: "hidden",
            borderRadius: 16,
            background: "white",
            boxShadow: "0 30px 62px #163D2D27",
            outline: "1px solid #A2B9AE",
          }}
        >
          {pixels(p.pageScale)}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: `rgba(21,39,34,${p.dim})`,
              backdropFilter:
                p.lift > 0 ? `blur(${p.lift * 1.1}px)` : undefined,
            }}
          />
          <SourceTranslationLabel treatment={media.translationOverlay} />
        </div>
        {p.selectionVisible ? (
          <svg
            width={width}
            height={height}
            style={{ ...layer, overflow: "visible" }}
          >
            <rect
              x={p.source.x}
              y={p.source.y}
              width={Math.max(1, p.source.width * p.drag)}
              height={Math.max(1, p.source.height * p.drag)}
              rx={7}
              fill="#54DFA830"
              stroke="white"
              strokeWidth={8}
            />
            <rect
              x={p.source.x}
              y={p.source.y}
              width={Math.max(1, p.source.width * p.drag)}
              height={Math.max(1, p.source.height * p.drag)}
              rx={7}
              fill="none"
              stroke="#168C68"
              strokeWidth={3.5}
            />
          </svg>
        ) : null}
      </div>
      {p.cardVisible ? (
        <div style={{ ...layer, transform: turn(p.cardRotation) }}>
          <div
            data-source-crop="repository-identity"
            style={{
              position: "absolute",
              left: p.card.x,
              top: p.card.y,
              width: p.card.width,
              height: p.card.height,
              borderRadius: 12,
              overflow: "hidden",
              background: "white",
              boxShadow: `0 ${14 + p.lift * 24}px ${30 + p.lift * 48}px #102D294A`,
              outline: "3px solid #168C68",
            }}
          >
            {pixels(p.cardScale, -b.x * p.cardScale, -b.y * p.cardScale)}
            <div
              style={{
                position: "absolute",
                inset: 0,
                boxShadow: "inset 0 0 0 3px #FFFFFF",
                borderRadius: 12,
              }}
            />
          </div>
          <svg
            width={width}
            height={height}
            style={{ ...layer, overflow: "visible" }}
          >
            {[
              [0, 0],
              [1, 0],
              [1, 1],
              [0, 1],
            ].map(([x, y], i) => (
              <rect
                key={i}
                x={p.card.x + x * p.card.width - 6}
                y={p.card.y + y * p.card.height - 6}
                width={12}
                height={12}
                rx={3}
                fill="white"
                stroke="#168C68"
                strokeWidth={3}
              />
            ))}
          </svg>
        </div>
      ) : null}
      {p.cursorOpacity > 0 ? (
        <div style={{ ...layer, transform: turn(p.cardRotation) }}>
          <svg
            width={width}
            height={height}
            style={{ ...layer, overflow: "visible", opacity: p.cursorOpacity }}
          >
            <SourcePointer
              x={p.cursor.x}
              y={p.cursor.y}
              width={width}
              height={height}
              pressed={p.pressed}
              pressProgress={p.drag}
            />
          </svg>
        </div>
      ) : null}
    </div>
  );
};
