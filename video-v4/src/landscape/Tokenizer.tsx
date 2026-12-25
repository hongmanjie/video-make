import {useCurrentFrame, useVideoConfig} from 'remotion';
import data from './tokenizer-data.json';
import {tokenizerPreviewSvg, tokenizerSvg, type TokenizerAct} from './tokenizer-scene';
import type {LessonScene} from '../types';

type Props = {time: number; motionCues?: LessonScene['motionCues']};

function TokenizerScene({act, time, motionCues}: Props & {act: TokenizerAct}) {
  const count = {compare: 8, decode: 7, test: 8}[act];
  if (motionCues?.length !== count) throw new Error(`The tokenizer ${act} scene requires ${count} narration cues`);
  return <g dangerouslySetInnerHTML={{__html: tokenizerSvg(data, act, time, motionCues.map(cue => cue.at))}}/>;
}

export const TokenCompare = (props: Props) => <TokenizerScene act="compare" {...props}/>;
export const TokenDecode = (props: Props) => <TokenizerScene act="decode" {...props}/>;
export const TokenTest = (props: Props) => <TokenizerScene act="test" {...props}/>;

export function TokenizerPreviewStage() {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return <svg width={1800} height={700} viewBox="0 0 1800 700" dangerouslySetInnerHTML={{
    __html: tokenizerPreviewSvg(data, frame / fps),
  }}/>;
}
