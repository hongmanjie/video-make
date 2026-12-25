import React from "react";
import {Audio} from "@remotion/media";
import {Sequence, staticFile, useVideoConfig} from "remotion";

export type UiSoundCue = {id: string; asset: string; startMs: number; durationMs: number; volume: number; role?: string};
export const UiSounds: React.FC<{cues?: UiSoundCue[]; silent?: boolean}> = ({cues = [], silent = false}) => {
  const {fps} = useVideoConfig();
  return silent ? null : <>{cues.map(c => <Sequence key={c.id} name={c.role ?? c.id} from={Math.round(c.startMs*fps/1000)} durationInFrames={Math.ceil(c.durationMs*fps/1000)} layout="none">
    <Audio src={staticFile(c.asset)} volume={c.volume} />
  </Sequence>)}</>;
};
