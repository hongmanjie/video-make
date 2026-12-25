import {AbsoluteFill, Easing, interpolate, Sequence, staticFile} from "remotion";
import {Audio} from "@remotion/media";
import layout from "./visual-layout.json";

export type BoardTopic = {chapter: string; short: string; blurb: string; color: string};
export type BoardBlock = {title: string; body: string};
const INK = "#202b3e";
export const SELECT_BLUE = "#2676d9";
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const ease = {...clamp, easing: Easing.bezier(0.22, 0.8, 0.3, 1)};

export const BoardBackground: React.FC = () => <AbsoluteFill style={{
  backgroundColor: "#f4f8fc",
  backgroundImage: "radial-gradient(#b3c5d9 1.6px, transparent 1.6px)",
  backgroundSize: "24px 24px",
}} />;

const paper = (color: string, dotted: boolean): React.CSSProperties => ({
  backgroundColor: "#fffefa",
  backgroundImage: dotted
    ? `radial-gradient(${color}50 1.5px, transparent 1.5px)`
    : `repeating-linear-gradient(0deg, transparent 0px, transparent 33px, ${color}38 33px, ${color}38 34.5px)`,
  backgroundSize: dotted ? "20px 20px" : undefined,
});

export const introTiming = (total: number) => {
  const last = Math.max(1, total - 1);
  // The existing aligned intro duration is the budget; this adds no dead air.
  const click = Math.max(1, last - 18);
  return {slide: Math.max(0, click - 16), click, last};
};

// The centre of the cursor artwork when it reaches the first overview card.
export const INTRO_CLICK_ORIGIN = {x: 318, y: 654};

export const StoryReveal: React.FC<{frame: number; totalFrames: number; children: React.ReactNode}> = ({frame, totalFrames, children}) => {
  const {click, last} = introTiming(totalFrames);
  if (frame < click) return null;
  return <AbsoluteFill data-story-reveal style={{
    zIndex: 110, overflow: "hidden", pointerEvents: "none",
    transformOrigin: `${INTRO_CLICK_ORIGIN.x}px ${INTRO_CLICK_ORIGIN.y}px`,
    scale: interpolate(frame, [click, last], [0, 1], ease),
  }}>{children}</AbsoluteFill>;
};

export const TopicOverview: React.FC<{
  topics: BoardTopic[]; frame: number; totalFrames: number; startFrame?: number; clickAsset?: string;
}> = ({topics, frame, totalFrames, startFrame = 0, clickAsset = "sounds/click.wav"}) => {
  const {slide, click} = introTiming(totalFrames);
  const selected = frame >= click;
  const cursorX = interpolate(frame, [slide, click], [865, 284], ease);
  const cursorY = interpolate(frame, [slide, click], [1410, 620], ease);
  const cursorOpacity = frame < slide ? 0 : interpolate(frame, [click + 2, click + 7], [1, 0], clamp);
  const columns = 2;
  const gap = 20;
  const width = (layout.contentWidth - gap) / columns;
  const height = 282;
  return <>
    {topics.slice(0, 5).map((topic, index) => {
      const first = index === 0;
      const expanded = first && selected;
      const baseX = layout.contentLeft + (index % 2) * (width + gap);
      const baseY = 480 + Math.floor(index / 2) * (height + gap);
      return <div key={topic.chapter} data-board-card={topic.chapter} style={{
        position: "absolute", left: baseX, top: baseY,
        width, height, borderRadius: 18,
        border: `2px solid ${expanded ? SELECT_BLUE : `${topic.color}88`}`,
        boxShadow: expanded ? "none" : "0 9px 0 #26374c0d",
        ...paper(topic.color, index % 2 === 1),
        ...(expanded ? {backgroundColor: SELECT_BLUE, backgroundImage: "none"} : {}),
        padding: "28px 26px", zIndex: 30,
      }}>
        <div>
          <div data-board-title style={{fontFamily: 'Arial, "Microsoft YaHei", sans-serif', color: expanded ? "white" : topic.color, fontSize: 42, lineHeight: 1.15, fontWeight: 900, overflowWrap: "anywhere"}}>{topic.short}</div>
          <div data-board-body style={{marginTop: 24, color: expanded ? "white" : INK, fontSize: 32, lineHeight: 1.4, fontWeight: 600}}>{topic.blurb}</div>
        </div>
      </div>;
    })}
    <svg data-intro-cursor width={68} height={68} viewBox="0 0 32 32" style={{position: "absolute", left: cursorX, top: cursorY, opacity: cursorOpacity, zIndex: 112, overflow: "visible", filter: "drop-shadow(0 0 3px #cce5ff) drop-shadow(0 0 9px #72aaffbb) drop-shadow(0 2px 2px #11182755)"}}>
      <path d="M5.2 3.5 Q3.8 3.1 4.2 5 L9.9 27.1 Q10.4 29.1 11.9 27.6 L17.3 19.2 L26.6 15 Q28.1 14 26.4 13.2 Z" fill="#101318" stroke="#ffffff" strokeWidth={2.4} strokeLinejoin="round" />
    </svg>
    <Sequence from={startFrame + click} durationInFrames={Math.max(1, totalFrames - click)}>
      <Audio src={staticFile(clickAsset)} volume={0.18} />
    </Sequence>
  </>;
};

export const StoryBoard: React.FC<{blocks: BoardBlock[]; accent: string; activeIndex?: number; frame: number}> = ({blocks, accent, activeIndex, frame}) => <div style={{position: "absolute", left: layout.contentLeft, top: 470, width: layout.contentWidth, display: "flex", flexDirection: "column", gap: 28}}>
  {blocks.slice(0, 2).map((block, index) => <div key={index} data-story-card style={{
    ...paper(accent, index === 1), border: `2px solid ${activeIndex === index ? accent : `${accent}66`}`,
    borderRadius: 18, padding: "34px 34px 38px", minHeight: 264,
    boxShadow: activeIndex === index ? `0 0 0 4px ${accent}12` : "0 8px 0 #26374c08",
    opacity: interpolate(frame, [0, 10], [0, 1], clamp),
  }}>
    <div data-story-title style={{color: accent, fontSize: 42, lineHeight: 1.22, fontWeight: 900}}>{block.title}</div>
    <div data-story-body style={{color: INK, fontSize: 36, lineHeight: 1.5, marginTop: 22, fontWeight: 600}}>{block.body}</div>
  </div>)}
</div>;
