import {SeriesBackground} from "./SeriesBackground";
import {FollowEnding} from "./FollowEnding";
import {UiSounds, UiSoundCue} from "./UiSounds";
import {
  AbsoluteFill,
  Composition,
  Easing,
  Freeze,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import {Audio} from "@remotion/media";
import {cueDataJson, captionsData} from "./episode-data";
import {LandscapeDaily, DailyTimeline, DailyCaption} from "./LandscapeDaily";
import dailyProfiles from "./daily-layouts.json";
import {CaptionLayer} from "./CaptionLayer";
import {TopicOverview, StoryBoard, StoryReveal} from "./NewsBoard";
import layout from "./visual-layout.json";
import {evidenceFit} from "./evidence-layout";
import {NewsHeadline} from "./NewsHeadline";

const FPS = 30;
const WIDTH = 1080;
const HEIGHT = 1920;
const BG = "#f8f5ee";
const PAPER = "#fffdf8";
const PAPER_ALT = "#eef2f5";
const INK = "#202735";
const MUTED = "#69758a";
const BLUE = "#287ea5";
const CYAN = "#2e98b2";
const YELLOW = "#d89d2b";
const ORANGE = "#f06a45";
const PURPLE = "#7863ad";
const GREEN = "#3e9a76";
const PALETTE = [BLUE, ORANGE, GREEN, PURPLE, CYAN, YELLOW];
const UI_FONT = '"Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans SC", Arial, sans-serif';

type Evidence = {
  asset: string;
  assetKind?: "x-screenshot" | "news-screenshot" | "real-image";
  captureUrl?: string;
  captureMethod?: "browser-screenshot" | "source-download" | "video-frame" | "user-provided-reference";
  sourceId?: string;
  translationMode?: "native" | "browser-translated" | "original";
  imageWidth?: number;
  imageHeight?: number;
  // Scroll presentation for a real tall screenshot: the visible window pans
  // from `from` to `to` (0-1 fractions of the pannable range) across the cue.
  // It only reveals parts of the real capture; it never redraws or restyles it.
  scroll?: {from: number; to: number};
};

type FocusMark = {
  id: string;
  type: "rect" | "circle" | "underline" | "line" | "arrow";
  x: number;
  y: number;
  width?: number;
  height?: number;
  x2?: number;
  y2?: number;
  color?: string;
  strokeWidth?: number;
  animation?: "draw" | "static";
  sourceId?: string;
  factSourceId?: string;
  targetText?: string;
  reason?: string;
};

type Metric = {
  value: string;
  label: string;
  detail?: string;
};

type SceneBlock = {
  title: string;
  body: string;
};

type Cue = {
  id: string;
  chapter: string;
  label: string;
  kind?: string;
  keyword?: string;
  headlineLines?: string[];
  visualType?: "intro" | "cards" | "process" | "metric" | "comparison" | "quote" | "outro";
  points?: string[];
  metric?: Metric | Metric[];
  quote?: string;
  sceneKey?: string;
  sceneTitle?: string;
  sceneHeadlineLines?: string[];
  sceneKeyword?: string;
  sceneNotice?: string;
  sceneBlocks?: SceneBlock[];
  sceneBlockIndex?: number;
  accent?: string;
  sourceIds?: string[];
  evidenceRequired?: boolean;
  focusMarkRequired?: boolean;
  focusMarks?: FocusMark[];
  focusMarkReview?: {
    status?: "passed" | "needs_review" | "failed";
    coordinatesCheckedInRenderedFrame?: boolean;
    targetTextVisible?: boolean;
    doesNotCoverText?: boolean;
    doesNotPointToWhitespace?: boolean;
    fullShapeVisible?: boolean;
  };
  unconfirmed?: boolean;
  notice?: string;
  topicShort?: string;
  topicBlurb?: string;
  index: number;
  startMs: number;
  endMs: number;
  durationMs: number;
  evidence?: Evidence;
};

type TimelineData = {
  followEnding?: import("./FollowEnding").FollowEndingData;
  episodeDate: string;
  audioDurationMs: number;
  durationMs?: number;
  uiSounds?: UiSoundCue[];
  audioFile: string;
  chapterCount: number;
  cues: Cue[];
};

type Topic = {chapter: string; label: string; short: string; blurb: string; color: string};

const TIMELINE = cueDataJson as TimelineData;
const CUES = TIMELINE.cues;
const EPISODE_DATE = TIMELINE.episodeDate.replace(/-/g, ".");
const DURATION_IN_FRAMES = Math.ceil(((TIMELINE.durationMs ?? TIMELINE.audioDurationMs) / 1000) * FPS) + (TIMELINE.followEnding ? 0 : 2);
const twoDigits = (value: number) => (value < 10 ? `0${value}` : String(value));

const isIntro = (cue: Cue) => cue.kind === "fixedIntro" || cue.visualType === "intro";
const isOutro = (cue: Cue) => cue.visualType === "outro" || cue.kind?.toLowerCase().startsWith("outro");

const storyCues = CUES.filter((cue) => !isIntro(cue) && !isOutro(cue));
const topicSource = storyCues.length > 0 ? storyCues : CUES;
const topicMap = new Map<string, Cue>();
for (const cue of topicSource) {
  if (!topicMap.has(cue.chapter)) topicMap.set(cue.chapter, cue);
}
const TOPICS: Topic[] = [...topicMap.values()].map((cue, index) => ({
  chapter: cue.chapter,
  label: cue.label || `热点 ${index + 1}`,
  short: (cue.topicShort || cue.keyword || cue.label || `热点 ${index + 1}`).trim(),
  blurb: (cue.topicBlurb || (cue.points ?? []).find((point) => point?.trim()) || cue.keyword || "").trim(),
  color: /^#[0-9a-f]{6}$/i.test(cue.accent ?? "") ? String(cue.accent) : PALETTE[index % PALETTE.length],
}));

const accentForCue = (cue: Cue) => {
  if (/^#[0-9a-f]{6}$/i.test(cue.accent ?? "")) return String(cue.accent);
  const topicIndex = Math.max(0, TOPICS.findIndex((topic) => topic.chapter === cue.chapter));
  return TOPICS[topicIndex]?.color ?? PALETTE[cue.index % PALETTE.length];
};

const getCue = (currentMs: number): Cue =>
  CUES.find((cue) => currentMs >= cue.startMs && currentMs < cue.endMs) ??
  (currentMs < CUES[0].startMs ? CUES[0] : CUES[CUES.length - 1]);

const getCueFrame = (cue: Cue, currentMs: number) =>
  Math.max(0, Math.floor(((currentMs - cue.startMs) / 1000) * FPS));

const getSceneCue = (cue: Cue): Cue => {
  if (!cue.sceneKey) return cue;
  return CUES.find((candidate) => candidate.sceneKey === cue.sceneKey) ?? cue;
};

const reveal = (frame: number, delay = 0, distance = 24): React.CSSProperties => {
  const progress = interpolate(frame, [delay, delay + 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  return {
    opacity: progress,
    transform: `translateY(${interpolate(progress, [0, 1], [distance, 0])}px)`,
  };
};

const isRealEvidenceAsset = (evidence: Evidence) =>
  ["x-screenshot", "news-screenshot", "real-image"].indexOf(evidence.assetKind ?? "") >= 0 &&
  /\.(png|jpe?g|webp)$/i.test(evidence.asset);

type EvidenceRun = {
  cue: Cue;
  startMs: number;
  endMs: number;
  hasFollowingEvidence: boolean;
};

const getActiveEvidenceRun = (cue: Cue): EvidenceRun | null => {
  const cueIndex = CUES.findIndex((candidate) => candidate.id === cue.id);
  if (cueIndex < 0 || !cue.evidence || !isRealEvidenceAsset(cue.evidence)) return null;

  const asset = cue.evidence.asset;
  let startIndex = cueIndex;
  let endIndex = cueIndex;
  while (startIndex > 0) {
    const previous = CUES[startIndex - 1];
    if (
      previous.chapter !== cue.chapter ||
      !previous.evidence ||
      previous.evidence.asset !== asset ||
      !isRealEvidenceAsset(previous.evidence)
    ) break;
    startIndex -= 1;
  }
  while (endIndex < CUES.length - 1) {
    const next = CUES[endIndex + 1];
    if (
      next.chapter !== cue.chapter ||
      !next.evidence ||
      next.evidence.asset !== asset ||
      !isRealEvidenceAsset(next.evidence)
    ) break;
    endIndex += 1;
  }

  return {
    cue: CUES[startIndex],
    startMs: CUES[startIndex].startMs,
    endMs: CUES[endIndex].endMs,
    hasFollowingEvidence:
      endIndex < CUES.length - 1 &&
      Boolean(CUES[endIndex + 1].evidence) &&
      isRealEvidenceAsset(CUES[endIndex + 1].evidence as Evidence),
  };
};

const cleanPoints = (cue: Cue) => {
  const points = (cue.points ?? []).filter((point) => typeof point === "string" && point.trim()).slice(0, 4);
  if (points.length > 0) return points;
  const fallback = [cue.keyword, cue.label].filter((item, index, all): item is string => Boolean(item?.trim()) && all.indexOf(item) === index);
  return fallback.slice(0, 4);
};

const headlineForCue = (cue: Cue): [string, string] => {
  if (cue.headlineLines && cue.headlineLines.length >= 2) {
    return [cue.headlineLines[0], cue.headlineLines[1]];
  }
  if (isIntro(cue)) return ["每日一分钟", "今天 AI 圈发生了什么？"];
  const text = (cue.keyword || cue.label || "今日焦点").trim();
  if (text.length <= 12) return [cue.label || "今日焦点", text];
  const splitAt = Math.min(16, Math.max(7, Math.ceil(text.length / 2)));
  return [text.slice(0, splitAt), text.slice(splitAt) || cue.label || "今日焦点"];
};

const TopNav: React.FC<{cue: Cue; frame: number}> = ({cue}) => {
  const index = Math.max(0, TOPICS.findIndex((topic) => topic.chapter === cue.chapter));
  const topic = TOPICS[index];
  return <div style={{position: "absolute", left: 60, right: 60, top: 66, zIndex: 70}}>
    <div style={{textAlign: "center", color: INK, fontSize: 30, fontWeight: 900}}>AI 资源速递
      <span style={{marginLeft: 20, fontSize: 23, fontWeight: 700, color: MUTED}}>{EPISODE_DATE}</span>
    </div>
    {!isIntro(cue) && !isOutro(cue) ? <div style={{marginTop: 30, marginRight: 60}}>
      <div style={{display: "flex", justifyContent: "space-between", color: topic?.color ?? BLUE, fontSize: 27, fontWeight: 800}}>
        <span>{topic?.short ?? cue.label}</span><span>{twoDigits(index + 1)} / {twoDigits(TOPICS.length)}</span>
      </div>
      <div style={{display: "flex", gap: 8, marginTop: 12}}>
        {TOPICS.map((item, i) => <div key={item.chapter} style={{flex: 1, height: 5, borderRadius: 3, backgroundColor: i === index ? item.color : "#c9d6e5"}} />)}
      </div>
    </div> : null}
  </div>;
};

const SceneHeader: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => {
  const fallbackLines = cue.sceneHeadlineLines && cue.sceneHeadlineLines.length > 0
    ? cue.sceneHeadlineLines
    : headlineForCue(cue);
  const title = cue.sceneTitle || fallbackLines.filter(Boolean).join(" ");
  const introLines = isIntro(cue) ? headlineForCue(cue) : null;
  if (introLines) {
    return <NewsHeadline lines={introLines} intro />;
  }
  return <NewsHeadline lines={cue.sceneTitle ? [title] : fallbackLines} style={reveal(frame, 0, 20)} />;
};

const Panel: React.FC<{children: React.ReactNode; accent: string; style?: React.CSSProperties}> = ({children, accent, style}) => (
  <div style={{position: "relative", borderRadius: 23, background: `linear-gradient(145deg, ${PAPER}, ${PAPER_ALT})`, border: "1px solid #d7d0c488", boxShadow: "0 20px 55px #6a5b4720", overflow: "hidden", ...style}}>
    <div style={{position: "absolute", left: 0, top: 0, width: 112, height: 5, backgroundColor: accent}} />
    {children}
  </div>
);

const IntroVisual: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => <TopicOverview
  topics={TOPICS} frame={frame}
  totalFrames={Math.max(30, Math.round(cue.durationMs * FPS / 1000))}
  startFrame={Math.round(cue.startMs * FPS / 1000)}
/>;

const SceneDetailsVisual: React.FC<{cue: Cue; activeCue: Cue; frame: number}> = ({cue, activeCue, frame}) => {
  const accent = accentForCue(cue);
  const blocks = (cue.sceneBlocks ?? []).filter((block) => block?.title && block?.body).slice(0, 2);
  if (blocks.length > 0) return <StoryBoard blocks={blocks} accent={accent}
    activeIndex={activeCue.sceneKey === cue.sceneKey ? activeCue.sceneBlockIndex : undefined}
    frame={frame} />;

  const points = cleanPoints(cue);
  return (
    <div style={{position: "absolute", left: 64, top: 480, width: 952, display: "grid", gridTemplateColumns: points.length >= 3 ? "1fr 1fr" : "1fr", gap: 16}}>
      {points.map((point, index) => (
        <Panel key={`${point}-${index}`} accent={index === 0 ? accent : `${accent}aa`} style={{height: points.length >= 3 ? 118 : 100, padding: "28px 28px", ...reveal(frame, 8 + index * 3, 18)}}>
          <div style={{display: "flex", alignItems: "center", gap: 17}}>
            <span style={{display: "flex", alignItems: "center", justifyContent: "center", width: 34, height: 34, borderRadius: 99, color: accent, backgroundColor: `${accent}16`, border: `1px solid ${accent}55`, fontSize: 14, fontWeight: 900}}>{twoDigits(index + 1)}</span>
            <span style={{color: INK, fontSize: 22, lineHeight: 1.25, fontWeight: 850}}>{point}</span>
          </div>
        </Panel>
      ))}
    </div>
  );
};

const ProcessVisual: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => {
  const accent = accentForCue(cue);
  const points = cleanPoints(cue);
  return (
    <Panel accent={accent} style={{position: "absolute", left: 64, top: 470, width: 952, minHeight: 280, padding: "36px 36px"}}>
      <div style={{display: "flex", alignItems: "stretch", gap: 10, marginTop: 36}}>
        {points.map((point, index) => (
          <div key={`${point}-${index}`} style={{display: "flex", flex: 1, minWidth: 0, alignItems: "center", ...reveal(frame, 8 + index * 4, 18)}}>
            <div style={{flex: 1, minHeight: 112, padding: "20px 15px", display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", borderRadius: 16, color: index === points.length - 1 ? accent : INK, backgroundColor: `${accent}${index === points.length - 1 ? "1e" : "0f"}`, border: `1px solid ${accent}55`, fontSize: 19, lineHeight: 1.35, fontWeight: 850}}>{point}</div>
            {index < points.length - 1 ? <div style={{width: 22, height: 2, margin: "0 4px", backgroundColor: `${accent}88`}} /> : null}
          </div>
        ))}
      </div>
    </Panel>
  );
};

const MetricVisual: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => {
  const accent = accentForCue(cue);
  const raw = cue.metric ? (Array.isArray(cue.metric) ? cue.metric : [cue.metric]) : [];
  const metrics = raw.filter((metric) => metric?.value && metric?.label).slice(0, 3);
  const fallback: Metric[] = cleanPoints(cue).map((point, index) => ({value: index === 0 ? point : twoDigits(index + 1), label: index === 0 ? cue.label : point}));
  const items = metrics.length > 0 ? metrics : fallback.slice(0, 3);
  return (
    <div style={{position: "absolute", left: 64, top: 470, width: 952, display: "grid", gridTemplateColumns: items.length === 1 ? "1fr" : `repeat(${items.length}, 1fr)`, gap: 16}}>
      {items.map((metric, index) => (
        <Panel key={`${metric.value}-${index}`} accent={accent} style={{height: 230, padding: "32px 25px", ...reveal(frame, 7 + index * 4, 20)}}>
          <div style={{color: accent, fontSize: items.length === 1 ? 58 : 43, fontWeight: 950, lineHeight: 1.05, overflowWrap: "anywhere"}}>{metric.value}</div>
          <div style={{marginTop: 22, color: INK, fontSize: 20, lineHeight: 1.3, fontWeight: 900}}>{metric.label}</div>
          {metric.detail ? <div style={{marginTop: 12, color: MUTED, fontSize: 15, lineHeight: 1.35}}>{metric.detail}</div> : null}
        </Panel>
      ))}
    </div>
  );
};

const ComparisonVisual: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => {
  const accent = accentForCue(cue);
  const points = cleanPoints(cue).slice(0, 4);
  const midpoint = Math.max(1, Math.ceil(points.length / 2));
  const columns = [points.slice(0, midpoint), points.slice(midpoint)];
  return (
    <div style={{position: "absolute", left: 64, top: 470, width: 952, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16}}>
      {columns.map((column, columnIndex) => (
        <Panel key={columnIndex} accent={columnIndex === 0 ? accent : ORANGE} style={{height: 260, padding: "31px 27px", ...reveal(frame, 7 + columnIndex * 5, 20)}}>
          <div style={{color: columnIndex === 0 ? accent : ORANGE, fontSize: 15, fontWeight: 800}}>{columnIndex === 0 ? "已确认" : "边界"}</div>
          {column.map((point, index) => <div key={`${point}-${index}`} style={{marginTop: 24, color: INK, fontSize: 20, lineHeight: 1.35, fontWeight: 850}}>• {point}</div>)}
        </Panel>
      ))}
    </div>
  );
};

const QuoteVisual: React.FC<{cue: Cue; frame: number}> = ({cue, frame}) => {
  const accent = accentForCue(cue);
  const points = cleanPoints(cue);
  return (
    <Panel accent={accent} style={{position: "absolute", left: 64, top: 470, width: 952, minHeight: 280, padding: "40px 42px", ...reveal(frame, 6, 22)}}>
      <div style={{position: "absolute", right: 32, top: 12, color: `${accent}24`, fontFamily: "Georgia, serif", fontSize: 118, lineHeight: 1}}>“</div>
      <div style={{position: "relative", color: INK, fontSize: 31, lineHeight: 1.35, fontWeight: 900}}>{cue.quote || cue.keyword || cue.label}</div>
      {points.length > 0 ? <div style={{position: "relative", marginTop: 28, display: "flex", flexWrap: "wrap", gap: 11}}>{points.map((point, index) => <span key={`${point}-${index}`} style={{padding: "9px 13px", borderRadius: 999, color: accent, backgroundColor: `${accent}12`, border: `1px solid ${accent}55`, fontSize: 16, fontWeight: 850}}>{point}</span>)}</div> : null}
    </Panel>
  );
};

const OutroVisual: React.FC<{frame: number}> = ({frame}) => (
  <div style={{position: "absolute", left: 64, top: 470, width: 952, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16}}>
    {TOPICS.slice(0, 4).map((topic, index) => (
      <Panel key={topic.chapter} accent={topic.color} style={{height: 120, padding: "27px 26px", ...reveal(frame, index * 3, 18)}}>
        <div style={{color: topic.color, fontSize: 14, fontWeight: 900}}>0{index + 1}</div>
        <div style={{marginTop: 12, color: INK, fontSize: 21, fontWeight: 900, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis"}}>{topic.label}</div>
      </Panel>
    ))}
  </div>
);

const CueVisual: React.FC<{cue: Cue; activeCue: Cue; frame: number}> = ({cue, activeCue, frame}) => {
  const visualType = cue.visualType ?? (isIntro(cue) ? "intro" : isOutro(cue) ? "outro" : "cards");
  if (visualType === "intro") return <IntroVisual cue={cue} frame={frame} />;
  // A scene with authored blocks is the durable left-side layout for the whole
  // scene. Individual cues only change the light active-block treatment.
  if (cue.sceneBlocks && cue.sceneBlocks.length > 0) return <SceneDetailsVisual cue={cue} activeCue={activeCue} frame={frame} />;
  if (visualType === "process") return <ProcessVisual cue={cue} frame={frame} />;
  if (visualType === "metric") return <MetricVisual cue={cue} frame={frame} />;
  if (visualType === "comparison") return <ComparisonVisual cue={cue} frame={frame} />;
  if (visualType === "quote") return <QuoteVisual cue={cue} frame={frame} />;
  if (visualType === "outro") return <OutroVisual frame={frame} />;
  return <SceneDetailsVisual cue={cue} activeCue={activeCue} frame={frame} />;
};

const bounded = (value: number, fallback = 0) =>
  Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : fallback;

const EVIDENCE_CONTENT_WIDTH = layout.evidenceContentWidth;
const EVIDENCE_CONTENT_HEIGHT = layout.evidenceContentHeight;

const EvidenceFocusMarks: React.FC<{
  cue: Cue;
  evidence: Evidence;
  currentMs: number;
  fillContainer?: boolean;
  containerHeight?: number;
  scrollOffsetPx?: number;
  scrollDisplayHeight?: number;
}> = ({cue, evidence, currentMs, fillContainer, containerHeight = EVIDENCE_CONTENT_HEIGHT, scrollOffsetPx, scrollDisplayHeight}) => {
  const review = cue.focusMarkReview;
  const marks =
    review?.status === "passed" &&
    review.coordinatesCheckedInRenderedFrame === true &&
    review.targetTextVisible === true &&
    review.doesNotCoverText === true &&
    review.doesNotPointToWhitespace === true &&
    review.fullShapeVisible === true
      ? (cue.focusMarks ?? []).slice(0, 4)
      : [];
  if (marks.length === 0) return null;
  const markerId = `focus-arrow-${cue.id.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
  // The evidence image uses object-fit: contain inside a tall fixed slot. The
  // normalized mark coordinates describe the source image, not the letterbox
  // around it. Map them through the same contain calculation so a marker can
  // never land in the blank paper above or below a real screenshot. In scroll
  // mode the marks live inside a world div that already matches the image
  // aspect exactly, so the mapping is the identity.
  const imageWidth = Number(evidence.imageWidth) > 0 ? Number(evidence.imageWidth) : 4;
  const imageHeight = Number(evidence.imageHeight) > 0 ? Number(evidence.imageHeight) : 3;
  const imageAspect = imageWidth / imageHeight;
  const contentAspect = EVIDENCE_CONTENT_WIDTH / containerHeight;
  const fittedWidth = fillContainer ? 1 : imageAspect >= contentAspect ? 1 : imageAspect / contentAspect;
  const fittedHeight = fillContainer ? 1 : imageAspect >= contentAspect ? contentAspect / imageAspect : 1;
  const offsetX = fillContainer ? 0 : (1 - fittedWidth) / 2;
  const offsetY = fillContainer ? 0 : (1 - fittedHeight) / 2;
  const mapX = (value: number) => offsetX + bounded(value) * fittedWidth;
  const mapY = (value: number) => offsetY + bounded(value) * fittedHeight;
  const progress = interpolate(currentMs, [cue.startMs, cue.startMs + 260], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  // Closed shapes must always render as a complete outline. The old generic
  // dash animation used a fixed dash length against each shape's real SVG
  // perimeter, so a short cue or a mid-animation frame could show only two or
  // three sides of a rectangle. Draw animations remain useful for lines and
  // arrows, but a frame/circle should fade in as a whole and never look open.
  const strokeProps = (mark: FocusMark) => {
    // A factual annotation must be fully visible as soon as it appears. Fade
    // the complete mark instead of exposing half a line/circle mid-draw.
    const animatesStroke = false;
    return {
      fill: "none",
      stroke: mark.color || ORANGE,
      // Focus-mark coordinates live in a 0–100 SVG viewBox. Treat the authored
      // width as a pixel-like hint and normalize it before drawing; otherwise a
      // value such as 5 becomes a huge opaque-looking band over the evidence.
      strokeWidth: Math.min(1.35, Math.max(0.45, (mark.strokeWidth || 0.65) / 5)),
      strokeLinecap: "round" as const,
      strokeLinejoin: "round" as const,
      strokeDasharray: animatesStroke ? 1 : undefined,
      strokeDashoffset: animatesStroke ? 1 - progress : undefined,
    };
  };
  const renderMark = (mark: FocusMark, index: number) => {
    const x = mapX(mark.x) * 100;
    const y = mapY(mark.y) * 100;
    const width = bounded(mark.width ?? 0.1) * fittedWidth * 100;
    const height = bounded(mark.height ?? 0.05) * fittedHeight * 100;
    const x2 = mapX(mark.x2 ?? mark.x + (mark.width ?? 0.1)) * 100;
    const y2 = mapY(mark.y2 ?? mark.y + (mark.height ?? 0.05)) * 100;
    // A closed shape must never be allowed to cross the clipped edge of a
    // scrolling evidence viewport. Otherwise the browser clips one or more
    // sides and the annotation looks like the draw animation failed. Hide it
    // until the whole shape (including a small stroke safety margin) is in
    // view; static/letterboxed evidence has no scrolling clip to account for.
    const isClosedShape = mark.type === "rect" || mark.type === "circle";
    const strokeSafetyPx = 8;
    const fullyVisibleInScroll =
      !isClosedShape ||
      !Number.isFinite(scrollOffsetPx) ||
      !Number.isFinite(scrollDisplayHeight) ||
      (() => {
        const worldY = bounded(mark.y) * (scrollDisplayHeight as number);
        const worldBottom = bounded(mark.y + (mark.height ?? 0.05)) * (scrollDisplayHeight as number);
        const viewportTop = scrollOffsetPx as number;
        const viewportBottom = viewportTop + EVIDENCE_CONTENT_HEIGHT;
        return worldY >= viewportTop + strokeSafetyPx && worldBottom <= viewportBottom - strokeSafetyPx;
      })();
    const props = {...strokeProps(mark), opacity: fullyVisibleInScroll ? 1 : 0};
    if (mark.type === "rect") {
      return <rect key={mark.id || index} pathLength={1} x={x} y={y} width={width} height={height} rx={1.2} {...props} />;
    }
    if (mark.type === "circle") {
      return <ellipse key={mark.id || index} pathLength={1} cx={x + width / 2} cy={y + height / 2} rx={width / 2} ry={height / 2} {...props} />;
    }
    return (
      <line
        key={mark.id || index}
        pathLength={1}
        x1={x}
        y1={y}
        x2={x2}
        y2={y2}
        markerEnd={mark.type === "arrow" ? `url(#${markerId})` : undefined}
        {...props}
      />
    );
  };
  return (
    <svg
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      style={{position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none", overflow: "visible"}}
      aria-hidden="true"
    >
      <defs>
        <marker id={markerId} markerWidth="4" markerHeight="4" refX="3.2" refY="2" orient="auto" markerUnits="strokeWidth">
          <path d="M0,0 L4,2 L0,4 z" fill={ORANGE} />
        </marker>
      </defs>
      {marks.map(renderMark)}
    </svg>
  );
};

// Resolve the scroll presentation for a tall real screenshot. Returns null
// (static contain view) whenever the data is missing, the image is not tall
// enough to pan, or the range is invalid — the render path fails closed.
const evidenceScroll = (evidence: Evidence, cue: Cue, currentMs: number) => {
  const scroll = evidence.scroll;
  if (!scroll) return null;
  const imageWidth = Number(evidence.imageWidth) > 0 ? Number(evidence.imageWidth) : 0;
  const imageHeight = Number(evidence.imageHeight) > 0 ? Number(evidence.imageHeight) : 0;
  if (imageWidth <= 0 || imageHeight <= 0) return null;
  const displayHeight = (EVIDENCE_CONTENT_WIDTH * imageHeight) / imageWidth;
  const maxScroll = displayHeight - EVIDENCE_CONTENT_HEIGHT;
  // A tiny pan range would read as jitter, not as reading a page.
  if (maxScroll <= 24) return null;
  const from = bounded(scroll.from);
  const to = bounded(scroll.to);
  if (to <= from) return null;
  // Constant speed while the narration reads the page; no easing gimmicks.
  const offset = interpolate(currentMs, [cue.startMs, cue.endMs], [from * maxScroll, to * maxScroll], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return {displayHeight, offset};
};

const EvidenceOverlay: React.FC<{cue: Cue; currentMs: number}> = ({cue, currentMs}) => {
  // Fail closed: only a real raster evidence image is rendered. The SVG below
  // is an annotation overlay and can never replace or redraw the source page.
  const run = getActiveEvidenceRun(cue);
  if (!run?.cue.evidence || !isRealEvidenceAsset(run.cue.evidence)) return null;
  // Evidence is a factual reading surface. Cut to it at the cue boundary so
  // the prior cue's cards cannot remain visible underneath a new screenshot.
  // A short opacity entrance makes the exact transition-in frame a composite
  // of two reading surfaces, which is especially harmful for dense tables and
  // web-page text.
  const entry = 1;
  // Keep the real source fully opaque until the cue boundary, then remove it
  // at the handoff. Fading it over the next scene exposes two competing
  // visual layers and makes text evidence look ghosted.
  const exit = 1;
  const cardStyle: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    padding: 12,
    borderRadius: 26,
    backgroundColor: PAPER,
    border: "1px solid #cfc7bb",
    boxShadow: "0 25px 72px #66543e2c",
    overflow: "hidden",
  };
  const evidenceImageStyle = (_asset: string): React.CSSProperties => ({
    width: "100%",
    height: "100%",
    objectFit: "contain",
    objectPosition: "center center",
    backgroundColor: PAPER,
  });
  const scroll = evidenceScroll(cue.evidence ?? run.cue.evidence, cue, currentMs);
  const imageWidth = Number(run.cue.evidence.imageWidth) > 0 ? Number(run.cue.evidence.imageWidth) : EVIDENCE_CONTENT_WIDTH;
  const imageHeight = Number(run.cue.evidence.imageHeight) > 0 ? Number(run.cue.evidence.imageHeight) : EVIDENCE_CONTENT_HEIGHT;
  // Static screenshots are already cropped to the relevant source page. Size
  // their card to the source aspect ratio so object-fit: contain cannot turn
  // the unused portion of the tall evidence slot into a second blank page.
  // Tall screenshots that intentionally pan retain the fixed reading window.
  const staticDisplayHeight = evidenceFit(imageWidth, imageHeight).height;
  const evidenceContentHeight = scroll ? EVIDENCE_CONTENT_HEIGHT : staticDisplayHeight;
  const evidenceTop = layout.evidenceTop + (EVIDENCE_CONTENT_HEIGHT - evidenceContentHeight) / 2;
  const evidenceHeight = evidenceContentHeight + 24;
  return (
    <>
    <div style={{position: "absolute", left: 48, top: 366, width: 924, height: 1160, backgroundColor: "#f4f8fcf2", zIndex: 80, pointerEvents: "none"}} />
    <div style={{position: "absolute", left: layout.contentLeft, top: evidenceTop, width: layout.contentWidth, height: evidenceHeight, zIndex: 85, pointerEvents: "none"}}>
      <div style={{...cardStyle, opacity: Math.min(entry, exit), scale: interpolate(entry, [0, 1], [0.996, 1]), transformOrigin: "50% 50%"}}>
        <div style={{position: "absolute", left: 12, right: 12, top: 12, bottom: 12, overflow: "hidden"}}>
          {scroll ? (
            <div
              style={{
                position: "absolute",
                left: 0,
                top: 0,
                width: "100%",
                height: scroll.displayHeight,
                transform: `translateY(${-scroll.offset}px)`,
              }}
            >
              <Img
                src={staticFile(run.cue.evidence.asset)}
                style={{width: "100%", height: "100%", objectFit: "fill", backgroundColor: PAPER}}
              />
              <EvidenceFocusMarks
                cue={cue}
                evidence={run.cue.evidence}
                currentMs={currentMs}
                fillContainer
                scrollOffsetPx={scroll.offset}
                scrollDisplayHeight={scroll.displayHeight}
              />
            </div>
          ) : (
            <>
              <Img src={staticFile(run.cue.evidence.asset)} style={evidenceImageStyle(run.cue.evidence.asset)} />
              <EvidenceFocusMarks cue={cue} evidence={run.cue.evidence} currentMs={currentMs} containerHeight={evidenceContentHeight} />
            </>
          )}
        </div>
      </div>
    </div>
    </>
  );
};

// Shared by the opening thumbnail and the live news: no captured still or
// duplicated news layout can drift from the actual first story frame.
const VideoPicture: React.FC<{frame: number}> = ({frame}) => {
  const currentMs = (frame / FPS) * 1000;
  if ((TIMELINE.followEnding?.version ?? 0) >= 2 && currentMs >= TIMELINE.followEnding!.startMs) return <FollowEnding data={TIMELINE.followEnding} theme="daily" silent />;
  const cue = getCue(currentMs);
  const sceneCue = getSceneCue(cue);
  // The first scene has already entered through the cursor reveal. It must
  // not fade out and animate in again at the end of the zoom.
  const sceneFrame = getCueFrame(sceneCue, currentMs) + (sceneCue === storyCues[0] ? 30 : 0);
  const firstStoryFrame = storyCues[0] ? Math.ceil(storyCues[0].startMs * FPS / 1000) : 0;
  const introStartFrame = Math.ceil(cue.startMs * FPS / 1000);
  return (
    <AbsoluteFill style={{backgroundColor: BG, color: INK, fontFamily: UI_FONT}}>
      <SeriesBackground />
      <TopNav cue={cue} frame={frame} />
      <SceneHeader cue={sceneCue} frame={sceneFrame} />
      <CueVisual cue={sceneCue} activeCue={cue} frame={sceneFrame} />
      <EvidenceOverlay cue={cue} currentMs={currentMs} />
      {(cue.unconfirmed || sceneCue.unconfirmed) ? <div style={{position: "absolute", top: 198, left: 60, zIndex: 95, padding: "8px 16px", borderRadius: 8, backgroundColor: "#fff1d9", color: "#9a4b08", fontSize: 28, fontWeight: 800}}>传闻 · 尚未确认</div> : null}
      <div style={{position: "absolute", left: 56, right: 56, bottom: 430, height: 1, backgroundColor: "#c9c1b566", zIndex: 35}} />
      <FollowEnding data={TIMELINE.followEnding} theme="daily" />
      <CaptionLayer />
      {isIntro(cue) && firstStoryFrame > frame ? <StoryReveal frame={frame - introStartFrame} totalFrames={firstStoryFrame - introStartFrame}>
        <Freeze frame={firstStoryFrame}><VideoPicture frame={firstStoryFrame} /></Freeze>
      </StoryReveal> : null}
    </AbsoluteFill>
  );
};

const MainVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const endingNow = (TIMELINE.followEnding?.version ?? 0) >= 2 && frame*1000/FPS >= TIMELINE.followEnding!.startMs;
  return <>{endingNow ? <FollowEnding data={TIMELINE.followEnding} theme="daily" /> : <VideoPicture frame={frame} />}<UiSounds cues={TIMELINE.uiSounds} /><Audio src={staticFile(TIMELINE.audioFile)} /></>;
};

const LANDSCAPE = (cueDataJson as {layoutProfile?: string}).layoutProfile === "landscape-daily-v1";
const HorizontalVideo: React.FC = () => <LandscapeDaily timeline={cueDataJson as unknown as DailyTimeline} captions={captionsData as DailyCaption[]} />;

export const MyComposition: React.FC = () => (
  <Composition
    id="AIResourceBrief"
    component={LANDSCAPE ? HorizontalVideo : MainVideo}
    durationInFrames={DURATION_IN_FRAMES}
    fps={FPS}
    width={LANDSCAPE ? dailyProfiles["landscape-daily-v1"].width : WIDTH}
    height={LANDSCAPE ? dailyProfiles["landscape-daily-v1"].height : HEIGHT}
  />
);
