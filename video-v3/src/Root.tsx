import {FollowEnding as FollowCard} from "./FollowEnding";
import React from "react";
import { Composition } from "remotion";
import { ensureFonts } from "./fonts";
import { GithubExplainer } from "./Video";
import { GithubCover } from "./Cover";
import { MintCodeDiffusion } from "./MintCodeDiffusion";
import { VideoProps } from "./types";
import data from "./default-data.json";
const GithubEndingPreview:React.FC=()=> <FollowCard theme="github" projectName={data.project.name} projectTagline={data.project.tagline} data={{version:2,startMs:0,endMs:3600,tapMs:1466.6666666667,avatarAsset:'branding/account-avatar.png',soundAsset:'sounds/follow-dingdong.wav',soundDurationMs:1456,soundVolume:.6}}/>;
export const Root: React.FC = () => {
  void ensureFonts();
  const props = data as unknown as VideoProps;
  const metadata = ({ props }: { props: VideoProps }) => ({
    durationInFrames: Math.max(1, Math.ceil(props.timeline.durationMs * 0.03)),
  });
  return (
    <>
      <Composition id="GithubEndingPreview" component={GithubEndingPreview} width={1080} height={1920} fps={30} durationInFrames={108}/>
      <Composition
        id="GithubBackgroundPreview"
        component={MintCodeDiffusion}
        width={1080}
        height={1920}
        fps={30}
        durationInFrames={300}
      />
      <Composition
        id="GithubPortrait"
        component={GithubExplainer}
        width={1080}
        height={1920}
        fps={30}
        durationInFrames={Math.ceil(props.timeline.durationMs * 0.03)}
        defaultProps={props}
        calculateMetadata={metadata}
      />
      <Composition
        id="GithubLandscape"
        component={GithubExplainer}
        width={1920}
        height={1080}
        fps={30}
        durationInFrames={Math.ceil(props.timeline.durationMs * 0.03)}
        defaultProps={props}
        calculateMetadata={metadata}
      />
      {[
        ["GithubCover43", 1280, 960],
        ["GithubCover169", 1280, 720],
        ["GithubCoverPortrait", 1080, 1440],
      ].map(([id, width, height]) => (
        <Composition
          key={id}
          id={String(id)}
          component={GithubCover}
          width={Number(width)}
          height={Number(height)}
          fps={30}
          durationInFrames={1}
          defaultProps={{ project: props.project }}
        />
      ))}
    </>
  );
};
