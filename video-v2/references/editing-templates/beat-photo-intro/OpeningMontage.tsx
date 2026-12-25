import React from "react";
import {AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

type Photo = {asset: string; width: number; height: number};
type SourceRect = {x: number; y: number; width: number; height: number};

export type OpeningMontageProps = {
  photos: Photo[];
  quote: SourceRect;
  nextFrame: string;
  timing: {entry: number; photoHold: number; focus: number; quoteHold: number; blur: number};
};
export const openingMontageFrames = ({photos, timing}: OpeningMontageProps, fps: number) =>
  Math.max(1, photos.length * (Math.round(timing.entry * fps) + Math.round(timing.photoHold * fps)) +
    Math.round(timing.focus * fps) + Math.round(timing.quoteHold * fps) + Math.round(timing.blur * fps));

export const emptyOpening: OpeningMontageProps = {
  photos: [], quote: {x: 0, y: 0, width: 1, height: 1}, nextFrame: "",
  timing: {entry: 5 / 30, photoHold: 1, focus: 12 / 30, quoteHold: 2, blur: 10 / 30},
};
const clamped = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const easeInOut = Easing.bezier(.42, 0, .24, 1);
const mix = (a: number, b: number, t: number) => a + (b - a) * t;

export const OpeningMontage: React.FC<OpeningMontageProps> = ({photos, quote, nextFrame, timing}) => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  if (!photos.length) return <AbsoluteFill style={{background: "#121419"}} />;

  const entry = Math.round(timing.entry * fps);
  const slot = entry + Math.round(timing.photoHold * fps);
  const focusStart = slot * photos.length;
  const focusEnd = focusStart + Math.round(timing.focus * fps);
  const blurStart = focusEnd + Math.round(timing.quoteHold * fps);
  const blurFrames = Math.round(timing.blur * fps);
  const index = Math.min(photos.length - 1, Math.floor(frame / slot));
  const photo = photos[index];
  const local = Math.min(slot, frame - index * slot);
  const entering = Math.min(1, local / Math.max(1, entry - 1));
  const settleScale = interpolate(entering, [0, .56, 1], [.94, 1.017, 1], clamped);
  const settlesAt = interpolate(entering, [0, 1], [34, 0], {...clamped, easing: Easing.out(Easing.cubic)});
  const focus = interpolate(frame, [focusStart, focusEnd], [0, 1], {...clamped, easing: easeInOut});
  const blur = interpolate(frame, [blurStart, blurStart + Math.max(1, blurFrames - 1)], [0, 1],
    {...clamped, easing: easeInOut});

  const fit = Math.min(width * .93 / photo.width, height * .70 / photo.height);
  const photoScale = fit * settleScale;
  const quoteScale = Math.max(fit, Math.min(width * .82 / quote.width, height * .24 / quote.height, 4.8));
  const scale = mix(photoScale, quoteScale, focus);
  const left = mix((width - photo.width * photoScale) / 2,
    width / 2 - (quote.x + quote.width / 2) * quoteScale, focus);
  const centerY = height * .492;
  const top = mix(centerY + settlesAt - photo.height * photoScale / 2,
    centerY - (quote.y + quote.height / 2) * quoteScale, focus);
  const entryBlur = interpolate(entering, [0, .7, 1], [9, 0, 0], clamped);

  return <AbsoluteFill style={{overflow: "hidden", background: "#15171d"}}>
    <AbsoluteFill style={{background: "radial-gradient(ellipse at 50% 48%, #292c33 0%, #181a20 56%, #101116 100%)"}} />
    <AbsoluteFill style={{filter: blur > 0 ? `blur(${blur * 30}px)` : undefined}}>
      <Img src={staticFile(photo.asset)} style={{position: "absolute", width: photo.width * scale,
        height: photo.height * scale, left, top, borderRadius: mix(10, 0, focus),
        boxShadow: "0px 20px 72px #0009", filter: entryBlur > 0 ? `blur(${entryBlur}px)` : undefined}} />
      {focus > 0 ? <AbsoluteFill style={{pointerEvents: "none", opacity: focus * .60,
        background: "linear-gradient(#12141988 0%, #12141900 43%, #12141900 57%, #12141988 100%)"}} /> : null}
    </AbsoluteFill>
    {frame >= blurStart && nextFrame ? <Img src={staticFile(nextFrame)} style={{position: "absolute", inset: 0,
      width, height, opacity: blur, filter: blur < 1 ? `blur(${(1 - blur) * 22}px)` : undefined}} /> : null}
  </AbsoluteFill>;
};