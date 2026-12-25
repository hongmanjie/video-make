import {loadFont} from "@remotion/fonts";
import {cancelRender, continueRender, delayRender, staticFile} from "remotion";
import {useLayoutEffect, useRef, useState} from "react";

export const DISPLAY_FONT = "Smiley Sans";
let displayFontStarted = false;

/** Start loading the bundled display font after the Remotion root has mounted. */
export const loadDisplayFont = (): void => {
  if (displayFontStarted) return;
  displayFontStarted = true;
  loadFont({
    family: DISPLAY_FONT,
    url: staticFile("fonts/SmileySans-Oblique.woff2"),
    format: "woff2",
    weight: "400",
    style: "normal",
    display: "block",
  });
};

// Shared by the isolated specimen and the actual data-driven news scenes.
export const NewsHeadline: React.FC<{lines: string[]; intro?: boolean; style?: React.CSSProperties}> = ({lines, intro, style}) => {
  const root = useRef<HTMLDivElement>(null);
  const preferredSize = intro ? 80 : 74;
  const [fontSize, setFontSize] = useState(preferredSize);
  const [handle] = useState(() => delayRender("Measure news headline"));
  const textKey = JSON.stringify(lines);
  useLayoutEffect(() => {
    let active = true;
    loadDisplayFont();
    document.fonts.load(`${preferredSize}px "${DISPLAY_FONT}"`).then(() => {
      if (!active) return;
      const context = document.createElement("canvas").getContext("2d");
      if (!context || !root.current) throw new Error("Cannot measure news headline");
      context.font = `${preferredSize}px "${DISPLAY_FONT}"`;
      const texts: string[] = JSON.parse(textKey);
      const widest = Math.max(1, ...texts.map(text => context.measureText(text).width + text.length * 0.5));
      setFontSize(Math.min(preferredSize, preferredSize * (root.current.clientWidth - 8) / widest));
      continueRender(handle);
    }).catch(cancelRender);
    return () => {active = false; continueRender(handle);};
  }, [textKey, preferredSize, handle]);
  return <div ref={root} data-news-headline style={{position: "absolute", left: 64, right: 64, top: 248, zIndex: 40,
    textAlign: "center", fontFamily: DISPLAY_FONT, fontWeight: 400, fontSize,
    lineHeight: 1.18, letterSpacing: 0.5, color: "#202b3e", ...style}}>
    {lines.map((line, index) => <div key={index} style={{whiteSpace: "nowrap"}}>{line}</div>)}
  </div>;
};
