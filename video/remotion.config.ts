import { Config } from "@remotion/cli/config";
import episodeConfig from "./episode.config.json";
import {readFileSync} from "fs";

const activeDate =
  process.env.AI_EPISODE_DATE ??
  (episodeConfig as { activeDate: string }).activeDate;

if (!activeDate || !/^\d{4}-\d{2}-\d{2}$/.test(activeDate)) {
  throw new Error(
    "Missing or invalid active episode date. Set episode.config.json.activeDate or AI_EPISODE_DATE to YYYY-MM-DD.",
  );
}

Config.setPublicDir(activeDate + "/public");
Config.setBundleOutDir(activeDate + "/build");
const timeline = JSON.parse(readFileSync(activeDate + "/public/cue.json", "utf8").replace(/^\uFEFF/, ""));
Config.setVideoImageFormat(timeline.layoutProfile === "landscape-daily-v1" ? "png" : "jpeg");
Config.setOverwriteOutput(true);
