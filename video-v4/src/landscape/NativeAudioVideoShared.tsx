import React from 'react';
import {Definitions, Type, blue, grey, ink, mix, ramp, ease} from './studio/Kit';
import {cueProgress} from './mechanism-motion';

export {Definitions, Type, blue, grey, ink, mix, ramp, ease, cueProgress};

export const AV = {
  ink: '#142641',
  muted: '#566780',
  blue: '#1266ed',
  blueSoft: '#e6f0ff',
  blueMid: '#4c94ff',
  teal: '#0f8a7e',
  tealSoft: '#daf5ee',
  tealBright: '#29c4b0',
  amber: '#d97706',
  amberSoft: '#fef3c7',
  amberBright: '#f59e0b',
  red: '#d9483b',
  redSoft: '#fee7e4',
  redBright: '#f26a5b',
  dark: '#101b2d',
  darkBar: '#1a2840',
  darkBorder: '#314563',
  darkGrid: '#223554',
  darkText: '#e7f0ff',
  darkMuted: '#8ca2c4',
  line: '#c7d5e8',
  panelLight: '#f8fbff',
} as const;

export type MotionCue = {at: number; beatId: string};
export type AvSceneProps = {time: number; motionCues: MotionCue[]};

export function cueAt(cues: MotionCue[], beatId: string, fallback = 9999): number {
  const found = cues.find((c) => c.beatId === beatId);
  return found ? found.at : fallback;
}

export function cue(t: number, cues: MotionCue[], beatId: string, duration = 0.65): number {
  return cueProgress(t, cueAt(cues, beatId), duration);
}

/** Cup horizontal displacement in pixels at a given second inside the 4.0s clip. */
export function cupNudgePx(clipSec: number, maxPx = 20): number {
  if (clipSec <= 1.56 || clipSec >= 1.94) return 0;
  const u = (clipSec - 1.56) / (1.94 - 1.56);
  return Math.sin(Math.PI * u) * maxPx;
}

export const AvDefs: React.FC = () => (
  <defs>
    <linearGradient id="av-pane" x1="0" y1="0" x2="0" y2="1">
      <stop stopColor="#ffffff" />
      <stop offset="1" stopColor="#f5f9ff" />
    </linearGradient>
    <linearGradient id="av-blue-grad" x1="0" y1="0" x2="1" y2="1">
      <stop stopColor="#3fa6ff" />
      <stop offset="1" stopColor="#1266ed" />
    </linearGradient>
    <linearGradient id="av-teal-grad" x1="0" y1="0" x2="1" y2="1">
      <stop stopColor="#29c4b0" />
      <stop offset="1" stopColor="#0f8a7e" />
    </linearGradient>
    <linearGradient id="av-desk-top" x1="0" y1="0" x2="0" y2="1">
      <stop stopColor="#edf3fb" />
      <stop offset="1" stopColor="#dce7f5" />
    </linearGradient>
    <filter id="av-shadow" x="-12%" y="-12%" width="124%" height="132%" colorInterpolationFilters="sRGB">
      <feDropShadow dx="0" dy="10" stdDeviation="12" floodColor="#123364" floodOpacity=".14" />
    </filter>
    <filter id="av-soft-shadow" x="-12%" y="-12%" width="124%" height="132%" colorInterpolationFilters="sRGB">
      <feDropShadow dx="0" dy="5" stdDeviation="6" floodColor="#123364" floodOpacity=".11" />
    </filter>
    <marker id="av-arrow-blue" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M1 1 L11 6 L1 11 z" fill={AV.blue} />
    </marker>
    <marker id="av-arrow-teal" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M1 1 L11 6 L1 11 z" fill={AV.teal} />
    </marker>
    <marker id="av-arrow-amber" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M1 1 L11 6 L1 11 z" fill={AV.amber} />
    </marker>
    <marker id="av-arrow-red" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M1 1 L11 6 L1 11 z" fill={AV.red} />
    </marker>
    <marker id="av-arrow-muted" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M1 1 L11 6 L1 11 z" fill={AV.muted} />
    </marker>
  </defs>
);

export const MacPanel: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  dark?: boolean;
  badge?: string;
  badgeColor?: string;
  badgeBg?: string;
  opacity?: number;
  coverUnit?: string;
  noShadow?: boolean;
  children?: React.ReactNode;
}> = ({
  x, y, w, h, title, dark = false, badge, badgeColor = AV.blue, badgeBg = AV.blueSoft,
  opacity = 1, coverUnit, noShadow = false, children,
}) => (
  <g transform={`translate(${x} ${y})`} opacity={opacity} data-cover-unit={coverUnit}>
    <rect
      width={w} height={h} rx={24}
      fill={dark ? AV.dark : 'url(#av-pane)'}
      stroke={dark ? AV.darkBorder : AV.line}
      strokeWidth={1.6}
      filter={noShadow ? undefined : 'url(#av-shadow)'}
    />
    <path
      d={`M0 24 Q0 0 24 0 H${w - 24} Q${w} 0 ${w} 24 V54 H0 Z`}
      fill={dark ? AV.darkBar : '#f2f6fc'}
    />
    <line x1={0} y1={54} x2={w} y2={54} stroke={dark ? AV.darkBorder : '#dce4f0'} strokeWidth={1.5} />
    {['#ff6059', '#ffbd44', '#28c841'].map((c, i) => (
      <circle key={c} cx={28 + i * 24} cy={27} r={7.5} fill={c} />
    ))}
    <Type x={108} y={35} size={22} weight={680} color={dark ? AV.darkText : AV.ink}>{title}</Type>
    {badge && (
      <g transform={`translate(${w - 20} 11)`}>
        <rect x={-Math.max(118, badge.length * 16 + 30)} y={0} width={Math.max(118, badge.length * 16 + 30)} height={32} rx={16} fill={badgeBg} />
        <Type x={-Math.max(118, badge.length * 16 + 30) / 2} y={22} center size={18} weight={680} color={badgeColor}>{badge}</Type>
      </g>
    )}
    {children}
  </g>
);

export const Pill: React.FC<{
  x: number;
  y: number;
  w: number;
  h?: number;
  text: string;
  color?: string;
  bg?: string;
  stroke?: string;
  size?: number;
  opacity?: number;
}> = ({x, y, w, h = 42, text, color = AV.ink, bg = AV.blueSoft, stroke, size = 21, opacity = 1}) => (
  <g transform={`translate(${x} ${y})`} opacity={opacity}>
    <rect width={w} height={h} rx={h / 2} fill={bg} stroke={stroke ?? 'none'} strokeWidth={stroke ? 1.8 : 0} />
    <Type x={w / 2} y={h / 2 + size * 0.36} center size={size} weight={660} color={color}>{text}</Type>
  </g>
);

/**
 * Clean vector tabletop coffee cup scene used continuously across scenes 1, 3, 4, 5.
 * Renders inside an arbitrary local box (w x h) with consistent geometry and reference baseline.
 */
export const DeskCupFrame: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  clipSec: number;
  highlightMotion?: number;
  showTimeTag?: string;
  showGrid?: boolean;
  dimmed?: boolean;
  scaleNudge?: number;
}> = ({
  x, y, w, h, clipSec, highlightMotion = 0, showTimeTag, showGrid = false, dimmed = false, scaleNudge = 1,
}) => {
  const nudge = cupNudgePx(clipSec, 22 * scaleNudge);
  const cx = w * 0.5;
  const cy = h * 0.53;
  const s = Math.min(w / 320, h / 210);
  const tapIntensity = Math.max(0, 1 - Math.abs(clipSec - 1.78) / 0.22);
  const fingerReach = Math.max(0, Math.min(1, nudge / Math.max(1, 18 * scaleNudge)));

  return (
    <g transform={`translate(${x} ${y})`} opacity={dimmed ? 0.55 : 1}>
      <rect width={w} height={h} rx={16} fill="url(#av-desk-top)" stroke="#bfd0e6" strokeWidth={1.6} />
      {/* Subtle desk wood/grid reference line */}
      <line x1={18} y1={cy + 46 * s} x2={w - 18} y2={cy + 46 * s} stroke="#b6c8e0" strokeWidth={1.4} strokeDasharray="5 5" />
      {/* Fixed desk corner coaster/note reference */}
      <rect x={22 * s} y={22 * s} width={44 * s} height={32 * s} rx={6 * s} fill="#f7fbff" stroke="#b9c9df" strokeWidth={1.2} />
      <line x1={30 * s} y1={34 * s} x2={56 * s} y2={34 * s} stroke="#9eb4d1" strokeWidth={2 * s} strokeLinecap="round" />
      <line x1={30 * s} y1={43 * s} x2={48 * s} y2={43 * s} stroke="#b8c9e0" strokeWidth={2 * s} strokeLinecap="round" />

      {/* Fixed vertical baseline mark showing original cup center */}
      <line x1={cx} y1={cy - 58 * s} x2={cx} y2={cy + 62 * s} stroke={AV.blue} strokeOpacity={0.28} strokeWidth={1.6} strokeDasharray="4 4" />
      <circle cx={cx} cy={cy + 58 * s} r={3.5 * s} fill={AV.blue} opacity={0.45} />

      {/* Stylized hand / finger gently touching cup from left during 1.6s-1.9s */}
      {fingerReach > 0.02 && (
        <g transform={`translate(${cx - 88 * s + fingerReach * 34 * s + nudge * 0.4} ${cy + 6 * s})`} opacity={Math.min(1, fingerReach * 1.6)}>
          <rect x={-52 * s} y={-11 * s} width={58 * s} height={22 * s} rx={11 * s} fill="#f2c4a2" stroke="#c98b63" strokeWidth={1.6} />
          <circle cx={2 * s} cy={0} r={7 * s} fill="#fae1cc" />
        </g>
      )}

      {/* Coffee cup + handle + espresso + shadow */}
      <g transform={`translate(${cx + nudge * s} ${cy})`}>
        {/* Soft cast shadow */}
        <ellipse cx={6 * s} cy={42 * s} rx={44 * s} ry={12 * s} fill="#1b3459" opacity={0.14} />
        {/* Cup handle */}
        <path
          d={`M ${34 * s} ${-16 * s} C ${58 * s} ${-16 * s}, ${58 * s} ${20 * s}, ${34 * s} ${20 * s}`}
          fill="none" stroke="#ffffff" strokeWidth={9 * s} strokeLinecap="round"
        />
        <path
          d={`M ${34 * s} ${-16 * s} C ${58 * s} ${-16 * s}, ${58 * s} ${20 * s}, ${34 * s} ${20 * s}`}
          fill="none" stroke="#9ab0cf" strokeWidth={2.2 * s} strokeLinecap="round"
        />
        {/* Cup body */}
        <path
          d={`M ${-38 * s} ${-30 * s} L ${-32 * s} ${32 * s} Q 0 ${46 * s} ${32 * s} ${32 * s} L ${38 * s} ${-30 * s} Z`}
          fill="#ffffff" stroke="#859fc2" strokeWidth={2.2 * s}
        />
        {/* Subtle cup shading */}
        <path
          d={`M ${-28 * s} ${-18 * s} L ${-24 * s} ${26 * s} Q ${-10 * s} ${32 * s} ${-8 * s} ${26 * s} L ${-12 * s} ${-18 * s} Z`}
          fill="#e8f1fc" opacity={0.75}
        />
        {/* Cup rim */}
        <ellipse cx={0} cy={-30 * s} rx={38 * s} ry={13 * s} fill="#f6faff" stroke="#7c96ba" strokeWidth={2.2 * s} />
        {/* Coffee liquid */}
        <ellipse cx={0} cy={-29 * s} rx={31 * s} ry={9.2 * s} fill="#6b442a" />
        <ellipse cx={-6 * s} cy={-31 * s} rx={12 * s} ry={3.2 * s} fill="#9c6a47" opacity={0.65} />
        {/* Acoustic tap ripple at rim when nudged */}
        {tapIntensity > 0.05 && (
          <g transform={`translate(${-36 * s} ${-10 * s})`} opacity={tapIntensity}>
            <circle r={(12 + (1 - tapIntensity) * 18) * s} fill="none" stroke={AV.amberBright} strokeWidth={2.4} />
            <circle r={(6 + (1 - tapIntensity) * 10) * s} fill="none" stroke={AV.amber} strokeWidth={1.8} />
          </g>
        )}
      </g>

      {/* Motion highlight bracket around cup rim */}
      {highlightMotion > 0.02 && (
        <g opacity={highlightMotion}>
          <rect
            x={cx - 48 * s + nudge * s * 0.5} y={cy - 48 * s}
            width={110 * s} height={98 * s} rx={12 * s}
            fill="none" stroke={AV.amber} strokeWidth={2.6} strokeDasharray="6 4"
          />
          {nudge > 3 && (
            <line
              x1={cx} y1={cy - 54 * s} x2={cx + nudge * s + 12 * s} y2={cy - 54 * s}
              stroke={AV.amber} strokeWidth={3} markerEnd="url(#av-arrow-amber)"
            />
          )}
        </g>
      )}

      {/* Optional patch grid overlay */}
      {showGrid && (
        <g opacity={0.55}>
          {[1, 2, 3, 4, 5].map((i) => (
            <line key={`vg${i}`} x1={(w / 6) * i} y1={0} x2={(w / 6) * i} y2={h} stroke={AV.blue} strokeWidth={1} />
          ))}
          {[1, 2, 3].map((i) => (
            <line key={`hg${i}`} x1={0} y1={(h / 4) * i} x2={w} y2={(h / 4) * i} stroke={AV.blue} strokeWidth={1} />
          ))}
        </g>
      )}

      {showTimeTag && (() => {
        const tagW = Math.max(70, Math.ceil(showTimeTag.length * 10.6 + 22));
        return (
          <g transform={`translate(${w - tagW - 10} 10)`}>
            <rect width={tagW} height={26} rx={8} fill="#142641d8" />
            <Type x={tagW / 2} y={19} center size={15} weight={650} color="#ffffff" mono>{showTimeTag}</Type>
          </g>
        );
      })()}
    </g>
  );
};

/** Deterministic audio waveform bars representing “轻叹 + 行吧，没问题” across 0..4s */
export const AUDIO_ENVELOPE: number[] = [
  0.08, 0.14, 0.18, 0.16, 0.11, 0.06, 0.04, 0.05, // 0.0-0.7s: low-energy sigh
  0.04, 0.05, 0.36, 0.78, 0.88, 0.64, 0.42, 0.72, // 0.7-1.4s: "行吧"
  0.54, 0.22, 0.08, 0.06, 0.46, 0.12, 0.07, 0.06, // 1.4-2.1s: pause + 1.8s faint cup tap spike!
  0.48, 0.82, 0.76, 0.58, 0.68, 0.72, 0.52, 0.48, // 2.1-3.0s: "没问"
  0.42, 0.34, 0.28, 0.22, 0.16, 0.11, 0.07, 0.05, // 3.0-4.0s: "题" falling tail
];

export const WaveformStrip: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  playSec?: number;
  highlightSigh?: number;
  highlightTap?: number;
  highlightTail?: number;
  dark?: boolean;
}> = ({x, y, w, h, playSec = 4, highlightSigh = 0, highlightTap = 0, highlightTail = 0, dark = false}) => {
  const n = AUDIO_ENVELOPE.length;
  const barW = w / n;
  const midY = h / 2;
  const playX = Math.max(0, Math.min(w, (playSec / 4) * w));

  return (
    <g transform={`translate(${x} ${y})`}>
      <rect width={w} height={h} rx={12} fill={dark ? '#0b1424' : '#eef4fc'} stroke={dark ? AV.darkBorder : '#cfdcef'} strokeWidth={1.3} />
      {highlightSigh > 0.02 && (
        <rect x={barW * 0.5} y={4} width={barW * 6.5} height={h - 8} rx={8} fill={AV.amberBright} opacity={0.22 * highlightSigh} stroke={AV.amber} strokeWidth={1.5} />
      )}
      {highlightTap > 0.02 && (
        <rect x={barW * 18.8} y={4} width={barW * 3.0} height={h - 8} rx={8} fill={AV.redBright} opacity={0.22 * highlightTap} stroke={AV.red} strokeWidth={1.5} />
      )}
      {highlightTail > 0.02 && (
        <rect x={barW * 31} y={4} width={barW * 8.2} height={h - 8} rx={8} fill={AV.amberBright} opacity={0.22 * highlightTail} stroke={AV.amber} strokeWidth={1.5} />
      )}
      {AUDIO_ENVELOPE.map((amp, i) => {
        const bx = i * barW + barW * 0.22;
        const bh = Math.max(6, amp * (h - 22));
        const active = bx <= playX;
        const isTap = i === 20;
        const isSigh = i >= 1 && i <= 5;
        const fill = isTap && highlightTap > 0.2
          ? AV.redBright
          : isSigh && highlightSigh > 0.2
            ? AV.amberBright
            : active
              ? (dark ? AV.tealBright : AV.blue)
              : (dark ? '#385073' : '#b7c8e0');
        return <rect key={i} x={bx} y={midY - bh / 2} width={Math.max(3, barW * 0.56)} height={bh} rx={2.5} fill={fill} />;
      })}
      {/* Live playhead */}
      <line x1={playX} y1={4} x2={playX} y2={h - 4} stroke={AV.redBright} strokeWidth={2.2} />
      <circle cx={playX} cy={6} r={4.5} fill={AV.redBright} />
    </g>
  );
};
