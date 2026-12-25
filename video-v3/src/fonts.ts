import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

let ready: Promise<void> | undefined;
export const ensureFonts = () =>
  (ready ??= Promise.all([
    loadFont({
      family: "V3 Display",
      url: staticFile("fonts/SmileySans-Oblique.woff2"),
      weight: "400",
    }),
    loadFont({
      family: "V3 Noto",
      url: staticFile("fonts/NotoSansSC-VF.ttf"),
      weight: "500",
    }),
    loadFont({
      family: "V3 Handle",
      url: staticFile("fonts/Georgia-Italic.ttf"),
      style: "italic",
      weight: "400",
    }),
  ]).then(() => undefined));
