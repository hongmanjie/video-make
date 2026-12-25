import React from 'react';
import {
  AV, AvDefs, AvSceneProps, DeskCupFrame, MacPanel, Pill, Type,
  cueAt, ease, mix, ramp,
} from './NativeAudioVideoShared';

/**
 * Scene 3 (video): Why isolated screenshots erase tiny cup motion vs
 * how native video encoders stack adjacent frames into 3D spatiotemporal patches.
 */
export const AvVideo: React.FC<AvSceneProps> = ({time: t, motionCues: cues}) => {
  const t03 = cueAt(cues, 'vid-03');
  const t04 = cueAt(cues, 'vid-04');
  const t06 = cueAt(cues, 'vid-06');
  const t07 = cueAt(cues, 'vid-07');
  const t08 = cueAt(cues, 'vid-08');
  const t09 = cueAt(cues, 'vid-09');
  const t10 = cueAt(cues, 'vid-10');
  const t11 = cueAt(cues, 'vid-11');
  const t12 = cueAt(cues, 'vid-12');
  const t14 = cueAt(cues, 'vid-14');

  const pOldFrames = ease(ramp(t, t03, 0.65));
  const pOldLabels = ease(ramp(t, t04, 0.7));
  const pOldFlattened = ease(ramp(t, t04 + 4.2, 0.75));
  const pNativeEnter = ease(ramp(t, t06, 0.65));
  const pStack = ease(ramp(t, t07, 0.85));
  const pCube = ease(ramp(t, t08, 0.75));
  const pGrid = ease(ramp(t, t09, 0.7));
  const pSelectTwo = ease(ramp(t, t10, 0.75));
  const pDeskFlat = ease(ramp(t, t11, 0.75));
  const pRimShift = ease(ramp(t, t12, 0.85));
  const pRimSpike = ease(ramp(t, t12 + 3.4, 0.8));
  const pToTokens = ease(ramp(t, t14, 0.75));
  // Live cup micro-nudge preview during vid-01..02 before vid-03 freezes into static 1.0s & 2.0s screenshots
  const liveOldSec = t < t03 ? (1.56 + ((t * 0.22) % 0.38)) : 1.0;

  // Isometric offsets for the 3 stacked consecutive frames (start separated, slide into a crisp 3D stack on vid-07)
  const stackGapX = mix(178, 36, pStack);
  const stackGapY = mix(0, -24, pStack);

  const frameTimes = [1.62, 1.78, 1.92];
  const frameTags = ['t-1 · 1.62s', 't · 1.78s', 't+1 · 1.92s'];

  return (
    <g>
      <AvDefs />

      {/* LEFT WINDOW: Legacy isolated screenshots -> identical static caption -> motion erased */}
      <MacPanel
        x={36} y={24} w={684} h={652}
        title="旧图文模型：孤立逐帧截图"
        badge="微动被抹平" badgeColor={AV.red} badgeBg={AV.redSoft}
        opacity={mix(1, 0.62, pSelectTwo)}
      >
        {/* Two separated static screenshots */}
        <g transform="translate(28 82)" opacity={Math.max(0.45, pOldFrames)}>
          <DeskCupFrame x={0} y={0} w={298} h={196} clipSec={liveOldSec} highlightMotion={t < t03 ? 0.85 : 0} showTimeTag={t < t03 ? `${liveOldSec.toFixed(2)}s` : '帧 1'} />
          <DeskCupFrame x={330} y={0} w={298} h={196} clipSec={2.0} showTimeTag="帧 2" />

          {/* Downward caption arrows */}
          <line x1={149} y1={204} x2={149} y2={252} stroke={AV.muted} strokeWidth={3} markerEnd="url(#av-arrow-muted)" />
          <line x1={479} y1={204} x2={479} y2={252} stroke={AV.muted} strokeWidth={3} markerEnd="url(#av-arrow-muted)" />

          {/* Static identical text labels */}
          <g transform={`translate(0 ${266 + (1 - pOldLabels) * 14})`} opacity={pOldLabels}>
            <rect width={298} height={74} rx={16} fill="#f0f4fa" stroke="#c0cde0" strokeWidth={1.6} />
            <Type x={149} y={45} center size={25} weight={700} color={AV.ink}>“桌上有杯子”</Type>

            <rect x={330} y={0} width={298} height={74} rx={16} fill="#f0f4fa" stroke="#c0cde0" strokeWidth={1.6} />
            <Type x={479} y={45} center size={25} weight={700} color={AV.ink}>“桌上有杯子”</Type>

            <Type x={314} y={46} center size={28} weight={800} color={AV.muted}>=</Type>
          </g>

          {/* Motion erased conclusion (arrives on vid-05) */}
          <g transform={`translate(0 ${370 + (1 - pOldFlattened) * 18})`} opacity={pOldFlattened}>
            <rect width={628} height={154} rx={18} fill={AV.redSoft} stroke={AV.redBright} strokeWidth={1.8} />
            <Type x={314} y={54} center size={25} weight={760} color={AV.red}>两帧静态描述完全相同</Type>
            <Type x={314} y={95} center size={21} weight={580} color={AV.ink}>中间杯子晃了那一下，没有时间厚度承载</Type>
            <Type x={314} y={130} center size={20} weight={640} color={AV.muted}>直接被拍扁抹平 ✕</Type>
          </g>
        </g>
      </MacPanel>

      {/* RIGHT HERO WINDOW: Native 3D Spatiotemporal Patching (Cover Tile 2) */}
      <MacPanel
        x={748} y={24} w={1016} h={652}
        title="原生视频编码器：3D 时空图块"
        badge="参考：Qwen2.5-VL / Omni" badgeColor={AV.teal} badgeBg={AV.tealSoft}
        opacity={Math.max(0.22, pNativeEnter)}
        coverUnit="video-3d-patch"
      >
        {/* Top Stage: 3 adjacent frames stacking into a 3D spatiotemporal volume */}
        <g transform="translate(46 72)">
          {/* Frame stack (back -> middle -> front) */}
          {[0, 1, 2].map((idx) => {
            const fx = pStack < 0.05 ? idx * 316 : (168 + idx * stackGapX);
            const fy = 58 + idx * stackGapY;
            const fw = pStack < 0.05 ? 286 : mix(286, 360, pStack);
            const fh = pStack < 0.05 ? 186 : mix(186, 224, pStack);
            return (
              <g key={idx} transform={`translate(${fx} ${fy})`}>
                <DeskCupFrame
                  x={0} y={0} w={fw} h={fh}
                  clipSec={frameTimes[idx]}
                  showGrid={pGrid > 0.15}
                  showTimeTag={frameTags[idx]}
                  highlightMotion={idx === 1 ? pStack * 0.7 : 0}
                  scaleNudge={1.15}
                />
                {/* Highlighted Patch A (Desk corner: col 0, row 0) on front frame */}
                {idx === 2 && pSelectTwo > 0.02 && (
                  <g opacity={pSelectTwo}>
                    <rect x={0} y={0} width={fw / 6} height={fh / 4} rx={5} fill={AV.blue} fillOpacity={0.22} stroke={AV.blue} strokeWidth={3} />
                    <Type x={fw / 12} y={-8} center size={17} weight={740} color={AV.blue}>格 A · 桌角</Type>
                  </g>
                )}
                {/* Highlighted Patch B (Cup rim: col 2, row 1) on front frame */}
                {idx === 2 && pSelectTwo > 0.02 && (
                  <g opacity={pSelectTwo}>
                    <rect x={(fw / 6) * 2} y={fh / 4} width={fw / 6} height={fh / 4} rx={5} fill={AV.amberBright} fillOpacity={0.28} stroke={AV.amber} strokeWidth={3.2} />
                    <Type x={(fw / 6) * 2.5} y={fh / 4 - 9} center size={17} weight={760} color={AV.amber}>格 B · 杯沿</Type>
                  </g>
                )}
              </g>
            );
          })}

          {/* 3D Time-thickness callout arrow on right side of stacked frames */}
          <g transform="translate(652 74)" opacity={pCube}>
            <rect width={286} height={158} rx={18} fill="#edf6ff" stroke="#a6c6f2" strokeWidth={1.6} />
            {/* Mini isometric 3D spatiotemporal cube icon */}
            <g transform="translate(46 42)">
              <polygon points="0,24 38,6 76,24 38,42" fill="#99c6ff" stroke={AV.blue} strokeWidth={1.8} />
              <polygon points="0,24 38,42 38,84 0,66" fill="#d8ebff" stroke={AV.blue} strokeWidth={1.8} />
              <polygon points="76,24 38,42 38,84 76,66" fill="#5da0ff" stroke={AV.blue} strokeWidth={1.8} />
              <Type x={38} y={102} center size={14} weight={700} color={AV.blue} mono>W × H × T</Type>
            </g>
            <Type x={142} y={50} size={22} weight={740} color={AV.ink}>时空图块</Type>
            <Type x={142} y={82} size={17} weight={580} color={AV.muted}>同一小格</Type>
            <Type x={142} y={108} size={17} weight={580} color={AV.muted}>沿时间叠厚</Type>
            <Type x={142} y={136} size={17} weight={680} color={AV.teal}>直接看像素变化</Type>
          </g>
        </g>

        {/* Bottom Comparison Stage: Two extracted 3D patch cubes (Desk Corner vs Cup Rim) */}
        <g transform="translate(36 376)">
          {/* Patch A: Desk corner — flat steady vector */}
          <g opacity={Math.max(0.18, pDeskFlat)} transform={`translate(0 ${(1 - pDeskFlat) * 16})`}>
            <rect width={458} height={192} rx={18} fill="#f2f7ff" stroke={AV.blue} strokeWidth={1.8} />
            <Pill x={18} y={16} w={172} h={34} text="格 A · 桌面角落" color={AV.blue} bg={AV.blueSoft} size={18} />
            <Type x={208} y={39} size={18} weight={660} color={AV.muted}>相邻 3 帧像素几乎没变</Type>

            {/* 3 tiny consecutive patch slices */}
            {[0, 1, 2].map((k) => (
              <g key={`da${k}`} transform={`translate(${20 + k * 66} 66)`}>
                <rect width={56} height={56} rx={9} fill="#dce8f8" stroke="#9bb7dd" strokeWidth={1.5} />
                <line x1={12} y1={24} x2={44} y2={24} stroke="#8aa6cb" strokeWidth={3} strokeLinecap="round" />
                <line x1={12} y1={36} x2={34} y2={36} stroke="#a6bddb" strokeWidth={3} strokeLinecap="round" />
                <Type x={28} y={76} center size={13} weight={640} color={AV.muted} mono>{`t${k}`}</Type>
              </g>
            ))}

            {/* Steady flat vector bar chart */}
            <g transform="translate(232 62)">
              <rect width={206} height={106} rx={12} fill="#ffffff" stroke="#cbd9ec" strokeWidth={1.4} />
              <Type x={103} y={24} center size={16} weight={700} color={AV.blue}>向量数值稳稳不动</Type>
              {[0.24, 0.25, 0.24, 0.25].map((v, i) => (
                <g key={i} transform={`translate(${18 + i * 44} 36)`}>
                  <rect x={0} y={54 - v * 46} width={28} height={v * 46} rx={5} fill="#89b4f8" />
                  <Type x={14} y={66} center size={12} weight={650} color={AV.muted} mono>{v.toFixed(2)}</Type>
                </g>
              ))}
            </g>
          </g>

          {/* Patch B: Cup rim — shifts on vid-12, spikes dramatically on vid-13! */}
          <g transform={`translate(486 ${(1 - pRimShift) * 16})`} opacity={Math.max(0.18, pRimShift)}>
            <rect width={458} height={192} rx={18} fill="#fff9ee" stroke={AV.amber} strokeWidth={2.2} />
            <Pill x={18} y={16} w={172} h={34} text="格 B · 杯沿边缘" color={AV.amber} bg={AV.amberSoft} size={18} />
            <Type x={206} y={39} size={18} weight={700} color={AV.amber}>外挪几像素又缩回</Type>

            {/* 3 tiny consecutive cup-rim patch slices showing real pixel shift */}
            {[0, 12, 0].map((dx, k) => {
              const shiftPx = dx * pRimShift;
              return (
                <g key={`rb${k}`} transform={`translate(${20 + k * 66} 66)`}>
                  <rect width={56} height={56} rx={9} fill={k === 1 ? '#fef0d5' : '#edf4fd'} stroke={k === 1 ? AV.amber : '#9bb7dd'} strokeWidth={k === 1 ? 2.2 : 1.5} />
                  {/* Baseline dashed ref */}
                  <line x1={22} y1={6} x2={22} y2={50} stroke={AV.blue} strokeOpacity={0.35} strokeWidth={1.2} strokeDasharray="3 3" />
                  {/* Moving cup rim curve */}
                  <path d={`M ${22 + shiftPx} 10 Q ${34 + shiftPx} 28 ${24 + shiftPx} 48`} fill="none" stroke={k === 1 ? AV.amber : '#5a7ba6'} strokeWidth={5} strokeLinecap="round" />
                  <Type x={28} y={76} center size={13} weight={700} color={k === 1 ? AV.amber : AV.muted} mono>{k === 1 ? '+6px' : '0px'}</Type>
                </g>
              );
            })}

            {/* Spiking vector bar chart */}
            <g transform="translate(232 62)" opacity={Math.max(0.25, pRimSpike)}>
              <rect width={206} height={106} rx={12} fill="#ffffff" stroke="#f0c87d" strokeWidth={1.6} />
              <Type x={103} y={24} center size={16} weight={740} color={AV.red}>数值立刻跳变 ↑</Type>
              {[0.22, 0.92, 0.84, 0.26].map((v, i) => {
                const bh = v * 46 * Math.max(0.15, pRimSpike);
                const hot = i === 1 || i === 2;
                return (
                  <g key={i} transform={`translate(${18 + i * 44} 36)`}>
                    <rect x={0} y={54 - bh} width={28} height={bh} rx={5} fill={hot ? AV.amberBright : '#9db8dc'} />
                    <Type x={14} y={66} center size={12} weight={700} color={hot ? AV.red : AV.muted} mono>{v.toFixed(2)}</Type>
                  </g>
                );
              })}
            </g>
          </g>

          {/* Bottom Flow Banner into Visual Tokens (vid-14..15) */}
          <g transform="translate(0 206)" opacity={pToTokens}>
            <rect width={944} height={48} rx={14} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={1.8} />
            <Type x={472} y={31} center size={21} weight={720} color={AV.teal}>
              边缘偏移 · 光影闪动 → 还没进主模型，就已直接写进视觉词元 Token
            </Type>
          </g>
        </g>
      </MacPanel>
    </g>
  );
};
