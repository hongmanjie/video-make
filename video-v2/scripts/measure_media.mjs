import {readFile} from "node:fs/promises";
import {File} from "node:buffer";
import {ALL_FORMATS, BlobSource, Input} from "mediabunny";

const filePath = process.argv[2];
if (!filePath) {
  throw new Error("Usage: node measure_media.mjs <audio-file>");
}

const bytes = await readFile(filePath);
const file = new File([bytes], "audio.mp3", {type: "audio/mpeg"});
const input = new Input({formats: ALL_FORMATS, source: new BlobSource(file)});
const durationSeconds = await input.computeDuration();
console.log(JSON.stringify({file: filePath, bytes: bytes.length, durationSeconds, durationMs: Math.round(durationSeconds * 1000)}));
