import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/** Decorative glyphs, never source code or project evidence. Global frame only. */
export const DAILY_WAVE_PRESET = {
  version: "daily-blue-diffusion-v1",
  paper: "#EEF5FC",
  ink: "#608CAC",
  waveInk: ["#679BC4", "#4C9FC0", "#888EC7"],
  fontSizeAt1080: 17,
  rowPitchAt1080: 24,
  columnPitchAt1080: 10.8,
  cadenceMs: 2700,
  lifetimeMs: 4700,
  crestOpacity: 0.84,
  frontWidthAt1080: 64,
} as const;

const clamp = (n: number) => Math.min(1, Math.max(0, n));
const smooth = (a: number, b: number, n: number) => {
  const t = clamp((n - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const mod = (n: number, m: number) => ((n % m) + m) % m;
const alphabet = "·····················+················";
const hash = (n: number) => {
  n = Math.imul(n ^ (n >>> 16), 0x45d9f3b);
  n = Math.imul(n ^ (n >>> 16), 0x45d9f3b);
  return (n ^ (n >>> 16)) >>> 0;
};

type Props = { offsetMs?: number; strength?: number };

export const DailyWaveBackground: React.FC<Props> = ({
  offsetMs = 0,
  strength = 1,
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  const timeMs = (frame * 1000) / fps + offsetMs;
  const seconds = timeMs / 1000;
  const glyphColumns =
    Math.ceil(width / (DAILY_WAVE_PRESET.columnPitchAt1080 * unit)) + 1;
  const glyphRowCount =
    Math.ceil(height / (DAILY_WAVE_PRESET.rowPitchAt1080 * unit)) + 1;
  const glyphTick = Math.floor(seconds / 1.7);
  const glyphRows = useMemo(
    () =>
      Array.from({ length: glyphRowCount }, (_, row) =>
        Array.from({ length: glyphColumns }, (_, column) => {
          const seed = hash(row * 92821 + column * 68917 + 1171);
          if (seed % 13 < 3) return " ";
          // A sparse subset refreshes; there is no whole-screen flash or falling rain.
          const updated = seed % 23 === 0 ? hash(seed + glyphTick * 131) : seed;
          return alphabet[updated % alphabet.length];
        }).join(""),
      ),
    [glyphColumns, glyphRowCount, glyphTick],
  );
  const amount = Math.max(0, Math.min(1.35, strength));
  const landscape = width > height;
  const diagonal = Math.hypot(width, height);
  const id = `daily-wave-${width}-${height}`;
  const cell = 46 * unit;
  const columns = Math.ceil(width / cell);
  const rows = Math.ceil(height / cell);
  // Several broad, uneven fronts overlap, leaving a soft wake. No circle stroke,
  // vertical "code rain", CSS clock, randomness or per-cut restart is involved.
  const currentEvent = Math.floor(timeMs / DAILY_WAVE_PRESET.cadenceMs);
  const events = [currentEvent - 2, currentEvent - 1, currentEvent].map(
    (index) => {
      const age = timeMs - index * DAILY_WAVE_PRESET.cadenceMs;
      const p = age / DAILY_WAVE_PRESET.lifetimeMs;
      const site = mod(index, 4);
      const sites = landscape
        ? [
            [0.09, 0.75],
            [0.89, 0.24],
            [0.53, 1.13],
            [0.16, -0.12],
          ]
        : [
            [-0.08, 0.48],
            [1.08, 0.7],
            [0.5, 1.05],
            [0.25, -0.1],
          ];
      return {
        index,
        x: sites[site][0] * width,
        y: sites[site][1] * height,
        progress: p,
        radius: (0.04 + p * 1.08) * diagonal,
        envelope: smooth(0, 0.055, p) * (1 - smooth(0.71, 1, p)),
      };
    },
  );
  const masks = [0, 1, 2].map((channel) =>
    Array.from({ length: columns * rows }, (_, i) => {
      const x = (i % columns) * cell;
      const y = Math.floor(i / columns) * cell;
      let energy = 0;
      for (const event of events) {
        if (event.envelope <= 0) continue;
        const dx = x + cell / 2 - event.x;
        const dy = (y + cell / 2 - event.y) * 0.88;
        const angle = Math.atan2(dy, dx);
        const distance = Math.hypot(dx, dy);
        const distortion =
          Math.sin(angle * 3 + event.index * 1.7 + seconds * 0.3) * 88 * unit +
          Math.sin(angle * 5 - seconds * 0.38) * 49 * unit +
          Math.sin(x / (185 * unit) + y / (240 * unit) + seconds * 0.48) *
            38 *
            unit;
        const delta = distance + distortion - event.radius;
        const front = Math.exp(
          -((delta / (DAILY_WAVE_PRESET.frontWidthAt1080 * unit)) ** 2),
        );
        const wake = Math.exp(-(((delta + 99 * unit) / (105 * unit)) ** 2));
        // Green wake, teal body and a blue-green crest travel through the SAME
        // field. A point visibly changes hue as the wave arrives then recedes.
        const cool = smooth(0.13, 0.62, event.progress);
        const channels = [
          wake * 0.29 + front * (1 - cool) * 0.19,
          front * (0.82 - cool * 0.38),
          front * (0.16 + cool * 0.67),
        ];
        energy += channels[channel] * event.envelope;
      }
      // Quiet only behind the actual centered title, not the entire upper field.
      const ny = (y + cell / 2) / height;
      const nx = (x + cell / 2) / width;
      const titleX = Math.exp(-(((nx - 0.5) / (landscape ? 0.17 : 0.26)) ** 4));
      const titleY = Math.exp(
        -(((ny - (landscape ? 0.12 : 0.14)) / 0.105) ** 4),
      );
      const titleQuiet = 1 - 0.78 * titleX * titleY;
      const opacity =
        Math.min(DAILY_WAVE_PRESET.crestOpacity, energy * 1.02) *
        titleQuiet *
        amount;
      return opacity < 0.003 ? null : (
        <rect
          key={i}
          x={x}
          y={y}
          width={cell + 1}
          height={cell + 1}
          fill="white"
          opacity={opacity}
        />
      );
    }),
  );

  return (
    <AbsoluteFill
      data-background-preset={DAILY_WAVE_PRESET.version}
      data-rhythm-source="global-frame-geometric-diffusion"
      style={{
        overflow: "hidden",
        pointerEvents: "none",
        background: DAILY_WAVE_PRESET.paper,
      }}
    >
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 5% 60%, #C1DDEE42, transparent 62%), radial-gradient(ellipse at 98% 70%, #CCD4F529, transparent 60%), linear-gradient(155deg, #F5FAFF55, #E5EFFB11)",
        }}
      />
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ position: "absolute", inset: 0 }}
      >
        <defs>
          {[DAILY_WAVE_PRESET.ink, ...DAILY_WAVE_PRESET.waveInk].map(
            (ink, colorIndex) => (
              <pattern
                key={ink}
                id={`${id}-glyphs-${colorIndex}`}
                width={glyphColumns * DAILY_WAVE_PRESET.columnPitchAt1080 * unit}
                height={glyphRowCount * DAILY_WAVE_PRESET.rowPitchAt1080 * unit}
                patternUnits="userSpaceOnUse"
              >
                {glyphRows.map((text, row) => (
                  <text
                    key={row}
                    x={0}
                    y={(row * DAILY_WAVE_PRESET.rowPitchAt1080 + 18) * unit}
                    fontFamily="Consolas, ui-monospace, monospace"
                    fontSize={DAILY_WAVE_PRESET.fontSizeAt1080 * unit}
                    textLength={
                      glyphColumns * DAILY_WAVE_PRESET.columnPitchAt1080 * unit
                    }
                    lengthAdjust="spacingAndGlyphs"
                    xmlSpace="preserve"
                    fill={ink}
                  >
                    {text}
                  </text>
                ))}
              </pattern>
            ),
          )}
          <filter
            id={`${id}-soft`}
            x="-15%"
            y="-15%"
            width="130%"
            height="130%"
            colorInterpolationFilters="sRGB"
          >
            <feGaussianBlur stdDeviation={12 * unit} />
          </filter>
          {masks.map((cells, i) => (
            <mask
              key={i}
              id={`${id}-wave-${i}`}
              maskUnits="userSpaceOnUse"
              x={-cell}
              y={-cell}
              width={width + cell * 2}
              height={height + cell * 2}
              style={{ maskType: "alpha" }}
            >
              <g filter={`url(#${id}-soft)`}>{cells}</g>
            </mask>
          ))}
          <linearGradient id={`${id}-quiet`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="white" stopOpacity="0.3" />
            <stop
              offset={landscape ? "0.2" : "0.22"}
              stopColor="white"
              stopOpacity="0.3"
            />
            <stop
              offset={landscape ? "0.3" : "0.32"}
              stopColor="white"
              stopOpacity="1"
            />
            <stop offset="0.84" stopColor="white" stopOpacity="1" />
            <stop offset="1" stopColor="white" stopOpacity="0.55" />
          </linearGradient>
          <mask id={`${id}-base-mask`}>
            <rect width={width} height={height} fill={`url(#${id}-quiet)`} />
          </mask>
        </defs>
        <rect
          width={width}
          height={height}
          fill={`url(#${id}-glyphs-0)`}
          opacity={0.036 * amount}
          mask={`url(#${id}-base-mask)`}
        />
        {DAILY_WAVE_PRESET.waveInk.map((color, i) => (
          <rect
            key={color}
            width={width}
            height={height}
            fill={`url(#${id}-glyphs-${i + 1})`}
            mask={`url(#${id}-wave-${i})`}
          />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
