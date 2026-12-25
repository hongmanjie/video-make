import React from "react";
import { interpolate, Easing } from "remotion";
import { SourceAnnotation } from "./types";
import { C } from "./style";

/** Coordinates remain in the untouched image, including during focus and switching. */
export const SourceMarks: React.FC<{
  annotations: SourceAnnotation[];
  elapsedMs: number;
  width: number;
  height: number;
  scale: number;
}> = ({ annotations, elapsedMs, width, height, scale }) => (
  <svg
    viewBox={`0 0 ${width} ${height}`}
    style={{
      position: "absolute",
      inset: 0,
      width,
      height,
      overflow: "visible",
      pointerEvents: "none",
    }}
  >
    {annotations.map((a) => {
      const p = interpolate(
        elapsedMs,
        [a.startMs, a.startMs + a.durationMs],
        [0, 1],
        {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.2, 0.75, 0.25, 1),
        },
      );
      const { x, y, width: w, height: h } = a.bounds,
        color = a.color ?? C.green,
        stroke = 3 / Math.max(0.05, scale);
      if (p <= 0) return null;
      const ring = `M ${x - 5} ${y + h * 0.28} C ${x - 8} ${y - 8} ${x + w * 0.85} ${y - 10} ${x + w + 6} ${y + 3} C ${x + w + 15} ${y + h * 0.8} ${x + w - 6} ${y + h + 8} ${x + w * 0.35} ${y + h + 7} C ${x - 10} ${y + h + 8} ${x - 10} ${y + h * 0.5} ${x - 5} ${y + h * 0.28}`;
      return (
        <g key={a.id} data-source-annotation={a.kind}>
          {a.kind === "marker" ? (
            <path
              d={`M ${x + 2} ${y + h * 0.68} Q ${x + w * 0.48} ${y + h * 0.5} ${x + w - 1} ${y + h * 0.68}`}
              fill="none"
              stroke={a.color ?? "#A9D26D"}
              strokeWidth={h * 0.9}
              strokeLinecap="round"
              opacity={0.43}
              pathLength={1}
              strokeDasharray="1"
              strokeDashoffset={1 - p}
            />
          ) : null}
          {a.kind === "ring" ? (
            <path
              d={ring}
              fill="none"
              stroke={color}
              strokeWidth={stroke}
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray="1"
              strokeDashoffset={1 - Math.max(0, (p - 0.16) / 0.84)}
            />
          ) : null}
          {a.kind === "underline" ? (
            <path
              d={`M ${x} ${y + h + 3} Q ${x + w * 0.5} ${y + h + 7} ${x + w} ${y + h + 2}`}
              fill="none"
              stroke={color}
              strokeWidth={stroke * 1.4}
              strokeLinecap="round"
              pathLength={1}
              strokeDasharray="1"
              strokeDashoffset={1 - p}
            />
          ) : null}
        </g>
      );
    })}
  </svg>
);
