import React from 'react';
import {
  AV, AvDefs, AvSceneProps, DeskCupFrame, MacPanel, Pill, Type, WaveformStrip,
  cue, cueAt, ease, mix, ramp,
} from './NativeAudioVideoShared';

/**
 * Scene 1 (compare): Same 4-second desktop clip ("行吧，没问题") -> opposite verdicts
 * from legacy proxy pipeline vs native audio-video model, then unfolds both pipelines.
 */
export const AvCompare: React.FC<AvSceneProps> = ({time: t, motionCues: cues}) => {
  const t05 = cueAt(cues, 'cmp-05');
  const t08 = cueAt(cues, 'cmp-08');
  const t09 = cueAt(cues, 'cmp-09');
  const t10 = cueAt(cues, 'cmp-10');
  const t11 = cueAt(cues, 'cmp-11');
  const t13 = cueAt(cues, 'cmp-13');
  const t14 = cueAt(cues, 'cmp-14');
  const t16 = cueAt(cues, 'cmp-16');

  const pOldVerdict = cue(t, cues, 'cmp-02', 0.65);
  const pNewVerdict = cue(t, cues, 'cmp-03', 0.65);
  const pSighCue = cue(t, cues, 'cmp-04', 0.7);
  const pNudgeCue = cue(t, cues, 'cmp-05', 0.7);
  const pWhyBridge = ease(ramp(t, t05 + 4.4, 0.75));
  const pSplit = ease(ramp(t, t08, 0.75));
  const pAsr = ease(ramp(t, t09, 0.7));
  const pFrames = ease(ramp(t, t10, 0.65));
  const pFilterDrop = ease(ramp(t, t11, 0.75));
  const pNativeBypass = ease(ramp(t, t13, 0.65));
  const pNativeTokens = ease(ramp(t, t14, 0.85));
  const pBoundary = ease(ramp(t, t16, 0.65));

  // Play 4.0s clip live from t=0; during cmp-05 physically act out the 1.54s->1.78s->1.94s push-and-return!
  const loopSec = (t * 0.85) % 4.0;
  const nudgeDemoU = ramp(t, t05, 3.2);
  const nudgeDemoSec = 1.52 + nudgeDemoU * 0.44;
  const clipSec = t < t05
    ? (t < 3.6 ? (t / 3.6) * 4.0 : loopSec)
    : t < t05 + 3.4
      ? nudgeDemoSec
      : t < t08
        ? (1.55 + ((t - t05) * 0.28) % 0.42)
        : (1.58 + ((t - t08) * 0.24) % 0.36);

  const leftW = mix(760, 438, pSplit);
  const videoH = mix(356, 260, pSplit);
  const waveY = mix(466, 366, pSplit);

  return (
    <g>
      <AvDefs />

      {/* Persistent Left Anchor: The exact 4-second tabletop clip */}
      <MacPanel
        x={36} y={24} w={leftW} h={652}
        title={pSplit > 0.5 ? '同一段 4 秒视频' : '原始输入 · 4 秒桌面视频（教学示意）'}
        badge={pSplit > 0.5 ? undefined : '00:04.0'}
        badgeColor={AV.blue} badgeBg={AV.blueSoft}
      >
        <DeskCupFrame
          x={24} y={76} w={leftW - 48} h={videoH}
          clipSec={clipSec}
          highlightMotion={Math.max(pNudgeCue * (1 - pSplit * 0.5), pNativeTokens * 0.6)}
          showTimeTag={`${clipSec.toFixed(1)}s`}
          scaleNudge={pSplit > 0.5 ? 0.9 : 1.1}
        />

        {/* Phrase caption badge inside video card */}
        <g transform={`translate(24 ${76 + videoH + 14})`}>
          <rect width={leftW - 48} height={38} rx={10} fill="#edf4ff" stroke="#cbddf5" strokeWidth={1.2} />
          <Type x={(leftW - 48) / 2} y={26} center size={pSplit > 0.5 ? 19 : 21} weight={660} color={AV.ink}>
            语音：“行吧，没问题。”
          </Type>
        </g>

        {/* Live waveform strip */}
        <WaveformStrip
          x={24} y={waveY + 14} w={leftW - 48} h={pSplit > 0.5 ? 92 : 112}
          playSec={clipSec}
          highlightSigh={pSighCue}
          highlightTap={pNudgeCue}
          highlightTail={pSighCue}
        />

        {/* Dynamic callout tags under waveform */}
        <g transform={`translate(24 ${waveY + (pSplit > 0.5 ? 122 : 140)})`}>
          {pSplit < 0.6 ? (
            <>
              <Pill x={0} y={0} w={218} h={38} text="0.2s 轻叹半口气" color={AV.amber} bg={AV.amberSoft} size={18} opacity={pSighCue} />
              <Pill x={236} y={0} w={228} h={38} text="1.8s 轻推杯子收回" color={AV.red} bg={AV.redSoft} size={18} opacity={pNudgeCue} />
              <Pill x={482} y={0} w={230} h={38} text="3.2s 尾音一路下掉" color={AV.amber} bg={AV.amberSoft} size={18} opacity={pSighCue} />
            </>
          ) : (
            <g opacity={pSplit}>
              <Pill x={0} y={0} w={leftW - 48} h={36} text="原声：轻叹 + 尾音下掉 + 轻碰" color={AV.amber} bg={AV.amberSoft} size={17} />
              <Pill x={0} y={48} w={leftW - 48} h={36} text="画面：1.6s–1.9s 微推杯子" color={AV.teal} bg={AV.tealSoft} size={17} />
              <Pill x={0} y={96} w={leftW - 48} h={34} text="注：此 4 秒片段为教学示意" color={AV.muted} bg="#eef3fa" size={16} />
            </g>
          )}
        </g>
      </MacPanel>

      {/* Phase A Right Side: Immediate opposite verdicts (fades out cleanly as Phase B opens) */}
      {pSplit < 0.99 && (
        <g opacity={1 - pSplit} transform={`translate(${pSplit * 40} 0)`}>
          {/* Top card: Legacy model verdict */}
          <MacPanel
            x={828} y={24} w={936} h={296}
            title="一般模型（非原生中转）"
            badge="仅看文字 + 静态图" badgeColor={AV.muted} badgeBg="#eef2f8"
            opacity={Math.max(0.18, pOldVerdict)}
          >
            <g transform={`translate(34 ${96 + (1 - pOldVerdict) * 16})`} opacity={pOldVerdict}>
              <rect width={868} height={96} rx={18} fill="#edf9f4" stroke="#9fdac6" strokeWidth={1.8} />
              <circle cx={46} cy={48} r={22} fill={AV.teal} />
              <path d="M36 48 L43 55 L58 39" fill="none" stroke="#ffffff" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
              <Type x={86} y={44} size={30} weight={760} color={AV.ink}>判断：对方干脆答应了。</Type>
              <Type x={86} y={78} size={20} weight={520} color={AV.muted}>读取内容：纯文本“行吧，没问题” · 未保留语气与微动</Type>
            </g>
            <g transform={`translate(34 ${214})`} opacity={pOldVerdict}>
              <Pill x={0} y={0} w={250} h={46} text="语音转文字：5 个汉字" color={AV.muted} bg="#f0f4fa" size={19} />
              <Pill x={270} y={0} w={265} h={46} text="抽帧截图：0.0s / 2.0s" color={AV.muted} bg="#f0f4fa" size={19} />
              <Pill x={555} y={0} w={313} h={46} text={pWhyBridge > 0.3 ? '为什么旧模型全漏了？' : '结论和真实意图刚好相反'} color={AV.red} bg={AV.redSoft} stroke={pWhyBridge > 0.3 ? AV.redBright : undefined} size={19} opacity={pNewVerdict} />
            </g>
          </MacPanel>

          {/* Bottom card: Native audio-video verdict */}
          <MacPanel
            x={828} y={346} w={936} h={330}
            title="GPT-6.3 Astra 这类原生音视频模型"
            badge="直接感知声波与动态" badgeColor={AV.teal} badgeBg={AV.tealSoft}
            opacity={Math.max(0.18, pNewVerdict)}
            coverUnit="compare-verdict"
          >
            <g transform={`translate(34 ${88 + (1 - pNewVerdict) * 16})`} opacity={pNewVerdict}>
              <rect width={868} height={94} rx={18} fill="#fff7e8" stroke="#f0be67" strokeWidth={2} />
              <circle cx={46} cy={47} r={22} fill={AV.amber} />
              <Type x={46} y={55} center size={26} weight={800} color="#ffffff">!</Type>
              <Type x={86} y={43} size={30} weight={760} color={AV.ink}>判断：嘴上说行，其实在犹豫。</Type>
              <Type x={86} y={76} size={20} weight={560} color={AV.amber}>同时捕捉到声音语气细节 + 帧间微小动作</Type>
            </g>
            {/* Two evidence pills popping in on cmp-04 and cmp-05 */}
            <g transform={`translate(34 ${202 + (1 - pSighCue) * 14})`} opacity={pSighCue}>
              <rect width={422} height={96} rx={16} fill={AV.blueSoft} stroke="#9ec2f7" strokeWidth={1.6} />
              <Type x={22} y={38} size={22} weight={720} color={AV.blue}>听出声音细节</Type>
              <Type x={22} y={72} size={20} weight={560} color={AV.ink}>开口前轻叹半口气 · 尾音下掉</Type>
            </g>
            <g transform={`translate(480 ${202 + (1 - pNudgeCue) * 14})`} opacity={pNudgeCue}>
              <rect width={422} height={96} rx={16} fill={AV.tealSoft} stroke="#88d5c6" strokeWidth={1.6} />
              <Type x={22} y={38} size={22} weight={720} color={AV.teal}>看见微小动作</Type>
              <Type x={22} y={72} size={20} weight={560} color={AV.ink}>1.8s 手指轻推杯子又马上收回</Type>
            </g>
          </MacPanel>
        </g>
      )}

      {/* Phase B Right Side: Architecture comparison (Proxy vs Native) */}
      {pSplit > 0.01 && (
        <g opacity={pSplit} transform={`translate(${(1 - pSplit) * 44} 0)`}>
          {/* Top Lane: Non-native proxy pipeline */}
          <MacPanel
            x={504} y={24} w={1260} h={306}
            title="非原生路线：外挂中转，关键信息在门口被滤掉"
            badge="信息丢失" badgeColor={AV.red} badgeBg={AV.redSoft}
          >
            {/* Audio proxy track */}
            <g transform="translate(32 82)" opacity={Math.max(0.2, pAsr)}>
              <rect width={220} height={64} rx={14} fill="#eef4fc" stroke="#b9cce6" strokeWidth={1.5} />
              <Type x={110} y={40} center size={21} weight={680} color={AV.ink}>外挂语音转文字</Type>
              <line x1={220} y1={32} x2={278} y2={32} stroke={AV.muted} strokeWidth={3} markerEnd="url(#av-arrow-muted)" />
              {/* 5 dry text characters */}
              <g transform="translate(292 6)">
                {['行', '吧', '没', '问', '题'].map((ch, i) => (
                  <g key={ch} transform={`translate(${i * 58} 0)`}>
                    <rect width={50} height={52} rx={10} fill="#f1f4f8" stroke="#c3cedd" strokeWidth={1.6} />
                    <Type x={25} y={35} center size={25} weight={700} color={AV.muted}>{ch}</Type>
                  </g>
                ))}
              </g>
              {/* Dropped nuance chips falling down */}
              <g transform={`translate(292 ${66 + pFilterDrop * 12})`} opacity={pFilterDrop}>
                <Pill x={0} y={0} w={94} h={34} text="语气 ✕" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={17} />
                <Pill x={104} y={0} w={94} h={34} text="音色 ✕" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={17} />
                <Pill x={208} y={0} w={94} h={34} text="轻叹 ✕" color={AV.red} bg={AV.redSoft} stroke={AV.redBright} size={17} />
              </g>
            </g>

            {/* Video proxy track */}
            <g transform="translate(32 198)" opacity={Math.max(0.2, pFrames)}>
              <rect width={220} height={64} rx={14} fill="#eef4fc" stroke="#b9cce6" strokeWidth={1.5} />
              <Type x={110} y={40} center size={21} weight={680} color={AV.ink}>隔几秒截静态图</Type>
              <line x1={220} y1={32} x2={278} y2={32} stroke={AV.muted} strokeWidth={3} markerEnd="url(#av-arrow-muted)" />
              <rect x={292} y={4} width={96} height={56} rx={10} fill="#edf3fb" stroke="#b3c4dc" strokeWidth={1.5} />
              <Type x={340} y={39} center size={18} weight={650} color={AV.muted} mono>0.0s</Type>
              <g opacity={pFilterDrop}>
                <rect x={398} y={10} width={92} height={44} rx={10} fill={AV.redSoft} stroke={AV.redBright} strokeWidth={1.5} strokeDasharray="4 3" />
                <Type x={444} y={38} center size={16} weight={700} color={AV.red}>1.8s 漏掉</Type>
              </g>
              <rect x={500} y={4} width={96} height={56} rx={10} fill="#edf3fb" stroke="#b3c4dc" strokeWidth={1.5} />
              <Type x={548} y={39} center size={18} weight={650} color={AV.muted} mono>2.0s</Type>
            </g>

            {/* Arrows into legacy LLM & wrong verdict */}
            <g transform="translate(650 86)" opacity={Math.max(0.2, pAsr)}>
              <path d="M 0 32 L 76 76 M 0 144 L 76 96" fill="none" stroke={AV.muted} strokeWidth={2.8} markerEnd="url(#av-arrow-muted)" />
              <rect x={88} y={24} width={212} height={124} rx={18} fill="#f4f7fb" stroke="#b8c7dc" strokeWidth={2} />
              <Type x={194} y={76} center size={25} weight={740} color={AV.ink}>纯文本主模型</Type>
              <Type x={194} y={114} center size={19} weight={560} color={AV.muted}>只看到 5 个干字</Type>
              <line x1={300} y1={86} x2={352} y2={86} stroke={AV.red} strokeWidth={3} markerEnd="url(#av-arrow-red)" />
              <rect x={364} y={42} width={214} height={88} rx={16} fill={AV.redSoft} stroke={AV.redBright} strokeWidth={1.8} />
              <Type x={471} y={79} center size={23} weight={740} color={AV.red}>误判：干脆同意</Type>
              <Type x={471} y={110} center size={18} weight={560} color={AV.muted}>信息进门前已丢</Type>
            </g>
          </MacPanel>

          {/* Bottom Lane: Native Audio-Video pipeline */}
          <MacPanel
            x={504} y={356} w={1260} h={320}
            title="原生音视频路线：绕开文字中转，声画词元直通同一主干"
            badge="原生直通" badgeColor={AV.teal} badgeBg={AV.tealSoft}
            opacity={Math.max(0.2, pNativeBypass)}
          >
            {/* Audio encoder -> Audio tokens */}
            <g transform="translate(32 82)" opacity={pNativeBypass}>
              <rect width={220} height={64} rx={14} fill={AV.blueSoft} stroke={AV.blue} strokeWidth={2} />
              <Type x={110} y={40} center size={22} weight={720} color={AV.blue}>音频编码器</Type>
              <line x1={220} y1={32} x2={276} y2={32} stroke={AV.blue} strokeWidth={3} markerEnd="url(#av-arrow-blue)" />
              <g transform={`translate(${mix(252, 290, pNativeTokens)} 8)`} opacity={pNativeTokens}>
                {['a1', 'a2', 'a3', 'a4', 'a5'].map((tok, i) => (
                  <g key={tok} transform={`translate(${i * 58} 0)`}>
                    <rect width={50} height={48} rx={10} fill={i === 0 || i === 4 ? AV.amberSoft : AV.blueSoft} stroke={i === 0 || i === 4 ? AV.amber : AV.blue} strokeWidth={1.8} />
                    <Type x={25} y={31} center size={18} weight={700} color={i === 0 || i === 4 ? AV.amber : AV.blue} mono>{tok}</Type>
                  </g>
                ))}
                <Type x={144} y={72} center size={17} weight={600} color={AV.blue}>音频词元 Token（保留语气、音色）</Type>
              </g>
            </g>

            {/* Video encoder -> Visual tokens */}
            <g transform="translate(32 178)" opacity={pNativeBypass}>
              <rect width={220} height={64} rx={14} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={2} />
              <Type x={110} y={40} center size={22} weight={720} color={AV.teal}>视频编码器</Type>
              <line x1={220} y1={32} x2={276} y2={32} stroke={AV.teal} strokeWidth={3} markerEnd="url(#av-arrow-teal)" />
              <g transform={`translate(${mix(252, 290, pNativeTokens)} 8)`} opacity={pNativeTokens}>
                {['v1', 'v2', 'v3', 'v4', 'v5'].map((tok, i) => (
                  <g key={tok} transform={`translate(${i * 58} 0)`}>
                    <rect width={50} height={48} rx={10} fill={i === 2 ? AV.amberSoft : AV.tealSoft} stroke={i === 2 ? AV.amber : AV.teal} strokeWidth={1.8} />
                    <Type x={25} y={31} center size={18} weight={700} color={i === 2 ? AV.amber : AV.teal} mono>{tok}</Type>
                  </g>
                ))}
                <Type x={144} y={72} center size={17} weight={600} color={AV.teal}>视觉词元 Token（保留连续微动）</Type>
              </g>
            </g>

            {/* Shared Backbone Transformer + Correct Verdict */}
            <g transform="translate(650 82)" opacity={pNativeTokens}>
              <path d="M 0 32 L 76 74" fill="none" stroke={AV.blue} strokeWidth={3} markerEnd="url(#av-arrow-blue)" />
              <path d="M 0 128 L 76 92" fill="none" stroke={AV.teal} strokeWidth={3} markerEnd="url(#av-arrow-teal)" />
              <rect x={88} y={20} width={224} height={128} rx={20} fill="url(#av-blue-grad)" />
              <Type x={200} y={74} center size={25} weight={760} color="#ffffff">同一主干模型</Type>
              <Type x={200} y={110} center size={18} weight={560} color="#dbeeff">声波 + 画面联合计算</Type>
              <line x1={312} y1={84} x2={358} y2={84} stroke={AV.teal} strokeWidth={3} markerEnd="url(#av-arrow-teal)" />
              <rect x={370} y={38} width={208} height={92} rx={16} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={2} />
              <Type x={474} y={76} center size={23} weight={760} color={AV.teal}>判断：其实在犹豫</Type>
              <Type x={474} y={108} center size={17} weight={600} color={AV.ink}>声画细节完整保留</Type>
            </g>

            {/* Honest technical boundary note on cmp-16..17 */}
            <g transform="translate(32 272)" opacity={pBoundary}>
              <rect width={1196} height={36} rx={10} fill="#edf3fc" stroke="#c3d4ea" strokeWidth={1.2} />
              <Type x={598} y={24} center size={18} weight={600} color={AV.muted}>
                架构来源边界：OpenAI 未公开 GPT-6.3 Astra 底层参数 · 后文结合其公开说明与 Qwen2.5-Omni / Gemini 等公开报告拆解通用原理
              </Type>
            </g>
          </MacPanel>
        </g>
      )}
    </g>
  );
};
