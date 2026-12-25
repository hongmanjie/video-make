import { useMemo } from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { Caption as BaseCaption } from "@remotion/captions";
type Caption = BaseCaption & {lines?: string[]; fontSize?: number; layoutVersion?: number};
import layout from "./visual-layout.json";
import { captionsData } from "./episode-data";

const CAPTIONS = captionsData as Caption[];
const TEXT = "#fffdf7";
const BLUE = "#7dd3fc";
const PANEL = "#06101ff5";
const GOLD = "#ffd166";

const renderHighlightedCaption = (text: string) => {
  const pieces = text.split(/([A-Za-z][A-Za-z0-9._+\-/]*|\d+(?:[.,]\d+)?%?)/g);
  return pieces.map((piece, index) => {
    const highlighted = /^[A-Za-z]|^\d/.test(piece);
    return highlighted ? <span key={`${piece}-${index}`} style={{color: /^\d/.test(piece) ? GOLD : BLUE, fontWeight: 900}}>{piece}</span> : piece;
  });
};

const CaptionLine: React.FC<{ caption: Caption }> = ({ caption }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localMs = (frame / fps) * 1000 - caption.startMs;
  const progress = interpolate(localMs, [0, 180], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  return (
    <div
      style={{
        opacity: caption.layoutVersion === 2 ? 1 : progress,
        translate: caption.layoutVersion === 2 ? "0 0" : `0 ${interpolate(progress, [0, 1], [16, 0])}px`,
        boxSizing: "border-box",
        maxWidth: layout.contentWidth,
        padding: "19px 30px 21px",
        borderRadius: 22,
        backgroundColor: PANEL,
        border: "1px solid #ffffff33",
        color: TEXT,
        fontSize: caption.fontSize ?? 50,
        fontFamily: "Microsoft YaHei",
        fontWeight: 800,
        lineHeight: 1.22,
        letterSpacing: 0.35,
        textAlign: "center",
        boxShadow: "0 12px 38px #0000002e",
      }}
    >
      {caption.lines ? caption.lines.map((line, i) => <div key={i} style={{whiteSpace: "pre"}}>{renderHighlightedCaption(line)}</div>) : renderHighlightedCaption(caption.text)}
    </div>
  );
};

const findCaptionAt = (currentMs: number): Caption | null => {
  const active = CAPTIONS.find(
    (caption) => currentMs >= caption.startMs && currentMs < caption.endMs,
  );
  if (active) return active;

  // Keep the last aligned subtitle visible across a tiny frame-rounding gap.
  // This does not invent timing: it only closes an at-most-120ms hole between
  // two real aligned captions, preventing a silent subtitle band at a join.
  let previous: Caption | null = null;
  for (const caption of CAPTIONS) {
    if (caption.startMs > currentMs) break;
    previous = caption;
  }
  if (previous && currentMs >= previous.endMs && currentMs - previous.endMs <= 120) {
    return previous;
  }
  return null;
};

export const CaptionLayer: React.FC<{ show?: boolean }> = ({ show = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentMs = (frame / fps) * 1000;
  const activeCaption = useMemo(() => findCaptionAt(currentMs), [currentMs]);

  if (!show || !activeCaption) return null;

  return (
    <AbsoluteFill style={{ zIndex: 100, pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: layout.contentLeft, right: layout.captionRight, bottom: layout.captionBottom, display: "flex", justifyContent: "center", alignItems: "center" }}>
        <CaptionLine key={activeCaption.startMs} caption={activeCaption} />
      </div>
    </AbsoluteFill>
  );
};
