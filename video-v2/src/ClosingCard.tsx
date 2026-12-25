import React from "react";
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from "remotion";

export type ClosingCardData = {text: string; startMs: number; endMs: number; durationMs: number};

const FONT = '"V3 Display", "Smiley Sans Bundled", "Smiley Sans", sans-serif';

// The programme track has finished. A black field carries one white line, then the
// branded follow tail starts on the next frame. No captions, header or watermark.
export const ClosingCard: React.FC<{data?: ClosingCardData}> = ({data}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!data || !data.text) return null;
  const ms = frame / fps * 1000;
  if (ms < data.startMs - .001 || ms >= data.endMs - .001) return null;
  const local = (ms - data.startMs) / 1000;
  const appear = interpolate(local, [0, .5], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(.22, 1, .36, 1),
  });
  const lift = interpolate(local, [0, .9], [14, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(.22, 1, .36, 1),
  });
  return (
    <AbsoluteFill style={{backgroundColor: "#000000"}}>
      <AbsoluteFill style={{alignItems: "center", justifyContent: "center"}}>
        <div
          style={{
            fontFamily: FONT,
            fontSize: 92,
            fontWeight: 700,
            letterSpacing: 6,
            color: "#FFFFFF",
            opacity: appear,
            transform: `translateY(${lift}px)`,
            textShadow: "0 0 28px rgba(255,255,255,.16)",
          }}
        >
          {data.text}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
