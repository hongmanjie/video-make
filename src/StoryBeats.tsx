import React from 'react';
import {EditorialCards} from './EditorialCards';
import {LayoutContext} from './VisualV5';
import {AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {CAPTION_FONT_FAMILY, TITLE_FONT_FAMILY} from './fonts';
import {ChartScoreGlass, type ChartScoreTarget} from './ChartScoreGlass';
import {IN_PLACE_GROWTH, TextGlass} from './TextGlass';
import {SourceTranslationOverlay} from './SourceTranslationOverlay';
import type {EvidenceMedia} from './types';
import {MotionDiagram,type Diagram} from './MotionDiagram';
import {MacDiagram} from './MacDiagram';
import {DesktopStyle} from './MacDesktop';
import {StudioContext} from './StudioSurface';

type Label = {frame: number; text: string; label?: string};
type TextRect = {x:number;y:number;width:number;height:number};
type TextLiftTarget = {asset:string;sourceWidth:number;sourceHeight:number;x:number;y:number;scale:number;
  bounds:TextRect;lines?:TextRect[];region?:boolean;viewerTextTreatment?:EvidenceMedia['viewerTextTreatment']};

export type StoryBeat = {id: string; startFrame: number; endFrame: number} & (
  | {kind: 'reaction'; text: string; captionInAsset?: boolean; asset?: string; variant?: 'gray-punch'; revealFrame?: number; motion?: {asset: string; trimBefore: number; zoom?: number}}
  | {kind: 'labels'; align: 'left' | 'center' | 'right'; labels: Label[]; variant?: 'parameters' | 'text'; diagram?:Diagram}
  | {kind: 'aa-score'; target: ChartScoreTarget}
  | {kind: 'evidence-lift'; target: TextLiftTarget; attention?: 'blur-context'}
  | {kind: 'accent'}
);

const enterEase = Easing.bezier(.18, .8, .25, 1);
const bounds = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const ReactionDrawing = () => <svg aria-hidden width="216" height="162" viewBox="0 0 216 162" fill="none">
  <path d="M33 68 21 52 M28 89 10 84 M181 59 195 43 M189 81 206 76" stroke="#bd9bff" strokeWidth="6" strokeLinecap="round" />
  <rect x="52" y="26" width="112" height="107" rx="38" fill="#d9c3ff" stroke="#5130a3" strokeWidth="5" />
  <path d="M75 60 93 53 M119 52l18 5 M105 128l14 20 11-18" stroke="#5130a3" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
  <ellipse cx="81" cy="76" rx="7.5" ry="10" fill="#261746" /><ellipse cx="130" cy="76" rx="7.5" ry="10" fill="#261746" />
  <ellipse cx="107" cy="102" rx="8" ry="7" fill="#5130a3" />
</svg>;

const MotionReaction: React.FC<{beat: Extract<StoryBeat, {kind: 'reaction'}>; height: number}> = ({beat, height}) => {
  if (!beat.motion) return null;
  return <Sequence from={beat.startFrame} durationInFrames={beat.endFrame - beat.startFrame} layout="none">
    <OffthreadVideo src={staticFile(beat.motion.asset)} trimBefore={beat.motion.trimBefore} muted
      style={{width: '100%', height, display: 'block', objectFit: 'contain', scale: beat.motion.zoom ?? 1}} />
  </Sequence>;
};

const CatalogCut: React.FC<{beat: Extract<StoryBeat, {kind: 'reaction'}>}> = ({beat}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const elapsed = (frame - beat.startFrame) * 1000 / fps;
  const scale = interpolate(elapsed, [0, 110, 215], [.93, 1.018, 1], {...bounds, easing: enterEase});
  return <AbsoluteFill data-story-beat={beat.id} data-reaction-treatment="catalog-cut" style={{zIndex: 50,
    pointerEvents: 'none', overflow: 'hidden', alignItems: 'center', justifyContent: 'center',
    background: 'radial-gradient(ellipse at center, #414049, #24242c 80%)'}}>
    <div style={{width: 768, maxWidth: '84%', borderRadius: 18, overflow: 'hidden', background: '#202027',
      boxShadow: '0 24px 72px #0d0c1180', scale}}>
      <MotionReaction beat={beat} height={650}/>
    </div>
  </AbsoluteFill>;
};

const GrayPunch: React.FC<{beat: Extract<StoryBeat, {kind: 'reaction'}>}> = ({beat}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const elapsed = (frame - beat.startFrame) * 1000 / fps;
  const after = (frame - (beat.revealFrame ?? beat.startFrame)) * 1000 / fps;
  const beforeEnd = (beat.endFrame - frame) * 1000 / fps;
  const inProgress = interpolate(elapsed, [0, 130], [.75, 1], {...bounds, easing: enterEase});
  const out = interpolate(beforeEnd, [0, 100], [0, 1], bounds);
  const gray = interpolate(after, [0, 130], [.26, 1], bounds);
  const impact = after < 0 ? 0 : interpolate(after, [0, 100, 235], [.79, 1.06, 1], {...bounds, easing: enterEase});
  return <AbsoluteFill data-story-beat={beat.id} data-reaction-treatment="gray-punch" style={{
    zIndex: 50, pointerEvents: 'none', overflow: 'hidden', justifyContent: 'center', alignItems: 'center'}}>
    <div style={{position: 'relative', width: '100%', height: 610, overflow: 'hidden', borderRadius: 16,
      backgroundColor: '#27282d', opacity: inProgress * out, scale: .94 + .06 * inProgress,
      boxShadow: '0 22px 62px #0d0b164f'}}>
      <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center',
        filter: after >= 0 ? `grayscale(${gray * .88}) brightness(${1 - gray * .43})` : undefined}}>
        {beat.motion ? <MotionReaction beat={beat} height={610} /> : beat.asset ?
          <Img src={staticFile(beat.asset)} alt="" style={{width: '100%', height: '100%', objectFit: 'contain'}} /> :
          <ReactionDrawing />}
      </AbsoluteFill>
      {after >= 0 && !beat.captionInAsset ? <AbsoluteFill data-punch-title style={{alignItems: 'center', justifyContent: 'center',
        padding: '0 54px', color: '#fff', fontSize: beat.text.length > 9 ? 92 : 122, lineHeight: 1.08,
        fontFamily: TITLE_FONT_FAMILY, letterSpacing: -1, textAlign: 'center',
        opacity: interpolate(after, [0, 90], [.67, 1], bounds), scale: impact, rotate: '-3deg',
        textShadow: '0 7px 0 #1d1f2b, 0 13px 27px #0d0e16'}}>
        <span style={{transform: 'skewX(-5deg)', overflowWrap: 'anywhere'}}>{beat.text}</span>
      </AbsoluteFill> : null}
    </div>
  </AbsoluteFill>;
};

const EvidenceCards: React.FC<{beat: Extract<StoryBeat, {kind: 'labels'}>; frame: number; fps: number; syncTextCards?: boolean}> = ({beat, frame, fps, syncTextCards}) => {
  const elapsed = (from: number) => (frame - from) * 1000 / fps;
  const rise = (from: number) => interpolate(elapsed(from), [0, 230], [0, 1], {...bounds, easing: enterEase});
  const fade = interpolate(-elapsed(beat.endFrame), [0, 185], [0, 1], bounds);
  const reveal = rise(beat.startFrame)*fade;
  const textOnly = beat.variant === 'text';
  return <AbsoluteFill data-text-cards={textOnly ? beat.id : undefined} data-parameter-cards={textOnly ? undefined : beat.id} style={{
    zIndex: 50, pointerEvents: 'none', alignItems: 'center', justifyContent: 'center',
    fontFamily: CAPTION_FONT_FAMILY,
  }}>
    <AbsoluteFill style={{background: '#151124', opacity: .5*reveal, backdropFilter: 'blur(7px)'}} />
    <div style={{position: 'relative', width: textOnly ? 760 : 650, maxWidth: '84%', display: 'grid', gap: 17,
      opacity: fade, translate: `0 ${(1-fade)*-10}px`}}>
      {beat.labels.map(item => {
        const scale = rise(item.frame);
        const valueUnits = [...item.text].reduce((sum,char)=>sum+(/[\u2e80-\uffff]/.test(char) ? 1 : .64),0);
        const valueSize = textOnly ? Math.max(46,Math.min(62,Math.floor(654/Math.max(1,valueUnits))))
          : Math.min(56, Math.floor(354 / Math.max(1,valueUnits)));
        const flare = Math.sin(Math.PI*interpolate(elapsed(item.frame), [65, 410], [0, 1], bounds))*scale;
        return <div key={item.frame} style={{
          visibility: frame < item.frame ? 'hidden' : 'visible', position:'relative', overflow: 'hidden',
          minHeight: textOnly ? 130 : 112, boxSizing: 'border-box', padding: '14px 30px 14px 26px',
          display: 'flex', alignItems: 'center', justifyContent: textOnly ? 'center' : 'space-between', gap: 22,
          border: '1.5px solid #c3cafca1', borderRadius: 19,
          background: 'linear-gradient(110deg,#252541fa,#18152bf5 64%,#212140fa)',
          boxShadow: 'inset 0 1px 1px #ffffff44, 0 10px 28px #14102454',
          opacity: textOnly && syncTextCards ? .88 + .12*scale : scale,
          transform: `translateY(${20*(1-scale)}px) scale(${.96+.04*scale})`,
          clipPath: textOnly && syncTextCards ? undefined : `inset(0 ${36*(1-scale)}% 0 0 round 19px)`,
        }}>
          {!textOnly && <div style={{display:'flex', alignItems:'center', gap:14, minWidth:0}}>
            <div style={{width:3, height:30, flexShrink:0, borderRadius:4, background:'linear-gradient(#a0f9e6,#a998fc)'}} />
            <div style={{fontSize:32, lineHeight:1.12, color:'#e1d9f0', fontWeight:700}}>{item.label}</div>
          </div>}
          <div style={{color:'#f8f7ff', fontVariantNumeric:'tabular-nums', fontSize:valueSize,
            lineHeight:textOnly ? 1.12 : 1.03, fontWeight:900, whiteSpace:textOnly ? 'normal' : 'nowrap',
            textAlign:textOnly ? 'center' : undefined, textWrap:textOnly ? 'balance' : undefined,
            overflowWrap:textOnly ? 'anywhere' : undefined}}>{item.text}</div>
          <AbsoluteFill style={{opacity:flare*.23, background:'linear-gradient(115deg,transparent 44%,#d2e9ff 51%,transparent 58%)',
            translate:`${(2*scale-1)*70}% 0`, pointerEvents:'none'}} />
        </div>;
      })}
    </div>
  </AbsoluteFill>;
};

export const StoryBeats: React.FC<{beats?: StoryBeat[]; readingInset?:number; stageWidth: number; stageHeight: number; refined?: boolean; inPlace?: boolean; syncTextCards?: boolean}> = ({
  beats = [], readingInset=0, stageWidth, stageHeight, refined, inPlace, syncTextCards,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {safeReading}=React.useContext(LayoutContext);
  const {mac}=React.useContext(DesktopStyle);
  const studio=React.useContext(StudioContext);
  const beat = beats.find(b => b.kind !== 'accent' && frame >= b.startFrame && frame < b.endFrame);
  if (!beat || beat.kind === 'accent') return null;
  if (beat.kind === 'evidence-lift') {
    const {asset,sourceWidth,sourceHeight,bounds:target,lines,region,viewerTextTreatment}=beat.target;
    const surface=studio?.surfaces[asset];
    const lane=surface?.offsetX!==undefined && !readingInset ? surface : undefined;
    const ratio=lane ? lane.width/stageWidth : 1;
    const x=lane ? (stageWidth-lane.width)/2+(lane.offsetX??0)+beat.target.x*ratio : beat.target.x;
    const y=lane ? stageHeight/2+(beat.target.y-stageHeight/2)*ratio : beat.target.y;
    const scale=beat.target.scale*ratio;
    const elapsed=(frame-beat.startFrame)*1000/fps;
    const remaining=(beat.endFrame-frame)*1000/fps;
    const lift=safeReading ? interpolate(elapsed,[0,230],[0,1],{...bounds,easing:Easing.bezier(.2,.72,.24,1)})*
      interpolate(remaining,[0,170],[0,1],{...bounds,easing:Easing.bezier(.3,0,.25,1)})
      : interpolate(elapsed,[0,240],[0,1],{...bounds,easing:enterEase})*Math.min(1,remaining/150);
    const edge=readingInset;
    const clearance={left:(x-edge)/scale+target.x,right:((lane?.width??stageWidth)-edge-x)/scale-target.x-target.width};
    const xRoom=Math.min(clearance.left,clearance.right)*scale-(safeReading?12:7);
    const yRoom=Math.min(y+target.y*scale,stageHeight-y-(target.y+target.height)*scale)-7;
    // Compensate for the narrower table only within the original space budget.
    const regionGrowth=safeReading ? Math.min(.76,1.52/ratio-1) : .76;
    const growth=Math.max(0,Math.min(region ? regionGrowth : inPlace ? IN_PLACE_GROWTH : refined ? .32 : .105,2*xRoom/(target.width*scale),yRoom/(target.height*scale)));
    const source=<div style={{position:'absolute',left:0,top:0,width:sourceWidth,height:sourceHeight}}>
      <Img src={staticFile(asset)} style={{position:'absolute',inset:0,width:sourceWidth,height:sourceHeight}} />
      <SourceTranslationOverlay treatment={viewerTextTreatment} sourceWidth={sourceWidth} sourceHeight={sourceHeight}/>
    </div>;
    return <>
      {beat.attention==='blur-context' && lift>0 && <AbsoluteFill data-context-focus="blur-context"
        style={{zIndex:23,pointerEvents:'none',backdropFilter:refined ? `blur(${(inPlace ? 3.5 : 5.5)*lift}px)` : `blur(${6.5*lift}px) brightness(${1-.075*lift})`}}/>}
      <div style={{position:'absolute',left:x,top:y,width:sourceWidth,height:sourceHeight,scale,transformOrigin:'0 0',zIndex:24}}>
        {(inPlace ? [target] : lines ?? [target]).map(row => <TextGlass key={row.y} id={beat.id} bounds={row} source={source}
          pixelScale={scale} clearance={safeReading?clearance:undefined} growth={growth} lift={lift} elapsedMs={elapsed} refined={refined}/>)}
      </div>
    </>;
  }
  if (beat.kind === 'aa-score') return <ChartScoreGlass target={beat.target} width={stageWidth} height={stageHeight} inPlace={inPlace}
    elapsedMs={(frame-beat.startFrame)*1000/fps} remainingMs={(beat.endFrame-frame)*1000/fps} />;
  if (safeReading && beat.kind==='labels' && beat.diagram) {
    const DiagramView=mac?MacDiagram:MotionDiagram;
    return <DiagramView beat={beat} frame={frame} fps={fps}/>;
  }
  if (safeReading && beat.kind==='labels' && beat.variant) return <EditorialCards beat={beat} frame={frame} fps={fps}/>;
  if (beat.kind === 'labels' && beat.variant) return <EvidenceCards beat={beat} frame={frame} fps={fps} syncTextCards={syncTextCards} />;
  if (beat.kind === 'reaction' && beat.variant === 'gray-punch') return <GrayPunch beat={beat} />;
  if (beat.kind === 'reaction' && beat.captionInAsset) return <CatalogCut beat={beat} />;
  const elapsed = (frame - beat.startFrame) * 1000 / fps;
  const remaining = (beat.endFrame - frame) * 1000 / fps;
  const exit = interpolate(remaining, [0, 150], [0, 1], bounds);
  const enter = (from: number) => interpolate((frame - from) * 1000 / fps, [0, 180], [0, 1], {...bounds, easing: enterEase});
  return <AbsoluteFill data-story-beat={beat.id} style={{pointerEvents: 'none', justifyContent: 'center',
    alignItems: 'center', fontFamily: CAPTION_FONT_FAMILY, overflow: 'hidden', zIndex: 50}}>
    <AbsoluteFill style={{background: '#120921', opacity: .38 * enter(beat.startFrame) * exit}} />
    {beat.kind === 'reaction' ? <div style={{position: 'relative', boxSizing: 'border-box', width: 660, maxWidth: '85%',
      borderRadius: 34, padding: '26px 32px', color: '#271746', background: '#f3eaff', textAlign: 'center',
      boxShadow: '0 28px 88px #110b2699', opacity: interpolate(elapsed, [0, 70], [.34, 1], bounds) * exit,
      transform: `translateY(${(1 - enter(beat.startFrame)) * 28}px) scale(${.88 + .12 * enter(beat.startFrame)})`}}>
      {beat.motion ? <MotionReaction beat={beat} height={360} /> : beat.asset ? <Img src={staticFile(beat.asset)} alt="" style={{width: '100%', height: 306, objectFit: 'contain', display: 'block'}} /> : <ReactionDrawing />}
      <div style={{fontSize: beat.text.length > 10 ? 42 : 62, lineHeight: 1.2, fontWeight: 900, overflowWrap: 'anywhere'}}>{beat.text}</div>
    </div> : <div style={{position: 'relative', width: '100%', padding: '0 7%', boxSizing: 'border-box', display: 'flex',
      flexDirection: 'column', gap: 16, alignItems: ({left: 'flex-start', center: 'center', right: 'flex-end'} as const)[beat.align], opacity: exit}}>
      {beat.labels.map((label, i) => {
        const p = enter(label.frame);
        const visible = frame >= label.frame;
        return <div key={label.frame} data-story-label={visible ? i + 1 : undefined} aria-hidden={!visible}
          style={{visibility: visible ? 'visible' : 'hidden', opacity: .28 + .72 * p,
          transform: `translateY(${(1 - p) * 24}px) scale(${.96 + .04 * p})`, transformOrigin: '50% 50%',
          background: '#f6efff', color: '#2b1b4b', borderRadius: 20, padding: '12px 24px', maxWidth: '100%',
          borderLeft: '8px solid #ac88fe', boxShadow: '0 12px 32px #21133588', fontWeight: 900,
          fontSize: label.text.length > 14 ? 36 : 53, lineHeight: 1.19, overflowWrap: 'anywhere'}}>{label.text}</div>;
      })}
    </div>}
  </AbsoluteFill>;
};
