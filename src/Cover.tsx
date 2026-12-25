import React from "react";
import {AbsoluteFill, Img, staticFile} from "remotion";
import {coverData} from "./episode-data";
import {CAPTION_FONT_FAMILY, TITLE_FONT_FAMILY} from "./fonts";
import type {CoverData, CoverIcon} from "./types";
import {AccountSeriesCover} from "./AccountSeriesCover";

const COVER = coverData as CoverData;

// The layout follows the daily-news cover, while the base palette is
// deliberately different so the two series are recognizable at a glance.
const TOPIC_COVER_BASE =
  "radial-gradient(circle at 80% 20%, rgba(95, 76, 174, .32), transparent 34%), radial-gradient(circle at 20% 82%, rgba(28, 102, 143, .24), transparent 38%), linear-gradient(145deg, #0d1631 0%, #111936 55%, #211443 100%)";
const INK = "#f7f8ff";
const MUTED = "#c6d1ef";
const TOPIC_ACCENT = "#c6a3ff";
const TOPIC_ACCENT_DARK = "#7652c7";

const coverTitleFontSize = (text: string, landscape: boolean): number => {
  const units = Math.max(
    1,
    [...text].reduce(
      (sum, char) =>
        sum +
        (/[^\x00-\xff]/.test(char)
          ? 1
          : /[MW@]/.test(char)
            ? 0.92
            : 0.65),
      0,
    ),
  );
  const width = landscape ? 710 : 948;
  const maximum = landscape ? 112 : 156;
  // Keep long historical cover copy renderable while leaving short new copy
  // at genuinely large type. The release gate guides new copy to 4–6 units.
  return Math.max(70, Math.min(maximum, Math.floor(width / units)));
};

const readCoverIcons = (data: CoverData): CoverIcon[] => {
  const configured = Array.isArray(data.icons)
    ? data.icons.filter((icon) => Boolean(icon?.asset?.trim()))
    : [];
  if (configured.length > 0) return [...configured];

  // Historical episodes used one iconAsset field. Keep them renderable while
  // all newly created episodes use the shared 1–2 item icons array.
  return data.iconAsset?.trim()
    ? [
        {
          asset: data.iconAsset,
          label: data.iconAlt,
          sourceId: data.iconSourceId,
          sourceUrl: data.iconSourceUrl,
        },
      ]
    : [];
};

const CoverIconStrip: React.FC<{portrait: boolean; icons: CoverIcon[]}> = ({
  portrait,
  icons,
}) => {
  if (icons.length === 0) return null;
  if (icons.length > 2) {
    throw new Error("A cover supports at most two real topic images or icons.");
  }

  const size = portrait
    ? icons.length === 1
      ? 460
      : 365
    : icons.length === 1
      ? 290
      : 236;

  return (
    <>
      {icons.map((icon, index) => {
        const left = portrait
          ? icons.length === 1
            ? 310
            : 88 + index * 539
          : icons.length === 1
            ? 800
            : 792;
        const top = portrait
          ? 770
          : icons.length === 1
            ? 210
            : 124 + index * 270;

        return (
          <div
            key={`${icon.asset}-${index}`}
            data-cover-icon
            style={{
              position: "absolute",
              left,
              top,
              width: size,
              height: size,
              padding: portrait ? 24 : 18,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              borderRadius: portrait ? 34 : 26,
              background: "rgba(244, 240, 255, .96)",
              border: "3px solid rgba(198, 163, 255, .68)",
              boxShadow: "0 12px 0 rgba(2, 7, 24, .34)",
            }}
          >
            <Img
              src={staticFile(icon.asset)}
              alt={icon.label ?? "真实热点图"}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
              }}
            />
          </div>
        );
      })}
    </>
  );
};

const CoverHeader: React.FC<{portrait: boolean}> = ({portrait}) => (
  <div
    style={{
      position: "absolute",
      left: portrait ? 66 : 52,
      right: portrait ? 66 : 52,
      top: portrait ? 84 : 48,
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      color: INK,
      fontFamily: CAPTION_FONT_FAMILY,
      fontWeight: 900,
    }}
  >
    <div style={{display: "flex", alignItems: "center", gap: portrait ? 18 : 14}}>
      <span style={{fontSize: portrait ? 38 : 29, letterSpacing: 1}}>
        {COVER.brand}
      </span>
      <span
        style={{
          padding: portrait ? "8px 16px" : "5px 12px",
          borderRadius: 999,
          background: TOPIC_ACCENT_DARK,
          color: "#fff",
          fontSize: portrait ? 24 : 19,
          letterSpacing: 1,
        }}
      >
        单热点
      </span>
    </div>
    <span
      style={{
        fontSize: portrait ? 28 : 23,
        color: MUTED,
        fontWeight: 700,
      }}
    >
      {COVER.date}
    </span>
  </div>
);

const CoverBase: React.FC<{portrait: boolean}> = ({portrait}) => {
  const icons = readCoverIcons(COVER);
  const titleFontSize = Math.min(
    coverTitleFontSize(COVER.titleLine1, portrait === false),
    coverTitleFontSize(COVER.titleLine2, portrait === false),
  );

  return (
    <AbsoluteFill
      style={{
        overflow: "hidden",
        background: TOPIC_COVER_BASE,
        color: INK,
        fontFamily: CAPTION_FONT_FAMILY,
      }}
    >
      {/* The structure follows the daily-news cover; this deep indigo base
          makes the single-topic series visibly distinct at a glance. */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          bottom: 0,
          width: portrait ? 18 : 14,
          background: `linear-gradient(180deg, ${TOPIC_ACCENT_DARK}, ${TOPIC_ACCENT} 52%, #8d72cb)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 0,
          height: portrait ? 18 : 14,
          background: `linear-gradient(90deg, ${TOPIC_ACCENT_DARK}, ${TOPIC_ACCENT} 52%, #8d72cb)`,
        }}
      />

      <CoverHeader portrait={portrait} />

      <div
        style={{
          position: "absolute",
          left: portrait ? 66 : 52,
          top: portrait ? 232 : 196,
          width: portrait ? 948 : 710,
        }}
      >
        <div
          style={{
            color: TOPIC_ACCENT_DARK,
            fontSize: portrait ? 30 : 24,
            fontWeight: 900,
            letterSpacing: portrait ? 2 : 1,
            marginBottom: portrait ? 18 : 12,
          }}
        >
          {COVER.eyebrow || "单热点 · 真实证据"}
        </div>
        <div
          data-cover-title
          style={{
            fontFamily: TITLE_FONT_FAMILY,
            fontSize: titleFontSize,
            fontWeight: 400,
            lineHeight: 1.12,
            letterSpacing: -2,
            whiteSpace: "nowrap",
            color: INK,
          }}
        >
          <div>{COVER.titleLine1}</div>
          <div style={{color: TOPIC_ACCENT, marginTop: portrait ? 14 : 10}}>
            {COVER.titleLine2}
          </div>
        </div>
        <div
          style={{
            width: portrait ? 150 : 118,
            height: portrait ? 10 : 8,
            marginTop: portrait ? 26 : 20,
            borderRadius: 999,
            background: `linear-gradient(90deg, ${TOPIC_ACCENT_DARK}, #9a7bd8)`,
          }}
        />
      </div>

      <CoverIconStrip portrait={portrait} icons={icons} />

    </AbsoluteFill>
  );
};

const TopicCover: React.FC<{portrait: boolean}> = ({portrait}) =>
  COVER.coverStyle === "account-series-v2" ? (
    <AccountSeriesCover variant={portrait ? "portrait" : "landscape"}
      seriesKind="topic" data={COVER} titleFontFamily={TITLE_FONT_FAMILY} />
  ) : <CoverBase portrait={portrait} />;

export const AITopicCoverLandscape: React.FC = () => <TopicCover portrait={false} />;
export const AITopicCoverPortrait: React.FC = () => <TopicCover portrait />;

export const AITopicCoverBilibili43: React.FC = () => <AccountSeriesCover variant="bilibili-4x3" seriesKind="topic" data={COVER} titleFontFamily={TITLE_FONT_FAMILY} />;
