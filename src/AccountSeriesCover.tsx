import React, {useEffect} from "react";
import {AbsoluteFill, Img, staticFile, useVideoConfig} from "remotion";
import {loadFont} from "@remotion/fonts";

const PIXEL_HEADER_FONT = "Account Cover Fusion Pixel";
const LANDSCAPE_TITLE_WIDTH = 630;
const LANDSCAPE_HEADER_WIDTH = 360;
let pixelFontStarted = false;
const loadPixelHeaderFont = () => {
  if (pixelFontStarted) return;
  pixelFontStarted = true;
  loadFont({family: PIXEL_HEADER_FONT,
    url: staticFile("fonts/fusion-pixel-12px-monospaced-zh_hans.otf.woff2"),
    format: "woff2", weight: "400", style: "normal", display: "block"});
};

/** Keep this implementation identical in video and video-v2. Each project owns
 * its runtime and assets; neither imports the other project's episode data. */
export type AccountCoverIcon = {
  asset: string;
  assetKind?: "official-logo";
  label?: string;
  sourceUrl?: string;
};
export type AccountCoverData = {
  date: string;
  titleLine1: string;
  titleLine2: string;
  icons?: readonly AccountCoverIcon[];
};
export type AccountCoverVariant = "landscape" | "portrait" | "bilibili-4x3";

export const accountCoverTitleSize = (text: string, landscape: boolean, fourThree = false) => {
  const units = [...text].reduce(
    (sum, char) => sum + (/[^\x00-\xff]/.test(char) ? 1 : /[MW@]/.test(char) ? 0.92 : 0.65),
    0,
  );
  if (!text.trim() || units > 7.9) {
    throw new Error("Shorten the cover headline: each line must fit large type in both sizes.");
  }
  return Math.min(fourThree ? 144 : landscape ? 112 : 156, Math.floor((fourThree ? 1104 : landscape ? LANDSCAPE_TITLE_WIDTH : 936) / Math.max(1, units)));
};

const dailyDate = (value: string) => {
  const match = /^(\d{4})[.-](\d{2})[.-](\d{2})$/.exec(value);
  if (!match) throw new Error("The daily cover needs the actual episode date, YYYY.MM.DD.");
  return `${match[1]}.${match[2]}.${match[3]}`;
};

export const AccountSeriesCover: React.FC<{
  variant: AccountCoverVariant;
  seriesKind: "daily" | "topic";
  data: AccountCoverData;
  titleFontFamily: string;
  canvasWidth?: number;
}> = ({variant, seriesKind, data, titleFontFamily, canvasWidth: givenWidth}) => {
  const {width} = useVideoConfig();
  useEffect(loadPixelHeaderFont, []);
  const landscape = variant === "landscape";
  const fourThree = variant === "bilibili-4x3";
  const daily = seriesKind === "daily";
  const icons = data.icons ?? [];
  if (icons.length < 1 || icons.length > 2 || icons.some((icon) => icon.assetKind !== "official-logo")) {
    throw new Error("This cover requires one or two related manufacturers' original official Logos.");
  }
  const titleSize = Math.min(
    accountCoverTitleSize(data.titleLine1, landscape, fourThree),
    accountCoverTitleSize(data.titleLine2, landscape, fourThree),
  );
  const ink = daily ? "#132d4e" : "#f8f7ff";
  const accent = daily ? "#1865aa" : "#c6a3ff";
  const frame = daily ? "#70a9db" : "#8866cd";
  const iconSize = fourThree ? (icons.length === 1 ? 244 : 220) : landscape ? (icons.length === 1 ? 200 : 180) : (icons.length === 1 ? 400 : 356);
  const gap = fourThree ? 80 : landscape ? 64 : 88;
  const canvasWidth = givenWidth ?? width;
  const rowWidth = icons.length * iconSize + (icons.length - 1) * gap;
  const titleTop = fourThree ? 242 : landscape ? 150 : 284;
  const titleGap = landscape ? 12 : 20;
  const headerSize = landscape ? 72 : 84;
  const headerTop = landscape ? titleTop + Math.round((titleSize * 1.12 - headerSize * 1.2) / 2) : 96;
  const dividerTop = Math.round(titleTop + titleSize * 2.24 + titleGap + (landscape ? 24 : 30));
  return (
    <AbsoluteFill style={{
      overflow: "hidden",
      background: daily ? "#d7e9fa" : "radial-gradient(ellipse at 86% 16%, rgba(131, 91, 199, .20), transparent 54%), linear-gradient(145deg, #0d1631 0%, #181632 60%, #271942 100%)",
      color: ink,
    }}>
      <div style={{position: "absolute", left: 0, top: 0, bottom: 0, width: landscape ? 10 : 14, background: frame}} />
      <div style={{position: "absolute", left: 0, top: 0, right: 0, height: landscape ? 10 : 14, background: frame}} />
      <div data-cover-header style={{
        position: "absolute", left: fourThree ? 88 : landscape ? canvasWidth - LANDSCAPE_HEADER_WIDTH - 66 : 66, top: headerTop,
        width: fourThree ? 1104 : landscape ? LANDSCAPE_HEADER_WIDTH : 948,
        fontFamily: PIXEL_HEADER_FONT, fontSize: headerSize,
        fontWeight: 400, lineHeight: 1.2, letterSpacing: 0,
        color: accent, whiteSpace: "nowrap",
        textShadow: `2px 2px 0 ${daily ? "rgba(24, 101, 170, .15)" : "rgba(198, 163, 255, .16)"}`,
      }}>{daily ? dailyDate(data.date) : "AI 热点"}</div>
      <div style={{
        position: "absolute", left: fourThree ? 88 : 66, top: titleTop,
        width: fourThree ? 1104 : landscape ? LANDSCAPE_TITLE_WIDTH : 948, fontFamily: titleFontFamily,
        fontSize: titleSize, fontWeight: 400, lineHeight: 1.12, letterSpacing: -2,
      }}>
        <div data-cover-title style={{whiteSpace: "nowrap"}}>{data.titleLine1}</div>
        <div data-cover-title style={{whiteSpace: "nowrap", color: accent, marginTop: titleGap}}>{data.titleLine2}</div>
      </div>
      <div data-cover-divider style={{position: "absolute", left: fourThree ? 88 : 66, top: dividerTop,
        width: landscape ? 144 : 168, height: landscape ? 8 : 10,
        borderRadius: 999, background: accent, opacity: .8}} />
      {icons.map((icon, index) => (
        <div key={`${icon.asset}-${index}`} data-cover-icon style={{
          position: "absolute", left: (canvasWidth - rowWidth) / 2 + index * (iconSize + gap),
          top: fourThree ? (icons.length === 1 ? 666 : 680) : landscape ? (icons.length === 1 ? 462 : 482) : (icons.length === 1 ? 772 : 816),
          width: iconSize, height: iconSize, boxSizing: "border-box",
          padding: fourThree ? (icons.length === 1 ? 40 : 34) : landscape ? (icons.length === 1 ? 34 : 28) : (icons.length === 1 ? 54 : 46),
          borderRadius: fourThree ? 36 : landscape ? 30 : 48,
          background: daily ? "rgba(255, 255, 255, .86)" : "#f7f3ff",
          border: `2px solid ${daily ? "#b5d2ed" : "#ab8ce2"}`,
          boxShadow: daily ? "0 10px 24px rgba(47, 95, 140, .10)" : "0 12px 28px rgba(3, 7, 24, .25)",
          display: "flex", alignItems: "center", justifyContent: "center",
        }}>
          <Img src={staticFile(icon.asset)} alt={icon.label ?? "厂商官方 Logo"}
            style={{width: "100%", height: "100%", objectFit: "contain"}} />
        </div>
      ))}
    </AbsoluteFill>
  );
};
