import React, { useEffect, useRef, useState } from "react";
import {
  continueRender,
  delayRender,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ImageStage } from "./ImageStage";
import { FONT, HANDLE } from "./style";
import type { TimedScene } from "./types";
import { ensureFonts } from "./fonts";

/** Real glyph metrics keep the source identity on one line without truncating IDs.
 * The author's sans face and account's italic serif are fitted by the same factor.
 */
const CaseIdentity: React.FC<{
  name: string;
  handle: string;
  width: number;
  landscape: boolean;
  sceneId: string;
}> = ({ name, handle, width, landscape, sceneId }) => {
  const nameSize = landscape ? 31 : 35;
  const handleSize = landscape ? 30 : 34;
  const logoSize = landscape ? 29 : 33;
  const gap = landscape ? 13 : 16;
  const [scale, setScale] = useState(1);
  const [renderHandle] = useState(() =>
    delayRender(`Measure X identity ${sceneId}`),
  );
  useEffect(() => {
    let live = true;
    void ensureFonts().then(() => {
      const context = document.createElement("canvas").getContext("2d")!;
      context.font = `800 ${nameSize}px ${FONT}`;
      const nameMetrics = context.measureText(name);
      context.font = `italic 400 ${handleSize}px ${HANDLE}`;
      const handleMetrics = context.measureText(`@${handle}`);
      const textWidth =
        Math.max(
          nameMetrics.width,
          nameMetrics.actualBoundingBoxLeft +
            nameMetrics.actualBoundingBoxRight,
        ) +
        Math.max(
          handleMetrics.width,
          handleMetrics.actualBoundingBoxLeft +
            handleMetrics.actualBoundingBoxRight,
        );
      if (live)
        setScale(
          Math.min(
            1,
            (width - logoSize - gap * 2 - 8) / Math.max(1, textWidth),
          ),
        );
      requestAnimationFrame(() => continueRender(renderHandle));
    });
    return () => {
      live = false;
    };
  }, [name, handle, width, nameSize, handleSize, logoSize, gap, renderHandle]);
  return (
    <div
      data-layout-text={`case-identity-${sceneId}`}
      style={{
        display: "flex",
        alignItems: "center",
        width,
        gap,
        whiteSpace: "nowrap",
        paddingBlock: 4,
        lineHeight: 1.36,
      }}
    >
      <Img
        src={staticFile("assets/branding/x-logo.svg")}
        style={{ width: logoSize, height: logoSize, flexShrink: 0 }}
      />
      <span
        data-case-author-name={name}
        style={{
          fontSize: nameSize * scale,
          fontFamily: FONT,
          fontWeight: 800,
          color: "#1E272E",
          flexShrink: 0,
        }}
      >
        {name}
      </span>
      <span
        data-case-author-handle={handle}
        style={{
          fontSize: handleSize * scale,
          fontFamily: HANDLE,
          fontStyle: "italic",
          fontWeight: 400,
          color: "#65707A",
          flexShrink: 0,
          paddingRight: 4,
        }}
      >
        @{handle}
      </span>
    </div>
  );
};

/** Highlight true source-backed terms, never rewrite or repeat the description. */
const Description: React.FC<{ text: string; emphasis: string[] }> = ({
  text,
  emphasis,
}) => {
  const ranges = emphasis
    .slice(0, 2)
    .filter((term) => term.length > 0 && text.includes(term))
    .map((term) => ({
      start: text.indexOf(term),
      end: text.indexOf(term) + term.length,
    }))
    .sort((a, b) => a.start - b.start);
  const content: React.ReactNode[] = [];
  let cursor = 0;
  for (const range of ranges) {
    if (range.start < cursor) continue;
    content.push(text.slice(cursor, range.start));
    content.push(
      <span
        key={range.start}
        data-case-emphasis={text.slice(range.start, range.end)}
        style={{
          color: "#17666B",
          fontWeight: 800,
          background: "linear-gradient(transparent 80%, #DAEAE6 80%)",
          boxDecorationBreak: "clone",
          WebkitBoxDecorationBreak: "clone",
        }}
      >
        {text.slice(range.start, range.end)}
      </span>,
    );
    cursor = range.end;
  }
  content.push(text.slice(cursor));
  return <>{content}</>;
};

/** One case per shot: small provenance, readable description, dominant real media.
 * ImageStage owns contain sizing, source-bound marks/focus and original video timing.
 * No screenshot of a social UI is reconstructed from these metadata fields.
 */
export const CaseStudy: React.FC<{
  scene: TimedScene;
  previous?: TimedScene;
  width: number;
  height: number;
  landscape: boolean;
}> = ({ scene, previous, width, height, landscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const details = scene.caseStudy!;
  const padding = landscape ? 32 : 26;
  const gap = landscape ? 40 : 22;
  const copyWidth = landscape ? 440 : width - padding * 2;
  const copyRef = useRef<HTMLDivElement>(null);
  const [copyHeight, setCopyHeight] = useState(landscape ? 440 : 220);
  const [layoutHandle] = useState(() =>
    delayRender(`Measure case card ${scene.id}`),
  );
  useEffect(() => {
    let live = true;
    void ensureFonts().then(async () => {
      // The creator FitLine first commits its fitted size; then measure the actual
      // wrapped description, so longer copy reserves space instead of covering video.
      for (let i = 0; i < 3; i++)
        await new Promise<void>((resolve) =>
          requestAnimationFrame(() => resolve()),
        );
      if (live && copyRef.current)
        setCopyHeight(
          Math.ceil(copyRef.current.getBoundingClientRect().height),
        );
      requestAnimationFrame(() => continueRender(layoutHandle));
    });
    return () => {
      live = false;
    };
  }, [
    scene.id,
    details.authorName,
    details.authorHandle,
    details.description,
    copyWidth,
    layoutHandle,
  ]);
  const availableMediaWidth = landscape
    ? width - padding * 2 - copyWidth - gap
    : width - padding * 2;
  const availableMediaHeight = landscape
    ? height - padding * 2
    : height - padding * 2 - copyHeight - gap;
  if (
    availableMediaHeight <= 180 ||
    (landscape && copyHeight > height - padding * 2)
  )
    throw new Error(
      `Case ${scene.id}: shorten the case description to preserve a readable original demonstration.`,
    );
  // Video dimensions are measured into these same fields as screenshot dimensions.
  // Fit the card itself as well as its content, avoiding a large empty black panel.
  const sourceWidth = scene.media?.imageWidth ?? availableMediaWidth;
  const sourceHeight = scene.media?.imageHeight ?? availableMediaHeight;
  const mediaScale = Math.min(
    availableMediaWidth / sourceWidth,
    availableMediaHeight / sourceHeight,
  );
  const mediaWidth = Math.round(sourceWidth * mediaScale);
  const mediaHeight = Math.round(sourceHeight * mediaScale);
  const innerWidth = landscape ? copyWidth + gap + mediaWidth : copyWidth;
  const innerHeight = landscape
    ? Math.max(copyHeight, mediaHeight)
    : copyHeight + gap + mediaHeight;
  const cardWidth = innerWidth + padding * 2;
  const cardHeight = innerHeight + padding * 2;
  const mediaLeft = landscape
    ? padding + copyWidth + gap
    : (cardWidth - mediaWidth) / 2;
  const mediaTop = landscape
    ? padding + (innerHeight - mediaHeight) / 2
    : padding + copyHeight + gap;
  const enter = {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  } as const;
  return (
    <div
      data-case-study={scene.id}
      data-case-source={details.evidenceSourceId}
      data-case-media-role={details.mediaRole}
      style={{ position: "relative", width, height, fontFamily: FONT }}
    >
      <div
        data-case-card="source-and-demo"
        style={{
          position: "absolute",
          left: (width - cardWidth) / 2,
          top: (height - cardHeight) / 2,
          width: cardWidth,
          height: cardHeight,
          borderRadius: 30,
          background: "#FCFDF8",
          border: "1px solid #D4DFD0",
          boxSizing: "border-box",
          boxShadow: "0 22px 54px #173D2D18",
          overflow: "hidden",
        }}
      >
        <div
          ref={copyRef}
          style={{
            position: "absolute",
            left: padding,
            top: landscape ? padding + (innerHeight - copyHeight) / 2 : padding,
            width: copyWidth,
            opacity: interpolate(frame, [0, fps * 0.3], [0, 1], enter),
            translate: `0px ${interpolate(frame, [0, fps * 0.5], [10, 0], enter)}px`,
          }}
        >
          <CaseIdentity
            name={details.authorName}
            handle={details.authorHandle}
            width={copyWidth}
            landscape={landscape}
            sceneId={scene.id}
          />
          <div
            data-layout-text={`case-description-${scene.id}`}
            style={{
              marginTop: landscape ? 27 : 19,
              fontSize: landscape ? 35 : 34,
              lineHeight: 1.52,
              fontWeight: 600,
              color: "#27313A",
              overflowWrap: "anywhere",
            }}
          >
            <Description
              text={details.description}
              emphasis={details.emphasis ?? []}
            />
          </div>
        </div>
        <div
          style={{
            position: "absolute",
            left: mediaLeft,
            top: mediaTop,
            width: mediaWidth,
            height: mediaHeight,
            borderRadius: 26,
            overflow: "hidden",
            background: "#101B19",
            boxShadow: "0 8px 22px #173D2D18, 0 0 0 1px #173D2D18",
          }}
        >
          <ImageStage
            scene={scene}
            previous={previous?.caseStudy ? previous : undefined}
            width={mediaWidth}
            height={mediaHeight}
          />
        </div>
      </div>
    </div>
  );
};
