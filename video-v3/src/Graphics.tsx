import React from "react";
import { C } from "./style";
export const Symbol: React.FC<{
  kind: string;
  size?: number;
  color?: string;
}> = ({ kind, size = 80, color = C.green }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    fill="none"
    stroke={color}
    strokeWidth="4"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    {kind === "app" ? (
      <>
        <rect x="16" y="17" width="68" height="66" rx="13" />
        <path d="M16 35h68M28 26h1m8 0h1M33 50l-10 9 10 9m34-18 10 9-10 9M55 47l-10 25" />
      </>
    ) : kind === "agent" ? (
      <>
        <rect x="19" y="27" width="62" height="51" rx="16" />
        <path d="M50 13v14M12 45v18m76-18v18M36 61h28" />
        <circle cx="36" cy="45" r="3" />
        <circle cx="64" cy="45" r="3" />
      </>
    ) : kind === "layers" ? (
      <>
        <path d="M50 15L14 35l36 20 36-20-36-20ZM17 51l33 19 33-19M17 67l33 19 33-19" />
        <path d="M50 15v40" opacity=".4" />
      </>
    ) : kind === "compress" ? (
      <>
        <rect x="15" y="14" width="70" height="72" rx="15" />
        <path d="M29 27h42M29 37h42M29 63h42M29 73h42M35 45l15 10 15-10M50 43v12" />
      </>
    ) : kind === "tools" ? (
      <>
        <path d="M62 15a24 24 0 0 0-29 30L14 64a12 12 0 0 0 17 17l20-20a24 24 0 0 0 31-28L66 48 52 34l10-19Z" />
      </>
    ) : kind === "evidence" ? (
      <>
        <rect x="24" y="12" width="52" height="77" rx="9" />
        <path d="M36 30h28M36 43h28M36 56h14m-12 16 8 7 17-17" />
      </>
    ) : (
      <>
        <rect x="14" y="20" width="72" height="60" rx="14" />
        <path d="m31 49 13 13 25-27M29 89h42" />
      </>
    )}
  </svg>
);

export const ProjectEmblem: React.FC<{
  symbol: "layers" | "compress";
  size: number;
  progress?: number;
}> = ({ symbol, size, progress = 1 }) => (
  <div
    style={{
      width: size,
      height: size,
      display: "grid",
      placeItems: "center",
      position: "relative",
    }}
  >
    <div
      style={{
        position: "absolute",
        width: "72%",
        height: "72%",
        borderRadius: "28%",
        background: C.paperDeep,
        rotate: "-10deg",
        translate: `${-12 * progress}px ${12 * progress}px`,
        border: `2px solid ${C.line}`,
      }}
    />
    <div
      style={{
        position: "relative",
        width: "76%",
        height: "76%",
        borderRadius: "26%",
        display: "grid",
        placeItems: "center",
        background: C.white,
        border: `2px solid ${C.line}`,
        boxShadow: "0 24px 54px #173D2D18",
        rotate: "4deg",
      }}
    >
      <Symbol kind={symbol} size={size * 0.49} />
    </div>
    <span
      style={{
        position: "absolute",
        right: "4%",
        top: "10%",
        width: size * 0.16,
        height: size * 0.16,
        borderRadius: "50%",
        background: C.lime,
        border: `5px solid ${C.paper}`,
      }}
    />
  </div>
);
