import React from 'react';
import {
  AV, AvDefs, AvSceneProps, MacPanel, Pill, Type, WaveformStrip,
  cueAt, ease, ramp,
} from './NativeAudioVideoShared';

/**
 * Scene 2 (audio): Raw waveform -> millisecond Mel-spectrogram -> 25–32 audio tokens/s.
 * Horizontal time axis preserves Tone (prosody/pitch/pauses);
 * Vertical frequency slice at one instant preserves Timbre (harmonics/breath) & ambient tap.
 */
export const AvAudio: React.FC<AvSceneProps> = ({time: t, motionCues: cues}) => {
  const t02 = cueAt(cues, 'aud-02');
  const t03 = cueAt(cues, 'aud-03');
  const t05 = cueAt(cues, 'aud-05');
  const t06 = cueAt(cues, 'aud-06');
  const t07 = cueAt(cues, 'aud-07');
  const t08 = cueAt(cues, 'aud-08');
  const t10 = cueAt(cues, 'aud-10');
  const t13 = cueAt(cues, 'aud-13');
  const t14 = cueAt(cues, 'aud-14');
  const t15 = cueAt(cues, 'aud-15');
  const t16 = cueAt(cues, 'aud-16');

  const pSlice = ease(ramp(t, t02, 0.8));
  const pTokens = ease(ramp(t, t03, 0.75));
  const pHoriz = ease(ramp(t, t05, 0.7));
  const pBrisk = ease(ramp(t, t06, 0.85));
  const pHesitant = ease(ramp(t, t07, 0.85));
  const pVectors = ease(ramp(t, t08, 0.75));
  const pVert = ease(ramp(t, t10, 0.75));
  const pCompareSlice = ease(ramp(t, t13, 0.7));
  const pTimbreBars = ease(ramp(t, t14, 0.85));
  const pPackSpeaker = ease(ramp(t, t15, 0.7));
  const pBgTap = ease(ramp(t, t16, 0.65));

  // Sliding window sweeping across the raw waveform at top
  const scanX = ((t * 0.55) % 1) * 440;
  const specX = 88;
  const specY = 82;
  const specW = 910;
  const specH = 342;

  // Pitch curve points (x in [0..specW], y from top of spectrogram box)
  const briskPath = `M ${specX + 120} ${specY + 135} C ${specX + 240} ${specY + 122}, ${specX + 370} ${specY + 115}, ${specX + 490} ${specY + 95} S ${specX + 670} ${specY + 72}, ${specX + 760} ${specY + 46}`;
  const hesitantPath = `M ${specX + 170} ${specY + 215} C ${specX + 280} ${specY + 224}, ${specX + 340} ${specY + 232}, ${specX + 410} ${specY + 242} M ${specX + 510} ${specY + 246} C ${specX + 630} ${specY + 264}, ${specX + 740} ${specY + 286}, ${specX + 860} ${specY + 308}`;

  // Frequency harmonic profiles (8 frequency bands from low -> high)
  const brightBands = [0.76, 0.92, 0.84, 0.78, 0.72, 0.64, 0.52, 0.38];
  const hoarseBands = [0.88, 0.72, 0.44, 0.30, 0.20, 0.16, 0.12, 0.09];
  const bandLabels = ['基频 F0', '2次泛音', '3次泛音', '中高频', '明亮泛音', '高频区', '极高频', '气声区'];

  const sliceColX = specX + 268; // vertical slice right on the word "行"

  return (
    <g>
      <AvDefs />

      {/* TOP PIPELINE STRIP: Raw waveform -> sliding ms window -> 25–32 audio tokens/sec */}
      <MacPanel
        x={36} y={18} w={1728} h={148}
        title="音频直通路径：跳过语音转文字，按几十毫秒直接切窗编码"
        badge="参考：Qwen2.5-Omni 25Hz · Gemini 32 tokens/s"
        badgeColor={AV.blue} badgeBg={AV.blueSoft}
      >
        {/* Raw waveform with moving millisecond window */}
        <WaveformStrip x={28} y={66} w={500} h={66} playSec={Math.min(4, (t * 0.7) % 4)} highlightSigh={pHesitant} highlightTap={pBgTap} />
        <g opacity={pSlice} transform={`translate(${28 + scanX} 62)`}>
          <rect width={44} height={74} rx={8} fill={AV.amberBright} fillOpacity={0.22} stroke={AV.amber} strokeWidth={2.2} />
          <Type x={22} y={-4} center size={15} weight={700} color={AV.amber} mono>25ms</Type>
        </g>

        {/* Arrow into Audio Encoder */}
        <line x1={540} y1={99} x2={606} y2={99} stroke={AV.blue} strokeWidth={3.2} markerEnd="url(#av-arrow-blue)" />
        <g transform="translate(620 68)">
          <rect width={206} height={62} rx={14} fill="url(#av-blue-grad)" />
          <Type x={103} y={38} center size={22} weight={720} color="#ffffff">音频编码器</Type>
        </g>
        <line x1={838} y1={99} x2={896} y2={99} stroke={AV.teal} strokeWidth={3.2} markerEnd="url(#av-arrow-teal)" />

        {/* Row of 25-32 audio tokens per second */}
        <g transform="translate(912 66)" opacity={Math.max(0.25, pTokens)}>
          {Array.from({length: 14}, (_, i) => {
            const delay = ease(ramp(t, t03 + i * 0.05, 0.35));
            const isSighTok = i <= 1;
            const isTapTok = i === 7;
            const col = isTapTok && pBgTap > 0.2 ? AV.red : isSighTok && pHesitant > 0.2 ? AV.amber : AV.teal;
            const bg = isTapTok && pBgTap > 0.2 ? AV.redSoft : isSighTok && pHesitant > 0.2 ? AV.amberSoft : AV.tealSoft;
            return (
              <g key={i} transform={`translate(${i * 56} ${(1 - delay) * 14})`} opacity={delay}>
                <rect width={46} height={46} rx={10} fill={bg} stroke={col} strokeWidth={1.6} />
                <Type x={23} y={29} center size={16} weight={700} color={col} mono>{`a${i + 1}`}</Type>
              </g>
            );
          })}
          <Type x={392} y={66} center size={17} weight={650} color={AV.teal}>
            每秒 25–32 个音频词元（约每 30–40ms 一帧连续特征）
          </Type>
        </g>
      </MacPanel>

      {/* MAIN LEFT DARK INSPECTOR: Time-Frequency Spectrogram (Cover Tile 1) */}
      <MacPanel
        x={36} y={184} w={1044} h={494}
        dark
        title="时频图（梅尔频谱示意） · 横轴 = 时间 · 纵轴 = 频率"
        badge={pVert > 0.4 ? '竖看：音色结构' : '横看：语气走势'}
        badgeColor={pVert > 0.4 ? '#9ee9ff' : '#fde68a'}
        badgeBg={pVert > 0.4 ? '#15385a' : '#4a3511'}
        coverUnit="audio-spectrogram"
      >
        {/* Dark spectrogram plotting grid */}
        <rect x={specX} y={specY} width={specW} height={specH} rx={12} fill="#0b1424" stroke={AV.darkBorder} strokeWidth={1.6} />
        {[1, 2, 3].map((row) => (
          <line key={`r${row}`} x1={specX} y1={specY + (specH / 4) * row} x2={specX + specW} y2={specY + (specH / 4) * row} stroke={AV.darkGrid} strokeWidth={1.2} />
        ))}
        {[1, 2, 3, 4, 5, 6, 7].map((col) => (
          <line key={`c${col}`} x1={specX + (specW / 8) * col} y1={specY} x2={specX + (specW / 8) * col} y2={specY + specH} stroke={AV.darkGrid} strokeWidth={1.2} />
        ))}

        {/* Axis labels */}
        <Type x={44} y={specY + 26} center size={17} weight={650} color="#9ee9ff">高频</Type>
        <Type x={44} y={specY + specH / 2 + 6} center size={17} weight={650} color={AV.darkMuted}>中频</Type>
        <Type x={44} y={specY + specH - 12} center size={17} weight={650} color="#9ee9ff">低频</Type>
        {['0.0s', '1.0s', '1.8s', '3.0s', '4.0s'].map((lbl, i) => {
          const xs = [0, 0.25, 0.45, 0.75, 1.0];
          return <Type key={lbl} x={specX + specW * xs[i]} y={specY + specH + 26} center size={17} weight={650} color={i === 2 ? '#fde68a' : AV.darkMuted} mono>{lbl}</Type>;
        })}

        {/* Ambient spectrogram energy heatmap cells (soft glow) */}
        {Array.from({length: 26}, (_, col) => {
          const cx = specX + 18 + col * 34;
          const isSigh = col >= 1 && col <= 4;
          const isTap = col === 12;
          const activeSpeech = (col >= 5 && col <= 10) || (col >= 15 && col <= 24);
          return Array.from({length: 6}, (_, row) => {
            const cy = specY + specH - 42 - row * 50;
            const intensity = isTap
              ? (row <= 4 ? 0.52 * Math.max(0.25, pBgTap) : 0.2)
              : isSigh
                ? (row <= 1 ? 0.42 * pHesitant : 0.08)
                : activeSpeech
                  ? (0.14 + (5 - row) * 0.08) * pSlice
                  : 0.04;
            const color = isTap && pBgTap > 0.2 ? AV.redBright : isSigh ? AV.amberBright : '#2563eb';
            return <rect key={`${col}-${row}`} x={cx} y={cy} width={26} height={36} rx={6} fill={color} opacity={intensity} />;
          });
        })}

        {/* Horizontal Scan Banner: Tone = Time Trajectory */}
        <g opacity={pHoriz * (1 - pVert * 0.9)}>
          <line x1={specX + 18} y1={specY + 24} x2={specX + 150} y2={specY + 24} stroke="#fde68a" strokeWidth={3} markerEnd="url(#av-arrow-amber)" />
          <Type x={specX + 164} y={specY + 30} size={19} weight={720} color="#fde68a">横看时间走势 = 语气</Type>
        </g>

        {/* Curve 1: Brisk rising tone (teal) */}
        <g opacity={pBrisk * (1 - pVert * 0.85)}>
          <path
            d={briskPath} fill="none" stroke={AV.tealBright} strokeWidth={5.5} strokeLinecap="round"
            pathLength={1} strokeDasharray="1" strokeDashoffset={1 - pBrisk}
          />
          <circle cx={specX + 760} cy={specY + 46} r={7.5} fill={AV.tealBright} />
          <rect x={specX + 518} y={specY + 12} width={274} height={34} rx={10} fill="#0e3b38ee" stroke={AV.tealBright} strokeWidth={1.4} />
          <Type x={specX + 655} y={specY + 35} center size={18} weight={700} color="#8ef7e8">爽快答应：紧密 · 尾音上扬 ↗</Type>
        </g>

        {/* Curve 2: Hesitant sigh + long pause + downward tail (amber) */}
        <g opacity={pHesitant * (1 - pVert * 0.35)}>
          {/* Low-energy sigh cloud */}
          <rect x={specX + 22} y={specY + 244} width={126} height={74} rx={14} fill={AV.amberBright} fillOpacity={0.22} stroke={AV.amberBright} strokeWidth={1.8} strokeDasharray="5 4" />
          <Type x={specX + 85} y={specY + 287} center size={18} weight={720} color="#fde68a">低能量轻叹</Type>
          {/* Stretched pause gap marker */}
          <line x1={specX + 414} y1={specY + 244} x2={specX + 506} y2={specY + 244} stroke="#fde68a" strokeWidth={2.4} strokeDasharray="5 4" />
          <Type x={specX + 460} y={specY + 226} center size={17} weight={700} color="#fde68a">停顿拉长</Type>
          <path
            d={hesitantPath} fill="none" stroke={AV.amberBright} strokeWidth={5.5} strokeLinecap="round"
            pathLength={1} strokeDasharray="1" strokeDashoffset={1 - pHesitant}
          />
          <circle cx={specX + 860} cy={specY + 308} r={7.5} fill={AV.amberBright} />
          <rect x={specX + 572} y={specY + 286} width={286} height={34} rx={10} fill="#442d09ee" stroke={AV.amberBright} strokeWidth={1.4} />
          <Type x={specX + 715} y={specY + 309} center size={18} weight={700} color="#fde68a">勉强答应：尾音一路下掉 ↘</Type>
        </g>

        {/* Vertical Timbre Slice Cursor (aud-10+) */}
        {pVert > 0.01 && (
          <g opacity={pVert}>
            <rect x={sliceColX - 18} y={specY + 6} width={36} height={specH - 12} rx={10} fill="#38bdf8" fillOpacity={0.2} stroke="#7dd3fc" strokeWidth={2.6} />
            <line x1={sliceColX} y1={specY + specH - 12} x2={sliceColX} y2={specY + 26} stroke="#7dd3fc" strokeWidth={2.5} strokeDasharray="5 4" />
            <rect x={sliceColX + 28} y={specY + 12} width={336} height={38} rx={10} fill="#0e2c4bee" stroke="#7dd3fc" strokeWidth={1.5} />
            <Type x={sliceColX + 196} y={specY + 37} center size={19} weight={720} color="#bae6fd">竖看同一竖条 = 音色（泛音分布）</Type>
          </g>
        )}

        {/* Background tap impulse highlight at 1.8s (aud-16) */}
        {pBgTap > 0.01 && (
          <g opacity={pBgTap} transform={`translate(${specX + 412} ${specY + 74})`}>
            <rect x={-12} y={0} width={24} height={240} rx={8} fill={AV.redBright} fillOpacity={0.28} stroke={AV.redBright} strokeWidth={2.2} />
            <rect x={22} y={24} width={212} height={42} rx={12} fill="#4a1614ee" stroke={AV.redBright} strokeWidth={1.6} />
            <Type x={128} y={51} center size={18} weight={720} color="#fecaca">1.8s 背景轻敲声留住</Type>
          </g>
        )}

        {/* Bottom legend inside spectrogram */}
        <Type x={specX + specW / 2} y={474} center size={17} weight={560} color={AV.darkMuted}>
          颜色越亮 = 该时刻、该频段声波能量越强（教学示意频谱，非特定封闭模型真实权重）
        </Type>
      </MacPanel>

      {/* MAIN RIGHT INSPECTOR: Switches smoothly from Tone Vectors -> Timbre Vertical Slice */}
      <MacPanel
        x={1104} y={184} w={660} h={494}
        title={pVert > 0.45 ? '同一竖条：音色频率分布' : '连续音频向量：保留两种语气走势'}
        badge={pVert > 0.45 ? '同字 · 同音高 F0' : '写入向量序列'}
        badgeColor={pVert > 0.45 ? AV.blue : AV.teal}
        badgeBg={pVert > 0.45 ? AV.blueSoft : AV.tealSoft}
      >
        {/* View 1: Tone vector trajectories (aud-05..09) */}
        {pVert < 0.98 && (
          <g opacity={1 - pVert} transform={`translate(28 76)`}>
            <Type x={0} y={22} size={20} weight={680} color={AV.teal}>爽快答应 · 音频向量序列（音高连续上行）</Type>
            <g transform="translate(0 38)" opacity={Math.max(0.25, pBrisk)}>
              {[0.46, 0.52, 0.58, 0.64, 0.72, 0.84, 0.94].map((v, i) => (
                <g key={`b${i}`} transform={`translate(${i * 86} 0)`}>
                  <rect width={74} height={116} rx={12} fill={AV.tealSoft} stroke="#8ad7c7" strokeWidth={1.5} />
                  <rect x={14} y={102 - v * 74} width={46} height={v * 74} rx={7} fill={AV.teal} />
                  <Type x={37} y={22} center size={15} weight={700} color={AV.teal} mono>{v.toFixed(2)}</Type>
                </g>
              ))}
            </g>

            <Type x={0} y={204} size={20} weight={680} color={AV.amber}>勉强答应 · 音频向量序列（叹气 + 停顿 + 下掉）</Type>
            <g transform="translate(0 220)" opacity={Math.max(0.25, pHesitant)}>
              {[0.14, 0.56, 0.48, 0.08, 0.42, 0.30, 0.16].map((v, i) => {
                const isGap = i === 0 || i === 3;
                return (
                  <g key={`h${i}`} transform={`translate(${i * 86} 0)`}>
                    <rect width={74} height={116} rx={12} fill={isGap ? '#fff1f0' : AV.amberSoft} stroke={isGap ? AV.redBright : '#ecc072'} strokeWidth={1.5} />
                    <rect x={14} y={102 - v * 74} width={46} height={v * 74} rx={7} fill={isGap ? AV.redBright : AV.amber} />
                    <Type x={37} y={22} center size={15} weight={700} color={isGap ? AV.red : AV.amber} mono>{i === 0 ? '叹' : i === 3 ? '停' : v.toFixed(2)}</Type>
                  </g>
                );
              })}
            </g>

            <g transform="translate(0 356)" opacity={pVectors}>
              <rect width={604} height={46} rx={12} fill={AV.blueSoft} stroke="#adcaf6" strokeWidth={1.4} />
              <Type x={302} y={30} center size={20} weight={680} color={AV.blue}>主模型顺着向量序列直接读出两种走势，无需靠纯文字猜</Type>
            </g>
          </g>
        )}

        {/* View 2: Timbre vertical frequency slice comparison (aud-10..16) */}
        {pVert > 0.02 && (
          <g opacity={pVert} transform="translate(26 72)">
            {/* Shared F0 caption */}
            <Pill x={0} y={0} w={608} h={38} text="同一声带音高（同说一个“行”字） · 声腔共振分布不同" color={AV.blue} bg={AV.blueSoft} size={18} opacity={pCompareSlice} />

            {/* Left Column: Bright clear voice */}
            <g transform="translate(0 54)" opacity={Math.max(0.25, pTimbreBars)}>
              <rect width={292} height={272} rx={16} fill="#f0f7ff" stroke="#a8c9f5" strokeWidth={1.6} />
              <Type x={146} y={32} center size={21} weight={740} color={AV.blue}>明亮嗓音</Type>
              <Type x={146} y={56} center size={16} weight={580} color={AV.muted}>高频泛音清晰饱满</Type>
              {brightBands.map((val, idx) => {
                const y = 236 - idx * 23;
                return (
                  <g key={idx}>
                    <Type x={14} y={y + 13} size={13} weight={620} color={AV.muted}>{bandLabels[idx]}</Type>
                    <rect x={82} y={y} width={val * 188 * pTimbreBars} height={15} rx={6} fill={idx >= 4 ? AV.tealBright : AV.blue} />
                  </g>
                );
              })}
            </g>

            {/* Right Column: Deep hoarse voice */}
            <g transform="translate(316 54)" opacity={Math.max(0.25, pTimbreBars)}>
              <rect width={292} height={272} rx={16} fill="#fff7ee" stroke="#efc287" strokeWidth={1.6} />
              <Type x={146} y={32} center size={21} weight={740} color={AV.amber}>低沉发哑嗓音</Type>
              <Type x={146} y={56} center size={16} weight={580} color={AV.muted}>高频变弱 + 气声噪点</Type>
              {hoarseBands.map((val, idx) => {
                const y = 236 - idx * 23;
                return (
                  <g key={idx}>
                    <Type x={14} y={y + 13} size={13} weight={620} color={AV.muted}>{bandLabels[idx]}</Type>
                    <rect x={82} y={y} width={val * 188 * pTimbreBars} height={15} rx={6} fill={idx <= 1 ? AV.amber : '#d99b66'} />
                    {idx >= 4 && (
                      <g opacity={0.7 * pTimbreBars}>
                        {[0, 1, 2, 3, 4].map((d) => (
                          <circle key={d} cx={126 + d * 24 + (idx % 2) * 8} cy={y + 7.5} r={2.6} fill={AV.redBright} />
                        ))}
                      </g>
                    )}
                  </g>
                );
              })}
            </g>

            {/* Bottom packing output pills */}
            <g transform="translate(0 342)" opacity={pPackSpeaker}>
              <rect width={608} height={66} rx={16} fill={AV.tealSoft} stroke={AV.teal} strokeWidth={1.8} />
              <Type x={304} y={29} center size={20} weight={720} color={AV.teal}>整条频率结构打包进向量 → 分得清是谁、嗓音发不发紧</Type>
              <Type x={304} y={55} center size={18} weight={640} color={pBgTap > 0.3 ? AV.red : AV.ink}>
                {pBgTap > 0.3 ? '同时保留背景里 1.8s 那一声清脆轻敲！' : '同时把环境音和声纹特征一并保留'}
              </Type>
            </g>
          </g>
        )}
      </MacPanel>
    </g>
  );
};
