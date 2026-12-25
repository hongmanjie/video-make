import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import rhythm from './background-rhythm.json';
import {rippleState, rippleSites, rippleColors} from './ripple-motion';

/** Fixed water-drop preset. Music only supplies beat times; no source audio is mixed here. */
export const RhythmicDots: React.FC<{offsetMs?: number}> = ({offsetMs = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const musicMs = t*1000 + offsetMs;
  const drift = (t * 5) % 24;
  const active = rhythm.beats.map((beat,index)=>({...beat,index,ageMs:musicMs-beat.timeMs}))
    .filter(beat=>beat.ageMs>=0 && beat.ageMs<580);
  return <AbsoluteFill style={{overflow:'hidden', background:'#171024'}}>
    <AbsoluteFill style={{background:'radial-gradient(ellipse at 12% 8%, #54357040, transparent 58%), radial-gradient(ellipse at 88% 72%, #38224c38, transparent 62%), linear-gradient(160deg, #21162f, #120d1d)'}} />
    <AbsoluteFill style={{backgroundImage:'radial-gradient(circle, rgba(193,166,226,.20) 1.35px, transparent 1.9px)',
      backgroundSize:'24px 24px', backgroundPosition:`12px ${12-drift}px`}} />
    <svg width={1080} height={1920} style={{position:'absolute',inset:0}}>
      <defs>
        <filter id="water-soft"><feGaussianBlur stdDeviation="1.2"/></filter>
        <linearGradient id="water-safe-bands" x1="0" y1="0" x2="0" y2="1">
          <stop offset=".17" stopColor="black"/><stop offset=".205" stopColor="white"/>
          <stop offset=".58" stopColor="white"/><stop offset=".625" stopColor="black"/>
        </linearGradient>
        <mask id="water-text-guard"><rect width={1080} height={1920} fill="url(#water-safe-bands)"/></mask>
      </defs>
      <g mask="url(#water-text-guard)">
      {active.map(beat=>rippleSites(beat.index,beat.strength).map((site,i)=>{
        const wave=rippleState(beat.ageMs-site.delayMs,beat.strength,site.radius);
        const alpha=wave.opacity*site.gain;
        const colors=rippleColors(t,i);
        const id=`water-${beat.index}-${i}`;
        return <g key={`${beat.index}-${i}`}>
          <defs>
            <linearGradient id={`${id}-color`}>
              <stop offset="0" stopColor={colors.primary}/><stop offset="1" stopColor={colors.secondary}/>
            </linearGradient>
            <pattern id={`${id}-dots`} x={0} y={-drift} width={24} height={24} patternUnits="userSpaceOnUse">
              <circle cx={12} cy={12} r={2.2} fill={colors.primary}/>
            </pattern>
            <radialGradient id={`${id}-core`}>
              <stop offset="0" stopColor={colors.primary} stopOpacity=".20"/>
              <stop offset=".55" stopColor={colors.secondary} stopOpacity=".10"/>
              <stop offset="1" stopColor={colors.secondary} stopOpacity="0"/>
            </radialGradient>
          </defs>
          <ellipse cx={site.x} cy={site.y} rx={wave.radius+40} ry={(wave.radius+40)*site.ratio}
            fill={`url(#${id}-core)`} opacity={alpha}/>
          <ellipse cx={site.x} cy={site.y} rx={wave.radius} ry={wave.radius*site.ratio}
            fill="none" stroke={`url(#${id}-dots)`} strokeWidth={28} opacity={alpha}/>
          <ellipse cx={site.x} cy={site.y} rx={wave.radius} ry={wave.radius*site.ratio}
            transform={`rotate(${site.rotation} ${site.x} ${site.y})`} pathLength={1}
            strokeDasharray=".36 .18 .22 .24" fill="none" stroke={`url(#${id}-color)`} strokeWidth={5}
            filter="url(#water-soft)" opacity={alpha*.64}/>
        </g>;
      }))}
      </g>
    </svg>
    <AbsoluteFill style={{background:'linear-gradient(180deg, transparent 38%, rgba(14,9,24,.18) 100%)'}} />
  </AbsoluteFill>;
};
