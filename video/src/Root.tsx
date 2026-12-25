import "./index.css";
import { MyComposition } from "./Composition";
import { CoverComposition } from "./Cover";
import { loadDisplayFont } from "./NewsHeadline";
import {Composition} from "remotion";
import {LandscapeDaily, DailyTimeline, DailyCaption} from "./LandscapeDaily";
import {cueDataJson, captionsData} from "./episode-data";

import {FollowEndingPortraitPreview, FollowEndingLandscapePreview} from "./FollowEnding";

export const RemotionRoot: React.FC = () => {
  loadDisplayFont();
  return (
    <>
      <Composition id="FollowEndingPortraitPreview" component={FollowEndingPortraitPreview} width={1080} height={1920} fps={30} durationInFrames={108} />
      <Composition id="FollowEndingLandscapePreview" component={FollowEndingLandscapePreview} width={1920} height={1080} fps={30} durationInFrames={108} />
      <MyComposition />
      <CoverComposition />
      <Composition id="DailyLandscapeLayoutPreview" component={LandscapeDaily} width={1920} height={1080} fps={30}
        durationInFrames={Math.ceil(cueDataJson.durationMs * 30 / 1000)}
        defaultProps={{timeline: cueDataJson as unknown as DailyTimeline, captions: captionsData as DailyCaption[], silent: true}}
        calculateMetadata={({props}: {props: {timeline: DailyTimeline}}) => ({durationInFrames: Math.max(1, Math.ceil(props.timeline.durationMs * 30 / 1000))})} />
    </>
  );
};
