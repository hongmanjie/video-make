import {TextSelection, stackedQuoteOpacity} from "./TextSelection";
import {underlineGeometry} from './annotation-geometry.cjs';
import {FollowEnding} from "./FollowEnding";
import {ClosingCard} from "./ClosingCard";
import {cardFocus} from "./EditorialCards";
import {StoryBeats} from "./StoryBeats";
import {SourceTranslationOverlay,SourceTranslationLabel,isSourceOverlay} from './SourceTranslationOverlay';
import mediaStage from "../references/media-stage.json";
import phoneCropSafety from "../references/phone-crop-safety.json";
import React, { useContext } from "react";
import { Aurora, LayoutContext } from "./VisualV5";
import {StudioContext, StudioSurface} from './StudioSurface';
import {DesktopStyle} from './MacDesktop';
import {isWallpaper} from './MacWallpapers';
import { Audio, Video } from "@remotion/media";
import {musicClockAt} from "./soundtrack-clock.cjs";
import {SourceFocus, type SourceFocusPlan} from "./SourceFocus";
import {TextDrag} from './SourcePointer';
import {textDragState} from './text-selection.cjs';
import {
  AbsoluteFill,
  Easing,
  Freeze,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import backgroundLibrary from "./backgrounds.json";
import { captionsData, cueData, topicData } from "./episode-data";
import { CAPTION_FONT_FAMILY, TITLE_FONT_FAMILY } from "./fonts";
import { dissolveFrames, shotFrameWindow } from "./mediaEditing";
import { emphasisTiming } from "./evidenceEffects";
import {ImageTransition,type ImageSwitchPlan} from './ImageTransition';
import {MarkerInk} from './MarkerInk';
import {deckMotion} from './evidence-motion.cjs';
import {readingClocks,readingViewportPose,viewportMask,isReadingFocus,type ReadingClock} from './visual-reading.cjs';
import {
  hasImageDimensions,
  normalizedContainRect,
  mapSourceRectToContain,
  safeSourceRect,
} from "./mediaGeometry";
import type {
  Caption,
  KeyPoint,
  Cue,
  EvidenceMedia,
  MediaCallout,
  Timeline,
  TopicData,
  VisualShot,
} from "./types";

const CAPTIONS = captionsData as Caption[];
const TIMELINE = cueData as unknown as Timeline;
const TOPIC = topicData as TopicData;
const shotsFromTimeline = (timeline: Timeline): VisualShot[] =>
  timeline.visualShots && timeline.visualShots.length > 0
    ? timeline.visualShots
    : timeline.cues
        .filter((cue) => cue.media)
        .map((cue) => ({
          index: cue.index,
          id: cue.id,
          cueIndex: cue.index,
          startMs: cue.startMs,
          endMs: cue.endMs,
          durationMs: cue.durationMs,
          sectionKey: cue.sectionKey,
          media: cue.media,
        }));

const clamp = {
  extrapolateLeft: "clamp" as const,
  extrapolateRight: "clamp" as const,
};

const editorialEase = Easing.bezier(0.16, 1, 0.3, 1);
const legacyStageSize = {width: mediaStage.width - 2 * mediaStage.insetX, height: mediaStage.height - 2 * mediaStage.insetY};
const centeredInset = mediaStage.phoneSafe.feedSideCrop + phoneCropSafety.edgeReservePx;
const centeredSafe = {left: centeredInset, width: mediaStage.fixed.width - 2 * centeredInset, height: mediaStage.fixed.height};
const centeredMediaWidth = (media?: EvidenceMedia, edgeToEdge?: boolean, safeReading?: boolean) =>
  (edgeToEdge && !safeReading) || (safeReading && (media?.readFocus?.length ||
    (media?.kind === 'video' && media.purpose === 'illustration' && media.visualSourceType !== 'official-page-recording'
      && media.footageType !== 'webpage-scroll' && media.footageType !== 'answer-scroll' && media.captureMethod !== 'screen-recording'))) || media?.fit === 'cover' || media?.stageSubjectScale ? mediaStage.fixed.width : centeredSafe.width;
const useEvidenceStageSize = (media?: EvidenceMedia) => {
  const {fixedEvidenceStage, phoneSafe, centeredPhone, edgeToEdgeMedia, safeReading} = useContext(LayoutContext);
  if (centeredPhone) return {width: centeredMediaWidth(media, edgeToEdgeMedia, safeReading), height: centeredSafe.height};
  return phoneSafe ? mediaStage.phoneSafe : fixedEvidenceStage ? mediaStage.fixed : legacyStageSize;
};
// Keep legacy entrances; V5 cuts cleanly unless a visual dissolve is selected.
const MEDIA_CROSSFADE_FRAMES = 6;
const MEDIA_ENTRY_OFFSET_PX = 8;

type BackgroundVariant = {
  id: string;
  label: string;
  pattern: "grid" | "rings" | "dots";
  base: string;
  titleLine1Gradient: string;
  titleLine1Stroke: string;
  titleLine1Shadow: string;
  titleLine2Gradient: string;
  titleLine2Stroke: string;
  titleLine2Shadow: string;
};

const BACKGROUND_LIBRARY = backgroundLibrary as {
  version: number;
  defaultBackgroundId: string;
  variants: BackgroundVariant[];
};

const resolveBackgroundVariant = (topic = TOPIC): BackgroundVariant => {
  const requested = topic.topic?.visualPlan?.backgroundId?.trim();
  const variants = BACKGROUND_LIBRARY.variants;
  return (
    variants.find((variant) => variant.id === requested) ??
    variants.find(
      (variant) => variant.id === BACKGROUND_LIBRARY.defaultBackgroundId,
    ) ??
    variants[0]
  );
};

const BackgroundPattern: React.FC<{
  pattern: BackgroundVariant["pattern"];
}> = ({ pattern }) => {
  const frame = useCurrentFrame();
  const drift = {
    translate: `${interpolate(frame, [0, 3000], [0, 42], {
      ...clamp,
      easing: Easing.linear,
    })}px ${interpolate(frame, [0, 3000], [0, -26], {
      ...clamp,
      easing: Easing.linear,
    })}px`,
  };
  if (pattern === "dots") {
    return (
      <div
        style={{
          position: "absolute",
          inset: -100,
          opacity: 0.3,
          backgroundImage:
            "radial-gradient(rgba(214,196,255,.16) 1.6px, transparent 1.6px)",
          backgroundSize: "46px 46px",
          maskImage:
            "radial-gradient(ellipse at 50% 45%, black 26%, transparent 82%)",
          ...drift,
        }}
      />
    );
  }
  if (pattern === "rings") {
    return (
      <div
        style={{
          position: "absolute",
          inset: -120,
          opacity: 0.26,
          backgroundImage:
            "repeating-radial-gradient(circle at 30% 38%, rgba(122,222,205,.12) 0 1px, transparent 1px 74px)",
          maskImage:
            "radial-gradient(ellipse at 50% 45%, black 24%, transparent 84%)",
          ...drift,
        }}
      />
    );
  }
  return (
    <div
      style={{
        position: "absolute",
        inset: -100,
        opacity: 0.28,
        backgroundImage:
          "linear-gradient(rgba(150,166,202,.13) 1px, transparent 1px), linear-gradient(90deg, rgba(150,166,202,.13) 1px, transparent 1px)",
        backgroundSize: "54px 54px",
        maskImage:
          "radial-gradient(ellipse at 50% 45%, black 24%, transparent 82%)",
        ...drift,
      }}
    />
  );
};

const Background: React.FC = () => {
  const variant = resolveBackgroundVariant();

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: variant.base }}>
      <BackgroundPattern pattern={variant.pattern} />
      <div
        style={{
          position: "absolute",
          left: -180,
          top: 120,
          width: 680,
          height: 680,
          borderRadius: "50%",
          border: "1px solid rgba(255,255,255,.10)",
          boxShadow: "0 0 120px rgba(255,255,255,.05) inset",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: -240,
          bottom: -80,
          width: 700,
          height: 700,
          rotate: "18deg",
          border: "1px solid rgba(255,255,255,.08)",
          background:
            "linear-gradient(135deg, transparent 48%, rgba(255,255,255,.05) 49%, rgba(255,255,255,.05) 51%, transparent 52%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0.18,
          background:
            "repeating-linear-gradient(115deg, transparent 0 118px, rgba(255,255,255,.025) 119px 120px)",
        }}
      />
    </AbsoluteFill>
  );
};

const Header: React.FC<{accent:string;activeShot:VisualShot|null;previousShot:VisualShot|null;topic:TopicData;timeline:Timeline}> = ({accent,topic,timeline}) => {
  const lines=(topic.titleLines?.length?topic.titleLines:timeline.titleLines??[topic.title]).slice(0,2);
  const units=(text:string)=>[...text].reduce((sum,c)=>sum+(/[\u2e80-\uffff]/.test(c)?1:.56),0);
  const concise = (topic.topic.visualPlan?.presentationVersion ?? 1) >= 3;
  const {phoneSafe} = useContext(LayoutContext);
  const inset = concise ? 82 : 58;
  const {light}=useContext(DesktopStyle);
  return <div data-topic-header={concise?'topic-stage-v3':'topic-stage-v2'} style={{position:'absolute',left:inset,right:inset,top:phoneSafe?0:50,height:phoneSafe?mediaStage.fixed.top:245,display:'flex',flexDirection:'column',alignItems:phoneSafe||!concise?'center':'flex-start',justifyContent:'center',gap:concise?12:10}}>
    {!concise && <div style={{fontFamily:CAPTION_FONT_FAMILY,fontSize:21,letterSpacing:5,color:'#C5B4E1',marginBottom:9}}>AI 热点</div>}
    {lines.map((line,i)=><div key={i} style={{fontFamily:TITLE_FONT_FAMILY,fontWeight:900,
      fontSize:Math.min(i?(concise?66:84):98,Math.floor((concise?876:944)/Math.max(1,units(line)))),
      lineHeight:1.13,whiteSpace:'nowrap',letterSpacing:1,color:light?(i?'#131d35':'#174ccc'):(i?'#FAF7FF':accent),
      textShadow:light?'0 3px 1px #ffffffac,0 8px 22px #284ba722':'0 5px 16px #0A061D90'}}>{line}</div>)}
  </div>;
};

const EvidenceWatermark: React.FC<{text:string;media:EvidenceMedia;diagram?:boolean}> = ({text,media,diagram}) => {
  const soft = useContext(LayoutContext).fixedEvidenceStage;
  const reading = ['text','mixed','chart','table'].indexOf(media.contentKind ?? '') >= 0 ||
    media.readability?.mode === 'text' || !!media.textSelection;
  const quantitative = media.contentKind === 'chart' || media.contentKind === 'table';
  return <div data-evidence-watermark aria-hidden style={{position:'absolute',left:'50%',top:'50%',translate:'-50% -50%',
    pointerEvents:'none',fontFamily:soft ? TITLE_FONT_FAMILY : CAPTION_FONT_FAMILY,
    fontSize:soft ? 31 : 32,fontWeight:soft ? 400 : 800,letterSpacing:soft ? 3 : 2,whiteSpace:'nowrap',
    color:'#87a9c8',textShadow:soft ? '0 1px 1px #273d5745' : '0 1px 1px #15203375',
    opacity:diagram ? .055 : quantitative ? .08 : reading ? .12 : .20}}>{text}</div>;
};

const ArrowCallout: React.FC<{
  color: string;
  progress: number;
}> = ({ color, progress }) => (
  <svg
    width="100%"
    height="100%"
    viewBox="0 0 100 100"
    preserveAspectRatio="none"
    style={{
      overflow: "visible",
      filter: "drop-shadow(0 3px 7px rgba(0,0,0,.48))",
    }}
  >
    <path
      d="M 8 22 C 40 18, 57 46, 82 74"
      fill="none"
      stroke={color}
      strokeWidth={6}
      strokeLinecap="round"
      pathLength={1}
      strokeDasharray={1}
      strokeDashoffset={1 - progress}
    />
    <path
      d="M 62 70 L 84 75 L 77 54"
      fill="none"
      stroke={color}
      strokeWidth={6}
      strokeLinecap="round"
      strokeLinejoin="round"
      pathLength={1}
      strokeDasharray={1}
      strokeDashoffset={1 - progress}
    />
  </svg>
);

const CursorCallout: React.FC<{
  color: string;
  progress: number;
}> = ({ color, progress }) => (
  <svg
    width="100%"
    height="100%"
    viewBox="0 0 100 100"
    preserveAspectRatio="none"
    style={{
      overflow: "visible",
      filter: "drop-shadow(0 3px 7px rgba(0,0,0,.55))",
    }}
  >
    <circle
      cx="50"
      cy="52"
      r={28 + progress * 7}
      fill="none"
      stroke={color}
      strokeWidth={2.6}
      opacity={0.32 * progress}
    />
    <g
      transform={`translate(${(1 - progress) * -16}, ${(1 - progress) * -11})`}
      opacity={0.4 + progress * 0.6}
    >
      <path
        d="M 45 32 L 57 66 L 63.5 51.5 L 78.5 49.5 Z"
        fill={color}
        stroke="rgba(4,7,14,.85)"
        strokeWidth={2.6}
        strokeLinejoin="round"
      />
    </g>
  </svg>
);

const HandDrawnCallout: React.FC<{
  type: "circle" | "box" | "underline";
  color: string;
  progress: number;
}> = ({ type, color, progress }) => {
  if (type === "box") {
    return (
      <div
        style={{
          position: "absolute",
          inset: 0,
          border: `6px solid ${color}`,
          borderRadius: 18,
          boxSizing: "border-box",
          opacity: progress,
          transform: `scale(${0.94 + progress * 0.06})`,
          boxShadow: "0 3px 7px rgba(0,0,0,.48)",
        }}
      />
    );
  }

  const solidStyle = {
    fill: "none",
    stroke: color,
    strokeWidth: 7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    vectorEffect: "non-scaling-stroke" as const,
  };
  return (
    <svg
      width="100%"
      height="100%"
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      style={{
        overflow: "visible",
        filter: "drop-shadow(0 3px 7px rgba(0,0,0,.58))",
        opacity: progress,
        transform: `scale(${0.94 + progress * 0.06})`,
        transformOrigin: "50% 50%",
      }}
    >
      {type === "circle" ? (
        <>
          <ellipse cx="50" cy="50" rx="44" ry="40" {...solidStyle} />
          <ellipse
            cx="50"
            cy="50"
            rx="46"
            ry="42"
            {...solidStyle}
            strokeWidth={4}
            opacity={0.72}
            transform="rotate(-3 50 50)"
          />
        </>
      ) : null}
      {type === "underline" ? (
        <path d="M 3 50 C 29 55, 69 45, 97 50" {...solidStyle} />
      ) : null}
    </svg>
  );
};

const isTextCallout = (mark:MediaCallout,media:EvidenceMedia) => mark.targetKind==='text-line' ||
  (!mark.targetKind && !!mark.targetText && media.contentKind==='text');

const EvidenceCallout: React.FC<{
  callout: MediaCallout;
  media: EvidenceMedia;
  durationInFrames: number;
  index: number;
  sourceDisplay?: {x:number;y:number;width:number;height:number};
  clockOffsetMs?:number;
  localFrame: number;
  dragCursor?:boolean;
}> = ({
  callout,
  media,
  durationInFrames,
  index,
  sourceDisplay,
  clockOffsetMs=0,
  localFrame,
  dragCursor,
}) => {
  const frame = localFrame + clockOffsetMs*useVideoConfig().fps/1000;
  const {width:stageWidth,height:stageHeight} = useEvidenceStageSize(media);
  const start = Math.round(durationInFrames * (callout.startProgress ?? 0.18));
  const end = Math.max(
    start + 8,
    Math.round(durationInFrames * (callout.endProgress ?? 0.9)),
  );
  const progress = interpolate(
    frame,
    [start, Math.min(start + 11, end)],
    [0, 1],
    {
      ...clamp,
      easing: editorialEase,
    },
  );
  const opacity = interpolate(
    frame,
    [start, start + 4, Math.max(start + 5, end - 5), end],
    [0, 1, 1, 0],
    clamp,
  );
  const color = callout.color ?? "#FF5E5B";
  const {enabled:modern,unifiedTextDrag} = useContext(LayoutContext);
  const {fps} = useVideoConfig();
  const emphasis = emphasisTiming(callout, frame, fps);
  const markOpacity = callout.startMs == null ? opacity : emphasis.opacity;
  if (modern) {
    if (
      !safeSourceRect(callout) ||
      !hasImageDimensions(media.imageWidth, media.imageHeight) ||
      ["box", "circle", "underline", "highlight"].indexOf(callout.type) < 0 ||
      media.kind !== "image" ||
      (media.fit ?? "contain") !== "contain" ||
      (media.focus && media.focus !== "50% 50%")
    )
      return null;
    const drag = unifiedTextDrag && isTextCallout(callout,media);
    const target = drag ? callout.textBounds ?? callout : callout;
    const r = sourceDisplay ? target : mapSourceRectToContain(
      target,
      media.imageWidth!,
      media.imageHeight!,
      stageWidth,
      stageHeight,
    );
    const canvasWidth = sourceDisplay?.width ?? stageWidth;
    const canvasHeight = sourceDisplay?.height ?? stageHeight;
    const px = {
      x: r.x * canvasWidth,
      y: r.y * canvasHeight,
      w: r.width * canvasWidth,
      h: r.height * canvasHeight,
    };
    if (sourceDisplay) {
      const x = px.x+sourceDisplay.x, y = px.y+sourceDisplay.y;
      if (x<4 || x+px.w>stageWidth-4 || y<8 || y+px.h>stageHeight-8) return null;
    }
    const underline = underlineGeometry({x:px.x,y:px.y,width:px.w,height:px.h});
    if (
      px.w < 12 ||
      px.h < 12 ||
      px.x < 4 ||
      px.y < 4 ||
      px.x + px.w > canvasWidth - 4 ||
      px.y + px.h > canvasHeight - 4
    )
      return null;
    if (drag) {
      const left = sourceDisplay?.x ?? 0, top = sourceDisplay?.y ?? 0;
      const bounds = {x:px.x+left,y:px.y+top,width:px.w,height:px.h};
      const state = textDragState({bounds,startMs:callout.startMs??0,durationMs:callout.drawMs??420},frame*1000/fps);
      return <TextDrag bounds={bounds} cursor={state.cursor} width={stageWidth} height={stageHeight}
        left={-left} top={-top} draw={state.draw} pressed={state.pressed} cursorOpacity={dragCursor?state.opacity:0}/>;
    }
    return (
      <svg
        width={canvasWidth}
        height={canvasHeight}
        style={{
          position: "absolute",
          inset: 0,
          opacity: markOpacity,
          pointerEvents: "none",
          zIndex: 6,
        }}
      >
        {callout.type === 'highlight' ? (
          <MarkerInk x={px.x} y={px.y} width={px.w} height={px.h} progress={emphasis.progress}/>
        ) : null}
        <g fill="none" stroke={color} strokeWidth={4}>
          {callout.type === "box" ? (
            <rect
              x={px.x + 3}
              y={px.y + 3}
              width={px.w - 6}
              height={px.h - 6}
              rx={8}
            />
          ) : null}
          {callout.type === "circle" ? (
            <ellipse
              cx={px.x + px.w / 2}
              cy={px.y + px.h / 2}
              rx={px.w / 2 - 3}
              ry={px.h / 2 - 3}
            />
          ) : null}
          {callout.type === "underline" ? (
            <line
              x1={underline.x1}
              x2={underline.x1 + (underline.x2 - underline.x1) * (callout.animation === "sweep" ? emphasis.progress : 1)}
              y1={underline.y}
              y2={underline.y}
              strokeWidth={underline.strokeWidth}
              strokeLinecap="butt"
            />
          ) : null}
        </g>
      </svg>
    );
  }

  const sourceRect = {
    x: callout.x,
    y: callout.y,
    width: callout.width,
    height: callout.height,
  };
  const mappedRect =
    !sourceDisplay &&
    (media.fit ?? "contain") === "contain" &&
    hasImageDimensions(media.imageWidth, media.imageHeight)
      ? mapSourceRectToContain(
          sourceRect,
          media.imageWidth ?? 0,
          media.imageHeight ?? 0,
          stageWidth,
          stageHeight,
        )
      : sourceRect;
  const canvasWidth = sourceDisplay?.width ?? stageWidth;
  const canvasHeight = sourceDisplay?.height ?? stageHeight;
  const visible = !sourceDisplay || (
    sourceDisplay.y + callout.y * canvasHeight >= 8 &&
    sourceDisplay.y + (callout.y + callout.height) * canvasHeight <= stageHeight - 8
  );
  if (callout.type === 'underline') {
    const line = underlineGeometry({x:mappedRect.x*canvasWidth,y:mappedRect.y*canvasHeight,
      width:mappedRect.width*canvasWidth,height:mappedRect.height*canvasHeight});
    return <svg width={canvasWidth} height={canvasHeight} style={{position:'absolute',inset:0,
      opacity:visible ? markOpacity : 0,pointerEvents:'none',zIndex:6}}>
      <line x1={line.x1} x2={line.x1+(line.x2-line.x1)*(callout.animation==='sweep'?emphasis.progress:progress)}
        y1={line.y} y2={line.y} stroke={color} strokeWidth={line.strokeWidth} strokeLinecap="butt"/>
    </svg>;
  }
  // The authored underline box identifies the text row. Place the visible
  // stroke just below that row so it cannot cross the glyphs.
  const displayRect = mappedRect;
  const isClosed = callout.type === "circle" || callout.type === "box";
  const fullyVisible = !isClosed || visible;
  const annotation =
    callout.type === "cursor" ? (
      <CursorCallout color={color} progress={progress} />
    ) : callout.type === "arrow" ? (
      <ArrowCallout color={color} progress={progress} />
    ) : callout.type === "highlight" ? null : (
      <HandDrawnCallout type={callout.type} color={color} progress={progress} />
    );

  return (
    <div
      style={{
        position: "absolute",
        left: `${displayRect.x * 100}%`,
        top: `${displayRect.y * 100}%`,
        width: `${displayRect.width * 100}%`,
        height: `${displayRect.height * 100}%`,
        opacity: fullyVisible ? opacity : 0,
        pointerEvents: "none",
        filter: "drop-shadow(0 3px 5px rgba(0,0,0,.42))",
        zIndex: 6,
      }}
    >
      {annotation}
    </div>
  );
};

const CameraMedia: React.FC<{
  media: EvidenceMedia;
  durationInFrames: number;
  shotDurationInFrames?: number;
  opening?: boolean;
  dissolveInFrames?: number;
  entryDurationMs?: number;
  entryPreset?: string;
  sourceFocus?: SourceFocusPlan;
  readingMoves?: VisualShot["readingMoves"];
  shotFrom?: number;
  readingClock?:ReadingClock;
  readingEntryMs?:number;
  snapshotFrame?: number;
  videoLeadFrames?:number;
}> = ({ media, durationInFrames, shotDurationInFrames = durationInFrames, opening = false, dissolveInFrames = 0, entryDurationMs = 0, entryPreset, sourceFocus, readingMoves, shotFrom=0, readingClock, readingEntryMs, snapshotFrame, videoLeadFrames=0 }) => {
  const liveFrame = useCurrentFrame();
  const frame = snapshotFrame ?? liveFrame;
  const { fps } = useVideoConfig();
  const layout = useContext(LayoutContext);
  const {width:stageWidth,height:stageHeight} = useEvidenceStageSize(media);
  if(media.viewerTextTreatment?.mode==='parallel-translation')throw new Error('Separate translation panels are retired. Use a measured source-overlay-translation on the original image.');
  if (readingMoves?.length) {
    const now = shotFrom + frame;
    const move = readingMoves.reduce((current, next) => now >= next.startFrame ? next : current);
    // Delay the pointer until the scripted approach. The full frame stays stationary before it.
    const plan = now < move.startFrame ? {...move, preset: "same-source-focus-v1"} : move;
    return <SourceFocus plan={plan} width={stageWidth} height={stageHeight}
      elapsedMs={Math.max(0, now-move.startFrame)*1000/fps} compactPointer/>;
  }
  if(media.textSelection)return <TextSelection media={media} width={stageWidth} height={stageHeight}
    flat={layout.fixedEvidenceStage} refined={layout.phoneSafe} inPlace={layout.centeredPhone} centeredEvidence={layout.paperEvidenceStage}
    edgeToEdge={layout.edgeToEdgeMedia}
    settledPost={readingClock?.settledPost} quickDrag={layout.unifiedTextDrag}
    elapsedMs={frame*1000/fps+(readingClock?.selectionOffsetMs??0)} durationMs={readingClock?.selectionDurationMs??durationInFrames*1000/fps}/>;
  const entryProgress = entryDurationMs > 0 ? interpolate(frame, [0, Math.max(1, Math.round(entryDurationMs*fps/1000))], [0,1], clamp) : 1;
  const imageEntry = entryDurationMs > 0 ? interpolate(entryProgress,[0,.72,1],[.55,1,1],clamp) : 1;
  const moveEntry = entryDurationMs > 0 && entryPreset !== "opacity-only" && !media.focusPush && !media.scroll;
  const maskReveal = entryDurationMs > 0 && entryPreset === 'mask-reveal-v4';
  const deck = entryDurationMs > 0 && entryPreset === 'evidence-deck-v1' ? deckMotion(frame*1000/fps,entryDurationMs) : null;
  // Marking text does not move the page. Whole-frame micro pushes used to
  // restart at every narration cue; only a declared semantic SourceFocus zooms.
  const scale = 1;
  const initialY = maskReveal ? 0 : entryPreset==='card-cut-v1' ? 12 : 32;
  const x = 0;
  const y = 0;
  const opacity =
    layout.enabled
      ? dissolveInFrames > 0
        ? interpolate(frame, [0, dissolveInFrames], [0, 1], { ...clamp, easing: editorialEase })
        : 1
      : shotDurationInFrames <= fps / 2 || !!media.focusPush
      ? 1
      : interpolate(frame, [0, MEDIA_CROSSFADE_FRAMES], [0, 1], {
          ...clamp,
          easing: editorialEase,
        });
  const entryY =
    layout.enabled || ["chart", "table"].indexOf(media.contentKind ?? "") >= 0 || shotDurationInFrames <= fps / 2 || !!media.focusPush
      ? 0
      : interpolate(
          frame,
          [0, MEDIA_CROSSFADE_FRAMES],
          [MEDIA_ENTRY_OFFSET_PX, 0],
          { ...clamp, easing: editorialEase },
        );
  const fit = media.fit ?? "contain";
  const objectPosition = layout.paperEvidenceStage && fit === 'contain' ? '50% 50%' : media.focus ?? '50% 50%';
  const overlayTranslation = media.kind === 'image' && isSourceOverlay(media.viewerTextTreatment);
  const sourceWidth = media.imageWidth ?? 0, sourceHeight = media.imageHeight ?? 0;
  const sourceScale = sourceWidth > 0 && sourceHeight > 0
    ? (fit === 'cover' ? Math.max : Math.min)(stageWidth/sourceWidth,stageHeight/sourceHeight) : 1;
  // Use one native-pixel container for both real source and editorial Chinese.
  // Object-position percentages and edge keywords preserve the source framing.
  const positions = objectPosition.trim().split(/\s+/);
  if (positions.length===1) positions.push('50%');
  const position = (value:string,available:number) => value==='left'||value==='top' ? 0 : value==='right'||value==='bottom' ? available :
    value==='center' ? available/2 : /^[-+]?\d+(?:\.\d+)?%$/.test(value) ? available*parseFloat(value)/100 :
    /^[-+]?\d+(?:\.\d+)?px$/.test(value) ? parseFloat(value) : available/2;
  const sourceX=position(positions[0],stageWidth-sourceWidth*sourceScale);
  const sourceY=position(positions[1],stageHeight-sourceHeight*sourceScale);
  const annotationReview = media.annotationReview;
  const inspection = layout.annotationInspection;
  const verifiedCallouts =
    inspection ||
    (annotationReview?.status === "passed" &&
      annotationReview.coordinatesCheckedInRenderedFrame === true &&
      annotationReview.targetTextVisible === true &&
      annotationReview.doesNotCoverText === true &&
      annotationReview.doesNotPointToWhitespace === true &&
      annotationReview.fullShapeVisible === true)
      ? (media.callouts ?? [])
      : [];
  const annotationElapsed = frame*1000/fps+(readingClock?.annotationOffsetMs??0);
  const dragMarks = layout.unifiedTextDrag ? verifiedCallouts.filter(mark=>isTextCallout(mark,media)) : [];
  const dragging = (mark:MediaCallout) => {
    const start=mark.startMs??0;
    return annotationElapsed>=start && annotationElapsed<start+.66*(mark.drawMs??420);
  };
  const approaching = dragMarks.filter(mark=>annotationElapsed>=(mark.startMs??0)-340);
  const dragCursor = dragMarks.find(dragging) ?? approaching[approaching.length-1];
  const scroll = (() => {
    if (
      media.kind !== "image" ||
      ["chart", "table"].indexOf(media.contentKind ?? "") >= 0 ||
      !media.scroll ||
      !hasImageDimensions(media.imageWidth, media.imageHeight)
    ) {
      return null;
    }
    const plan = readingClock?.settledPost ? {...media.scroll, overviewMs:0} : media.scroll;
    return readingViewportPose(frame*1000/fps+(readingClock?.offsetMs??0),
      readingClock?.durationMs??durationInFrames*1000/fps,plan,sourceWidth,sourceHeight,stageWidth,stageHeight,readingEntryMs,layout.phoneSafe);
  })();
  const readingColumn = media.scroll?.column;
  const readingMask = layout.phoneSafe && scroll && !scroll.settled && readingColumn
    ? viewportMask(stageWidth,stageHeight,{left:scroll.x+readingColumn.x*scroll.scale,
      right:stageWidth-scroll.x-(readingColumn.x+readingColumn.width)*scroll.scale},scroll.progress)
    : undefined;
  const foregroundStyle: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    width: "100%",
    height: "100%",
    objectPosition,
  };
  const videoScale = media.stageSubjectScale;
  const videoStyle: React.CSSProperties = videoScale ? {
    position:'absolute', width:sourceWidth*videoScale, height:sourceHeight*videoScale,
    left:(stageWidth-sourceWidth*videoScale)/2, top:(stageHeight-sourceHeight*videoScale)/2,
  } : foregroundStyle;
  const trimBefore = Math.max(
    0,
    Math.round(((media.trimStartMs ?? 0) / 1000) * fps),
  );
  const trimAfter =
    media.trimEndMs == null
      ? undefined
      : Math.max(trimBefore + 1, Math.round((media.trimEndMs / 1000) * fps));
  const frameRect = !scroll && fit === "contain"
    ? normalizedContainRect(media.imageWidth ?? 0, media.imageHeight ?? 0, stageWidth, stageHeight)
    : { x: 0, y: 0, width: 1, height: 1 };

  if (sourceFocus && frame*1000/fps<sourceFocus.durationMs) {
    return <SourceFocus plan={sourceFocus} width={stageWidth} height={stageHeight} elapsedMs={frame*1000/fps} compactPointer={layout.unifiedTextDrag}/>;
  }
  // The reveal uses the exact first decoded frame. Advance the source clock only after it reaches its full view.
  const video = media.kind!=='video' ? null : !media.loop ? <OffthreadVideo
    src={staticFile(media.asset)} muted trimBefore={trimBefore} trimAfter={trimAfter}
    playbackRate={media.playbackRate??1} style={{...videoStyle,objectFit:fit}}/>
    : <Video src={staticFile(media.asset)} muted loop trimBefore={trimBefore} trimAfter={trimAfter}
      playbackRate={media.playbackRate??1} objectFit={fit} style={videoStyle}/>;

  return (
    <AbsoluteFill
      style={{
        overflow: layout.enabled ? "visible" : "hidden",
        opacity: opacity * (maskReveal || deck ? 1 : imageEntry),
        scale,
        translate: scroll ? "0px 0px" : `${x+(deck?.x??0)}px ${y + entryY + (deck?.y??0) + (moveEntry && !maskReveal && !deck ? interpolate(entryProgress,[0,.72,.9,1],[initialY,1,0,0],clamp) : 0)}px`,
        rotate: deck ? `${deck.rotate}deg` : undefined,
        ...readingMask,
      }}
    >
      {media.kind === "image" ? (
        <>
          {deck && deck.backOpacity>0 ? [1,2].map(n=><div key={n} aria-hidden style={{position:'absolute',left:frameRect.x*stageWidth-n*6,top:frameRect.y*stageHeight+n*6,width:frameRect.width*stageWidth,height:frameRect.height*stageHeight,transform:`rotate(${n*.4}deg)`,border:'1px solid #b4a2d6',background:'#b4a2d6',opacity:deck.backOpacity/n,borderRadius:5}}/>):null}
          {!layout.enabled ? <Img
            src={staticFile(media.asset)}
            style={{
              position: "absolute",
              inset: -34,
              width: "calc(100% + 68px)",
              height: "calc(100% + 68px)",
              objectFit: "cover",
              filter: "blur(28px) brightness(.24) saturate(.8)",
              opacity: layout.enabled ? 0.2 : 0.9,
            }}
          /> : null}
          {scroll ? (
            <div
              data-reading-view={scroll.settled ? 'width' : 'overview'}
              style={{
                position: "absolute",
                left: scroll.x,
                top: scroll.y,
                width: scroll.width,
                height: scroll.height,
              }}
            >
              {overlayTranslation ? <div style={{position:'absolute',inset:0,width:sourceWidth,height:sourceHeight,
                transform:`scale(${scroll.scale})`,transformOrigin:'0 0'}}>
                <Img src={staticFile(media.asset)} style={{position:'absolute',inset:0,width:'100%',height:'100%'}}/>
                <SourceTranslationOverlay treatment={media.viewerTextTreatment} sourceWidth={sourceWidth} sourceHeight={sourceHeight}/>
              </div> : <Img
                src={staticFile(media.asset)}
                style={{ width: "100%", height: "100%", objectFit: "fill" }}
              />}
              {scroll.settled && verifiedCallouts.map((callout, index) => (
                <EvidenceCallout
                  key={callout.id ?? `${callout.type}-${index}`}
                  callout={callout}
                  media={media}
                  durationInFrames={readingClock?Math.round(readingClock.annotationDurationMs*fps/1000):durationInFrames}
                  clockOffsetMs={readingClock?.annotationOffsetMs}
                  localFrame={frame}
                  index={index}
                  sourceDisplay={scroll}
                  dragCursor={dragCursor===callout}
                />
              ))}
            </div>
          ) : (
            overlayTranslation ? <div style={{position:'absolute',left:sourceX,top:sourceY,width:sourceWidth,height:sourceHeight,
              transform:`scale(${sourceScale})`,transformOrigin:'0 0'}}>
              <Img src={staticFile(media.asset)} style={{position:'absolute',inset:0,width:'100%',height:'100%'}}/>
              <SourceTranslationOverlay treatment={media.viewerTextTreatment} sourceWidth={sourceWidth} sourceHeight={sourceHeight}/>
            </div> : maskReveal ? <>
              <Img src={staticFile(media.asset)} style={{...foregroundStyle,objectFit:fit,opacity:.45}} />
              <Img src={staticFile(media.asset)} style={{...foregroundStyle,objectFit:fit,clipPath:`inset(0 ${(1-editorialEase(entryProgress))*100}% 0 0)`}} />
            </> : <Img src={staticFile(media.asset)} style={{ ...foregroundStyle, objectFit: fit }} />
          )}
        </>
      ) : snapshotFrame !== undefined ? <Freeze frame={Math.max(0, snapshotFrame - videoLeadFrames)}>{video}</Freeze>
        : videoLeadFrames === 0 ? video : frame < videoLeadFrames ?
          <Freeze frame={0}>{video}</Freeze> : <Sequence from={videoLeadFrames} layout="none">{video}</Sequence>}
      {overlayTranslation ? <SourceTranslationLabel treatment={media.viewerTextTreatment} style={{top:frameRect.y*stageHeight+10,right:(1-frameRect.x-frameRect.width)*stageWidth+10}}/> : null}
      {layout.enabled && !layout.fixedEvidenceStage && media.stageFill !== "width" ? (
        <div
          aria-hidden
          style={{
            position: "absolute",
            left: frameRect.x * stageWidth - 4,
            top: frameRect.y * stageHeight - 4,
            width: frameRect.width * stageWidth + 8,
            height: frameRect.height * stageHeight + 8,
            border: "1.5px solid rgba(194,168,230,.62)",
            borderRadius: 6,
            boxShadow: "0 10px 26px rgba(7,3,15,.28), 0 0 16px rgba(155,111,201,.07)",
            pointerEvents: "none",
            zIndex: 5,
          }}
        />
      ) : null}
      {!scroll
        ? verifiedCallouts.map((callout, index) => (
            <EvidenceCallout
              key={callout.id ?? `${callout.type}-${index}`}
              callout={callout}
              media={media}
              durationInFrames={readingClock?Math.round(readingClock.annotationDurationMs*fps/1000):durationInFrames}
              clockOffsetMs={readingClock?.annotationOffsetMs}
              localFrame={frame}
              index={index}
              dragCursor={dragCursor===callout}
            />
          ))
        : null}
      {!layout.enabled && media.contextLabel ? (
        <div
          style={{
            position: "absolute",
            right: 24,
            bottom: 18,
            padding: "7px 12px",
            borderRadius: 6,
            background: "rgba(7,14,32,.72)",
            color: "#fff",
            fontFamily: CAPTION_FONT_FAMILY,
            fontSize: 32,
            zIndex: 8,
          }}
        >
          {media.contextLabel}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const MediaStage: React.FC<{ shots: VisualShot[]; entry?: NonNullable<Timeline["accountMotionPolicy"]>["openingImage"]; focusTransitions?: SourceFocusPlan[]; imageTransitions?:ImageSwitchPlan[]; storyBeats?:Timeline["storyBeats"]; followStartMs?:number; carrySelection?:boolean }> = ({ shots, entry, focusTransitions, imageTransitions, storyBeats, followStartMs, carrySelection }) => {
  const {fps, durationInFrames: compositionFrames} = useVideoConfig();
  const studio = useContext(StudioContext);
  const {light,continuousPaper}=useContext(DesktopStyle);
  const {enabled: modern, fixedEvidenceStage: fixed, phoneSafe, centeredPhone, paperEvidenceStage, continuousEvidence, unifiedTextDrag, edgeToEdgeMedia, safeReading} = useContext(LayoutContext);
  const {width:stageWidth,height:stageHeight} = useEvidenceStageSize();
  const endOfStage = followStartMs ?? (fixed ? compositionFrames * 1000 / fps : undefined);
  const clocks=readingClocks(shots,fps,carrySelection,continuousEvidence);
  const frame = useCurrentFrame();
  // read_focus targets (including glass) are already in full canvas coordinates.
  const readingActive = safeReading && shots.some(shot => shot.media?.readFocus?.length &&
    frame >= Math.round(shot.startMs*fps/1000) && frame < Math.round(shot.endMs*fps/1000));
  const card = safeReading && storyBeats?.find(b=>b.kind==='labels' && b.variant && frame>=b.startFrame && frame<b.endFrame);
  const blur = card ? cardFocus((frame-card.startFrame+.4)*1000/fps,(card.endFrame-frame)*1000/fps) : 0;
  const beatWidth = readingActive || card ? mediaStage.fixed.width : stageWidth;
  const quoteIndex = phoneSafe && !centeredPhone ? shots.findIndex(shot => shot.startMs <= (frame+.5)*1000/fps && shot.endMs > (frame+.5)*1000/fps) : -1;
  const quoteShot = shots[quoteIndex];
  const quotePlan = quoteShot?.media?.textSelection;
  const quoteWindow = quoteShot ? shotFrameWindow(quoteShot,fps) : undefined;
  const matte = quotePlan && quoteWindow && quotePlan.selections.some(row=>row.layout==='stacked')
    ? stackedQuoteOpacity(quotePlan,(frame-quoteWindow.from)*1000/fps+(clocks[quoteIndex].selectionOffsetMs??0),
        clocks[quoteIndex].selectionDurationMs??quoteWindow.duration*1000/fps)
    : 0;
  const readingEntry=(index:number) => {
    if (!shots[index]?.media?.scroll?.overviewMs) return undefined;
    const startMs=shots[index].startMs-clocks[index].offsetMs;
    return imageTransitions?.find(move => Math.abs(move.startMs-startMs)<.01)?.durationMs;
  };
  // A shot may declare stageFill="width": the clip then spans the full 1080 canvas width and
  // keeps its own aspect ratio, so the stage grows downward instead of letterboxing inside
  // the 1032x804 evidence box. Used by the three-row model comparison.
  const stageFillHeight = fixed ? null : (() => {
    for (const shot of shots) {
      const source = shot.media;
      if (!source || source.stageFill !== "width") continue;
      const w = source.imageWidth ?? 0, h = source.imageHeight ?? 0;
      if (w > 0 && h > 0) return (mediaStage.width * h) / w;
    }
    return null;
  })();

  return (
    <div data-evidence-stage={centeredPhone ? 'fixed-centered' : phoneSafe ? 'fixed-phone-safe' : fixed ? 'fixed-4x3' : undefined}
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top: fixed ? mediaStage.fixed.top : stageFillHeight ? 300 : modern ? 330 : 495,
        height: fixed ? stageHeight : stageFillHeight ?? mediaStage.height,
        overflow: "hidden",
        backgroundColor: continuousPaper ? 'transparent' : paperEvidenceStage ? '#f4f1e9' : fixed ? '#fff' : modern ? 'transparent' : '#05070C',
        backgroundImage: continuousPaper ? undefined : light ? 'linear-gradient(#f5f9ff,#f5f9ff)' : studio ? 'linear-gradient(125deg,#f7f9fd,#e9eef8 52%,#f3f1fa)' : paperEvidenceStage ? [
          'linear-gradient(90deg,#675b4f17 1px,transparent 1px)',
          'linear-gradient(#675b4f17 1px,transparent 1px)',
          'linear-gradient(90deg,#675b4f0d 1px,transparent 1px)',
          'linear-gradient(#675b4f0d 1px,transparent 1px)',
          'radial-gradient(ellipse at center,#faf8f2,#eeebe3)',
        ].join(',') : undefined,
        backgroundSize: !studio && paperEvidenceStage ? '144px 144px,144px 144px,36px 36px,36px 36px,100% 100%' : undefined,
        backgroundPosition: paperEvidenceStage ? 'center' : undefined,
        borderTop: modern ? undefined : "2px solid rgba(187,174,255,.26)",
        borderBottom: modern ? undefined : "2px solid rgba(187,174,255,.18)",
        boxShadow: modern ? undefined : "0 26px 70px rgba(0,0,0,.46), 0 -18px 48px rgba(0,0,0,.24)",
      }}
    >
      {matte > 0 && quoteShot.media ? <AbsoluteFill style={{opacity:matte,pointerEvents:'none',overflow:'hidden'}}>
        <Img src={staticFile(quoteShot.media.asset)} style={{width:'100%',height:'100%',objectFit:'cover',scale:1.08,filter:'blur(18px) brightness(.90)'}}/>
      </AbsoluteFill> : null}
      <div style={{
        position: "absolute",
        left: centeredPhone ? 0 : phoneSafe ? mediaStage.phoneSafe.left : fixed || stageFillHeight ? 0 : mediaStage.insetX,
        top: fixed || stageFillHeight ? 0 : mediaStage.insetY,
        width: centeredPhone || stageFillHeight ? mediaStage.width : stageWidth,
        height: stageFillHeight ?? stageHeight,
        overflow: phoneSafe ? 'hidden' : undefined,
      }}>
      {shots.map((shot, index) => {
        if (!shot.media) return null;
        const window = shotFrameWindow(shot, fps, index===shots.length-1 ? endOfStage : undefined);
        const startFrame = window.from;
        const baseDuration = modern ? window.duration : Math.max(
          1,
          Math.ceil(((shot.endMs - shot.startMs) / 1000) * fps),
        );
        const switchPlan=modern?imageTransitions?.find(p=>p.id===shot.id):undefined;
        const transitionWidth = centeredPhone ? mediaStage.fixed.width : stageWidth;
        const placeSurface = (media: EvidenceMedia, child: React.ReactNode) => {
          if (!centeredPhone) return child;
          const width = centeredMediaWidth(media, edgeToEdgeMedia, safeReading);
          if (studio) return <StudioSurface media={media} width={width} height={stageHeight} stage={transitionWidth}>{child}</StudioSurface>;
          return <AbsoluteFill style={{background:media.stageMatte}}>
            <div style={{position:'absolute',width,left:(transitionWidth-width)/2,top:0,height:stageHeight,overflow:'hidden'}}>
              {child}
            </div>
          </AbsoluteFill>;
        };
        const openingRise=modern&&!!entry&&entry.id===shot.id&&['evidence-rise-v1','impact-reveal-v2'].indexOf(entry.preset)>=0&&entry.durationMs>0;
        const layered=!!switchPlan||openingRise;
        const fadeIn = modern&&!layered ? dissolveFrames(shot, shots[index - 1]) : 0;
        const fadeOut = modern&&!imageTransitions?.some(p=>p.previousId===shot.id) ? dissolveFrames(shots[index + 1], shot) : 0;
        const candidateFocus = focusTransitions?.find(item=>item.id===shot.id);
        const focusPlan = isReadingFocus(candidateFocus,shot.media,shots[index-1]?.media) ? undefined : candidateFocus;
        const ordinaryEntry = 0; // Appearance belongs to the declared entrance/switch, never a cue boundary.
        const durationInFrames = modern ? baseDuration + fadeOut :
          baseDuration +
          (index + 1 < shots.length && baseDuration > fps / 2 && shots[index + 1].durationMs > 500 ? MEDIA_CROSSFADE_FRAMES : 0);
        const surface=placeSurface(shot.media,<CameraMedia media={shot.media}
          readingMoves={shot.readingMoves} shotFrom={startFrame}
          opening={shot.startMs===0||baseDuration<=fps/2||(index>0&&shots[index-1].durationMs<=500)}
          durationInFrames={durationInFrames} shotDurationInFrames={baseDuration} dissolveInFrames={fadeIn}
          entryDurationMs={layered?0:entry&&entry.id===shot.id&&entry.preset!=='width-reading-v1'?entry.durationMs:ordinaryEntry}
          entryPreset={entry&&entry.id===shot.id?entry.preset:'card-cut-v1'} sourceFocus={focusPlan}
          readingClock={clocks[index]} readingEntryMs={readingEntry(index)} videoLeadFrames={switchPlan?.videoLeadFrames}/>);
        const previous=switchPlan?shots.find(s=>s.id===switchPlan.previousId):undefined;
        const previousDuration=previous?shotFrameWindow(previous,fps).duration:0;
        const shotContent = layered?<ImageTransition media={shot.media} previousMedia={previous?.media??undefined}
          width={transitionWidth} height={stageHeight} fullSurface={fixed} refined={phoneSafe} durationMs={switchPlan?.durationMs??entry!.durationMs} opening={openingRise} openingPreset={entry?.preset} switchPlan={switchPlan}
          attachmentViewports={centeredPhone ? {source:centeredMediaWidth(previous?.media ?? undefined, edgeToEdgeMedia, safeReading),
            target:centeredMediaWidth(shot.media, edgeToEdgeMedia, safeReading), centeredEvidence:paperEvidenceStage} : undefined}
          previous={previous?.media?
            placeSurface(previous.media,<CameraMedia media={previous.media} durationInFrames={previousDuration} shotDurationInFrames={previousDuration}
              readingMoves={previous.readingMoves} shotFrom={shotFrameWindow(previous,fps).from}
              snapshotFrame={Math.max(0,previousDuration-1)}
              videoLeadFrames={imageTransitions?.find(move=>move.id===previous.id)?.videoLeadFrames}
              readingEntryMs={readingEntry(shots.indexOf(previous))}
              sourceFocus={(()=>{const p=focusTransitions?.find(p=>p.id===previous.id);return isReadingFocus(p,previous.media,shots[shots.indexOf(previous)-1]?.media)?undefined:p;})()} readingClock={clocks[shots.indexOf(previous)]}/>)
          :undefined}>{surface}</ImageTransition>:surface;
        return (
          <Sequence
            key={shot.id ?? `${shot.startMs}-${index}`}
            name={`Evidence ${shot.id ?? shot.index}`}
            from={startFrame}
            durationInFrames={durationInFrames}
          >
            {blur>0 ? <AbsoluteFill style={{filter:`blur(${blur*9}px)`}}>{shotContent}</AbsoluteFill> : shotContent}
          </Sequence>
        );
      })}
      {modern ? <div style={{position:'absolute',inset:0,left:centeredPhone ? (mediaStage.fixed.width-beatWidth)/2 : 0,width:beatWidth,pointerEvents:'none'}}>
        <StoryBeats beats={storyBeats} readingInset={readingActive?centeredInset:0} stageWidth={beatWidth} stageHeight={stageHeight} refined={phoneSafe} inPlace={centeredPhone} syncTextCards={unifiedTextDrag} />
      </div> : null}
      </div>
    </div>
  );
};

const HighlightedText: React.FC<{
  text: string;
  terms: string[];
  accent: string;
}> = ({ text, terms, accent }) => {
  const {light}=useContext(DesktopStyle);
  if (terms.length === 0) return <>{text}</>;
  const escaped = terms
    .filter(Boolean)
    .map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (escaped.length === 0) return <>{text}</>;
  const matcher = new RegExp(`(${escaped.join("|")})`, "gi");

  return (
    <>
      {text.split(matcher).map((part, index) =>
        terms.some((term) => term.toLowerCase() === part.toLowerCase()) ? (
          <span
            key={`${part}-${index}`}
            style={{
              color: light?'#95d5ff':accent,
              WebkitTextStroke: light?'0':"3px rgba(13,8,32,.88)",
              textShadow: light?'none':`0 0 18px ${accent}3A, 0 5px 12px rgba(0,0,0,.78)`,
            }}
          >
            {part}
          </span>
        ) : (
          <React.Fragment key={`${part}-${index}`}>{part}</React.Fragment>
        ),
      )}
    </>
  );
};

const BottomCaption: React.FC<{
  caption: Caption | null;
  cue: Cue | null;
  accent: string;
  stageFill?: boolean;
}> = ({ caption, cue, accent, stageFill = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const {enabled: modern, fixedEvidenceStage: fixed, phoneSafe, centeredPhone} = useContext(LayoutContext);
  const {light}=useContext(DesktopStyle);
  if (!caption) return null;
  const startFrame = Math.round((caption.startMs / 1000) * fps);
  const localFrame = Math.max(0, frame - startFrame);
  const lines = caption.lines ?? [caption.text];
  const longestLine = Math.max(...lines.map((line) => line.length));
  const fontSize = caption.fontSize ?? (longestLine > 19 ? 52 : longestLine > 15 ? 57 : 62);
  const safe = centeredPhone ? centeredSafe : mediaStage.phoneSafe;

  return (
    <div
      style={{
        position: "absolute",
        left: phoneSafe ? safe.left : 54,
        right: phoneSafe ? mediaStage.fixed.width - safe.left - safe.width : 54,
        // A stageFill shot owns the whole 1080x1560 frame, so the caption sits over the
        // lower part of the last row (forest floor) instead of covering its black title.
        top: fixed ? mediaStage.fixed.top+mediaStage.fixed.height+90 : stageFill ? 1630 : modern ? 1510 : 1335,
        height: 300,
        display: "flex",
        alignItems: "flex-start",
        justifyContent: "center",
        paddingTop: modern ? 20 : 36,
        opacity: caption.layoutVersion === 2 ? 1 : interpolate(localFrame, [0, 4], [0, 1], {
          ...clamp,
          easing: editorialEase,
        }),
        translate: caption.layoutVersion === 2 ? "0 0" : `0 ${interpolate(localFrame, [0, 6], [14, 0], {
          ...clamp,
          easing: editorialEase,
        })}px`,
      }}
    >
      <div
        style={{
          width: "100%",
          fontFamily: CAPTION_FONT_FAMILY,
          fontSize: phoneSafe ? Math.min(fontSize, caption.phoneSafeFontSize ?? fontSize * (safe.width - 20) / 948) : fontSize,
          lineHeight: 1.26,
          letterSpacing: -0.8,
          fontWeight: 900,
          textAlign: "center",
          color: "#FFFFFF",
          WebkitTextStroke: "4px rgba(4,7,14,.92)",
          paintOrder: "stroke fill",
          textShadow: "0 5px 0 rgba(0,0,0,.50), 0 9px 18px rgba(0,0,0,.72)",
          maxHeight: 175,
          overflow: "hidden",
          ...(light?{background:'rgba(13,24,45,.92)',borderRadius:27,width:'max-content',maxWidth:'100%',
            padding:'16px 28px 20px',boxSizing:'border-box',maxHeight:214,fontWeight:750,
            fontSize:Math.floor(Math.min(fontSize,caption.phoneSafeFontSize??fontSize)*.91),
            WebkitTextStroke:'0',textShadow:'none',boxShadow:'0 9px 23px #16397524'} as React.CSSProperties:{}),
        }}
      >
        {lines.map((line, index) => (
          <div key={`${line}-${index}`} style={{whiteSpace: caption.lines ? "pre" : "normal"}}>
            <HighlightedText
              text={line}
              terms={cue?.accentTerms ?? []}
              accent={accent}
            />
          </div>
        ))}
      </div>
    </div>
  );
};

export const AITopicExplainer: React.FC<{
  layoutPreview?: boolean;
  previewMuted?: boolean;
  previewPoints?: KeyPoint[];
  annotationInspection?: boolean;
  studyTopic?: TopicData;
  studyTimeline?: Timeline;
  studyCaptions?: Caption[];
  studyLabel?: string;
}> = ({
  layoutPreview = false,
  previewMuted = false,
  annotationInspection = false,
  studyTopic,
  studyTimeline,
  studyCaptions,
  studyLabel,
}) => {
  const topic = studyTopic ?? TOPIC;
  const timeline = studyTimeline ?? TIMELINE;
  const captions = studyCaptions ?? CAPTIONS;
  const shots = shotsFromTimeline(timeline);
  const modern = layoutPreview || topic.topic.visualPlan?.layoutVersion === 5;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const timeMs = (frame / fps) * 1000;
  const cue =
    [...timeline.cues]
      .reverse()
      .find((item) => timeMs >= item.startMs && timeMs < item.endMs) ??
    timeline.cues[0] ??
    null;
  const activeShot =
    [...shots]
      .reverse()
      .find((item) => timeMs >= item.startMs && timeMs < item.endMs) ??
    shots[0] ??
    null;
  const activeShotIndex = activeShot ? shots.indexOf(activeShot) : -1;
  const previousShot = activeShotIndex > 0 ? shots[activeShotIndex - 1] : null;
  const caption =
    [...captions]
      .reverse()
      .find((item) => timeMs >= item.startMs && timeMs < item.endMs) ?? null;
  const accent = topic.accent || timeline.accent || "#9B7BFF";
  const musicClock = timeline.backgroundMusic ? musicClockAt(timeMs, timeline.backgroundMusic) : null;
  const endingNow = (timeline.followEnding?.version ?? 0) >= 2 && timeMs >= timeline.followEnding!.startMs;
  const closingCard = timeline.closingCard;
  const closingNow = !!closingCard && timeMs >= closingCard.startMs && timeMs < closingCard.endMs;
  const visualPlan = topic.topic.visualPlan;
  const presentation = visualPlan?.presentationVersion ?? 1;
  const light=isWallpaper(visualPlan?.backgroundMotion);
  const macDiagrams = visualPlan?.diagramTheme==='mac'||(!visualPlan?.diagramTheme&&light);
  const watermarkText = presentation >= 3
    ? visualPlan?.watermarkText ?? (presentation >= 4 ? '今天ai圈发生了什么' : 'AI 热点') : '';

  return (
    <DesktopStyle.Provider value={{light,continuousPaper:light&&visualPlan?.backgroundMotion!=='mac-blue',
      mac:macDiagrams,
      timeMs:musicClock?.absoluteMusicMs??timeMs}}>
    <StudioContext.Provider value={timeline.studio}>
    <LayoutContext.Provider value={{ enabled: modern, annotationInspection, fixedEvidenceStage: modern && presentation >= 5, phoneSafe: modern && presentation >= 6, centeredPhone: modern && presentation >= 7, paperEvidenceStage: modern && presentation >= 8, continuousEvidence: modern && presentation >= 9, unifiedTextDrag: modern && presentation >= 10, edgeToEdgeMedia: modern && presentation >= 11, safeReading: modern && presentation >= 12 }}>
      <AbsoluteFill>
        {closingNow ? <ClosingCard data={closingCard} /> : endingNow ? <FollowEnding data={timeline.followEnding} background={modern ? <Aurora motion={topic.topic.visualPlan?.backgroundMotion} offsetMs={topic.topic.visualPlan?.rhythmOffsetMs} musicTimeMs={visualPlan?.backgroundMotion==='silk'?musicClock?.absoluteMusicMs:musicClock?.musicTimeMs} /> : <Background />} /> : <>
        {modern ? (
          <Aurora motion={topic.topic.visualPlan?.backgroundMotion} offsetMs={topic.topic.visualPlan?.rhythmOffsetMs} musicTimeMs={visualPlan?.backgroundMotion==='silk'?musicClock?.absoluteMusicMs:musicClock?.musicTimeMs} />
        ) : (
          <Background />
        )}
        <Header
          topic={topic}
          timeline={timeline}
          accent={accent}
          activeShot={activeShot}
          previousShot={previousShot}
        />
        <MediaStage shots={shots} entry={timeline.accountMotionPolicy?.openingImage} focusTransitions={timeline.accountMotionPolicy?.focusTransitions} imageTransitions={timeline.accountMotionPolicy?.imageTransitions} storyBeats={timeline.storyBeats} followStartMs={timeline.followEnding?.version===2 ? timeline.followEnding.startMs : undefined} carrySelection={timeline.editorialMotionVersion===1}/>
        {watermarkText && activeShot?.media && <EvidenceWatermark text={watermarkText} media={activeShot.media}
          diagram={macDiagrams && timeline.storyBeats?.some(b=>b.kind==='labels'&&!!b.variant&&frame>=b.startFrame&&frame<b.endFrame)} />}
        {(timeline.followEnding?.version ?? 0) < 2 ? <FollowEnding data={timeline.followEnding} /> : null}
        <BottomCaption caption={caption} cue={cue} accent={accent} stageFill={shots.some((shot) => shot.media?.stageFill === "width")} />
        {studyLabel ? (
          <div
            style={{
              position: "absolute",
              bottom: 24,
              width: "100%",
              textAlign: "center",
              fontSize: 22,
              color: "#91a0b7",
            }}
          >
            {studyLabel}
          </div>
        ) : null}
        </>}
        {!previewMuted ? <Audio src={staticFile(timeline.renderAudioFile ?? timeline.audioFile)} /> : null}
      </AbsoluteFill>
    </LayoutContext.Provider>
    </StudioContext.Provider>
    </DesktopStyle.Provider>
  );
};
