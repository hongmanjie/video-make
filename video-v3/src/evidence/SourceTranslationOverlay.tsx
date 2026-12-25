import React, { useLayoutEffect, useRef, useState } from "react";
import { continueRender, delayRender } from "remotion";

/** All rectangle, font and padding values are in the unchanged source pixels. */
export type SourceTranslationRegion = {
  id: string;
  x: number;
  y: number;
  width: number;
  height: number;
  sourceExcerpt: string;
  chineseText: string;
  backgroundColor: string;
  color?: string;
  textColor?: string;
  fontSize: number;
  lineHeight?: number;
  fontWeight?: number | string;
  fontFamily?: string;
  padding?: number;
  protectedTokens?: string[];
  contentRole?: string;
  review?: { status?: string };
};
export type SourceOverlayTreatment = {
  mode: string;
  sourceAssetSha256?: string;
  sourceWidth?: number;
  sourceHeight?: number;
  regions?: SourceTranslationRegion[];
};

export const isSourceOverlay = (treatment?: SourceOverlayTreatment): boolean =>
  treatment?.mode === "source-overlay-translation";

const finitePositive = (value: number | undefined): boolean =>
  typeof value === "number" && Number.isFinite(value) && value > 0;

const regionProblem = (
  region: SourceTranslationRegion,
  width: number,
  height: number,
): string => {
  if (
    !region.id ||
    !region.sourceExcerpt?.trim() ||
    !region.chineseText?.trim()
  )
    return "missing-region-text";
  if (
    ![region.x, region.y].every(Number.isFinite) ||
    region.x < 0 ||
    region.y < 0 ||
    !finitePositive(region.width) ||
    !finitePositive(region.height) ||
    region.x + region.width > width + 0.01 ||
    region.y + region.height > height + 0.01
  )
    return "region-outside-source";
  if (!finitePositive(region.fontSize) || !region.backgroundColor?.trim())
    return "missing-font-or-background";
  if (region.lineHeight != null && !finitePositive(region.lineHeight))
    return "invalid-line-height";
  if (
    region.padding != null &&
    (!Number.isFinite(region.padding) ||
      region.padding < 0 ||
      region.padding * 2 >= Math.min(region.width, region.height))
  )
    return "invalid-padding";
  return "";
};

const protectedText = (
  text: string,
  tokens: string[] = [],
): React.ReactNode => {
  const protectedWords = tokens
    .filter((token) => !!token.trim())
    .sort((a, b) => b.length - a.length);
  if (!protectedWords.length) return text;
  const escape = (value: string) =>
    value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text
    .split(new RegExp("(" + protectedWords.map(escape).join("|") + ")", "g"))
    .map((part, index) =>
      protectedWords.indexOf(part) >= 0 ? (
        <span key={index} style={{ whiteSpace: "nowrap" }}>
          {part}
        </span>
      ) : (
        part
      ),
    );
};

type Measurement = {
  width: number;
  height: number;
  availableWidth: number;
  availableHeight: number;
  fontSize: number;
  lineHeight: number;
  renderedFontSize: number;
  fontsReady: boolean;
};
const Region: React.FC<{ region: SourceTranslationRegion }> = ({ region }) => {
  const ref = useRef<HTMLDivElement>(null);
  const [measurement, setMeasurement] = useState<Measurement | null>(null);
  const padding = region.padding ?? 0;
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;
    let cancelled = false,
      fontsReady = false;
    const measure = () => {
      if (cancelled) return;
      const computed = getComputedStyle(node),
        fontSize = parseFloat(computed.fontSize);
      const next = {
        width: Math.max(node.scrollWidth, node.offsetWidth),
        height: Math.max(node.scrollHeight, node.offsetHeight),
        availableWidth: region.width - padding * 2,
        availableHeight: region.height - padding * 2,
        fontSize,
        lineHeight: parseFloat(computed.lineHeight),
        renderedFontSize:
          fontSize *
          (node.offsetWidth > 0
            ? node.getBoundingClientRect().width / node.offsetWidth
            : 1),
        fontsReady,
      };
      setMeasurement((previous) =>
        previous &&
        Object.keys(next).every(
          (key) =>
            previous[key as keyof Measurement] ===
            next[key as keyof Measurement],
        )
          ? previous
          : next,
      );
    };
    measure();
    void Promise.resolve(document.fonts?.ready).then(() => {
      fontsReady = true;
      measure();
    });
    const observer =
      typeof ResizeObserver === "undefined"
        ? null
        : new ResizeObserver(measure);
    observer?.observe(node);
    return () => {
      cancelled = true;
      observer?.disconnect();
    };
  }, [
    region.chineseText,
    region.width,
    region.height,
    region.fontSize,
    region.lineHeight,
    region.fontWeight,
    region.fontFamily,
    padding,
  ]);
  const overflow = measurement
    ? measurement.width > measurement.availableWidth + 1 ||
      measurement.height > measurement.availableHeight + 1
    : null;
  return (
    <div
      data-source-translation-region={region.id}
      data-source-translation-overflow={
        overflow == null ? "pending" : String(overflow)
      }
      data-source-translation-required-width={measurement?.width}
      data-source-translation-required-height={measurement?.height}
      data-source-translation-available-width={region.width - padding * 2}
      data-source-translation-available-height={region.height - padding * 2}
      data-source-translation-font-size={measurement?.fontSize}
      data-source-translation-line-height={measurement?.lineHeight}
      data-source-translation-rendered-font-size={measurement?.renderedFontSize}
      data-source-translation-measured-after-fonts={String(
        measurement?.fontsReady ?? false,
      )}
      style={{
        position: "absolute",
        left: region.x,
        top: region.y,
        width: region.width,
        height: region.height,
        padding,
        boxSizing: "border-box",
        backgroundColor: region.backgroundColor,
        overflow: "visible",
      }}
    >
      <div
        ref={ref}
        style={{
          width: "100%",
          margin: 0,
          fontFamily:
            region.fontFamily ??
            '"Microsoft YaHei", "Noto Sans SC", Arial, sans-serif',
          color: region.color ?? region.textColor ?? "#202124",
          fontSize: region.fontSize,
          lineHeight: region.lineHeight ?? 1.45,
          fontWeight:
            (region.fontWeight as React.CSSProperties["fontWeight"]) ?? 500,
          whiteSpace: "pre-wrap",
          wordBreak: "normal",
          overflowWrap: "anywhere",
        }}
      >
        {protectedText(region.chineseText, region.protectedTokens)}
      </div>
    </div>
  );
};

/** Mount inside the native-pixel image container, before annotations. Never fit to a second column. */
const MeasuredOverlay: React.FC<{
  treatment?: SourceOverlayTreatment;
  sourceWidth: number;
  sourceHeight: number;
}> = ({ treatment, sourceWidth, sourceHeight }) => {
  const root = useRef<HTMLDivElement>(null);
  const [handle] = useState(() =>
    delayRender("Measure source-pixel Chinese overlay"),
  );
  useLayoutEffect(() => {
    const node = root.current;
    if (!node) return;
    let lastReport = "";
    let fontsReady = false,
      cancelled = false,
      released = false;
    const release = () => {
      if (!released) {
        released = true;
        continueRender(handle);
      }
    };
    const update = () => {
      const items = Array.from(
        node.querySelectorAll("[data-source-translation-overflow]"),
      );
      const status = node.dataset.sourceTranslationInvalid
        ? "invalid"
        : items.some(
              (item) =>
                item.getAttribute("data-source-translation-overflow") ===
                  "pending" ||
                item.getAttribute(
                  "data-source-translation-measured-after-fonts",
                ) !== "true",
            )
          ? "pending"
          : items.some(
                (item) =>
                  item.getAttribute("data-source-translation-overflow") ===
                  "true",
              )
            ? "overflow"
            : "pass";
      node.dataset.sourceTranslationLayout = status;
      if (status === "pending" || !fontsReady) return;
      const number = (item: Element, name: string) => {
        const value = item.getAttribute(name);
        return value == null ? null : Number(value);
      };
      const report = JSON.stringify({
        status,
        sourceAssetSha256: treatment?.sourceAssetSha256,
        sourceWidth,
        sourceHeight,
        source: {
          sha256: treatment?.sourceAssetSha256,
          width: sourceWidth,
          height: sourceHeight,
        },
        invalid: node.dataset.sourceTranslationInvalid || undefined,
        regions: items.map((item) => ({
          id: item.getAttribute("data-source-translation-region"),
          overflow:
            item.getAttribute("data-source-translation-overflow") === "true",
          requiredWidth: number(item, "data-source-translation-required-width"),
          requiredHeight: number(
            item,
            "data-source-translation-required-height",
          ),
          availableWidth: number(
            item,
            "data-source-translation-available-width",
          ),
          availableHeight: number(
            item,
            "data-source-translation-available-height",
          ),
          fontSize: number(item, "data-source-translation-font-size"),
          lineHeight: number(item, "data-source-translation-line-height"),
          renderedFontSize: number(
            item,
            "data-source-translation-rendered-font-size",
          ),
        })),
      });
      // Existing renderStill batches can collect this through onBrowserLog;
      // the report measures editable Chinese, never substitutes source PIL proof.
      if (report !== lastReport) {
        lastReport = report;
        console.info("SOURCE_TRANSLATION_LAYOUT " + report);
      }
      // Report before allowing renderStill to capture; the existing batch owns
      // overflow failure and actual phone-frame review, with no extra approval.
      release();
    };
    const observer = new MutationObserver(update);
    observer.observe(node, {
      subtree: true,
      attributes: true,
      attributeFilter: [
        "data-source-translation-overflow",
        "data-source-translation-measured-after-fonts",
      ],
    });
    update();
    void Promise.resolve(document.fonts?.ready).then(() => {
      if (!cancelled) {
        fontsReady = true;
        update();
      }
    });
    return () => {
      cancelled = true;
      observer.disconnect();
      release();
    };
  }, [treatment, sourceWidth, sourceHeight, handle]);
  const mismatch =
    !finitePositive(sourceWidth) ||
    !finitePositive(sourceHeight) ||
    treatment?.sourceWidth !== sourceWidth ||
    treatment?.sourceHeight !== sourceHeight ||
    !treatment?.sourceAssetSha256 ||
    !treatment.regions?.length;
  const errors = (treatment?.regions ?? []).map((region) =>
    regionProblem(region, sourceWidth, sourceHeight),
  );
  const invalid = mismatch
    ? "source-binding-or-dimensions"
    : errors.filter(Boolean).join(",");
  return (
    <div
      ref={root}
      data-source-translation-overlay="true"
      data-source-translation-layout={invalid ? "invalid" : "pending"}
      data-source-translation-invalid={invalid || undefined}
      data-source-translation-sha256={treatment?.sourceAssetSha256}
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width: sourceWidth,
        height: sourceHeight,
        pointerEvents: "none",
        overflow: "visible",
      }}
    >
      {!mismatch
        ? treatment?.regions?.map((region, index) =>
            !errors[index] ? <Region key={region.id} region={region} /> : null,
          )
        : null}
    </div>
  );
};

export const SourceTranslationOverlay: React.FC<{
  treatment?: SourceOverlayTreatment;
  sourceWidth: number;
  sourceHeight: number;
}> = (props) =>
  isSourceOverlay(props.treatment) ? <MeasuredOverlay {...props} /> : null;

/** A small editorial label in the evidence slot, outside the source-pixel transform. */
export const SourceTranslationLabel: React.FC<{
  treatment?: SourceOverlayTreatment;
}> = ({ treatment }) =>
  isSourceOverlay(treatment) ? (
    <div
      data-source-translation-label="true"
      style={{
        position: "absolute",
        right: 10,
        top: 10,
        padding: "4px 8px",
        borderRadius: 4,
        background: "rgba(22,34,51,.78)",
        color: "#fff",
        fontFamily: '"Microsoft YaHei", sans-serif',
        fontSize: 16,
        lineHeight: 1.3,
        fontWeight: 500,
        pointerEvents: "none",
        zIndex: 7,
      }}
    >
      中文译制
    </div>
  ) : null;
