export const Aurora: React.FC<{ motion?: string; offsetMs?: number; musicTimeMs?: number }> = ({motion, offsetMs, musicTimeMs}) => {
  const {fps} = useVideoConfig();
  if (isWallpaper(motion)) return <MacWallpaper name={motion}/>;
  if (motion === 'silk') return <Silk timeMs={musicTimeMs}/>;
  if (motion === 'purple-code-rhythm') return <PurpleCodeRhythm offsetMs={offsetMs} musicTimeMs={musicTimeMs} />;
  if (motion === 'rhythmic-dots') return musicTimeMs == null ? <RhythmicDots offsetMs={offsetMs} /> : <Freeze frame={Math.floor(musicTimeMs*fps/1000)}><RhythmicDots offsetMs={0} /></Freeze>;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#171024" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 12% 8%, #54357040, transparent 58%), radial-gradient(ellipse at 88% 72%, #38224c38, transparent 62%), linear-gradient(160deg, #21162f, #120d1d)",
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage:
            "radial-gradient(circle, rgba(189,166,222,.23) 1.4px, transparent 1.8px)",
          backgroundSize: "24px 24px",
          backgroundPosition: "12px 12px",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, transparent 38%, rgba(14,9,24,.18) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
