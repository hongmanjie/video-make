import {readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {ALL_FORMATS, BlobSource, Input} from 'mediabunny';
const root = path.resolve(process.argv[2] ?? '2026-09-05/qa/pipeline-review');
const bytes = await readFile(path.join(root, 'daily-design-demo.mp4'));
const input = new Input({formats: ALL_FORMATS, source: new BlobSource(new Blob([bytes]))});
const videos = await input.getVideoTracks();
const audios = await input.getAudioTracks();
const result = {artifactType: 'layout-specimen', sha256: createHash('sha256').update(bytes).digest('hex'),
  durationSeconds: await input.computeDuration(), bytes: bytes.length,
  videoTracks: videos.map(t => ({width: t.displayWidth, height: t.displayHeight, codec: t.codec})),
  audioTracks: audios.map(t => ({codec: t.codec, sampleRate: t.sampleRate, channels: t.numberOfChannels})),
};
if (videos.length !== 1 || audios.length !== 1 || videos[0].displayWidth !== 1080 || videos[0].displayHeight !== 1920 || Math.abs(result.durationSeconds - 6) > 0.1) throw new Error('Unexpected specimen duration or tracks');
await writeFile(path.join(root, 'media-inspection.json'), JSON.stringify(result, null, 2));
console.log(JSON.stringify(result));
input.dispose();
