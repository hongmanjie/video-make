import React from 'react';
import {
  AV, AvDefs, AvSceneProps, DeskCupFrame, MacPanel, Pill, Type,
  cueAt, ease, mix, ramp,
} from './NativeAudioVideoShared';

/**
 * Scene 5 (experiment): Single-variable controlled test on the EXACT SAME 4s clip & audio:
 * Condition A: Fixed 1fps, no re-reading -> 1.6s-1.9s (0.3s) nudge vanishes between 1.0s & 2.0s.
 * Condition B: Unlock on-demand high-FPS zoom -> 1.5s-2.0s expands -> micro-nudge appears!
 * Closes with honest capability boundary + 3-point reusable verification checklist.
 */
export const AvExperiment: React.FC<AvSceneProps> = ({time: t, motionCues: cues}) => {
  const t02 = cueAt(cues, 'exp-02');
  const t03 = cueAt(cues, 'exp-03');
  const t05 = cueAt(cues, 'exp-05');
  const t07 = cueAt(cues, 'exp-07');
  const t08 = cueAt(cues, 'exp-08');
  const t09 = cueAt(cues, 'exp-09');
  const t10 = cueAt(cues, 'exp-10');
  const t12 = cueAt(cues, 'exp-12');

  const pGapMark = ease(ramp(t, t02, 1.1));
  const pCondA = ease(ramp(t, t03, 0.7));
  const pGuessMark = ease(ramp(t, t03 + 3.4, 0.7));
  const pRevealA = ease(ramp(t, t05, 0.75));
  const pGapSlip = ease(ramp(t, t05 + 3.6, 0.8));
  const pSoundOnly = ease(ramp(t, t07, 0.65));
  const pUnlock = ease(ramp(t, t08, 0.7));
  const pRevealB = ease(ramp(t, t09, 0.85));
  const pBoundary = ease(ramp(t, t10, 0.75));
  const pBoundaryReasons = ease(ramp(t, t10 + 3.6, 0.8));
  const pCheckHead = ease(ramp(t, t12, 0.65));
  const pCheck1 = ease(ramp(t, t12 + 3.4, 0.65));
  const pCheck2 = ease(ramp(t, t12 + 6.0, 0.65));
  const pCheck3 = ease(ramp(t, t12 + 9.4, 0.65));
  const masterSweepSec = Math.min(4.0, (t * 0.65) % 4.0);

  const barX = 110;
  const barW = 1500;
  const xSec = (s: number) => barX + (s / 4.0) * barW;

  const denseSecs = [1.5, 1.65, 1.78, 1.9, 2.0];

  return (
    <g>
      <AvDefs />

      {/* TOP MASTER CONTROL STRIP: Same 4s video & audio locked across both conditions */}
      <MacPanel
        x={36} y={16} w={1728} h={114}
        title="单变量对照实验：视频和原声完全不变 · 动作卡在 1.6s–1.9s（仅 0.3 秒）"
        badge="保持同一输入" badgeColor={AV.blue} badgeBg={AV.blueSoft}
      >
        <g transform="translate(0 72)">
          <line x1={barX} y1={14} x2={barX + barW} y2={14} stroke={AV.ink} strokeWidth={2.4} />
          {/* Live sweep playhead across the 4s master timeline during opening setup */}
          {t < t05 && (
            <g>
              <line x1={xSec(masterSweepSec)} y1={0} x2={xSec(masterSweepSec)} y2={28} stroke={AV.redBright} strokeWidth={2.5} />
              <circle cx={xSec(masterSweepSec)} cy={14} r={5} fill={AV.redBright} />
            </g>
          )}
          {/* Highlighted 0.3s micro-nudge gap strictly between 1.0s and 2.0s */}
          <rect
            x={xSec(1.6)} y={2} width={(xSec(1.9) - xSec(1.6)) * pGapMark} height={24} rx={8}
            fill={AV.amberBright} fillOpacity={0.34} stroke={AV.amber} strokeWidth={2}
          />
          <g opacity={pGapMark}>
            <Type x={xSec(1.75)} y={-4} center size={16} weight={760} color={AV.amber}>
              1.6s–1.9s 推杯收回（0.3s）
            </Type>
          </g>
          {[0, 1, 2, 3, 4].map((sec) => {
            const sx = xSec(sec);
            const focus = sec === 1 || sec === 2;
            return (
              <g key={sec}>
                <circle cx={sx} cy={14} r={focus ? 7 : 5} fill={focus ? AV.blue : AV.muted} />
                <Type x={sx} y={36} center size={15} weight={focus ? 740 : 600} color={focus ? AV.blue : AV.muted} mono>{`${sec}.0s`}</Type>
              </g>
            );
          })}
        </g>
      </MacPanel>

      {/* MAIN EXPERIMENT STAGE: Side-by-side Condition A vs Condition B */}
      <g opacity={1 - pBoundary * 0.92}>
        {/* Condition A: Locked 1fps, NO re-reading */}
        <MacPanel
          x={36} y={148} w={846} h={530}
          title="条件 A：锁死每秒 1 帧 · 禁止回头重看"
          badge="仅抽整数秒" badgeColor={AV.red} badgeBg={AV.redSoft}
          opacity={Math.max(0.2, pCondA)}
        >
          {/* Toggle indicator OFF */}
          <g transform="translate(28 72)">
            <rect width={790} height={46} rx={12} fill="#f4f6fa" stroke="#ced8e6" strokeWidth={1.4} />
            <Type x={22} y={30} size={19} weight={680} color={AV.ink}>按需局部高帧率回看（video_read）</Type>
            <rect x={684} y={9} width={84} height={28} rx={14} fill="#cbd5e1" />
            <circle cx={698} cy={23} r={10} fill="#ffffff" />
            <Type x={638} y={29} size={17} weight={740} color={AV.red}>关闭</Type>
          </g>

          {/* The ONLY two frames sampled: 1.0s and 2.0s */}
          <g transform={`translate(28 ${136 + (1 - pRevealA) * 14})`} opacity={Math.max(0.25, pRevealA)}>
            <DeskCupFrame x={0} y={0} w={316} h={210} clipSec={1.0} showTimeTag="1.0s" />
            {/* Missing gap callout (shows guess "?" on exp-04, reveals red slip on exp-06!) */}
            <g transform="translate(328 38)" opacity={Math.max(pGuessMark, pGapSlip)}>
              <rect width={134} height={134} rx={16} fill={pGapSlip > 0.2 ? AV.redSoft : AV.amberSoft} stroke={pGapSlip > 0.2 ? AV.redBright : AV.amber} strokeWidth={2} strokeDasharray="6 4" />
              <Type x={67} y={54} center size={18} weight={760} color={pGapSlip > 0.2 ? AV.red : AV.amber}>{pGapSlip > 0.2 ? '帧缝漏掉' : '你先猜？'}</Type>
              <Type x={67} y={84} center size={16} weight={660} color={AV.ink} mono>1.6–1.9s</Type>
              <Type x={67} y={110} center size={16} weight={680} color={pGapSlip > 0.2 ? AV.red : AV.amber}>{pGapSlip > 0.2 ? '0.3s 溜走' : '能看见吗'}</Type>
            </g>
            <DeskCupFrame x={474} y={0} w={316} h={210} clipSec={2.0} showTimeTag="2.0s" />
          </g>

          {/* Position comparison verdict (arrives cleanly on exp-06) */}
          <g transform={`translate(28 ${366 + (1 - pGapSlip) * 14})`} opacity={pGapSlip}>
            <rect width={790} height={140} rx={16} fill="#fff4f3" stroke="#f0b6b0" strokeWidth={1.6} />
            <Pill x={22} y={18} w={254} h={36} text="1.0s 杯子位置 = 0px" color={AV.muted} bg="#ffffff" stroke="#d1dce9" size={18} />
            <Type x={294} y={42} center size={22} weight={800} color={AV.muted}>=</Type>
            <Pill x={312} y={18} w={254} h={36} text="2.0s 杯子位置 = 0px" color={AV.muted} bg="#ffffff" stroke="#d1dce9" size={18} />
            <Pill x={584} y={18} w={184} h={36} text="画面位移：0" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={18} />

            <Type x={24} y={90} size={22} weight={740} color={AV.red}>结果：0.3 秒的小动作彻底隐身 ✕</Type>
            <g opacity={pSoundOnly}>
              <Type x={24} y={122} size={19} weight={580} color={AV.ink}>
                即便原声听见 1.8s 轻响，模型依然看不出画面里到底动了哪儿
              </Type>
            </g>
          </g>
        </MacPanel>

        {/* Condition B: ONLY flip ONE switch -> allow local high-FPS re-reading! */}
        <MacPanel
          x={918} y={148} w={846} h={530}
          title="条件 B：只放开这一个条件 → 允许局部拉高帧率回看"
          badge="按需加密展开" badgeColor={AV.teal} badgeBg={AV.tealSoft}
          opacity={Math.max(0.22, pUnlock)}
        >
          {/* Toggle indicator flips smoothly OFF -> ON */}
          <g transform="translate(28 72)">
            <rect width={790} height={46} rx={12} fill={AV.tealSoft} stroke="#8ad7c7" strokeWidth={1.6} />
            <Type x={22} y={30} size={19} weight={700} color={AV.ink}>按需局部高帧率回看（video_read）</Type>
            <rect x={684} y={9} width={84} height={28} rx={14} fill={AV.teal} />
            <circle cx={mix(698, 754, pUnlock)} cy={23} r={10} fill="#ffffff" />
            <Type x={642} y={29} size={17} weight={760} color={AV.teal}>开启</Type>
          </g>

          {/* 5 dense re-sampled frames across 1.5s..2.0s revealing the exact nudge! */}
          <g transform={`translate(24 ${138 + (1 - pRevealB) * 16})`} opacity={pRevealB}>
            {denseSecs.map((sec, idx) => {
              const fw = 152;
              const gap = 10;
              const fx = idx * (fw + gap);
              const peak = Math.abs(sec - 1.78) < 0.05;
              const moving = sec >= 1.64 && sec <= 1.91;
              return (
                <g key={sec} transform={`translate(${fx} 0)`}>
                  <rect
                    width={fw} height={210} rx={14}
                    fill={peak ? '#fff8ea' : '#ffffff'}
                    stroke={peak ? AV.amber : moving ? AV.teal : '#bfd0e6'}
                    strokeWidth={peak ? 2.8 : 1.5}
                  />
                  <DeskCupFrame
                    x={6} y={8} w={fw - 12} h={150}
                    clipSec={sec}
                    highlightMotion={peak ? 1 : 0}
                    showTimeTag={`${sec.toFixed(2)}s`}
                    scaleNudge={1.3}
                  />
                  <Type x={fw / 2} y={190} center size={16} weight={peak ? 760 : 620} color={peak ? AV.amber : AV.muted}>
                    {peak ? '★ 轻推顶点' : sec === 1.65 ? '开始外推' : sec === 1.9 ? '迅速收回' : '原位静止'}
                  </Type>
                </g>
              );
            })}
          </g>

          {/* Success verdict card */}
          <g transform="translate(28 366)" opacity={pRevealB}>
            <rect width={790} height={140} rx={16} fill="#edfbf6" stroke="#7dd4c0" strokeWidth={1.8} />
            <Pill x={22} y={18} w={278} h={36} text="声画线索锁定 1.8s 异常" color={AV.blue} bg={AV.blueSoft} size={18} />
            <Pill x={316} y={18} w={262} h={36} text="局部加密展开 1.5s–2.0s" color={AV.teal} bg="#ffffff" stroke={AV.teal} size={18} />
            <Pill x={594} y={18} w={174} h={36} text="位移清晰可见" color={AV.amber} bg={AV.amberSoft} stroke={AV.amber} size={18} />

            <Type x={24} y={90} size={23} weight={760} color={AV.teal}>结果：0.3 秒推杯小动作立刻现形 ✓</Type>
            <Type x={24} y={122} size={19} weight={580} color={AV.ink}>
              只改“能否按需回看”这一个变量，就能解释为什么原生架构既准又省
            </Type>
          </g>
        </MacPanel>
      </g>

      {/* CLOSING OVERLAY CARD (exp-10..14): Capability Boundary + 3-Point Checklist */}
      {pBoundary > 0.01 && (
        <g transform={`translate(36 ${mix(210, 148, pBoundary)})`} opacity={pBoundary}>
          <MacPanel
            x={0} y={0} w={1728} h={530}
            title="边界与判断法：怎么看一个模型是不是真能原生听懂、看懂？"
            badge="可复用清单" badgeColor={AV.teal} badgeBg={AV.tealSoft}
          >
            {/* Capability Boundary Warning Banner (exp-10..11) */}
            <g transform="translate(36 74)">
              <rect width={1656} height={88} rx={16} fill={AV.amberSoft} stroke={AV.amberBright} strokeWidth={2} />
              <circle cx={46} cy={44} r={20} fill={AV.amber} />
              <Type x={46} y={52} center size={24} weight={800} color="#ffffff">!</Type>
              <Type x={84} y={38} size={24} weight={760} color={AV.ink}>能力边界：原生音视频模型并不是自带透视眼</Type>
              <Type x={84} y={70} size={20} weight={580} color={AV.amber}>
                如果视频被严重压缩，或者调用系统一直锁死低帧率，夹在帧缝里的微小变化照样会被漏掉
              </Type>
              <g transform="translate(1152 24)" opacity={pBoundaryReasons}>
                <Pill x={0} y={0} w={224} h={40} text="画面严重压缩 ✕" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={18} />
                <Pill x={242} y={0} w={236} h={40} text="系统锁死低帧率 ✕" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={18} />
              </g>
            </g>

            {/* Three-item checklist header cue on exp-12 */}
            <g transform="translate(36 174)" opacity={pCheckHead}>
              <Pill x={0} y={0} w={380} h={34} text="判断模型能否原生听懂、看懂：看这三件事" color={AV.blue} bg={AV.blueSoft} size={18} />
            </g>

            {/* Three Reusable Judgment Cards appearing sequentially on exp-13..14 */}
            <g transform="translate(36 218)">
              {/* Card 01: Audio */}
              <g opacity={pCheck1} transform={`translate(0 ${(1 - pCheck1) * 18})`}>
                <rect width={532} height={282} rx={20} fill="#f2f7ff" stroke={AV.blue} strokeWidth={2} />
                <Pill x={24} y={20} w={132} h={40} text="01 声音" color="#ffffff" bg={AV.blue} size={21} />
                <Type x={24} y={100} size={27} weight={760} color={AV.ink}>有没有绕开文字转写？</Type>
                <Type x={24} y={144} size={20} weight={560} color={AV.muted}>声波直接进入音频编码器，</Type>
                <Type x={24} y={176} size={20} weight={560} color={AV.muted}>才能横看留住语气、竖看留住音色</Type>
                <Type x={24} y={208} size={20} weight={560} color={AV.muted}>和背景里的细微声响。</Type>
                <Pill x={24} y={230} w={272} h={36} text="时频图 → 音频词元 Token" color={AV.blue} bg={AV.blueSoft} size={17} />
              </g>

              {/* Card 02: Video */}
              <g opacity={pCheck2} transform={`translate(562 ${(1 - pCheck2) * 18})`}>
                <rect width={532} height={282} rx={20} fill="#edfbf6" stroke={AV.teal} strokeWidth={2} />
                <Pill x={24} y={20} w={132} h={40} text="02 画面" color="#ffffff" bg={AV.teal} size={21} />
                <Type x={24} y={100} size={27} weight={760} color={AV.ink}>有没有把相邻帧叠着看？</Type>
                <Type x={24} y={144} size={20} weight={560} color={AV.muted}>不再孤立拍扁单张静态截图，</Type>
                <Type x={24} y={176} size={20} weight={560} color={AV.muted}>而是切成立体时空图块，</Type>
                <Type x={24} y={208} size={20} weight={560} color={AV.muted}>把像素偏移和光影微变写进词元。</Type>
                <Pill x={24} y={230} w={278} h={36} text="相邻帧堆叠 → 3D 时空图块" color={AV.teal} bg={AV.tealSoft} size={17} />
              </g>

              {/* Card 03: Timeline & Zoom */}
              <g opacity={pCheck3} transform={`translate(1124 ${(1 - pCheck3) * 18})`}>
                <rect width={532} height={282} rx={20} fill="#fff8ec" stroke={AV.amber} strokeWidth={2} />
                <Pill x={24} y={20} w={156} h={40} text="03 时间轴" color="#ffffff" bg={AV.amber} size={21} />
                <Type x={24} y={100} size={27} weight={760} color={AV.ink}>关键瞬间能否拉高帧率回看？</Type>
                <Type x={24} y={144} size={20} weight={560} color={AV.muted}>音画先对齐到同一把时间尺，</Type>
                <Type x={24} y={176} size={20} weight={560} color={AV.muted}>平时低帧率省算力，发现异常后</Type>
                <Type x={24} y={208} size={20} weight={560} color={AV.muted}>顺着时间轴局部加密回头细看。</Type>
                <Pill x={24} y={230} w={308} h={36} text="统一时间编码 + 按需 video_read" color={AV.amber} bg={AV.amberSoft} size={17} />
              </g>
            </g>
          </MacPanel>
        </g>
      )}
    </g>
  );
};
