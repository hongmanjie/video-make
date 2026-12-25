import React, { useEffect, useState } from "react";
import { continueRender, delayRender } from "remotion";
import { ensureFonts } from "./fonts";
import { DISPLAY } from "./style";

/** Fit actual loaded glyphs, keeping a long repository name on one cover line. */
export const FitLine: React.FC<{
  text: string;
  width: number;
  fontSize: number;
  color?: string;
  name: string;
  fontFamily?: string;
  fontWeight?: number;
  lineHeight?: number;
}> = ({
  text,
  width,
  fontSize,
  color,
  name,
  fontFamily,
  fontWeight,
  lineHeight,
}) => {
  const [size, setSize] = useState(fontSize);
  const [handle] = useState(() => delayRender("Measure cover font"));
  useEffect(() => {
    let live = true;
    void ensureFonts().then(() => {
      const context = document.createElement("canvas").getContext("2d")!;
      context.font = `${fontWeight ?? 400} ${fontSize}px ${fontFamily ?? DISPLAY}`;
      const metrics = context.measureText(text);
      const extent = Math.max(
        metrics.width,
        metrics.actualBoundingBoxLeft + metrics.actualBoundingBoxRight,
      );
      if (live)
        setSize(fontSize * Math.min(1, (width - 8) / Math.max(1, extent)));
      // Wait for React to commit the measured size before releasing this frame.
      requestAnimationFrame(() => continueRender(handle));
    });
    return () => {
      live = false;
    };
  }, [text, width, fontSize, handle, fontFamily, fontWeight]);
  return (
    <div
      data-layout-text={name}
      style={{
        width,
        fontSize: size,
        fontFamily,
        fontWeight,
        color,
        lineHeight: lineHeight ?? 1.12,
        paddingBlock: ".08em",
        boxSizing: "border-box",
        whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

export const LayoutReport: React.FC = () => {
  const [handle] = useState(() => delayRender("Inspect actual text layout"));
  useEffect(() => {
    void ensureFonts()
      .then(
        () =>
          new Promise<void>((resolve) =>
            requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
          ),
      )
      .then(() => {
        const measurements = Array.from(
          document.querySelectorAll<HTMLElement>("[data-layout-text]"),
        ).map((n) => ({
          name: n.dataset.layoutText,
          width: n.clientWidth,
          height: n.clientHeight,
          scrollWidth: n.scrollWidth,
          scrollHeight: n.scrollHeight,
        }));
        console.info(
          "V3_LAYOUT " +
            JSON.stringify({
              overflow: measurements
                .filter(
                  (n) =>
                    n.scrollWidth > n.width + 1 ||
                    n.scrollHeight > n.height + 1,
                )
                .map((n) => n.name),
              measurements,
            }),
        );
        continueRender(handle);
      });
  }, [handle]);
  return null;
};
