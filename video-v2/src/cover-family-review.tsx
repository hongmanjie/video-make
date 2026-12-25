import React from "react";
import {AbsoluteFill, Composition, registerRoot, staticFile} from "remotion";
import {loadFont} from "@remotion/fonts";
import {AccountSeriesCover, AccountCoverData, AccountCoverVariant} from "./AccountSeriesCover";

const titleFont = "Account Cover Review Display";
loadFont({family: titleFont, url: staticFile("fonts/SmileySans-Oblique.woff2"), format: "woff2", weight: "400"});

const openai = {asset: "assets/openai-official-symbol.svg", assetKind: "official-logo" as const,
  label: "OpenAI", sourceUrl: "https://openai.com/brand/"};
const claude = {asset: "assets/claude-official-symbol.svg", assetKind: "official-logo" as const,
  label: "Anthropic / Claude", sourceUrl: "https://www.anthropic.com/brand"};
const daily: AccountCoverData = {
  date: "2026.10.08", titleLine1: "OpenAI上新", titleLine2: "Claude又降价", icons: [openai, claude],
};
const topic: AccountCoverData = {
  date: "2026.10.08", titleLine1: "ChatGPT升级", titleLine2: "回答能操作了", icons: [openai],
};
const Specimen: React.FC<{variant: AccountCoverVariant; seriesKind: "daily" | "topic"}> = ({variant, seriesKind}) => (
  <AccountSeriesCover variant={variant} seriesKind={seriesKind} data={seriesKind === "daily" ? daily : topic}
    titleFontFamily={titleFont} canvasWidth={variant === "portrait" ? 1080 : seriesKind === "daily" ? 1280 : 1146} />
);
const Comparison: React.FC<{variant: AccountCoverVariant}> = ({variant}) => {
  const width = variant === "portrait" ? 1080 : 1280;
  return <AbsoluteFill style={{background: "#e8edf4"}}>
    {(["daily", "topic"] as const).map((kind, index) => (
      <div key={kind} style={{position: "absolute", left: index * (width + 48), top: 0, width, height: "100%"}}>
        <Specimen variant={variant} seriesKind={kind} />
      </div>
    ))}
  </AbsoluteFill>;
};
const CoverReviewRoot: React.FC = () => <>
  <Composition id="CoverFamilyPortrait" component={Comparison} width={2208} height={1440} fps={30} durationInFrames={1} defaultProps={{variant: "portrait" as const}} />
  <Composition id="CoverFamilyLandscape" component={Comparison} width={2608} height={720} fps={30} durationInFrames={1} defaultProps={{variant: "landscape" as const}} />
  <Composition id="DailyFamilyPortrait" component={Specimen} width={1080} height={1440} fps={30} durationInFrames={1} defaultProps={{variant: "portrait" as const, seriesKind: "daily" as const}} />
  <Composition id="TopicFamilyPortrait" component={Specimen} width={1080} height={1440} fps={30} durationInFrames={1} defaultProps={{variant: "portrait" as const, seriesKind: "topic" as const}} />
  <Composition id="DailyFamilyLandscape" component={Specimen} width={1280} height={720} fps={30} durationInFrames={1} defaultProps={{variant: "landscape" as const, seriesKind: "daily" as const}} />
  <Composition id="TopicFamilyLandscape" component={Specimen} width={1146} height={716} fps={30} durationInFrames={1} defaultProps={{variant: "landscape" as const, seriesKind: "topic" as const}} />
</>;
registerRoot(CoverReviewRoot);
