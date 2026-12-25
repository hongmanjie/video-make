import React from 'react';
import {AbsoluteFill, Img, staticFile, useVideoConfig} from 'remotion';
import {Fonts} from './Lesson';
import {ReferenceAsciiSurface} from './design-study/ReferenceAscii';
import type {Lesson} from './types';
import course from '../curriculum/course.json';
import profile from './series-profile.json';

export type CoverFrame = {
  sceneId: string;
  time: number;
  crop: number[];
  unit?: string;
  asset: string;
  sha256?: string;
  description: string;
  artwork?: [x: number, y: number, width: number, height: number];
  illustration?: 'token-feedback-loop';
};
export type CoverInfo = {
  version?: number;
  frames?: CoverFrame[];
  question?: string;
  concept?: string;
  keywords?: string[];
  svgAsset?: string;
};

type TilePosition = {x: number; y: number; size: number; rotation: number; yaw: number; pitch: number};
type CoverLayout = {
  width: number;
  seriesY: number;
  seriesSize: number;
  seriesWidth: number;
  topicY: number;
  topicSize: number;
  tiles: [TilePosition, TilePosition, TilePosition];
};

const landscape: CoverLayout = {
  width: 1600, seriesY: 141, seriesSize: 106, seriesWidth: 880, topicY: 324, topicSize: 169,
  tiles: [
    {x: 303, y: 400, size: 339, rotation: -13, yaw: -8, pitch: 6},
    {x: 956, y: 413, size: 337, rotation: 11, yaw: 7, pitch: 5},
    {x: 606, y: 436, size: 388, rotation: -2.5, yaw: -4, pitch: 9},
  ],
};
const classic: CoverLayout = {
  width: 1600, seriesY: 179, seriesSize: 124, seriesWidth: 995, topicY: 408, topicSize: 194,
  tiles: [
    {x: 194, y: 521, size: 428, rotation: -13, yaw: -8, pitch: 7},
    {x: 979, y: 531, size: 427, rotation: 11, yaw: 8, pitch: 5},
    {x: 559, y: 613, size: 482, rotation: -2.5, yaw: -4, pitch: 9},
  ],
};
const portrait: CoverLayout = {
  width: 1080, seriesY: 165, seriesSize: 108, seriesWidth: 882, topicY: 382, topicSize: 181,
  tiles: [
    {x: 92, y: 492, size: 384, rotation: -13, yaw: -8, pitch: 8},
    {x: 604, y: 512, size: 384, rotation: 11, yaw: 8, pitch: 6},
    {x: 310, y: 830, size: 460, rotation: -3, yaw: -4, pitch: 9},
  ],
};
const vertical: CoverLayout = {
  width: 1080, seriesY: 286, seriesSize: 116, seriesWidth: 888, topicY: 525, topicSize: 193,
  tiles: [
    {x: 86, y: 658, size: 400, rotation: -13, yaw: -8, pitch: 8},
    {x: 594, y: 678, size: 400, rotation: 11, yaw: 8, pitch: 6},
    {x: 288, y: 1032, size: 504, rotation: -3, yaw: -4, pitch: 9},
  ],
};

const materials = [
  {middle: '#F6F9F5', shade: '#E4EBE6', edge: '#B5C3BC', center: '45%', artworkWidth: '76%', artworkY: '44%'},
  {middle: '#FCF8F0', shade: '#EEE7DB', edge: '#C7BAA8', center: '55%', artworkWidth: '75%', artworkY: '44%'},
  {middle: '#F8FBFC', shade: '#E4ECED', edge: '#B4C3C7', center: '50%', artworkWidth: '80%', artworkY: '49%'},
] as const;

const CAPTURE_SIZE = 1024;

const CapturedArtwork: React.FC<{frame: CoverFrame; position: React.CSSProperties}> = ({frame, position}) => {
  const [x, y, width, height] = frame.artwork ?? [0, 0, CAPTURE_SIZE, CAPTURE_SIZE];
  return (
    <div style={{position: 'absolute', ...position, aspectRatio: width / height, overflow: 'hidden', borderRadius: '14%', mixBlendMode: 'multiply'}}>
      <Img
        src={staticFile(frame.asset)}
        alt={frame.description}
        style={{
          position: 'absolute', left: `${-x * 100 / width}%`, top: `${-y * 100 / height}%`,
          width: `${CAPTURE_SIZE * 100 / width}%`, height: `${CAPTURE_SIZE * 100 / height}%`,
          filter: 'brightness(1.024)',
        }}
      />
    </div>
  );
};

// The model plate is captured from the film. The arrows and token shapes
// condense the film's prediction and feedback cycle for a square tile.
const FeedbackLoopArtwork: React.FC<{frame: CoverFrame}> = ({frame}) => (
  <div style={{position: 'absolute', left: '50%', top: '49%', width: '87%', aspectRatio: 440 / 410, translate: '-50% -50%'}}>
    <svg width="100%" height="100%" viewBox="0 0 440 410" style={{position: 'absolute', inset: 0}} aria-hidden="true">
      <g fill="none" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M195 106 V136 M184 125 L195 136 L206 125 M195 288 V316 M184 305 L195 316 L206 305" stroke="#418077" />
        <path d="M245 348 H321 Q363 348 363 304 V112 Q363 75 329 75 H315 M324 65 L314 75 L324 85" stroke="#188B81" />
      </g>
      {[70, 130, 190, 250].map((x, index) => (
        <g key={x}>
          <rect
            x={x} y="54" width="48" height="42" rx="10"
            fill={index === 3 ? '#BAE4D3' : '#DAE7F0'}
            stroke={index === 3 ? '#3B9682' : '#9DADC4'} strokeWidth="2.5"
          />
          <path d={`M${x + 13} 70 h22 M${x + 13} 80 h15`} stroke={index === 3 ? '#278779' : '#587493'} strokeWidth="3.4" strokeLinecap="round" />
        </g>
      ))}
      <rect x="158" y="327" width="74" height="42" rx="12" fill="#1B8A7F" />
      <path d="M177 342 h37 M177 354 h25" stroke="#E8F7EF" strokeWidth="4" strokeLinecap="round" />
    </svg>
    <CapturedArtwork frame={frame} position={{left: '16%', top: '36%', width: '57%'}} />
  </div>
);

const PorcelainTile: React.FC<{
  frame: CoverFrame;
  position: TilePosition;
  slot: 0 | 1 | 2;
  scale: number;
}> = ({frame, position, slot, scale}) => {
  const {x, y, rotation, yaw, pitch} = position;
  const size = position.size * scale;
  const material = materials[slot];
  const roundness = '23%';
  return (
    <div
      style={{
        position: 'absolute', left: x * scale, top: y * scale, width: size, height: size,
        transform: `perspective(${size * 4}px) rotateZ(${rotation}deg) rotateX(${pitch}deg) rotateY(${yaw}deg)`,
      }}
    >
      <div
        style={{
          position: 'absolute', inset: 0, borderRadius: roundness,
          translate: `${size * .017}px ${size * .038}px`,
          background: `linear-gradient(145deg, #FBFBF8 19%, ${material.shade} 58%, ${material.edge} 100%)`,
          boxShadow: [
            `${size * .038}px ${size * .063}px ${size * .125}px rgba(62,54,44,.19)`,
            `${size * .012}px ${size * .020}px ${size * .042}px rgba(59,50,42,.19)`,
          ].join(','),
        }}
      />
      <div
        style={{
          position: 'absolute', inset: 0, borderRadius: roundness, overflow: 'hidden', isolation: 'isolate',
          background: [
            'radial-gradient(110% 96% at 24% 10%, #FFFFFF 5%, rgba(255,255,255,0) 75%)',
            `linear-gradient(151deg, #FDFDF9 20%, ${material.middle} 61%, ${material.shade} 100%)`,
          ].join(','),
          boxShadow: [
            `inset 0 ${size * .009}px ${size * .018}px rgba(255,255,255,.86)`,
            `inset ${-size * .006}px ${-size * .013}px ${size * .027}px rgba(53,69,72,.10)`,
            `inset 0 0 0 ${Math.max(1, size * .003)}px rgba(255,255,255,.76)`,
          ].join(','),
        }}
      >
        {frame.illustration === 'token-feedback-loop' ? (
          <FeedbackLoopArtwork frame={frame} />
        ) : (
          <CapturedArtwork frame={frame} position={{
            left: material.center, top: material.artworkY, translate: '-50% -50%', width: material.artworkWidth,
          }} />
        )}
      </div>
    </div>
  );
};

export const SeriesCover: React.FC<{lesson: Lesson; cover: CoverInfo}> = ({lesson, cover}) => {
  const {width, height} = useVideoConfig();
  const aspect = height / width;
  const layout = aspect < .65 ? landscape : aspect < 1 ? classic : aspect < 1.6 ? portrait : vertical;
  const layoutHeight = layout.width * aspect;
  const scale = width / layout.width;
  const meta = course.episodes.find(episode => episode.lessonId === lesson.id);
  const number = String(meta?.number ?? 1).padStart(2, '0');
  const frames = cover.frames ?? [];
  if (frames.length < 2 || frames.length > 3) {
    throw new Error('Cover requires 2–3 completed animation frames; run render-covers for the current episode.');
  }

  return (
    <AbsoluteFill style={{background: profile.paper}}>
      <Fonts />
      <AbsoluteFill style={{opacity: .55}}>
        <ReferenceAsciiSurface width={width} height={height} time={4.2} />
      </AbsoluteFill>
      <AbsoluteFill
        style={{background: 'radial-gradient(ellipse at 43% 25%, rgba(255,255,250,.60), transparent 68%)'}}
      />
      <svg width={width} height={height} viewBox={`0 0 ${layout.width} ${layoutHeight}`} style={{position: 'absolute', inset: 0}}>
        <text
          x={layout.width / 2} y={layout.seriesY} textAnchor="middle" fontFamily="V4Noto"
          fontSize={layout.seriesSize} fontWeight="820" letterSpacing="-1.2" fill="#2C7772"
          textLength={layout.seriesWidth} lengthAdjust="spacingAndGlyphs"
        >
          {profile.seriesTitle} {number}
        </text>
        <text
          x={layout.width / 2} y={layout.topicY} textAnchor="middle" fontFamily="V4Display"
          fontSize={Math.min(layout.topicSize, (layout.width - 170) / lesson.title.length)}
          letterSpacing="5" fill="#202D3D"
        >
          {lesson.title}
        </text>
        <path
          d={(() => {
            const desc = /[gjpqy]/.test(lesson.title) ? 18 : 0;
            return `M${layout.width * .345} ${layout.topicY + 29 + desc} Q${layout.width / 2} ${layout.topicY + 24 + desc} ${layout.width * .655} ${layout.topicY + 29 + desc}`;
          })()}
          fill="none" stroke="#C49B50" strokeWidth="8" strokeLinecap="round" opacity=".66"
        />
      </svg>
      {frames.map((frame, index) => {
        const slot = (frames.length === 2 && index === 1 ? 2 : index) as 0 | 1 | 2;
        return <PorcelainTile key={frame.asset} frame={frame} position={layout.tiles[slot]} slot={slot} scale={scale} />;
      })}
    </AbsoluteFill>
  );
};
