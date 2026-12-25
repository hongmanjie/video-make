import {loadFont} from "@remotion/fonts";
import {staticFile} from "remotion";

export const TITLE_FONT_FAMILY = "Smiley Sans Bundled";
export const CAPTION_FONT_FAMILY = "Noto Sans SC Bundled";

let fontsStarted = false;

/** Start loading bundled fonts after Remotion has mounted the root. */
export const loadBundledFonts = (): void => {
  if (fontsStarted) return;
  fontsStarted = true;

  loadFont({
    family: TITLE_FONT_FAMILY,
    url: staticFile("fonts/SmileySans-Oblique.woff2"),
    format: "woff2",
    weight: "400",
    style: "normal",
    display: "block",
  });

  loadFont({
    family: CAPTION_FONT_FAMILY,
    url: staticFile("fonts/NotoSansSC-VF.ttf"),
    format: "truetype",
    weight: "900",
    style: "normal",
    display: "block",
  });
};
