import React from 'react';
import {
  AV, AvDefs, AvSceneProps, DeskCupFrame, MacPanel, Pill, Type,
  cueAt, ease, ramp,
} from './NativeAudioVideoShared';

/**
 * Scene 4 (sync): Solves the 1-hour 100k-frame compute explosion with two steps:
 * 1) Shared timestamp alignment (interleaved audio + video tokens, e.g. TMRoPE)
 * 2) Low-FPS skim + continuous audio -> on-demand high-FPS video_read zoom-in
 * Followed by OpenAI's public single-camera tennis demo and LVBench cost/accuracy data.
 */
export const AvSync: React.FC<AvSceneProps> = ({time: t, motionCues: cues}) => {
  const t01 = cueAt(cues, 'syn-01');
  const t04 = cueAt(cues, 'syn-04');
  const t05 = cueAt(cues, 'syn-05');
  const t07 = cueAt(cues, 'syn-07');
  const t09 = cueAt(cues, 'syn-09');
  const t10 = cueAt(cues, 'syn-10');
  const t12 = cueAt(cues, 'syn-12');
  const t13 = cueAt(cues, 'syn-13');
  const t14 = cueAt(cues, 'syn-14');
  const t15 = cueAt(cues, 'syn-15');
  const t18 = cueAt(cues, 'syn-18');

  const pOverflow = ease(ramp(t, t01 + 2.8, 2.2));
  const pTwoStepPreview = ease(ramp(t, t01 + 7.2, 0.85));
  const pStep1 = ease(ramp(t, t04, 0.7));
  const pTimePosCode = ease(ramp(t, t05 + 4.4, 1.4));
  const pAttention = ease(ramp(t, t07, 0.75));
  const pStep2 = ease(ramp(t, t09, 0.7));
  const pToolBadge = ease(ramp(t, t10, 0.65));
  const pCoarseScan = ease(ramp(t, t12, 0.75));
  const pTrigger = ease(ramp(t, t13, 0.65));
  const pZoomFan = ease(ramp(t, t14, 0.85));
  const pRealDemos = ease(ramp(t, t15, 0.75));
  const pTennisFlight = ease(ramp(t, t15 + 2.4, 3.6));
  const pTennisBounce = ease(ramp(t, t15 + 4.8, 0.9));
  const pLvOldBar = ease(ramp(t, t18, 0.9));
  const pLvNewBar = ease(ramp(t, t18 + 3.8, 1.0));
  // Tennis ball live quadratic arc point from (140,132) via (340,18) to bounce (524,128)
  const bU = Math.min(1, pTennisFlight * 1.35);
  const ballX = (1 - bU) * (1 - bU) * 140 + 2 * (1 - bU) * bU * 340 + bU * bU * 524;
  const ballY = (1 - bU) * (1 - bU) * 132 + 2 * (1 - bU) * bU * 18 + bU * bU * 128;

  const rulerX = 180;
  const rulerW = 1480;
  const xForSec = (sec: number) => rulerX + (sec / 4.0) * rulerW;

  const denseSecs = [1.5, 1.6, 1.7, 1.8, 1.9, 2.0];

  return (
    <g>
      <AvDefs />

      {/* Phase A Intro Banner (syn-01..03): 1-hour video compute bottleneck -> collapses smoothly on syn-04 */}
      {pStep1 < 0.99 && (
        <g opacity={1 - pStep1}>
          <MacPanel
            x={160} y={96} w={1480} h={496}
            title="长视频算力瓶颈：全量逐帧精切为什么行不通？"
            badge="算力告急" badgeColor={AV.red} badgeBg={AV.redSoft}
          >
            <g transform="translate(56 96)">
              {/* Left: 4s ok */}
              <rect width={620} height={152} rx={18} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={1.8} />
              <Type x={30} y={48} size={26} weight={740} color={AV.teal}>4 秒短视频 · 30fps</Type>
              <Type x={30} y={88} size={22} weight={600} color={AV.ink}>约 120 帧 → 局部精切轻松装进上下文</Type>
              <rect x={30} y={110} width={560} height={20} rx={10} fill="#ffffff" />
              <rect x={30} y={110} width={76} height={20} rx={10} fill={AV.teal} />

              {/* Right: 1 hour explodes (animates in on syn-02) */}
              <g opacity={Math.max(0.18, pOverflow)}>
                <rect x={660} y={0} width={708} height={152} rx={18} fill={AV.redSoft} stroke={AV.redBright} strokeWidth={2} />
                <Type x={690} y={48} size={26} weight={740} color={AV.red}>1 小时高清视频 · 30fps</Type>
                <Type x={690} y={88} size={22} weight={600} color={AV.ink}>超过 108,000 帧 → 词元数瞬间撑爆显存与算力</Type>
                <rect x={690} y={110} width={648} height={20} rx={10} fill="#ffffff" />
                <rect x={690} y={110} width={Math.min(648, 648 * pOverflow)} height={20} rx={10} fill={AV.red} />
              </g>

              {/* Two-step solution preview cards (arrive on syn-03) */}
              <g transform={`translate(0 ${198 + (1 - pTwoStepPreview) * 18})`} opacity={pTwoStepPreview}>
                <rect width={664} height={156} rx={18} fill={AV.blueSoft} stroke={AV.blue} strokeWidth={1.8} />
                <Type x={32} y={54} size={27} weight={760} color={AV.blue}>第一步 · 音画对表</Type>
                <Type x={32} y={98} size={21} weight={580} color={AV.ink}>音频词元与视频图块共用同一把时间尺（统一时间位置编码）</Type>
                <Type x={32} y={132} size={19} weight={560} color={AV.muted}>让声音线索直接指向准确画面时刻</Type>

                <rect x={704} y={0} width={664} height={156} rx={18} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={1.8} />
                <Type x={736} y={54} size={27} weight={760} color={AV.teal}>第二步 · 先粗看，再按需细看</Type>
                <Type x={736} y={98} size={21} weight={580} color={AV.ink}>低帧率扫画面 + 连续听音频 → 发现异常拉高帧率回看</Type>
                <Type x={736} y={132} size={19} weight={560} color={AV.muted}>兼顾超低成本与毫秒级细微变化</Type>
              </g>
            </g>
          </MacPanel>
        </g>
      )}

      {/* Phase B Hero Window: Shared Audio-Visual Timeline + video_read Zoom-In (Cover Tile 3) */}
      {pStep1 > 0.01 && (
        <g opacity={pStep1}>
          <MacPanel
            x={36} y={20} w={1728} h={660}
            title="音画同一时间尺 + 按需拉高帧率回看（video_read）"
            badge="参考：TMRoPE 统一时间编码 · GPT-6.3 Astra video_read"
            badgeColor={AV.blue} badgeBg={AV.blueSoft}
            coverUnit="sync-timeline"
          >
            {/* STEP 1: Unified Interleaved Timeline (y=68..318) */}
            <g transform="translate(0 70)">
              <Pill x={28} y={6} w={218} h={34} text="第一步 · 音画对表" color={AV.blue} bg={AV.blueSoft} size={18} />
              <Type x={264} y={29} size={19} weight={600} color={AV.muted}>
                音频词元与视频图块按真实时间戳交错排入同一序列
              </Type>

              {/* Master Timestamp Ruler + sweeping TMRoPE alignment sweep on syn-06 */}
              <line x1={rulerX} y1={134} x2={rulerX + rulerW} y2={134} stroke={AV.ink} strokeWidth={2.4} />
              {pTimePosCode > 0.01 && (
                <g opacity={pTimePosCode}>
                  <line x1={rulerX} y1={134} x2={rulerX + rulerW * pTimePosCode} y2={134} stroke={AV.blue} strokeWidth={4.5} />
                  <Pill x={1360} y={6} w={332} h={34} text="统一时间位置编码（如 TMRoPE）已对齐" color={AV.teal} bg={AV.tealSoft} size={17} />
                </g>
              )}
              {[0, 0.5, 1, 1.5, 1.8, 2, 2.5, 3, 3.5, 4].map((sec) => {
                const sx = xForSec(sec);
                const isHot = Math.abs(sec - 1.8) < 0.01;
                return (
                  <g key={sec}>
                    <line x1={sx} y1={isHot ? 120 : 126} x2={sx} y2={isHot ? 148 : 142} stroke={isHot ? AV.amber : AV.ink} strokeWidth={isHot ? 3 : 1.6} />
                    <Type x={sx} y={166} center size={isHot ? 17 : 15} weight={isHot ? 780 : 620} color={isHot ? AV.amber : AV.muted} mono>
                      {`${sec.toFixed(1)}s`}
                    </Type>
                  </g>
                );
              })}

              {/* Video Coarse Row ABOVE ruler (1fps frames: 0, 1, 2, 3, 4s) */}
              <Type x={96} y={96} center size={19} weight={720} color={AV.teal}>视频轨</Type>
              {[0, 1, 2, 3, 4].map((sec, i) => {
                const vx = xForSec(sec);
                const show = ease(ramp(t, t05 + i * 0.08, 0.45));
                return (
                  <g key={`v${sec}`} transform={`translate(${vx - 39} ${60 + (1 - show) * 10})`} opacity={show}>
                    <rect width={78} height={44} rx={10} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={1.8} />
                    <Type x={39} y={28} center size={16} weight={700} color={AV.teal} mono>{`V @ ${sec}s`}</Type>
                  </g>
                );
              })}

              {/* Target 1.8s marker on ruler — cleanly positioned in the open 1.15s–1.80s zone (zero overlap with V @ 2s!) */}
              <g opacity={pAttention}>
                <line x1={xForSec(1.8)} y1={60} x2={xForSec(1.8)} y2={134} stroke={AV.amber} strokeWidth={3} strokeDasharray="5 4" />
                <circle cx={xForSec(1.8)} cy={134} r={7} fill={AV.amber} />
              </g>

              {/* Continuous Audio Row BELOW ruler (dense cheap audio tokens!) */}
              <Type x={96} y={208} center size={19} weight={720} color={AV.blue}>音频轨</Type>
              {Array.from({length: 20}, (_, i) => {
                const sec = i * 0.2 + 0.1;
                const ax = xForSec(sec);
                const isTap = i === 8; // ~1.7-1.9s
                const isSigh = i <= 2;
                const show = ease(ramp(t, t05 + i * 0.03, 0.35));
                const col = isTap && pAttention > 0.2 ? AV.red : isSigh ? AV.amber : AV.blue;
                const bg = isTap && pAttention > 0.2 ? AV.redSoft : isSigh ? AV.amberSoft : AV.blueSoft;
                return (
                  <g key={`a${i}`} transform={`translate(${ax - 28} 182)`} opacity={show}>
                    <rect width={56} height={38} rx={9} fill={bg} stroke={col} strokeWidth={isTap && pAttention > 0.2 ? 2.4 : 1.4} />
                    <Type x={28} y={25} center size={14} weight={700} color={col} mono>{isTap ? '轻碰' : `A${i + 1}`}</Type>
                  </g>
                );
              })}

              {/* Attention Arc firing from Audio 1.8s -> open 1.8s marker (zero overlap with V @ 2s!) */}
              {pAttention > 0.02 && (
                <g opacity={pAttention}>
                  <path
                    d={`M ${xForSec(1.78)} 180 C ${xForSec(1.78) - 48} 152, ${xForSec(1.78) - 44} 126, ${xForSec(1.8) - 8} 106`}
                    fill="none" stroke={AV.amber} strokeWidth={3.8} strokeLinecap="round"
                    markerEnd="url(#av-arrow-amber)"
                    pathLength={1} strokeDasharray="1" strokeDashoffset={1 - pAttention}
                  />
                  <rect x={xForSec(1.8) - 246} y={62} width={232} height={40} rx={10} fill={AV.amberSoft} stroke={AV.amber} strokeWidth={1.8} />
                  <Type x={xForSec(1.8) - 130} y={88} center size={17} weight={740} color={AV.amber}>注意力顺时间戳锁住 1.8s</Type>
                </g>
              )}
            </g>

            {/* STEP 2: Low-FPS Skim -> video_read High-FPS Zoom Fan (y=318..640) */}
            <g transform="translate(0 318)" opacity={Math.max(0.12, pStep2) * (1 - pRealDemos * 0.92)}>
              <line x1={28} y1={0} x2={1700} y2={0} stroke="#dce5f2" strokeWidth={1.6} />

              <Pill x={28} y={16} w={252} h={34} text="第二步 · 按需拉高帧率回看" color={AV.teal} bg={AV.tealSoft} size={18} />

              {/* Tool call dark pill */}
              <g transform={`translate(298 ${14 + (1 - pToolBadge) * 10})`} opacity={pToolBadge}>
                <rect width={562} height={38} rx={10} fill={AV.dark} stroke={AV.darkBorder} strokeWidth={1.4} />
                <Type x={18} y={25} size={17} weight={650} color="#9ee9ff" mono>
                  {pTrigger > 0.3
                    ? 'video_read(range="1.5s–2.0s", fps="high")  → 加密重看'
                    : 'tools: [{ type: "video_read" }]  ·  低帧率粗扫 + 持续听音频'}
                </Type>
              </g>

              {/* Low-cost audio scanning note */}
              <g transform="translate(886 16)" opacity={pCoarseScan}>
                <Pill x={0} y={0} w={370} h={34} text="听音频远比看高清帧省算力" color={AV.blue} bg={AV.blueSoft} size={17} />
              </g>

              {/* Magnifying trapezoid connecting 1.5s–2.0s on ruler down to the 6 dense frames */}
              {pZoomFan > 0.02 && (
                <polygon
                  points={`${xForSec(1.5)},-10 ${xForSec(2.0)},-10 1684,84 44,84`}
                  fill={AV.amberBright} fillOpacity={0.11 * pZoomFan}
                  stroke={AV.amber} strokeOpacity={0.55 * pZoomFan} strokeWidth={1.8} strokeDasharray="6 4"
                />
              )}

              {/* 6 dense high-FPS expanded frames of 1.5s..2.0s */}
              <g transform={`translate(44 ${88 + (1 - pZoomFan) * 20})`} opacity={pZoomFan}>
                {denseSecs.map((sec, idx) => {
                  const cardW = 262;
                  const gap = 14;
                  const cx = idx * (cardW + gap);
                  const hot = sec >= 1.68 && sec <= 1.85;
                  return (
                    <g key={sec} transform={`translate(${cx} 0)`}>
                      <rect
                        width={cardW} height={224} rx={16}
                        fill={hot ? '#fff8eb' : '#ffffff'}
                        stroke={hot ? AV.amber : '#bfd0e6'}
                        strokeWidth={hot ? 2.8 : 1.5}
                      />
                      <DeskCupFrame
                        x={10} y={10} w={cardW - 20} h={164}
                        clipSec={sec}
                        highlightMotion={hot ? 1 : 0}
                        showTimeTag={`${sec.toFixed(1)}s`}
                        scaleNudge={1.15}
                      />
                      <Type x={cardW / 2} y={204} center size={18} weight={hot ? 760 : 620} color={hot ? AV.amber : AV.muted}>
                        {sec === 1.8 ? '★ 1.8s 轻推顶点' : sec === 1.7 ? '手指开始轻推' : sec === 1.9 ? '迅速收回原位' : '杯子静止在原位'}
                      </Type>
                    </g>
                  );
                })}
              </g>
            </g>

            {/* Phase C Overlay (syn-15..19): OpenAI Public Real-World Evidence (Tennis + LVBench) */}
            {pRealDemos > 0.01 && (
              <g transform={`translate(28 ${326 + (1 - pRealDemos) * 28})`} opacity={pRealDemos}>
                <rect width={1672} height={314} rx={20} fill="#f4f8ff" stroke="#adc7ea" strokeWidth={1.8} />

                {/* Left Card: OpenAI Single-Camera Tennis Rally Demo */}
                <g transform="translate(22 18)">
                  <rect width={804} height={278} rx={16} fill="#ffffff" stroke="#c3d5ec" strokeWidth={1.5} />
                  <Pill x={20} y={16} w={308} h={34} text="OpenAI 公开演示 · 单机位网球回球" color={AV.teal} bg={AV.tealSoft} size={18} />
                  <Type x={346} y={39} size={17} weight={600} color={AV.muted}>声画时间轴联合反推落点</Type>

                  {/* Clean vector tennis court perspective + ball trajectory + acoustic pulses */}
                  <g transform="translate(24 66)">
                    <rect width={756} height={192} rx={12} fill="#e9f5ef" stroke="#9fd2bb" strokeWidth={1.5} />
                    {/* Court perspective trapezoid */}
                    <polygon points="150,24 606,24 700,168 56,168" fill="#4b9c7a" fillOpacity={0.22} stroke="#2f8563" strokeWidth={2} />
                    <line x1={104} y1={96} x2={652} y2={96} stroke="#ffffff" strokeWidth={3.5} />
                    <line x1={378} y1={24} x2={378} y2={168} stroke="#2f8563" strokeWidth={1.4} strokeDasharray="5 4" />

                    {/* Ball 3D trajectory arc animated along flight + live ball + acoustic bounce */}
                    <path
                      d="M 140 132 Q 340 18 524 128 Q 596 84 654 112"
                      fill="none" stroke={AV.amber} strokeWidth={4} strokeDasharray="8 5"
                      opacity={0.35 + 0.65 * pTennisFlight}
                    />
                    {/* Animated tennis ball flying along the 3D arc */}
                    <circle cx={ballX} cy={ballY} r={8} fill="#d4f438" stroke="#4d7c0f" strokeWidth={2} />
                    {/* Racket hit sound pulse */}
                    <circle cx={140} cy={132} r={10} fill={AV.blue} />
                    <circle cx={140} cy={132} r={14 + pTennisFlight * 14} fill="none" stroke={AV.blue} strokeWidth={2.2} opacity={Math.max(0.25, 1 - pTennisFlight * 0.6)} />
                    <rect x={86} y={70} width={116} height={30} rx={8} fill="#ffffffef" stroke={AV.blue} strokeWidth={1.4} />
                    <Type x={144} y={91} center size={16} weight={720} color={AV.blue}>击球声 t₀</Type>

                    {/* First bounce acoustic + visual pin */}
                    <g opacity={pTennisBounce}>
                      <circle cx={524} cy={128} r={10} fill={AV.red} />
                      <circle cx={524} cy={128} r={14 + pTennisBounce * 12} fill="none" stroke={AV.red} strokeWidth={2.4} opacity={0.75} />
                      <rect x={440} y={40} width={220} height={38} rx={10} fill="#ffffffef" stroke={AV.redBright} strokeWidth={1.6} />
                      <Type x={550} y={65} center size={17} weight={740} color={AV.red}>精准算出落地时间与位置</Type>
                    </g>
                  </g>
                </g>

                {/* Right Card: LVBench 1-Hour Video Cost & Accuracy */}
                <g transform="translate(848 18)" opacity={Math.max(0.2, pLvOldBar)}>
                  <rect width={802} height={278} rx={16} fill="#ffffff" stroke="#c3d5ec" strokeWidth={1.5} />
                  <Pill x={20} y={16} w={352} h={34} text="LVBench 1 小时视频公开评测（OpenAI）" color={AV.blue} bg={AV.blueSoft} size={18} />

                  {/* Cost bar 1: Old pipeline $5.11 */}
                  <g transform="translate(28 76)">
                    <Type x={0} y={20} size={20} weight={680} color={AV.muted}>旧路线单次问答成本（GPT-6.2 Astra）</Type>
                    <rect x={0} y={34} width={608} height={38} rx={10} fill="#edf1f7" />
                    <rect x={0} y={34} width={608 * pLvOldBar} height={38} rx={10} fill="#9aa8bd" />
                    <Type x={626} y={60} size={24} weight={760} color={AV.muted} mono>$5.11</Type>
                  </g>

                  {/* Cost bar 2: Native + video_read $0.26 (reveals on syn-19) */}
                  <g transform="translate(28 168)" opacity={Math.max(0.15, pLvNewBar)}>
                    <Type x={0} y={20} size={20} weight={720} color={AV.teal}>原生理解 + 按需读取（GPT-6.3 Astra）</Type>
                    <rect x={0} y={34} width={608} height={38} rx={10} fill="#e6f7f2" />
                    <rect x={0} y={34} width={Math.max(36, 36 * pLvNewBar)} height={38} rx={10} fill={AV.teal} />
                    <Type x={54} y={60} size={24} weight={800} color={AV.teal} mono>$0.26</Type>
                    <Pill x={156} y={34} w={172} h={38} text="成本直降约 95%" color={AV.teal} bg={AV.tealSoft} stroke={AV.teal} size={18} opacity={pLvNewBar} />
                    <Pill x={346} y={34} w={252} h={38} text="准确率 > 90%（90.6%）" color={AV.blue} bg={AV.blueSoft} stroke={AV.blue} size={18} opacity={pLvNewBar} />
                  </g>
                </g>
              </g>
            )}
          </MacPanel>
        </g>
      )}
    </g>
  );
};
