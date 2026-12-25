import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Freeze, useVideoConfig } from "remotion";
import { CAPTION_FONT_FAMILY } from "./fonts";
import type { KeyPoint } from "./types";
import { RhythmicDots } from "./RhythmicDots";
import { PurpleCodeRhythm } from "./PurpleCodeRhythm";
import {Silk} from './Silk';
import {isWallpaper,MacWallpaper} from './MacWallpapers';

export const LayoutContext = React.createContext({
  enabled: false,
  annotationInspection: false,
  fixedEvidenceStage: false,
  phoneSafe: false,
  centeredPhone: false,
  paperEvidenceStage: false,
  continuousEvidence: false,
  unifiedTextDrag: false,
  edgeToEdgeMedia: false,
  safeReading: false,
});

// Explicit legacy routes remain available. New-episode defaults are set in create_episode.
export const Aurora: React.FC<{ motion?: string; offsetMs?: number; musicTimeMs?: number }> = ({motion, offsetMs, musicTimeMs}) => {
  const {fps} = useVideoConfig();
  if (isWallpaper(motion)) return <MacWallpaper name={motion}/>;
  if (motion === 'silk') return <Silk timeMs={musicTimeMs}/>;
  if (motion === 'purple-code-rhythm') return <PurpleCodeRhythm offsetMs={offsetMs} musicTimeMs={musicTimeMs} />;
  if (motion === 'rhythmic-dots') return musicTimeMs == null ? <RhythmicDots offsetMs={offsetMs} /> : <Freeze frame={Math.floor(musicTimeMs*fps/1000)}><RhythmicDots offsetMs={0} /></Freeze>;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#171024" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 12% 8%, #54357040, transparent 58%), radial-gradient(ellipse at 88% 72%, #38224c38, transparent 62%), linear-gradient(160deg, #21162f, #120d1d)",
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage:
            "radial-gradient(circle, rgba(189,166,222,.23) 1.4px, transparent 1.8px)",
          backgroundSize: "24px 24px",
          backgroundPosition: "12px 12px",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, transparent 38%, rgba(14,9,24,.18) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

export const NumberedPoints: React.FC<{
  points: KeyPoint[];
  cueId?: string;
  accent: string;
}> = ({ points, cueId, accent }) => {
  const [handle] = useState(() => delayRender("Measure numbered points with bundled font"));
  const [columns, setColumns] = useState<number | null>(null);
  const single = useRef<HTMLDivElement>(null);
  const double = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let cancelled = false;
    document.fonts.load(`900 36px "${CAPTION_FONT_FAMILY}"`).then(() => document.fonts.ready).then(() => {
      if (cancelled) return;
      const fits = (node: HTMLDivElement | null) => !!node && node.offsetHeight <= 432 && node.scrollWidth <= node.clientWidth;
      const chosen = fits(single.current) ? 1 : fits(double.current) ? 2 : null;
      if (chosen === null) {
        cancelRender(new Error("Numbered points exceed the readable 432px area. Shorten the summaries; do not shrink or clip text."));
        return;
      }
      setColumns(chosen);
    }).catch(cancelRender);
    return () => { cancelled = true; };
  }, [points]);
  useEffect(() => {
    if (columns !== null) continueRender(handle);
  }, [columns, handle]);
  const layout = (count: number, probe?: React.Ref<HTMLDivElement>) => <div
    ref={probe}
    data-key-points-columns={count}
    aria-hidden={!!probe}
    style={{
      position: "absolute",
      top: 1410,
      left: 64,
      right: 64,
      fontFamily: CAPTION_FONT_FAMILY,
      display: "grid",
      gridTemplateColumns: `repeat(${count}, minmax(0, 1fr))`,
      gap: "6px 24px",
      visibility: probe ? "hidden" : "visible",
    }}
  >
    {points.map((point, index) => {
      const active = !!cueId && point.cueIds.indexOf(cueId) >= 0;
      return (
        <div
          key={point.id}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 14,
            minWidth: 0,
            minHeight: points.length > 5 ? 50 : 72,
            padding: "2px 12px",
            boxSizing: "border-box",
            borderRadius: 12,
            background: active ? "#ffffff0d" : "transparent",
            borderLeft: `3px solid ${active ? accent : "transparent"}`,
          }}
        >
          <span
            style={{
              fontSize: 31,
              minWidth: 43,
              flexShrink: 0,
              color: active ? accent : "#8e9fbc",
              fontWeight: 800,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {index + 1}.
          </span>
          <span
            style={{
              fontSize: 36,
              fontWeight: 650,
              letterSpacing: -0.4,
              color: active ? "#ffffff" : "#b5c2d8",
              lineHeight: 1.3,
              minWidth: 0,
              overflowWrap: "anywhere",
              whiteSpace: "normal",
            }}
          >
            {point.text}
          </span>
        </div>
      );
    })}
  </div>;
  return <>{layout(1, single)}{layout(2, double)}{columns !== null ? layout(columns) : null}</>;
};
