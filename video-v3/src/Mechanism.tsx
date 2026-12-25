import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Beat,
  Node,
  Project,
  MechanismVisual,
  MechanismVisualItem,
} from "./types";
import { FONT } from "./style";
import { Symbol } from "./Graphics";
import { FitLine } from "./TextLayout";

/**
 * Source-bound motion grammar: objects change structure and relationship, not
 * merely card colour. All timings derive from the Remotion frame. No decorative
 * source code, generated claims, audio rhythm or external project assumptions.
 */
const PALETTE = ["#60D9EC", "#F7BF64", "#AE95F3", "#66D9B0"];
const INK = "#F1F5FC";
const MUTED = "#A5B8D1";
const ease = Easing.bezier(0.18, 0.82, 0.2, 1);
type Point = { x: number; y: number };
type Rect = Point & { w: number; h: number };
type Progress = (start: number, end: number) => number;
type Item = MechanismVisualItem;
const clamp = (x: number) => Math.max(0, Math.min(1, x));
const mix = (a: number, b: number, p: number) => a + (b - a) * p;
const rect = (r: Rect): React.CSSProperties => ({
  position: "absolute",
  zIndex: 2,
  left: r.x,
  top: r.y,
  width: r.w,
  height: r.h,
  boxSizing: "border-box",
});
const move = (a: Rect, b: Rect, p: number): Rect => ({
  x: mix(a.x, b.x, p),
  y: mix(a.y, b.y, p),
  w: mix(a.w, b.w, p),
  h: mix(a.h, b.h, p),
});

/** A cable illuminates before a payload crosses it; no claim is added by a cable. */
const Beam: React.FC<{
  a: Point;
  b: Point;
  reveal: number;
  packet?: number;
  color?: string;
  vertical?: boolean;
  opacity?: number;
}> = ({ a, b, reveal, packet, color = PALETTE[0], vertical, opacity = 1 }) => {
  const middleX = (a.x + b.x) / 2,
    middleY = (a.y + b.y) / 2;
  const c1 = vertical ? { x: a.x, y: middleY } : { x: middleX, y: a.y };
  const c2 = vertical ? { x: b.x, y: middleY } : { x: middleX, y: b.y };
  const path = `M${a.x} ${a.y} C${c1.x} ${c1.y} ${c2.x} ${c2.y} ${b.x} ${b.y}`;
  const q = packet === undefined ? 0 : clamp(packet);
  const pos = {
    x:
      (1 - q) ** 3 * a.x +
      3 * (1 - q) ** 2 * q * c1.x +
      3 * (1 - q) * q * q * c2.x +
      q ** 3 * b.x,
    y:
      (1 - q) ** 3 * a.y +
      3 * (1 - q) ** 2 * q * c1.y +
      3 * (1 - q) * q * q * c2.y +
      q ** 3 * b.y,
  };
  return (
    <svg
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        zIndex: 0,
        overflow: "visible",
        opacity,
      }}
    >
      <path d={path} stroke="#263F5C" strokeWidth={2} fill="none" />
      <path
        d={path}
        stroke={color}
        opacity={0.12}
        strokeWidth={15}
        fill="none"
        pathLength={1}
        strokeDasharray="1"
        strokeDashoffset={1 - clamp(reveal)}
      />
      <path
        d={path}
        stroke={color}
        strokeWidth={2.6}
        fill="none"
        pathLength={1}
        strokeDasharray="1"
        strokeDashoffset={1 - clamp(reveal)}
      />
      {reveal > 0.98 ? <circle cx={b.x} cy={b.y} r={5} fill={color} /> : null}
      {q > 0 && q < 1 ? (
        <g>
          <circle cx={pos.x} cy={pos.y} r={21} fill={color} opacity={0.12} />
          <rect
            x={pos.x - 10}
            y={pos.y - 6}
            width={20}
            height={12}
            rx={4}
            fill={color}
          />
          <circle cx={pos.x} cy={pos.y} r={3} fill="white" />
        </g>
      ) : null}
    </svg>
  );
};

const StageLabel: React.FC<{
  text?: string;
  width: number;
  opacity: number;
}> = ({ text, width, opacity }) =>
  text ? (
    <div
      data-layout-text="mechanism-stage-label"
      style={{
        position: "absolute",
        top: 28,
        left: 36,
        width: width - 72,
        color: MUTED,
        fontSize: 25,
        fontWeight: 650,
        lineHeight: 1.35,
        textAlign: "center",
        opacity,
      }}
    >
      {text}
    </div>
  ) : null;

/** A physical plug-in object with a coloured spine and exposed connector pins. */
const Module: React.FC<{
  r: Rect;
  item: Item;
  color: string;
  opacity?: number;
  rotate?: number;
  docked?: number;
  index?: number;
}> = ({ r, item, color, opacity = 1, rotate = 0, docked = 1, index = 0 }) => {
  const compact = r.w < 310;
  return (
    <div
      data-layout-text="mechanism-module"
      data-source-ids={item.sourceIds.join(",")}
      style={{ ...rect(r), opacity, rotate: `${rotate}deg` }}
    >
      <svg
        width={r.w}
        height={r.h}
        style={{ position: "absolute", inset: 0, overflow: "visible" }}
      >
        <path
          d={`M16 0 H${r.w - 32} L${r.w} 30 V${r.h - 14} Q${r.w} ${r.h} ${r.w - 14} ${r.h} H16 Q0 ${r.h} 0 ${r.h - 16} V16 Q0 0 16 0 Z`}
          fill="#12243A"
          stroke={`${color}8C`}
          strokeWidth={1.6}
        />
        <path
          d={`M16 0 H${r.w - 32} L${r.w} 30`}
          fill="none"
          stroke={color}
          strokeWidth={3}
        />
        <rect
          x={0}
          y={22}
          width={5}
          height={r.h - 44}
          rx={2}
          fill={color}
          opacity={0.75}
        />
        {[0, 1, 2].map((i) => (
          <rect
            key={i}
            x={r.w - 58 + i * 12}
            y={r.h - 4}
            width={6}
            height={11}
            rx={2}
            fill={color}
            opacity={0.35 + 0.65 * docked}
          />
        ))}
        <circle cx={r.w - 20} cy={16} r={3.5} fill={color} opacity={docked} />
      </svg>
      <div
        style={{
          position: "absolute",
          inset: compact ? "22px 17px 15px 21px" : "21px 25px",
          display: "flex",
          alignItems: "center",
          gap: compact ? 12 : 19,
        }}
      >
        <div
          style={{
            flexShrink: 0,
            width: compact ? 38 : 50,
            display: "grid",
            placeItems: "center",
          }}
        >
          <Symbol
            kind={item.symbol ?? "tools"}
            size={compact ? 38 : 50}
            color={color}
          />
        </div>
        <div style={{ minWidth: 0 }}>
          <div
            style={{
              fontSize: compact ? 25 : 29,
              fontWeight: 800,
              lineHeight: 1.2,
              overflowWrap: "anywhere",
              color: INK,
            }}
          >
            {item.label}
          </div>
          {item.detail ? (
            <div
              style={{
                fontSize: compact ? 18 : 21,
                color: MUTED,
                lineHeight: 1.35,
                marginTop: 7,
                overflowWrap: "anywhere",
              }}
            >
              {item.detail}
            </div>
          ) : null}
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          right: 15,
          bottom: 12,
          fontSize: 10,
          color,
          opacity: 0.5,
          fontFamily: "Consolas,monospace",
        }}
      >
        {String(index + 1).padStart(2, "0")}
      </div>
    </div>
  );
};

/** Circular endpoint, not an architecture-specific icon. Label uses actual node. */
const Port: React.FC<{
  node: Node;
  x: number;
  y: number;
  radius: number;
  color: string;
  appear: number;
  core?: boolean;
  activation?: number;
}> = ({ node, x, y, radius, color, appear, core, activation = 0 }) => (
  <div
    data-source-ids={node.sourceIds.join(",")}
    style={{
      position: "absolute",
      left: x - radius,
      zIndex: 2,
      top: y - radius,
      width: radius * 2,
      height: radius * 2,
      opacity: appear,
      scale: mix(0.82, 1, appear),
    }}
  >
    <svg
      width={radius * 2}
      height={radius * 2}
      style={{ position: "absolute", inset: 0, overflow: "visible" }}
    >
      <circle
        cx={radius}
        cy={radius}
        r={radius - 2}
        fill="#10273D"
        stroke={`${color}73`}
        strokeWidth={1.5}
      />
      <circle
        cx={radius}
        cy={radius}
        r={radius - 12}
        fill="#0B1B2D"
        stroke={`${color}30`}
        strokeWidth={1}
      />
      <circle
        cx={radius}
        cy={radius}
        r={radius + 7}
        fill="none"
        stroke={color}
        strokeWidth={2.5}
        pathLength={1}
        strokeDasharray=".18 .07 .18 .07 .18 .07 .18 .07"
        opacity={0.25 + activation * 0.6}
      />
      {core ? (
        <g stroke={color} strokeWidth={3} opacity={0.75}>
          {[0, 1, 2, 3].map((i) => (
            <g key={i} transform={`rotate(${i * 90} ${radius} ${radius})`}>
              <path d={`M${radius - 24} 7 V0 H${radius + 24} V7`} />
              <path d={`M${radius - 8} 0 V-12 M${radius + 8} 0 V-12`} />
            </g>
          ))}
        </g>
      ) : null}
    </svg>
    <div
      style={{
        position: "absolute",
        inset: 0,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: core ? 12 : 9,
      }}
    >
      <Symbol kind={node.symbol} size={core ? 60 : 52} color={color} />
      <div style={{ fontWeight: 850, color: INK, textAlign: "center" }}>
        <FitLine
          text={node.title}
          width={radius * 2 - 16}
          fontSize={core ? 31 : 27}
          fontFamily={FONT}
          fontWeight={850}
          name="mechanism-port-title"
        />
      </div>
    </div>
    <div
      data-layout-text="mechanism-port-detail"
      style={{
        position: "absolute",
        top: radius * 2 + 18,
        left: -65,
        width: radius * 2 + 130,
        textAlign: "center",
        color: MUTED,
        fontSize: 21,
        lineHeight: 1.3,
      }}
    >
      {node.detail}
    </div>
  </div>
);

const Tag: React.FC<{
  x: number;
  y: number;
  text?: string;
  color?: string;
  opacity?: number;
}> = ({ x, y, text, color = PALETTE[0], opacity = 1 }) =>
  text ? (
    <div
      data-layout-text="mechanism-packet-label"
      style={{
        position: "absolute",
        left: x,
        top: y,
        zIndex: 3,
        translate: "-50% -50%",
        color,
        background: "#0B1B2DF2",
        border: `1px solid ${color}66`,
        padding: "9px 18px",
        borderRadius: 8,
        fontSize: 22,
        fontWeight: 650,
        whiteSpace: "nowrap",
        opacity,
      }}
    >
      {text}
    </div>
  ) : null;

const Unpack: React.FC<{
  input: Node;
  items: Item[];
  visual: MechanismVisual;
  wide: boolean;
  p: Progress;
}> = ({ input, items, visual, wide, p }) => {
  const list = items.slice(0, 3),
    shell: Rect = wide
      ? { x: 65, y: 165, w: 440, h: 290 }
      : { x: 160, y: 130, w: 580, h: 275 };
  const source = { x: shell.x + 30, y: shell.y + 90, w: shell.w - 60, h: 120 };
  const explode = p(0.12, 0.68),
    appear = p(0, 0.15);
  const dest = list.map((_, i) =>
    wide
      ? { x: 680, y: 120 + i * 158, w: 660, h: 126 }
      : { x: 75, y: 490 + i * 163, w: 750, h: 133 },
  );
  return (
    <>
      <StageLabel
        text={visual.stageLabel}
        width={wide ? 1440 : 900}
        opacity={appear}
      />
      <div
        data-source-ids={input.sourceIds.join(",")}
        style={{ ...rect(shell), opacity: appear }}
      >
        {[2, 1].map((i) => (
          <div
            key={i}
            style={{
              position: "absolute",
              inset: 0,
              translate: `${-i * 13 * explode}px ${i * 19 * explode}px`,
              rotate: `${-i * 3 * explode}deg`,
              border: "1px solid #2A4665",
              background: "#0B1B2D",
              borderRadius: 23,
            }}
          />
        ))}
        <div
          style={{
            position: "absolute",
            inset: 0,
            border: "1.6px solid #60D9EC90",
            background: "linear-gradient(150deg,#16374B,#101E31)",
            borderRadius: 23,
            overflow: "hidden",
          }}
        >
          <div
            style={{
              height: 38,
              borderBottom: "1px solid #60D9EC35",
              display: "flex",
              alignItems: "center",
              gap: 8,
              paddingLeft: 20,
            }}
          >
            {PALETTE.slice(0, 3).map((c) => (
              <span
                key={c}
                style={{ width: 8, height: 8, borderRadius: 5, background: c }}
              />
            ))}
          </div>
          <div
            style={{
              position: "absolute",
              left: 24,
              right: 24,
              top: 62,
              display: "flex",
              alignItems: "center",
              gap: 22,
            }}
          >
            <Symbol kind={input.symbol} size={74} color={PALETTE[0]} />
            <div
              data-layout-text="mechanism-program-label"
              style={{ minWidth: 0, flex: 1 }}
            >
              <div style={{ fontSize: 32, fontWeight: 850, color: INK }}>
                {input.title}
              </div>
              <div style={{ fontSize: 22, color: MUTED, marginTop: 9 }}>
                {input.detail}
              </div>
            </div>
          </div>
          <div
            style={{
              position: "absolute",
              left: 27,
              right: 27,
              bottom: 33,
              height: 54,
              display: "flex",
              gap: 14,
            }}
          >
            {PALETTE.slice(0, 3).map((c, i) => (
              <div
                key={c}
                style={{
                  flex: 1,
                  border: `1px solid ${c}65`,
                  borderRadius: 10,
                  background: `${c}12`,
                  opacity: 1 - explode * 0.75,
                }}
              >
                <svg width="100%" height="100%">
                  <path
                    d={`M20 27 H${62 + i * 16} M20 35 H${46 + i * 7}`}
                    stroke={c}
                    strokeWidth={3}
                  />
                </svg>
              </div>
            ))}
          </div>
          <div
            style={{
              position: "absolute",
              left: `${mix(5, 95, p(0.04, 0.4))}%`,
              top: 39,
              bottom: 0,
              width: 2,
              background: PALETTE[0],
              boxShadow: "0 0 25px 7px #60D9EC33",
              opacity: (1 - p(0.38, 0.62)) * 0.75,
            }}
          />
        </div>
      </div>
      {list.map((item, i) => {
        const u = p(0.13 + i * 0.06, 0.64 + i * 0.05),
          r = move({ ...source, y: source.y + i * 20 }, dest[i], u),
          color = PALETTE[i];
        return (
          <React.Fragment key={i}>
            <Beam
              a={{ x: shell.x + shell.w * 0.8, y: shell.y + shell.h - 15 }}
              b={{ x: dest[i].x + 25, y: dest[i].y + dest[i].h / 2 }}
              reveal={p(0.35 + i * 0.06, 0.74 + i * 0.05)}
              color={color}
              vertical={!wide}
              opacity={p(0.3, 0.5)}
            />
            <Module
              r={r}
              item={item}
              color={color}
              opacity={p(0.14 + i * 0.06, 0.29 + i * 0.06)}
              rotate={mix(-5 + i * 5, 0, u)}
              docked={u}
              index={i}
            />
          </React.Fragment>
        );
      })}
      <Tag
        x={wide ? 290 : 450}
        y={wide ? 550 : 1000}
        text={visual.packetLabel}
        opacity={p(0.72, 0.9)}
      />
    </>
  );
};

const Hub: React.FC<{
  input: Node;
  hub: Node;
  items: Item[];
  visual: MechanismVisual;
  wide: boolean;
  p: Progress;
}> = ({ input, hub, items, visual, wide, p }) => {
  const list = items.slice(0, 6),
    core = wide ? { x: 600, y: 310 } : { x: 450, y: 405 },
    agent = wide ? { x: 185, y: 310 } : { x: 450, y: 155 };
  const radius = wide ? 112 : 102;
  const dest = list.map((_, i) =>
    wide
      ? {
          x: 950 + (i % 2) * 225,
          y: 100 + Math.floor(i / 2) * 170,
          w: 205,
          h: 138,
        }
      : {
          x: 48 + (i % 2) * 436,
          y: 625 + Math.floor(i / 2) * 126,
          w: 368,
          h: 110,
        },
  );
  const gather = p(0.1, 0.58);
  return (
    <>
      <StageLabel
        text={visual.stageLabel}
        width={wide ? 1440 : 900}
        opacity={p(0, 0.12)}
      />
      <svg
        width={wide ? 1440 : 900}
        height={wide ? 640 : 1040}
        style={{ position: "absolute", inset: 0 }}
      >
        <circle
          cx={core.x}
          cy={core.y}
          r={radius + 32}
          fill="none"
          stroke="#25425D"
          strokeWidth={1.5}
          strokeDasharray="4 11"
        />
        <circle
          cx={core.x}
          cy={core.y}
          r={radius + 48}
          fill="none"
          stroke="#60D9EC"
          strokeWidth={2}
          pathLength={1}
          strokeDasharray=".15 .85"
          strokeDashoffset={mix(0.25, -0.15, gather)}
          opacity={0.6 * (1 - p(0.58, 0.76))}
        />
      </svg>
      {dest.map((r, i) => (
        <Beam
          key={i}
          a={{
            x: core.x + (wide ? radius : 0),
            y: core.y + (wide ? 0 : radius),
          }}
          b={{ x: wide ? r.x : r.x + r.w / 2, y: wide ? r.y + r.h / 2 : r.y }}
          color={PALETTE[i % 4]}
          reveal={p(0.48 + i * 0.025, 0.77 + i * 0.025)}
          packet={p(0.68 + i * 0.025, 0.91 + i * 0.018)}
          vertical={!wide}
          opacity={p(0.32, 0.5)}
        />
      ))}
      <Beam
        a={{ x: agent.x + (wide ? 83 : 0), y: agent.y + (wide ? 0 : 70) }}
        b={{ x: core.x - (wide ? radius : 0), y: core.y - (wide ? 0 : radius) }}
        reveal={p(0.58, 0.78)}
        packet={p(0.76, 0.96)}
        vertical={!wide}
        opacity={p(0.43, 0.6)}
      />
      <Port
        node={input}
        x={agent.x}
        y={agent.y}
        radius={wide ? 83 : 70}
        color={PALETTE[2]}
        appear={p(0.42, 0.64)}
        activation={p(0.65, 0.84)}
      />
      <Port
        node={hub}
        x={core.x}
        y={core.y}
        radius={radius}
        color={PALETTE[0]}
        core
        appear={p(0.24, 0.51)}
        activation={p(0.5, 0.85)}
      />
      {dest.map((r, i) => {
        const angle = (i / list.length) * Math.PI * 2 - 1.8;
        const origin = {
          x: core.x + Math.cos(angle) * (wide ? 280 : 225) - r.w / 2,
          y: core.y + Math.sin(angle) * (wide ? 190 : 195) - r.h / 2,
          w: r.w,
          h: r.h,
        };
        return (
          <Module
            key={i}
            r={move(origin, r, gather)}
            item={list[i]}
            color={PALETTE[i % 4]}
            opacity={p(i * 0.025, 0.12 + i * 0.025)}
            rotate={mix(i % 2 ? 5 : -5, 0, gather)}
            docked={p(0.58 + i * 0.025, 0.8 + i * 0.025)}
            index={i}
          />
        );
      })}
      <Tag
        x={wide ? 393 : 650}
        y={wide ? 267 : 280}
        text={visual.packetLabel}
        opacity={p(0.7, 0.88)}
      />
    </>
  );
};

const Evidence: React.FC<{
  input: Node;
  output: Node;
  items: Item[];
  visual: MechanismVisual;
  wide: boolean;
  p: Progress;
}> = ({ input, output, items, visual, wide, p }) => {
  const list = items.slice(0, 3),
    source = wide ? { x: 220, y: 295 } : { x: 450, y: 185 };
  const book: Rect = wide
    ? { x: 660, y: 110, w: 690, h: 465 }
    : { x: 85, y: 450, w: 730, h: 530 };
  const appear = p(0.12, 0.37);
  return (
    <>
      <StageLabel
        text={visual.stageLabel}
        width={wide ? 1440 : 900}
        opacity={p(0, 0.12)}
      />
      <Beam
        a={{ x: source.x + (wide ? 90 : 0), y: source.y + (wide ? 0 : 85) }}
        b={{
          x: wide ? book.x : book.x + book.w / 2,
          y: wide ? book.y + book.h / 2 : book.y,
        }}
        reveal={p(0.13, 0.48)}
        packet={p(0.26, 0.59)}
        vertical={!wide}
      />
      <Port
        node={input}
        {...source}
        radius={wide ? 93 : 82}
        color={PALETTE[1]}
        appear={p(0, 0.14)}
        activation={p(0.1, 0.5)}
      />
      <Tag
        x={wide ? 475 : 450}
        y={wide ? 230 : 365}
        text={visual.packetLabel}
        color={PALETTE[1]}
        opacity={p(0.15, 0.34)}
      />
      <div
        style={{
          ...rect(book),
          opacity: appear,
          translate: `0px ${mix(45, 0, appear)}px`,
          perspective: 1200,
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: "-11px -12px 12px 16px",
            border: "1px solid #40557A",
            background: "#17283E",
            borderRadius: 22,
            rotate: `${mix(7, 2, p(0.15, 0.6))}deg`,
          }}
        />
        <div
          data-layout-text="mechanism-evidence-book"
          data-source-ids={output.sourceIds.join(",")}
          style={{
            position: "absolute",
            inset: 0,
            borderRadius: 22,
            border: "1.5px solid #60D9EC85",
            background: "linear-gradient(125deg,#183449,#0E1D31 65%)",
            boxShadow: "0 22px 45px #00000035",
            padding: "26px 30px 20px 62px",
          }}
        >
          <div
            style={{
              position: "absolute",
              left: 29,
              top: 0,
              bottom: 0,
              width: 1,
              background: "#53698270",
            }}
          />
          {[0.22, 0.48, 0.74].map((y) => (
            <div
              key={y}
              style={{
                position: "absolute",
                left: -10,
                top: book.h * y,
                width: 44,
                height: 14,
                border: "3px solid #6F8DA5",
                background: "#0C192A",
                borderRadius: 10,
              }}
            />
          ))}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 17,
              fontSize: 32,
              fontWeight: 850,
              color: INK,
            }}
          >
            <Symbol kind={output.symbol} size={44} color={PALETTE[0]} />
            {output.title}
          </div>
          <div
            style={{
              fontSize: 20,
              color: MUTED,
              marginTop: 8,
              marginBottom: 18,
            }}
          >
            {output.detail}
          </div>
          {list.map((item, i) => {
            const arrive = p(0.3 + i * 0.12, 0.54 + i * 0.12),
              color = PALETTE[i];
            return (
              <div
                key={i}
                data-layout-text="mechanism-evidence-row"
                data-source-ids={item.sourceIds.join(",")}
                style={{
                  position: "relative",
                  display: "flex",
                  alignItems: "center",
                  gap: 19,
                  minHeight: wide ? 88 : 102,
                  marginBottom: 12,
                  padding: "10px 17px",
                  border: `1px solid ${color}55`,
                  borderRadius: 10,
                  background: `${color}0C`,
                  opacity: arrive,
                  translate: `${mix(-90, 0, arrive)}px 0px`,
                }}
              >
                <div
                  style={{
                    width: 45,
                    height: 53,
                    flexShrink: 0,
                    display: "grid",
                    placeItems: "center",
                    border: `1px solid ${color}99`,
                    background: "#15283C",
                    borderRadius: 5,
                    rotate: `${mix(-12, 0, arrive)}deg`,
                  }}
                >
                  <Symbol
                    kind={item.symbol ?? "evidence"}
                    size={35}
                    color={color}
                  />
                </div>
                <div>
                  <div style={{ fontSize: 28, fontWeight: 800, color: INK }}>
                    {item.label}
                  </div>
                  <div
                    style={{
                      fontSize: 21,
                      color: MUTED,
                      marginTop: 5,
                      lineHeight: 1.3,
                    }}
                  >
                    {item.detail}
                  </div>
                </div>
                <div
                  style={{
                    position: "absolute",
                    right: 0,
                    top: 14,
                    bottom: 14,
                    width: 3,
                    background: color,
                    opacity: arrive,
                  }}
                />
              </div>
            );
          })}
        </div>
      </div>
      {list.map((item, i) => {
        const fly = p(0.18 + i * 0.12, 0.4 + i * 0.12),
          color = PALETTE[i],
          end = { x: book.x + 35, y: book.y + 125 + i * (wide ? 100 : 114) };
        return (
          <div
            key={i}
            data-source-ids={item.sourceIds.join(",")}
            style={{
              position: "absolute",
              left: mix(source.x, end.x, fly) - 22,
              top: mix(source.y, end.y, fly) - 28,
              width: 44,
              height: 56,
              border: `2px solid ${color}`,
              background: "#13263C",
              borderRadius: 6,
              rotate: `${mix(-25, 8, fly)}deg`,
              scale: mix(0.6, 1, fly),
              opacity: fly > 0 && fly < 1 ? 1 : 0,
              boxShadow: `0 0 20px ${color}35`,
              display: "grid",
              placeItems: "center",
            }}
          >
            <Symbol kind={item.symbol ?? "evidence"} size={31} color={color} />
          </div>
        );
      })}
    </>
  );
};

const Resolve: React.FC<{
  input: Node;
  output: Node;
  items: Item[];
  visual: MechanismVisual;
  wide: boolean;
  p: Progress;
}> = ({ input, output, items, visual, wide, p }) => {
  const list = items.slice(0, 3),
    source = wide ? { x: 210, y: 310 } : { x: 450, y: 170 };
  const result: Rect = wide
    ? { x: 600, y: 140, w: 700, h: 205 }
    : { x: 125, y: 420, w: 650, h: 185 };
  const branches = list
    .slice(1)
    .map((_, i) =>
      wide
        ? { x: 590 + i * 380, y: 435, w: 350, h: 138 }
        : { x: 55 + i * 415, y: 805, w: 375, h: 140 },
    );
  const main = list[0];
  return (
    <>
      <StageLabel
        text={visual.stageLabel}
        width={wide ? 1440 : 900}
        opacity={p(0, 0.12)}
      />
      <Port
        node={input}
        {...source}
        radius={wide ? 94 : 80}
        color={PALETTE[2]}
        appear={p(0, 0.15)}
        activation={p(0.12, 0.5)}
      />
      <Beam
        a={{ x: source.x + (wide ? 94 : 0), y: source.y + (wide ? 0 : 80) }}
        b={{
          x: wide ? result.x : result.x + result.w / 2,
          y: wide ? result.y + result.h / 2 : result.y,
        }}
        reveal={p(0.14, 0.4)}
        packet={p(0.23, 0.5)}
        vertical={!wide}
        color={PALETTE[2]}
      />
      <Tag
        x={wide ? 420 : 450}
        y={wide ? 235 : 320}
        text={visual.packetLabel}
        color={PALETTE[2]}
        opacity={p(0.2, 0.4)}
      />
      <div
        data-layout-text="mechanism-result-document"
        data-source-ids={output.sourceIds.join(",")}
        style={{
          ...rect(result),
          opacity: p(0.25, 0.48),
          scale: mix(0.88, 1, p(0.25, 0.48)),
          border: "1.5px solid #60D9EC90",
          borderRadius: 16,
          background: "linear-gradient(130deg,#173B4D,#102237)",
          boxShadow: "0 15px 45px #00000038",
          padding: 25,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            right: -1,
            top: -1,
            width: 45,
            height: 45,
            background: "#60D9EC25",
            clipPath: "polygon(0 0,100% 100%,100% 0)",
          }}
        />
        <div style={{ display: "flex", gap: 20, alignItems: "center" }}>
          <Symbol kind={output.symbol} size={57} color={PALETTE[0]} />
          <div>
            <div style={{ fontSize: 32, fontWeight: 850, color: INK }}>
              {output.title}
            </div>
            <div style={{ fontSize: 21, color: MUTED, marginTop: 6 }}>
              {output.detail}
            </div>
          </div>
        </div>
        {main ? (
          <div
            data-source-ids={main.sourceIds.join(",")}
            style={{
              display: "flex",
              gap: 12,
              marginTop: 17,
              alignItems: "center",
              fontSize: 23,
              color: PALETTE[0],
              opacity: p(0.4, 0.6),
            }}
          >
            <span
              style={{
                width: 6,
                height: 6,
                borderRadius: 3,
                background: PALETTE[0],
              }}
            />
            {main.label}
            <span style={{ fontSize: 19, color: MUTED }}>· {main.detail}</span>
          </div>
        ) : null}
      </div>
      {branches.map((r, i) => {
        const color = PALETTE[i + 1],
          u = p(0.48 + i * 0.12, 0.73 + i * 0.12);
        return (
          <React.Fragment key={i}>
            <Beam
              a={{ x: result.x + result.w / 2, y: result.y + result.h }}
              b={{ x: r.x + r.w / 2, y: r.y }}
              reveal={p(0.46 + i * 0.1, 0.68 + i * 0.1)}
              packet={p(0.6 + i * 0.1, 0.85 + i * 0.08)}
              vertical
              color={color}
            />
            <Module
              r={{ ...r, y: r.y + mix(40, 0, u) }}
              item={list[i + 1]}
              color={color}
              opacity={u}
              index={i + 1}
              docked={p(0.68 + i * 0.08, 0.88 + i * 0.08)}
            />
          </React.Fragment>
        );
      })}
    </>
  );
};

const Dispatch: React.FC<{
  project: Project;
  beat: Beat;
  visual: MechanismVisual;
  wide: boolean;
  p: Progress;
}> = ({ project, beat, visual, wide, p }) => {
  const ids = [visual.input, visual.hub, visual.output].filter(
    (id): id is string => !!id,
  );
  const nodes = (ids.length ? ids : beat.nodes)
    .map((id) => project.mechanism.nodes.find((n) => n.id === id))
    .filter((n): n is Node => !!n)
    .slice(0, 3);
  const centres = nodes.map((_, i) =>
    wide ? { x: 230 + i * 485, y: 300 } : { x: 450, y: 175 + i * 340 },
  );
  return (
    <>
      <StageLabel
        text={visual.stageLabel}
        width={wide ? 1440 : 900}
        opacity={p(0, 0.12)}
      />
      {centres.slice(0, -1).map((a, i) => {
        const b = centres[i + 1];
        return (
          <React.Fragment key={i}>
            <Beam
              a={{ x: a.x + (wide ? 95 : 0), y: a.y + (wide ? 0 : 95) }}
              b={{ x: b.x - (wide ? 95 : 0), y: b.y - (wide ? 0 : 95) }}
              reveal={p(0.12 + i * 0.22, 0.38 + i * 0.22)}
              packet={p(0.26 + i * 0.23, 0.55 + i * 0.23)}
              vertical={!wide}
              color={PALETTE[i]}
            />
            <Beam
              a={{ x: b.x - (wide ? 95 : 0), y: b.y - (wide ? 0 : 95) }}
              b={{ x: a.x + (wide ? 95 : 0), y: a.y + (wide ? 0 : 95) }}
              reveal={p(0.6, 0.83)}
              packet={p(0.75, 0.96)}
              vertical={!wide}
              color={PALETTE[2]}
              opacity={0.5 * p(0.6, 0.75)}
            />
          </React.Fragment>
        );
      })}
      {nodes.map((n, i) => (
        <Port
          key={n.id}
          node={n}
          {...centres[i]}
          radius={95}
          color={PALETTE[i]}
          appear={p(i * 0.08, 0.16 + i * 0.08)}
          activation={p(0.25 + i * 0.2, 0.5 + i * 0.15)}
          core={i === 1}
        />
      ))}
      <Tag
        x={wide ? 470 : 650}
        y={wide ? 230 : 350}
        text={visual.packetLabel}
        opacity={p(0.15, 0.4)}
      />
    </>
  );
};

export const Mechanism: React.FC<{
  project: Project;
  beat: Beat;
  landscape: boolean;
  durationMs?: number;
}> = ({ project, beat, landscape, durationMs = 4000 }) => {
  const frame = useCurrentFrame(),
    { fps } = useVideoConfig(),
    visual = beat.visual ?? { mode: "dispatch" as const };
  const seconds =
    ((visual.timing?.revealMs ?? 650) +
      (visual.timing?.travelMs ?? 1900) +
      (visual.timing?.settleMs ?? 450)) /
    1000;
  const span = Math.min(
    seconds * fps,
    Math.max(1, ((durationMs * fps) / 1000) * 0.9),
  );
  const p: Progress = (a, b) =>
    interpolate(frame, [span * a, Math.max(span * a + 1, span * b)], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: ease,
    });
  const bind = (id: string | undefined, fallback: string | undefined) =>
    project.mechanism.nodes.find((n) => n.id === (id ?? fallback));
  const input = bind(visual.input, beat.nodes[0]),
    hub = bind(visual.hub, beat.nodes[1]),
    output = bind(visual.output, beat.nodes[beat.nodes.length - 1]);
  const items =
    visual.items ??
    (visual.members ?? beat.nodes)
      .map((id) => project.mechanism.nodes.find((n) => n.id === id))
      .filter((n): n is Node => !!n)
      .map((n) => ({
        label: n.title,
        detail: n.detail,
        symbol: n.symbol,
        sourceIds: n.sourceIds,
      }));
  const width = landscape ? 1440 : 900,
    height = landscape ? 640 : 1040,
    actualW = landscape ? 1560 : 920,
    actualH = landscape ? 690 : 1080,
    scale = Math.min(actualW / width, actualH / height);
  const common = { visual, wide: landscape, p };
  const content =
    visual.mode === "unpack" && input ? (
      <Unpack input={input} items={items} {...common} />
    ) : visual.mode === "hub" && input && hub ? (
      <Hub input={input} hub={hub} items={items} {...common} />
    ) : visual.mode === "evidence" && input && output ? (
      <Evidence input={input} output={output} items={items} {...common} />
    ) : visual.mode === "resolve" && input && output ? (
      <Resolve input={input} output={output} items={items} {...common} />
    ) : (
      <Dispatch project={project} beat={beat} {...common} />
    );
  return (
    <div
      data-mechanism-mode={visual.mode}
      data-mechanism-treatment="ink-lab-objects-v2"
      style={{
        position: "relative",
        width: actualW,
        height: actualH,
        flexShrink: 0,
        fontFamily: FONT,
        color: INK,
        borderRadius: 32,
        overflow: "hidden",
        background: "#091524",
        border: "1px solid #56728B60",
        boxShadow: "0 18px 38px #0A243E30",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 22% 29%,#17536F32,transparent 62%),radial-gradient(ellipse at 83% 76%,#694A8A24,transparent 55%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(#5D7D9E0D 1px,transparent 1px),linear-gradient(90deg,#5D7D9E0D 1px,transparent 1px)",
          backgroundSize: `${40 * scale}px ${40 * scale}px`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width,
          height,
          left: (actualW - width * scale) / 2,
          top: (actualH - height * scale) / 2,
          scale,
          transformOrigin: "top left",
        }}
      >
        {content}
      </div>
    </div>
  );
};
