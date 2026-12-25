import React from "react";
import { Composition } from "remotion";
import { AITopicExplainer } from "./Composition";
import { PurpleCodeRhythm } from "./PurpleCodeRhythm";
import { RhythmicDots } from "./RhythmicDots";
import { AITopicCoverLandscape, AITopicCoverPortrait, AITopicCoverBilibili43 } from "./Cover";
import { cueData, coverData } from "./episode-data";
import {landscapeCoverSize, bilibili43CoverSize} from "./cover-layout.cjs";
import { loadBundledFonts } from "./fonts";
import type { Timeline } from "./types";
import "./index.css";

const TIMELINE = cueData as unknown as Timeline;
const fps = 30;
const landscapeCover = landscapeCoverSize(coverData);
const bilibili43 = bilibili43CoverSize();
const durationInFrames = Math.max(
  1,
  Math.ceil((TIMELINE.durationMs / 1000) * fps),
);

// Remotion types these props as an empty object until defaultProps are declared, so the
// inspection override is read through the component's own props type instead.
type ExplainerProps = React.ComponentProps<typeof AITopicExplainer>;

const inspectionDuration = ({ props }: { props: Record<string, unknown> }) => {
  const studyTimeline = (props as Partial<ExplainerProps>).studyTimeline ?? TIMELINE;
  return {
    durationInFrames: Math.max(1, Math.ceil((studyTimeline.durationMs / 1000) * fps)),
  };
};

import {FollowEndingPortraitPreview, FollowEndingLandscapePreview} from "./FollowEnding";

export const RemotionRoot: React.FC = () => {
  loadBundledFonts();
  return (
    <>
      <Composition id="TopicBackgroundLegacyPreview" component={RhythmicDots} width={1080} height={1920} fps={30} durationInFrames={360} />
      <Composition id="TopicBackgroundCandidatePreview" component={PurpleCodeRhythm} width={1080} height={1920} fps={30} durationInFrames={360} />
      <Composition id="FollowEndingPortraitPreview" component={FollowEndingPortraitPreview} width={1080} height={1920} fps={30} durationInFrames={108} />
      <Composition id="FollowEndingLandscapePreview" component={FollowEndingLandscapePreview} width={1920} height={1080} fps={30} durationInFrames={108} />
      <Composition
        id="AITopicInspection"
        component={AITopicExplainer}
        durationInFrames={durationInFrames}
        calculateMetadata={inspectionDuration}
        fps={fps}
        width={1080}
        height={1920}
      />
      <Composition
        id="AITopicExplainer"
        component={AITopicExplainer}
        durationInFrames={durationInFrames}
        fps={fps}
        width={1080}
        height={1920}
      />
      <Composition
        id="AITopicCoverLandscape"
        component={AITopicCoverLandscape}
        durationInFrames={1}
        fps={fps}
        width={landscapeCover.width}
        height={landscapeCover.height}
      />
      <Composition id="AITopicCoverBilibili43" component={AITopicCoverBilibili43} durationInFrames={1} fps={fps} width={bilibili43.width} height={bilibili43.height} />
      <Composition
        id="AITopicCoverPortrait"
        component={AITopicCoverPortrait}
        durationInFrames={1}
        fps={fps}
        width={1080}
        height={1440}
      />
    </>
  );
};
