import {SeriesBackground} from "./SeriesBackground";
import {FollowEnding} from "./FollowEnding";
import {DailyInfoCard} from "./DailyInfoCard";
import {EvidenceTranslation,type TranslationTreatment} from './EvidenceTranslation';
import {SourceTranslationOverlay,SourceTranslationLabel} from './SourceTranslationOverlay';
import {SourceFocus, type SourceFocusPlan} from "./SourceFocus";
import {UiSounds, UiSoundCue} from "./UiSounds";
import React from "react";
import {AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {Audio} from "@remotion/media";
import profiles from "./daily-layouts.json";
import {DISPLAY_FONT} from "./NewsHeadline";
import motion from "./daily-motion.json";
import {isStoryCue, chapterOverview, storySummary, activeVisualCue} from "./daily-story-presentation.cjs";
import {sourceTransitionState, SourceTransitionBinding} from "./daily-source-motion";

const L = profiles["landscape-daily-v1"];
const FONT = '"Microsoft YaHei", "Noto Sans SC", Arial, sans-serif';
type Mark = {id: string; type: string; x: number; y: number; width?: number; height?: number; x2?: number; y2?: number; strokeWidth?: number; color?: string; animation?: string; startMs?: number; drawMs?: number; targetText?: string};
type Evidence = {asset: string; sourceId?: string; contentKind?: string; imageWidth: number; imageHeight: number; callouts?: Mark[]; viewerTextTreatment?:TranslationTreatment; scroll?: {from: number; to: number; zoom?: number; path?: {t:number;x:number;y:number}[]}};
type VideoMedia = {asset: string; trimStartMs: number; trimEndMs: number; shotId: string; playbackStartMs?: number};
type VisualMedia = Evidence | VideoMedia;
export type DailyCue = {
  id: string; chapter: string; startMs: number; endMs: number; kind?: string; visualType?: string;
  sceneKey?: string; sceneTitle?: string; sceneHeadlineLines?: string[]; headlineLines?: string[];
  topicShort?: string; topicBlurb?: string; label?: string; accent?: string;
  sourceIds?: string[];
  sceneBlocks?: {title: string; body: string}[]; sceneBlockIndex?: number;
  visualLayout?: string; visualLayoutReason?: string; evidence?: Evidence; focusMarks?: Mark[]; videoMedia?: VideoMedia;
  visualKey?: string; visualStartMs?: number; visualEndMs?: number;
  visuals?: {id?: string | number; startMs: number; endMs: number; media: VisualMedia; focusMarks?: Mark[]; sceneHeadlineLines?: string[]; sceneBlocks?: {title:string;body:string}[]}[];
  motion?: {preset: string; shotId: string; sourceId: string; asset: string; startMs: number; transition?: SourceTransitionBinding};
};
export type DailyCaption = {text: string; startMs: number; endMs: number; lines?: string[]; fontSize?: number};
export type DailyTimeline = {followEnding?: import("./FollowEnding").FollowEndingData; accountMotionPolicy?: {focusTransitions?: SourceFocusPlan[]}; uiSounds?: UiSoundCue[]; durationMs: number; audioFile: string; episodeDate: string; cues: DailyCue[]; motionPolicy?: {version: number}};
export type LandscapeProps = {timeline: DailyTimeline; captions: DailyCaption[]; silent?: boolean};

const isStory = isStoryCue;
const highlighted = (text: string) => text.split(/([A-Za-z][A-Za-z0-9._+\-/]*|\d+(?:[.,]\d+)?%?)/g).map((part, i) =>
  <span key={i} style={{color: /^\d/.test(part) ? "#ffd685" : /^[A-Za-z]/.test(part) ? "#9bdbf8" : undefined}}>{part}</span>);

const SourceImage: React.FC<{cue: DailyCue; timeline: DailyTimeline; currentMs: number; width: number; height: number; animateEntrance?: boolean}> = ({cue, timeline, currentMs, width, height, animateEntrance = true}) => {
  const ev = cue.evidence!;
  if(ev.viewerTextTreatment?.mode==='parallel-translation')return <EvidenceTranslation width={width} height={height} treatment={ev.viewerTextTreatment} elapsedMs={currentMs-cue.startMs} durationMs={cue.endMs-cue.startMs} renderSource={(w,h)=><SourceImage cue={{...cue,evidence:{...ev,viewerTextTreatment:undefined}}} timeline={timeline} currentMs={currentMs} width={w} height={h} animateEntrance={animateEntrance}/>}/>;
  const sourceStart = cue.visualStartMs ?? cue.startMs;
  const sourceEnd = cue.visualEndMs ?? cue.endMs;
  const focus = timeline.accountMotionPolicy?.focusTransitions?.find(item=>item.id===(cue.visualKey ?? cue.id));
  if (focus && currentMs-focus.startMs<focus.durationMs) {
    const previous=timeline.cues.find(item=>item.id===focus.previousId);
    const bounds=focus.toBounds,elapsed=currentMs-focus.startMs;
    const marks=(cue.focusMarks??[]).map(mark=>({
      ...mark,x:bounds.x+mark.x*bounds.width,y:bounds.y+mark.y*bounds.height,
      x2:bounds.x+(mark.x2??mark.x+(mark.width??0))*bounds.width,
      y2:bounds.y+(mark.y2??mark.y)*bounds.height,
      width:(mark.width??0)*bounds.width,height:(mark.height??0)*bounds.height,
      drawProgress:previous?.focusMarks?.some(prior=>prior.id===mark.id&&prior.targetText===mark.targetText)?1:
        Math.max(0,Math.min(1,(elapsed-(mark.startMs??motion.markDelayMs))/(mark.drawMs??motion.markDrawMs))),
    }));
    return <SourceFocus plan={focus} width={width} height={height} elapsedMs={elapsed} marks={marks}/>;
  }
  // A complete source table stays still even if an old cue contains pan data.
  const structured = ["chart", "table"].indexOf(ev.contentKind ?? "") >= 0;
  const scroll = structured ? undefined : ev.scroll;
  const scale = scroll ? width / ev.imageWidth * (scroll.zoom ?? 1) : Math.min(width / ev.imageWidth, height / ev.imageHeight);
  const iw = ev.imageWidth * scale;
  const ih = ev.imageHeight * scale;
  let x = (width - iw) / 2;
  const progress = Math.max(0, Math.min(1, (currentMs - sourceStart) / Math.max(1, sourceEnd - sourceStart)));
  let y = scroll ? -Math.max(0, ih - height) * (scroll.from + (scroll.to - scroll.from) * progress) : (height - ih) / 2;
  if (scroll?.path) {
    const path = scroll.path;
    let a = path[0], b = path[path.length-1];
    for (let i=0;i<path.length-1;i++) if (path[i].t <= progress && progress <= path[i+1].t) {a=path[i];b=path[i+1];break;}
    const f = Math.max(0,Math.min(1,(progress-a.t)/Math.max(1e-9,b.t-a.t)));
    x = -Math.max(0,iw-width)*(a.x+(b.x-a.x)*f);
    y = -Math.max(0,ih-height)*(a.y+(b.y-a.y)*f);
  }
  let first = timeline.cues.findIndex(item=>item.id===cue.id);
  while (!cue.visualKey && first > 0 && !timeline.cues[first - 1].videoMedia && timeline.cues[first - 1].evidence?.asset === ev.asset && (timeline.cues[first - 1].visualLayout ?? "split") === (cue.visualLayout ?? "split") && timeline.cues[first - 1].endMs === timeline.cues[first].startMs) first--;
  const revealStart = cue.visualKey ? sourceStart : timeline.cues[first].startMs;
  const reveal = structured || !animateEntrance || first === 0 ? 1 : interpolate(currentMs - revealStart, [0, motion.sourceRevealMs], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return <div style={{position: "relative", width, height, overflow: "hidden", background: "#fafbfd", opacity: reveal}}>
    <div style={{position:"absolute",left:x,top:y,width:ev.imageWidth,height:ev.imageHeight,transform:`scale(${scale})`,transformOrigin:"0 0"}}>
      <Img src={staticFile(ev.asset)} style={{position:"absolute",inset:0,width:"100%",height:"100%"}} />
      <SourceTranslationOverlay treatment={ev.viewerTextTreatment} sourceWidth={ev.imageWidth} sourceHeight={ev.imageHeight}/>
    </div>
    <SourceTranslationLabel treatment={ev.viewerTextTreatment}/>
    <svg width={width} height={height} style={{position: "absolute", inset: 0, pointerEvents: "none"}}>
      {(cue.focusMarks ?? []).map(mark => {
        const stroke = mark.strokeWidth ?? 4;
        const mx = x + mark.x * iw, my = y + mark.y * ih;
        const mw = (mark.width ?? 0) * iw, mh = (mark.height ?? 0) * ih;
        const closed = ["rect", "circle"].indexOf(mark.type) >= 0;
        if (closed && (mx < stroke || my < stroke || mx + mw > width - stroke || my + mh > height - stroke)) return null;
        const trace = timeline.motionPolicy?.version === 1;
        let markStart = timeline.cues.findIndex(item=>item.id===cue.id);
        while (!cue.visualKey && markStart > 0 && !timeline.cues[markStart - 1].videoMedia && timeline.cues[markStart - 1].evidence?.asset === ev.asset && timeline.cues[markStart - 1].visualLayout === cue.visualLayout && timeline.cues[markStart - 1].focusMarks?.some(m => m.id === mark.id && m.type === mark.type && m.x === mark.x && m.y === mark.y && m.x2 === mark.x2 && m.y2 === mark.y2 && m.width === mark.width && m.height === mark.height)) markStart--;
        const markElapsed = currentMs - (cue.visualKey ? sourceStart : timeline.cues[markStart].startMs);
        const delay = mark.startMs ?? motion.markDelayMs;
        const duration = mark.drawMs ?? motion.markDrawMs;
        const opacity = mark.animation === "static" ? 1 : interpolate(markElapsed, [delay, delay+Math.min(180,duration)], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
        const draw = (trace || mark.animation === "sweep") && mark.animation !== "static" ? interpolate(markElapsed, [delay, delay+duration], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"}) : 1;
        const attrs = {fill: "none", stroke: mark.color ?? "#e17670", strokeWidth: stroke, opacity, strokeLinejoin: "round" as const, strokeLinecap: "round" as const};
        if (mark.type === "rect") return <rect key={mark.id} x={mx} y={my} width={mw} height={mh} rx={7} {...attrs} />;
        if (mark.type === "circle") return <ellipse key={mark.id} cx={mx + mw / 2} cy={my + mh / 2} rx={mw / 2} ry={mh / 2} {...attrs} />;
        const endX = x + (mark.x2 ?? mark.x + (mark.width ?? 0)) * iw;
        const endY = y + (mark.y2 ?? mark.y) * ih;
        if (mark.type === "arrow") {
          const angle = Math.atan2(endY - my, endX - mx), size = 14;
          return <path key={mark.id} d={`M${mx},${my} L${endX},${endY} M${endX - size * Math.cos(angle - 0.5)},${endY - size * Math.sin(angle - 0.5)} L${endX},${endY} L${endX - size * Math.cos(angle + 0.5)},${endY - size * Math.sin(angle + 0.5)}`} {...attrs} />;
        }
        return <line key={mark.id} x1={mx} y1={my} x2={endX} y2={endY} pathLength={1} strokeDasharray="1" strokeDashoffset={1 - draw} {...attrs} />;
      })}
    </svg>
  </div>;
};

const EvidenceCard: React.FC<{
  cue: DailyCue; timeline: DailyTimeline; currentMs: number; fps: number;
  slotWidth: number; story?: DailyCue; opacity?: number; offset?: number; animateEntrance?: boolean;
}> = ({cue, timeline, currentMs, fps, slotWidth, story, opacity = 1, offset = 0, animateEntrance = true}) => {
  const accent = cue.accent ?? story?.accent ?? "#287ea5";
  const video = cue.videoMedia;
  let videoStart = timeline.cues.findIndex(c => c.id === cue.id);
  while (videoStart > 0 && video && timeline.cues[videoStart - 1].videoMedia?.shotId === video.shotId) videoStart--;
  // Move the whole card inside the canvas safe margin. No mask cuts source edges.
  return <div style={{position: "absolute", inset: 0, padding: 12, boxSizing: "border-box", borderRadius: 12, background: "#fff", outline: "1px solid " + accent + "50", boxShadow: "0 16px 46px #32597712", opacity, translate: String(offset) + "px 0"}}>
    {video ? <div style={{width: slotWidth, height: L.evidenceContentHeight, overflow: "hidden", background: "#fafbfd"}}>
      <Sequence from={Math.ceil((video.playbackStartMs ?? timeline.cues[videoStart].startMs) * fps / 1000)} layout="none">
        <OffthreadVideo src={staticFile(video.asset)} muted startFrom={Math.round(video.trimStartMs * fps / 1000)} endAt={Math.round(video.trimEndMs * fps / 1000)} style={{width: slotWidth, height: L.evidenceContentHeight, objectFit: "contain"}} />
      </Sequence>
    </div> : cue.evidence ? <SourceImage cue={cue} timeline={timeline} currentMs={currentMs} width={slotWidth} height={L.evidenceContentHeight} animateEntrance={animateEntrance} /> : <div style={{height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 24, padding: 64, boxSizing: "border-box"}}>
      <div style={{fontSize: 24, color: accent, fontWeight: 800}}>{story?.topicShort}</div>
      <div style={{fontFamily: DISPLAY_FONT, fontSize: 58, lineHeight: 1.35, textAlign: "center", maxWidth: 860}}>{story?.topicBlurb}</div>
      <div style={{width: 80, height: 4, background: accent, borderRadius: 4}} />
    </div>}
  </div>;
};


const DailyOverview: React.FC<{cues: DailyCue[]; currentMs: number; startMs: number}> = ({cues,currentMs,startMs}) => {
  const topics = chapterOverview(cues);
  const count = topics.length;
  const columns = count <= 1 ? 1 : count === 2 || count === 4 ? 2 : 3;
  const rows = Math.max(1,Math.ceil(count/columns));
  const gridTop = 108;
  const gridHeight = L.evidenceContentHeight + 24 - gridTop;
  const compact = rows > 1;
  const padding = compact ? 28 : count === 1 ? 56 : 40;
  const titleSize = compact ? (columns === 3 ? 50 : 56) : count === 1 ? 88 : columns === 2 ? 78 : 66;
  const bodySize = compact ? 32 : count === 1 ? 48 : 42;
  return <div data-daily-overview style={{position:"absolute",left:L.contentLeft,top:L.evidenceTop,width:L.contentWidth,height:L.evidenceContentHeight+24}}>
    <div style={{fontFamily:DISPLAY_FONT,fontSize:52,lineHeight:1.2,color:"#20364e"}}>今日概要</div>
    <div data-topic-card-grid style={{position:"absolute",left:0,right:0,top:gridTop,height:gridHeight,display:"grid",gridTemplateColumns:`repeat(${columns},minmax(0,1fr))`,gridTemplateRows:`repeat(${rows},minmax(0,1fr))`,gap:24}}>
      {topics.map((topic,index) => {
        const progress = Math.max(0,Math.min(1,(currentMs-startMs-index*35)/220));
        return <DailyInfoCard key={topic.chapter} chapter={topic.chapter} kind="overview" toneIndex={index} active style={{minWidth:0,height:"100%",padding,boxSizing:"border-box",translate:`0 ${(1-progress)*8}px`,opacity:.94+.06*progress}} contentStyle={{height:"100%",display:"flex",flexDirection:"column",alignItems:"flex-start"}}>
          <div style={{fontSize:compact?18:22,lineHeight:1.2,fontWeight:800,letterSpacing:2,color:topic.accent,fontVariantNumeric:"tabular-nums"}}>{index<9 ? "0"+String(index+1) : String(index+1)}</div>
          <div style={{marginTop:compact?12:34,fontFamily:DISPLAY_FONT,fontSize:titleSize,lineHeight:1.12,color:"#20364e",overflowWrap:"break-word",maxWidth:"100%"}}>{topic.short}</div>
          {topic.blurb ? <div style={{marginTop:compact?14:22,fontSize:bodySize,lineHeight:1.35,fontWeight:600,color:"#405970",textWrap:"balance",maxWidth:"100%"}}>{topic.blurb}</div> : null}
        </DailyInfoCard>;
      })}
    </div>
  </div>;
};

export const LandscapeDaily: React.FC<LandscapeProps> = ({timeline, captions, silent = false}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const currentMs = frame / fps * 1000;
  if ((timeline.followEnding?.version ?? 0) >= 2 && currentMs >= timeline.followEnding!.startMs) return <AbsoluteFill>
    <FollowEnding data={timeline.followEnding} theme="daily" silent={silent} />
    {!silent ? <Audio src={staticFile(timeline.audioFile)} /> : null}
  </AbsoluteFill>;
  const cues = timeline.cues;
  const originalCue = cues.find(c => currentMs >= c.startMs && currentMs < c.endMs) ?? cues[cues.length - 1];
  const visual = originalCue.visuals?.find(v => currentMs >= v.startMs && currentMs < v.endMs);
  const cue = activeVisualCue(originalCue, currentMs);
  const stories = cues.filter(isStory);
  const chapterCues = stories.filter((c, i) => stories.findIndex(s => s.chapter === c.chapter) === i);
  const brandCue = !isStory(cue);
  const brandIntro = cue.kind === "fixedIntro" || cue.visualType === "intro";
  const story = isStory(cue) ? cue : undefined;
  const scene = brandCue ? undefined : visual ? cue : cues.find(c => c.chapter === story?.chapter && c.sceneKey === story?.sceneKey) ?? story;
  const wide = cue.visualLayout === "evidence-wide";
  const accent = story?.accent ?? "#287ea5";
  const slotWidth = wide ? L.wideEvidenceContentWidth : L.evidenceContentWidth;
  const activeIndex = chapterCues.findIndex(c => c.chapter === story?.chapter);
  const caption = captions.find(c => currentMs >= c.startMs && currentMs < c.endMs) ?? [...captions].reverse().find(c => c.endMs <= currentMs && currentMs - c.endMs <= 120);
  const summary = storySummary(originalCue, scene ?? originalCue);
  const titleLines = summary.headlineLines;
  const sceneProgress = scene?.id === stories[0]?.id ? 1 : interpolate(currentMs - (scene?.startMs ?? 0), [0, 280], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const useMotion = timeline.motionPolicy?.version === 1;
  const hasFocus = timeline.accountMotionPolicy?.focusTransitions?.some(item=>item.id===(cue.visualKey ?? cue.id));
  const sourceTransition = brandCue || hasFocus ? null : sourceTransitionState(cues, cue, currentMs, useMotion);
  const chapterEnd = story ? Math.max(...stories.filter(c => c.chapter === story.chapter).map(c => c.endMs)) : 0;
  const chapterStart = story ? chapterCues.find(c => c.chapter === story.chapter)?.startMs ?? 0 : 0;
  const chapterProgress = interpolate(currentMs, [chapterStart, Math.max(chapterStart + 1, chapterEnd)], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return <AbsoluteFill style={{background: "#eef5fc", color: "#1d3047", fontFamily: FONT}}>
    <SeriesBackground />
    <div style={{position: "absolute", left: 72, right: 72, top: 38, display: "flex", alignItems: "center", gap: 22}}>
      <div style={{fontWeight: 900, fontSize: 30, padding: "8px 12px", background: "#1f405b", color: "white", borderRadius: 10}}>AI</div>
      <div style={{fontSize: 34, fontWeight: 900}}>资源速递</div>
      {wide ? <div style={{marginLeft: 22, fontSize: 36, fontFamily: DISPLAY_FONT, color: accent}}>{scene?.sceneTitle ?? summary.headlineLines.join(" ")}</div> : null}
      <div style={{marginLeft: "auto", color: "#6c8196", fontSize: 27, fontWeight: 700}}>{timeline.episodeDate.replace(/-/g, ".")}</div>
    </div>
    <div style={{position: "absolute", left: 72, right: 72, top: 123, display: "flex", gap: 16}}>
      {chapterCues.map((c, i) => <div key={c.chapter} style={{position: "relative", overflow: "hidden", flex: chapterCues.length === 1 ? "0 0 280px" : 1, minWidth: 0, padding: "10px 18px", background: i === activeIndex ? "#ffffff" : "#ffffff70", border: `1px solid ${i === activeIndex ? accent + "77" : "#afc5d63b"}`, borderRadius: 10, display: "flex", gap: 12, alignItems: "center", color: i === activeIndex ? accent : "#718398"}}>
        <span style={{fontSize: 19, opacity: 0.8, fontVariantNumeric: "tabular-nums"}}>{`0${i + 1}`}</span>
        <span style={{fontSize: 27, fontWeight: 800, whiteSpace: "nowrap"}}>{c.topicShort ?? c.label}</span>
        {useMotion && i === activeIndex ? <div style={{position:"absolute", left:0, bottom:0, height:3, width:`${chapterProgress*100}%`, background:accent, opacity:0.65}} /> : null}
      </div>)}
    </div>
    {!wide && scene ? <div style={{position: "absolute", left: L.contentLeft, top: 241, width: L.storyWidth, opacity: sceneProgress}}>
      <div style={{width: useMotion ? interpolate(currentMs - (scene.startMs ?? 0), [0, motion.chapterSweepMs], [16, 72], {extrapolateLeft:"clamp", extrapolateRight:"clamp"}) : 54, height: 5, borderRadius: 4, background: accent, marginBottom: 24}} />
      <div style={{fontFamily: DISPLAY_FONT, fontSize: L.headlineFontSize, lineHeight: 1.2, letterSpacing: 0.5, color: "#20364e"}}>{titleLines.map((line, i) => <div key={i} style={{whiteSpace: "normal", overflowWrap: "break-word"}}>{line}</div>)}</div>
      <div style={{marginTop: 46, display: "flex", flexDirection: "column", gap: 26}}>
        {summary.blocks.map((block, i) => <DailyInfoCard key={i} kind="summary" toneIndex={Math.max(0,activeIndex)} active={i === (cue.sceneBlockIndex ?? 0)} style={{padding: "20px 22px 22px", borderRadius: 12, borderLeft: `4px solid ${i === (cue.sceneBlockIndex ?? 0) ? accent : "#bfcedb"}`}}>
          {block.title ? <div style={{fontSize: L.blockTitleFontSize, fontWeight: 800, color: accent, marginBottom: 9}}>{block.title}</div> : null}
          <div style={{fontSize: L.blockFontSize, lineHeight: 1.42, fontWeight: 700, textWrap: "balance"}}>{block.body}</div>
        </DailyInfoCard>)}
      </div>
    </div> : null}
    {brandIntro ? <DailyOverview cues={cues} currentMs={currentMs} startMs={cue.startMs} /> : <div style={{position: "absolute", left: wide ? L.contentLeft : L.evidenceLeft, top: L.evidenceTop, width: slotWidth + 24, height: L.evidenceContentHeight + 24, overflow: "visible", background: sourceTransition ? "#fff" : undefined, borderRadius: 12}}>
      {sourceTransition && sourceTransition.outgoing.opacity > 0 ? <EvidenceCard key={"outgoing-" + sourceTransition.previous.id} cue={sourceTransition.previous} timeline={timeline} currentMs={sourceTransition.previousMs} fps={fps} slotWidth={slotWidth} opacity={sourceTransition.outgoing.opacity} offset={sourceTransition.outgoing.x} animateEntrance={false} /> : null}
      {brandCue ? <div style={{position: "absolute", inset: 0, padding: 12, boxSizing: "border-box", borderRadius: 12, background: "#fff", outline: "1px solid #287ea550", boxShadow: "0 16px 46px #32597712", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 20}}>
        <div style={{fontFamily: DISPLAY_FONT, fontSize: 64, lineHeight: 1.2, fontWeight: 900, color: "#20364e"}}>{brandIntro ? "AI 晚报" : "感谢收听"}</div>
        <div style={{fontSize: 30, fontWeight: 700, color: "#287ea5"}}>{brandIntro ? "今日资讯" : "明天见"}</div>
      </div> : <EvidenceCard cue={cue} timeline={timeline} currentMs={currentMs} fps={fps} slotWidth={slotWidth} story={story} opacity={sourceTransition?.incoming.opacity ?? 1} offset={sourceTransition?.incoming.x ?? 0} animateEntrance={!sourceTransition} />}
    </div>}
    <FollowEnding data={timeline.followEnding} theme="daily" silent={silent} />
    {caption ? <div style={{position: "absolute", left: 72, right: 72, bottom: L.captionBottom, display: "flex", justifyContent: "center", pointerEvents: "none"}}>
      <div style={{maxWidth: L.captionTextWidth + 60, padding: "14px 30px", background: "#162a40f5", color: "#fff", fontSize: caption.fontSize ?? L.captionFontSize, fontWeight: 800, lineHeight: 1.22, letterSpacing: L.captionSpacing, borderRadius: 14, textAlign: "center", boxShadow: "0 8px 24px #10273b12"}}>
        {(caption.lines ?? [caption.text]).map((line, i) => <div key={i} style={{whiteSpace: "pre"}}>{highlighted(line)}</div>)}
      </div>
    </div> : null}
    {!silent ? <Audio src={staticFile(timeline.audioFile)} /> : null}
    <UiSounds cues={timeline.uiSounds} silent={silent} />
  </AbsoluteFill>;
};
