import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import fieldInfo from './ascii-seekbuddy-field.json';
import profile from '../series-profile.json';

const alphabet = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
const cellCount = fieldInfo.cols * fieldInfo.rows;
const loopSeconds = fieldInfo.loopFrames / fieldInfo.fps;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (value: number, max = 1) => Math.max(0, Math.min(max, value));
const smooth = (value: number) => {
  const t = clamp(value);
  return t * t * (3 - 2 * t);
};
const wrap = (value: number, length: number) => ((value % length) + length) % length;
const bell = (value: number) => Math.exp(-value * value);

export const seekBuddyAsciiLoopSeconds = loopSeconds;

let fieldRequest: Promise<Uint8Array> | undefined;
const loadField = () => fieldRequest ??= (async () => {
  const response = await fetch(staticFile(fieldInfo.asset));
  if (!response.ok) throw new Error('The SeekBuddy character field is missing');
  const data = new Uint8Array(await response.arrayBuffer());
  if (data.length !== fieldInfo.bytes || data.length !== fieldInfo.frames * cellCount) {
    throw new Error('The SeekBuddy character field has an incorrect size');
  }
  return data;
})();

function noise(index: number, salt: number) {
  let value = Math.imul(index + 17, 374761393) ^ Math.imul(salt + 113, 668265263);
  value = Math.imul(value ^ (value >>> 13), 1274126177);
  return ((value ^ (value >>> 16)) >>> 0) / 0x100000000;
}

function canvas(width: number, height: number) {
  const element = document.createElement('canvas');
  element.width = width;
  element.height = height;
  const context = element.getContext('2d');
  if (!context) throw new Error('Canvas is required to render the character field');
  return {element, context};
}

function axis(cell: number, pitch: number, size: number, samples: number) {
  const position = clamp(((cell + .5) * pitch / size) * samples - .5, samples - 1);
  const start = Math.floor(position);
  return {start, end: Math.min(samples - 1, start + 1), mix: position - start};
}

function glyphGrid(width: number, height: number) {
  const scale = Math.min(width / profile.width, height / profile.height);
  const pitchX = Math.max(4, Math.round(fieldInfo.pitchX * scale));
  const pitchY = Math.max(8, Math.round(fieldInfo.pitchY * scale));
  const cols = Math.ceil(width / pitchX);
  const rows = Math.ceil(height / pitchY);
  const ink = canvas(cols * pitchX, rows * pitchY);
  const opacity = canvas(cols, rows);
  const atlas = canvas(pitchX * alphabet.length, pitchY);
  atlas.context.font = `600 ${pitchY * .615}px Consolas, "Courier New", monospace`;
  atlas.context.textBaseline = 'middle';
  atlas.context.textAlign = 'center';
  atlas.context.fillStyle = '#504C42';
  for (const [index, char] of Array.from(alphabet).entries()) {
    atlas.context.fillText(char, (index + .5) * pitchX, pitchY * .51);
  }
  const cells = Array.from({length: cols * rows}, (_, index) => {
    const x = index % cols;
    const y = Math.floor(index / cols);
    const u = (x + .5) * pitchX / width;
    const v = (y + .5) * pitchY / height;
    const titleRelief = .30 * bell((u - .20) / .26) * bell((v - .06) / .11);
    const captionRelief = .40 * smooth((v - .80) / .17) * bell((u - .5) / .49);
    return {
      x, y, column: axis(x, pitchX, width, fieldInfo.cols), row: axis(y, pitchY, height, fieldInfo.rows),
      steps: Math.round(loopSeconds * (1.4 + 1.12 * noise(index, 3))), phase: noise(index, 5),
      paperRelief: (1 - titleRelief) * (1 - captionRelief), previous: -1,
    };
  });
  return {
    width, height, pitchX, pitchY, cells, ink, opacity, atlas,
    mask: opacity.context.createImageData(cols, rows),
  };
}

type Grid = ReturnType<typeof glyphGrid>;
type GridCell = Grid['cells'][number];

function offsets(frame: number) {
  const low = Math.floor(frame);
  return {a: low * cellCount, b: Math.min(fieldInfo.frames - 1, low + 1) * cellCount, mix: frame - low};
}

function sample(data: Uint8Array, cell: GridCell, frame: ReturnType<typeof offsets>) {
  const {column, row} = cell;
  const i = row.start * fieldInfo.cols;
  const j = row.end * fieldInfo.cols;
  const get = (at: number) => lerp(
    lerp(data[at + i + column.start], data[at + i + column.end], column.mix),
    lerp(data[at + j + column.start], data[at + j + column.end], column.mix),
    row.mix,
  );
  return lerp(get(frame.a), get(frame.b), frame.mix) / 255;
}

function paint(
  context: CanvasRenderingContext2D, grid: Grid, data: Uint8Array, time: number, paper: string, readingMask: boolean,
) {
  const phase = wrap(time * fieldInfo.fps, fieldInfo.loopFrames);
  const head = offsets(phase);
  const overlap = phase < fieldInfo.crossfadeFrames;
  const tail = overlap ? offsets(phase + fieldInfo.loopFrames) : head;
  const mix = overlap ? smooth(phase / fieldInfo.crossfadeFrames) : 1;
  const {pitchX, pitchY, ink, atlas, opacity, mask} = grid;
  const maximumAlpha = readingMask ? 54 : 62;

  for (const [index, cell] of grid.cells.entries()) {
    const current = Math.floor(phase / fieldInfo.loopFrames * cell.steps + cell.phase) % cell.steps;
    if (cell.previous !== current) {
      const glyph = Math.floor(noise(index, current + 29) * alphabet.length);
      ink.context.clearRect(cell.x * pitchX, cell.y * pitchY, pitchX, pitchY);
      ink.context.drawImage(
        atlas.element, glyph * pitchX, 0, pitchX, pitchY, cell.x * pitchX, cell.y * pitchY, pitchX, pitchY,
      );
      cell.previous = current;
    }
    const density = lerp(sample(data, cell, tail), sample(data, cell, head), mix);
    const relief = readingMask ? cell.paperRelief : 1;
    mask.data[index * 4 + 3] = Math.round((1 + maximumAlpha * density) * relief);
  }
  opacity.context.putImageData(mask, 0, 0);
  context.clearRect(0, 0, grid.width, grid.height);
  context.drawImage(ink.element, 0, 0);
  context.globalCompositeOperation = 'destination-in';
  context.drawImage(opacity.element, 0, 0, ink.element.width, ink.element.height);
  context.globalCompositeOperation = 'destination-over';
  context.fillStyle = paper;
  context.fillRect(0, 0, grid.width, grid.height);
  context.globalCompositeOperation = 'source-over';
}

export const SeekBuddyAsciiSurface: React.FC<{
  width: number; height: number; time: number; paper: string; readingMask?: boolean;
}> = ({width, height, time, paper, readingMask = true}) => {
  const element = useRef<HTMLCanvasElement>(null);
  const grid = useRef<Grid | null>(null);
  const painted = useRef(false);
  const [data, setData] = useState<Uint8Array | null>(null);
  const [handle] = useState(() => delayRender('Loading SeekBuddy character opacity'));

  useEffect(() => {
    loadField().then(setData).catch(cancelRender);
  }, []);
  useLayoutEffect(() => {
    const context = element.current?.getContext('2d');
    if (!data || !context) return;
    if (!grid.current || grid.current.width !== width || grid.current.height !== height) {
      grid.current = glyphGrid(width, height);
    }
    paint(context, grid.current, data, time, paper, readingMask);
    if (!painted.current) {
      painted.current = true;
      continueRender(handle);
    }
  }, [data, height, width, time, paper, readingMask, handle]);

  return <canvas ref={element} width={width} height={height} aria-hidden="true" style={{position: 'absolute', inset: 0}} />;
};

export const SeekBuddyAsciiPreview: React.FC = () => {
  const {width, height, fps} = useVideoConfig();
  return <SeekBuddyAsciiSurface width={width} height={height} time={useCurrentFrame() / fps} paper={profile.paper} readingMask={false} />;
};
