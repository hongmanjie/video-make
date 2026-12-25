import {FollowEnding} from "./FollowEnding";
import React from "react";
import {
  AbsoluteFill,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
  staticFile,
} from "remotion";
import { Audio } from "@remotion/media";
import { VideoProps, TimedScene } from "./types";
import { C, FONT, DISPLAY } from "./style";
import { Mechanism } from "./Mechanism";
import { FitLine, LayoutReport } from "./TextLayout";
import { ImageStage } from "./ImageStage";
import { MintCodeDiffusion } from "./MintCodeDiffusion";
import { CaseStudy } from "./CaseStudy";

const Background: React.FC = () => <MintCodeDiffusion />;

const SceneView: React.FC<
  VideoProps & { scene: TimedScene; previous?: TimedScene; landscape: boolean }
> = ({ project, scene, previous, timeline, landscape }) => {
  const { fps, width } = useVideoConfig(),
    mechanism = scene.type === "mechanism";
  const stageWidth = landscape ? 1660 : 960,
    stageHeight = landscape ? 690 : 1120;
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.ink }}>
      {
        <div
          data-title-treatment="project-two-line"
          style={{
            position: "absolute",
            top: landscape ? 32 : 124,
            left: landscape ? 150 : 70,
            right: landscape ? 150 : 70,
            fontFamily: DISPLAY,
            textAlign: "center",
          }}
        >
          <div
            style={{
              color: C.ink,
              filter:
                "drop-shadow(0 4px 0 #FFFFFFBB) drop-shadow(0 10px 18px #173D2D13)",
            }}
          >
            <FitLine
              text={project.name}
              width={landscape ? 1620 : 940}
              fontSize={landscape ? 103 : 154}
              name="project-title"
            />
          </div>
          <div
            style={{
              marginTop: landscape ? -18 : -8,
              color: C.green,
              filter: "drop-shadow(0 3px 0 #FFFFFFAA)",
            }}
          >
            <FitLine
              text={`—— ${project.tagline}`}
              width={landscape ? 1620 : 940}
              fontSize={landscape ? 53 : 73}
              name="project-tagline"
            />
          </div>
        </div>
      }
      <div
        style={{
          position: "absolute",
          left: (width - stageWidth) / 2,
          top: landscape ? 282 : 460,
          width: stageWidth,
          height: stageHeight,
          display: "grid",
          placeItems: "center",
        }}
      >
        {mechanism ? (
          <Mechanism
            project={project}
            beat={scene.beat!}
            landscape={landscape}
            durationMs={scene.endMs - scene.startMs}
          />
        ) : scene.type === "example" && scene.caseStudy ? (
          <CaseStudy
            scene={scene}
            previous={previous}
            width={stageWidth}
            height={stageHeight}
            landscape={landscape}
          />
        ) : (
          <ImageStage
            scene={scene}
            previous={previous}
            width={stageWidth}
            height={stageHeight}
          />
        )}
      </div>
      {!timeline.preview &&
      scene.narrationStartMs != null &&
      timeline.audioFile ? (
        <Audio
          src={staticFile(timeline.audioFile)}
          trimBefore={Math.round((scene.narrationStartMs * fps) / 1000)}
          trimAfter={Math.round((scene.narrationEndMs! * fps) / 1000)}
        />
      ) : null}
    </AbsoluteFill>
  );
};

export const GithubExplainer: React.FC<VideoProps> = ({
  project,
  timeline,
}) => {
  const frame = useCurrentFrame(),
    { fps, width } = useVideoConfig(),
    now = (frame * 1000) / fps,
    landscape = width > 1200;
  const caption = timeline.captions.find(
    (c) => now >= c.startMs && now < c.endMs,
  );
  if (timeline.followEnding && now >= timeline.followEnding.startMs) return <AbsoluteFill>
    <FollowEnding theme="github" projectName={project.name} projectTagline={project.tagline} data={timeline.followEnding} silent={timeline.preview} />
  </AbsoluteFill>;
  return (
    <AbsoluteFill>
      <Background />
      <LayoutReport />
      {timeline.scenes.map((scene, index) => (
        <Sequence
          key={scene.id}
          name={scene.id}
          from={Math.round((scene.startMs * fps) / 1000)}
          durationInFrames={Math.max(
            1,
            Math.round((scene.endMs * fps) / 1000) -
              Math.round((scene.startMs * fps) / 1000),
          )}
        >
          <SceneView
            project={project}
            timeline={timeline}
            scene={scene}
            previous={timeline.scenes[index - 1]}
            landscape={landscape}
          />
        </Sequence>
      ))}
      {caption ? (
        <div
          style={{
            position: "absolute",
            bottom: landscape ? 34 : 100,
            left: landscape ? 160 : 65,
            right: landscape ? 160 : 65,
            display: "flex",
            justifyContent: "center",
            fontFamily: FONT,
          }}
        >
          <div
            data-layout-text="caption"
            style={{
              fontSize: landscape ? 38 : 43,
              fontWeight: 700,
              lineHeight: 1.45,
              color: C.white,
              background: C.ink,
              padding: "12px 26px",
              borderRadius: 17,
              maxWidth: "100%",
              boxSizing: "border-box",
              whiteSpace: "pre-wrap",
            }}
          >
            {caption.text}
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
