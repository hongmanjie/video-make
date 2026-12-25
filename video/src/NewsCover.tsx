import {AbsoluteFill, Img, staticFile} from "remotion";
import layout from "./visual-layout.json";
import {AccountSeriesCover} from "./AccountSeriesCover";
import {DISPLAY_FONT} from "./NewsHeadline";

export type CoverVariant = "landscape" | "portrait" | "bilibili-4x3";
export type CoverIcon = {asset: string; label?: string; sourceUrl?: string; provenance?: string; assetKind?: "official-logo"};
export type NewsCoverData = {
  coverStyle?: "account-series-v2"; seriesKind?: "daily";
  landscapeProfile?: "bilibili-16x9-v1";
  deliveryProfile?: "bilibili-dual-v1";
  brand?: string; date: string; titleLine1: string; titleLine2: string;
  subtitle?: string; bottomLine?: string; icons?: readonly CoverIcon[];
};

// Conservative width budgeting, followed by a rendered small-thumbnail review.
// Fail on overlong copy instead of silently clipping it or shrinking into fine print.
export const coverTitleFontSize = (text: string, landscape: boolean) => {
  const units = [...text].reduce((sum, char) => sum + (/[^\x00-\xff]/.test(char) ? 1 : /[MW@]/.test(char) ? 0.92 : 0.65), 0);
  const size = Math.min(landscape ? 112 : 156, Math.floor((landscape ? 686 : 940) / Math.max(1, units)));
  if (size < (landscape ? 84 : 118)) throw new Error("Cover title is too long for large type. Shorten the cover copy.");
  return size;
};

export const NewsCover: React.FC<{variant: CoverVariant; data: NewsCoverData}> = ({variant, data}) => {
  if (data.coverStyle === "account-series-v2") {
    return <AccountSeriesCover variant={variant} seriesKind="daily" data={data}
      titleFontFamily={DISPLAY_FONT} />;
  }
  const landscape = variant === "landscape";
  const icons = data.icons ?? [];
  if (icons.length > 2) throw new Error("A cover supports at most two topic images.");
  const fontSize = Math.min(coverTitleFontSize(data.titleLine1, landscape), coverTitleFontSize(data.titleLine2, landscape));
  const iconSize = landscape ? (icons.length === 1 ? 302 : 250) : (icons.length === 1 ? 480 : 384);
  return <AbsoluteFill style={{backgroundColor: layout.coverBackground, color: "#17273e", fontFamily: '"Microsoft YaHei", Arial, sans-serif'}}>
    <div style={{position: "absolute", left: landscape ? 52 : 66, top: landscape ? 48 : 84, fontSize: landscape ? 29 : 38, fontWeight: 900}}>{data.brand}
      <span style={{marginLeft: 22, fontSize: landscape ? 23 : 28, color: "#4e6788", fontWeight: 700}}>{data.date}</span>
    </div>
    <div style={{position: "absolute", left: landscape ? 52 : 66, top: landscape ? 196 : 232, width: landscape ? 710 : 948, fontSize, fontWeight: 950, lineHeight: 1.12, letterSpacing: -2}}>
      <div data-cover-title style={{whiteSpace: "nowrap"}}>{data.titleLine1}</div>
      <div data-cover-title style={{whiteSpace: "nowrap", color: "#ce342d", marginTop: 14}}>{data.titleLine2}</div>
      {data.subtitle ? <div style={{fontSize: landscape ? 30 : 36, lineHeight: 1.4, color: "#425c7e", marginTop: 32, letterSpacing: 0, fontWeight: 700}}>{data.subtitle}</div> : null}
    </div>
    {icons.map((icon, index) => <div key={icon.asset} data-cover-icon style={{
      position: "absolute", width: iconSize, height: iconSize,
      left: landscape ? (icons.length === 1 ? 790 : 816) : icons.length === 1 ? 300 : 130 + index * 436,
      top: landscape ? (icons.length === 1 ? 207 : 92 + index * 282) : 784,
      display: "flex", alignItems: "center", justifyContent: "center",
    }}>
      <Img src={staticFile(icon.asset)} style={{width: "100%", height: "100%", objectFit: "contain"}} />
    </div>)}
    {data.bottomLine ? <div style={{position: "absolute", left: landscape ? 52 : 66, bottom: landscape ? 54 : 94, fontSize: landscape ? 27 : 32, fontWeight: 800, color: "#425c7e"}}>{data.bottomLine}</div> : null}
  </AbsoluteFill>;
};
