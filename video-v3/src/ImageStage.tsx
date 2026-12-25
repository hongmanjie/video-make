import React from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import { Media, TimedScene } from "./types";
import { C } from "./style";
import { coverUpPose, isImageSwitch } from "./image-transition.cjs";
import { SourceMarks } from "./SourceMarks";
import { ReadmeIntro } from "./ReadmeIntro";
import { fitReadmeTiming } from "./readme-intro.cjs";
import {
  sourceFocusGeometry,
  sourceSelectionGeometry,
  SourceFocusPlan,
} from "./evidence/source-focus-geometry.cjs";
import { SourcePointer } from "./evidence/SourcePointer";
import { POINTER_STYLE } from "./evidence/source-pointer-style.cjs";
import {
  SourceTranslationOverlay,
  SourceTranslationLabel,
} from "./evidence/SourceTranslationOverlay";

const ImageSurface: React.FC<{
  media: Media;
  width: number;
  height: number;
  elapsedMs: number;
  sceneDurationMs: number;
}> = ({ media, width, height, elapsedMs, sceneDurationMs }) => {
  if (!media.imageWidth || !media.imageHeight)
    throw Error(
      "prepare must measure actual image dimensions before rendering",
    );
  const sw = media.imageWidth,
    sh = media.imageHeight;
  if (media.readmeIntro)
    return (
      <ReadmeIntro
        media={{
          ...media,
          readmeIntro: fitReadmeTiming(media.readmeIntro, sceneDurationMs),
        }}
        width={width}
        height={height}
        elapsedMs={elapsedMs}
      />
    );
  const plan: SourceFocusPlan = media.focus ?? {
    id: "contain",
    previousId: "",
    startMs: 0,
    durationMs: 1,
    sourceAsset: media.asset,
    sourceSha256: media.sha256,
    sourceWidth: sw,
    sourceHeight: sh,
    fromBounds: { x: 0, y: 0, width: sw, height: sh },
    toBounds: { x: 0, y: 0, width: sw, height: sh },
    preset: "contain",
  };
  const p = Math.max(
    0,
    Math.min(1, (elapsedMs - plan.startMs) / plan.durationMs),
  );
  const pose = sourceFocusGeometry(plan, width, height, p),
    selection = sourceSelectionGeometry(plan, width, height, p);
  return (
    <>
      <div
        data-media-asset={media.asset}
        style={{
          position: "absolute",
          left: pose.mask.x,
          top: pose.mask.y,
          width: pose.mask.width,
          height: pose.mask.height,
          overflow: "hidden",
          borderRadius: 18,
          background: C.white,
          boxShadow: "0 20px 55px #173D2D18",
          outline: `1.5px solid ${C.line}`,
        }}
      >
        <div
          style={{
            position: "absolute",
            width: sw,
            height: sh,
            left: pose.x - pose.mask.x,
            top: pose.y - pose.mask.y,
            scale: pose.scale,
            transformOrigin: "0 0",
          }}
        >
          <Img
            src={staticFile(media.asset)}
            style={{
              position: "absolute",
              inset: 0,
              width: sw,
              height: sh,
              maxWidth: "none",
            }}
          />
          <SourceTranslationOverlay
            treatment={media.translationOverlay}
            sourceWidth={sw}
            sourceHeight={sh}
          />
          <SourceMarks
            annotations={media.annotations ?? []}
            elapsedMs={elapsedMs}
            width={sw}
            height={sh}
            scale={pose.scale}
          />
        </div>
        <SourceTranslationLabel treatment={media.translationOverlay} />
      </div>
      {selection && selection.opacity > 0 ? (
        <svg
          width={width}
          height={height}
          style={{
            position: "absolute",
            inset: 0,
            overflow: "visible",
            opacity: selection.opacity,
          }}
        >
          {selection.draw > 0 ? (
            <>
              <rect
                x={selection.rect.x}
                y={selection.rect.y}
                width={selection.rect.width}
                height={selection.rect.height}
                rx={4}
                fill={POINTER_STYLE.selectionFill}
                stroke="white"
                strokeWidth={5.5}
              />
              <rect
                x={selection.rect.x}
                y={selection.rect.y}
                width={selection.rect.width}
                height={selection.rect.height}
                rx={4}
                fill="none"
                stroke={POINTER_STYLE.selectionStroke}
                strokeWidth={2.5}
              />
            </>
          ) : null}
          <SourcePointer
            x={selection.cursor.x}
            y={selection.cursor.y}
            width={width}
            height={height}
            pressed={selection.pressed}
            pressProgress={selection.pressProgress}
          />
        </svg>
      ) : null}
    </>
  );
};

/** Full opaque sheet rises over a retracting old sheet. Fit never becomes cover. */
export const ImageStage: React.FC<{
  scene: TimedScene;
  previous?: TimedScene;
  width: number;
  height: number;
}> = ({ scene, previous, width, height }) => {
  const frame = useCurrentFrame(),
    { fps } = useVideoConfig(),
    elapsedMs = (frame * 1000) / fps,
    media = scene.media!;
  if (media.kind === "video")
    return (
      <div style={{ position: "relative", width, height }}>
        <Video
          src={staticFile(media.asset)}
          trimBefore={Math.round(((media.trimStartMs ?? 0) * fps) / 1000)}
          trimAfter={
            media.trimEndMs == null
              ? undefined
              : Math.round((media.trimEndMs * fps) / 1000)
          }
          objectFit="contain"
          playbackRate={media.speed ?? 1}
          muted={media.audioMode !== "source-only"}
          style={{
            position: "absolute",
            inset: 0,
            width,
            height,
          }}
        />
      </div>
    );
  const previousMedia = isImageSwitch(previous?.media, media)
    ? previous!.media
    : undefined;
  const same =
    previous?.media?.kind === "image" && previous.media.asset === media.asset;
  const duration = Math.min(
    media.transition?.durationMs ?? 760,
    Math.max(180, (scene.endMs - scene.startMs) * 0.24),
  );
  const pose = coverUpPose(
    same || (media.readmeIntro && !previous) ? duration : elapsedMs,
    duration,
    height,
    !previousMedia,
  );
  return (
    <div
      data-image-transition="stack-cover-up-v1"
      style={{
        position: "relative",
        width,
        height,
        overflow: "hidden",
        borderRadius: 22,
        isolation: "isolate",
      }}
    >
      {previousMedia && !pose.complete ? (
        <div
          style={{
            position: "absolute",
            inset: 0,
            clipPath: `inset(0px 0px ${pose.previousClipBottom}px 0px)`,
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              translate: `0px ${pose.previousY}px`,
              scale: pose.previousScale,
              transformOrigin: "50% 0%",
            }}
          >
            <ImageSurface
              media={previousMedia}
              width={width}
              height={height}
              elapsedMs={previous!.endMs - previous!.startMs - 1}
              sceneDurationMs={previous!.endMs - previous!.startMs}
            />
          </div>
        </div>
      ) : null}
      <div
        style={{
          position: "absolute",
          inset: 0,
          clipPath: `inset(${pose.incomingClipTop}px 0px 0px 0px)`,
          background: "transparent",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: 0,
            translate: `0px ${pose.incomingY}px`,
          }}
        >
          <ImageSurface
            media={media}
            width={width}
            height={height}
            elapsedMs={elapsedMs}
            sceneDurationMs={scene.endMs - scene.startMs}
          />
        </div>
      </div>
      {!pose.complete ? (
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: pose.incomingClipTop,
            height: 1,
            background: `linear-gradient(90deg,transparent,${C.green}55,transparent)`,
            boxShadow: "0 -10px 28px #173D2D1C",
          }}
        />
      ) : null}
    </div>
  );
};
