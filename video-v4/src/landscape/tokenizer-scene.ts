import {cueProgress as step, lerp as mix, travel} from './mechanism-motion';

export type TokenPiece = {id: number; hex: string; text: string | null};
type Run = {encoding: string; pieces: TokenPiece[]; decoded: string};
type Example = {text: string; rows: Run[]};
export type TokenizerData = {tiktokenVersion: string; examples: Record<'ai' | 'compact' | 'spaced', Example>};
export type TokenizerAct = 'compare' | 'decode' | 'test';

const ink = '#182d35';
const muted = '#506267';
const teal = '#12685e';
const blue = '#335b81';
const gold = '#885324';
const line = '#d8e2dc';
const sans = 'V4Noto, sans-serif';
const mono = 'Consolas, monospace';

const escape = (s: string | number) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function label(x: number, y: number, value: string | number, size: number, opts: {
  color?: string; weight?: number; anchor?: 'start' | 'middle' | 'end'; mono?: boolean;
} = {}) {
  return `<text x="${x}" y="${y}" font-family="${opts.mono ? mono : sans}" font-size="${size}" font-weight="${opts.weight ?? 600}" text-anchor="${opts.anchor ?? 'start'}" fill="${opts.color ?? ink}" xml:space="preserve">${escape(value)}</text>`;
}

function rect(x: number, y: number, width: number, height: number, radius: number, fill: string, stroke = 'none') {
  return `<rect x="${x}" y="${y}" width="${width}" height="${height}" rx="${radius}" fill="${fill}" stroke="${stroke}" stroke-width="2"/>`;
}

function arrow(x: number, y: number, target: number, progress: number, color = teal) {
  const tip = mix(x, target, progress);
  return `<g opacity="${progress}" fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M${x} ${y}H${tip}m-10 -7 10 7-10 7"/></g>`;
}

function group(x: number, y: number, opacity: number, content: string) {
  return `<g transform="translate(${x} ${y})" opacity="${opacity}">${content}</g>`;
}

function card(piece: TokenPiece, w: number, emphasis: number, color: string, showId = 0) {
  const incomplete = piece.text === null;
  const display = piece.text === ' ' ? '␣' : piece.text?.replace(/ /g, '␣') ?? piece.hex;
  const monoText = incomplete || !/[^\x00-\x7F]/.test(display) || display.includes('␣');
  const accent = incomplete ? gold : color;
  return rect(0, 4, w, 88, 16, '#e4e9df') +
    rect(0, 0, w, 88, 16, incomplete ? '#fff3dd' : '#f3f8f5', line) +
    group(0, 0, emphasis, rect(0, 0, w, 88, 16, 'none', accent)) +
    group(0, mix(7, 0, showId), 1, label(w / 2, 50, display, incomplete ? 28 : 41, {anchor: 'middle', color: accent, mono: monoText, weight: 750})) +
    group(0, 0, showId, label(w / 2, 76, piece.id, 24, {anchor: 'middle', color: muted, mono: true}));
}

function stage(title: string, hint: string, body: string) {
  return label(94, 73, title, 33, {color: teal, weight: 750}) +
    label(1698, 73, hint, 26, {color: muted, anchor: 'end'}) + body;
}

const encoder = new TextEncoder();

function compare(data: TokenizerData, t: number, marks: number[]) {
  const [first, second, focus, byteHint, flip, rules, name, ids] = marks;
  const ai = data.examples.ai;
  const glyphs = Array.from(ai.text);
  const sourceX = 153;
  const spacing = 109;
  const entrance = step(t, 0, .42);
  const sourceY = mix(163, 182, entrance);
  const seeBytes = step(t, focus) * (1 - step(t, flip));
  const seeByteHint = step(t, byteHint) * (1 - step(t, flip));
  const focusBottom = step(t, flip) * (1 - step(t, name));
  const showRules = step(t, rules) * (1 - step(t, name));
  const showName = step(t, name);
  const showIds = step(t, ids);
  const sourceSpans = glyphs.reduce<{start: number; end: number; x: number}[]>((spans, glyph, i) => {
    const start = i ? spans[i - 1].end : 0;
    spans.push({start, end: start + encoder.encode(glyph).length, x: sourceX + spacing * i});
    return spans;
  }, []);

  const rows = ai.rows.map((row, ri) => {
    const y = 249 + 165 * ri;
    const accent = ri === 0 ? blue : teal;
    const emphasize = ri === 0 ? seeBytes : focusBottom;
    const entry = ri === 0 ? first : second;
    const p = step(t, entry, .66);
    const count = step(t, entry + .53 + .06 * (row.pieces.length - 1), .18);
    const width = row.pieces.length < 3 ? 251 : 159;
    let offset = 0;
    const chips = row.pieces.map((piece, i) => {
      const start = offset;
      offset += piece.hex.split(' ').length;
      const origin = sourceSpans.filter(span => span.start < offset && span.end > start);
      const x = (origin[0].x + origin[origin.length - 1].x) / 2;
      const arrive = step(t, entry + .06 * i, .62);
      const point = travel({x: x - width / 2, y: sourceY - 63}, {x: 498 + i * (width + 16), y: y + 20}, arrive, 25);
      return group(point.x, point.y, arrive * arrive, card(piece, width,
        (piece.text === null || ri === 1) ? emphasize : 0, accent, step(t, ids + .06 * i)));
    }).join('');
    const frame = group(0, 0, p,
      rect(88, y, 1624, 132, 22, ri === 0 ? '#f4f5f8' : '#f0f6ef', line) +
      group(0, 0, showRules, rect(105, y + 35, 264, 59, 14, ri === 0 ? '#e0eaf4' : '#d9eae0')) +
      label(120, y + 75, row.encoding, 36, {mono: true, color: accent, weight: 750}) +
      arrow(385, y + 67, 460, p, accent) +
      group(0, mix(9, 0, count), count,
        label(1497, y + 89, row.pieces.length, 76, {color: accent, anchor: 'end', weight: 850}) +
        group(0, 0, 1 - showName, label(1521, y + 85, '块', 34, {color: accent})) +
        group(0, 0, showName, label(1521, y + 85, '个 Token', 31, {color: accent}))));
    return {frame, chips};
  });

  const letters = glyphs.map((glyph, i) => {
    const color = glyph === '智' ? gold : ink;
    const x = sourceSpans[i].x;
    return group(0, 0, 1,
      ((glyph === '智') ? group(0, 0, seeBytes, rect(x - 46, sourceY - 78, 92, 96, 15, '#ffedcf')) : '') +
      label(x, sourceY, glyph, 88, {color: ink, anchor: 'middle', weight: 850}) +
      ((glyph === '智') ? group(0, 0, seeBytes, label(x, sourceY, glyph, 88, {color, anchor: 'middle', weight: 850})) : ''));
  }).join('');
  return stage('同一段文字，换一套规则', 'tiktoken ' + data.tiktokenVersion + ' 实测',
    '<g data-cover-unit="token-comparison">' + rows.map(row => row.frame).join('') +
    rows.slice().reverse().map(row => row.chips).join('') + '</g>' +
    letters + label(601, sourceY - 5, glyphs.length + ' 个汉字', 40, {color: muted}) +
    group(0, mix(9, 0, seeByteHint), seeByteHint, rect(95, 584, 17, 17, 4, '#e8b978') +
      label(125, 603, '这两块合起来，才是“智”的完整字节', 33, {color: gold})) +
    group(0, mix(9, 0, showRules), showRules, label(94, 603, '规则和词表换了，切分位置也变了', 33, {color: muted})) +
    group(0, 0, showName * (1 - showIds), label(1698, 603, '每一块叫词元（Token）', 32, {color: teal, anchor: 'end'})) +
    group(0, 0, showIds, label(1698, 603, '块下方是词元编号', 32, {color: teal, anchor: 'end'})));
}

function decode(data: TokenizerData, t: number, marks: number[]) {
  const [challenge, select, lookup, rest, join, read, takeaway] = marks;
  const row = data.examples.ai.rows[0];
  const j = step(t, join, 1.05);
  const r = step(t, read, .65);
  const show = step(t, takeaway);
  const joinedText = Array.from(row.decoded).map((glyph, i, glyphs) => {
    const x = 902 + (i - (glyphs.length - 1) / 2) * 71;
    const highlight = glyph === '智' ? show : 0;
    return group(0, 0, highlight, rect(x - 33, 466, 66, 77, 10, '#ffedcf')) +
      label(x, 531, glyph, 69, {anchor: 'middle', color: teal, weight: 850}) +
      group(0, 0, highlight, label(x, 531, glyph, 69, {anchor: 'middle', color: gold, weight: 850}));
  }).join('');
  const question = step(t, challenge + .16, .25) * (1 - step(t, select, .16));
  const method = (1 - step(t, challenge, .16)) + step(t, select + .16, .32);
  const joinedWidths = row.pieces.map(piece => piece.hex.length * 21 + 33);
  let joinedX = 900 - joinedWidths.reduce((sum, width) => sum + width, 0) / 2;
  const cells = row.pieces.map((piece, i) => {
    const x = 296 + i * 211;
    const p = step(t, i === 0 ? lookup : rest + (i - 1) * .15, .6);
    const accent = piece.text === null ? gold : blue;
    const byteFill = piece.text === null ? '#734b2a' : '#365468';
    const showId = step(t, i * .09, .59);
    const firstId = i === 0 ? step(t, select) * (1 - step(t, rest)) : 0;
    const joinedWidth = joinedWidths[i];
    const point = travel({x, y: 329 - (1 - p) * 27}, {x: joinedX, y: 428}, j, 32);
    joinedX += joinedWidth;
    return group(x, 226 + mix(-20, 0, showId) - 8 * firstId, showId, rect(0, 4, 176, 69, 15, '#e5eae0') +
      rect(0, 0, 176, 69, 15, '#edf3f5', line) +
      group(0, 0, firstId, rect(0, 0, 176, 69, 15, 'none', blue)) +
      label(88, 46, piece.id, 31, {mono: true, color: blue, anchor: 'middle'})) +
      `<path d="M${x + 88} 302v${30 * p}" stroke="${accent}" stroke-width="4" stroke-linecap="round" opacity="${p * (1 - j)}"/>` +
      group(point.x, point.y, p * (1 - r),
        rect(0, 0, mix(176, joinedWidth, j), 75, mix(15, 2, j), byteFill) +
        label(mix(88, joinedWidth / 2, j), 50, piece.hex, 31, {mono: true, color: '#fffdf5', anchor: 'middle'}));
  }).join('');
  return stage('把词元 ID 还原成文字', row.encoding,
    group(0, 0, method, label(96, 168, '按 ID 取出字节，按原顺序拼接', 52, {weight: 800})) +
    group(0, 0, question, label(96, 168, '只有编号，还能把原话找回来吗？', 52, {weight: 800})) +
    label(112, 270, 'ID', 33, {color: blue}) +
    group(0, 0, step(t, lookup), label(112, 381, '字节', 31, {color: muted})) + cells +
    group(0, 0, j * (1 - r), label(112, 481, '拼接', 31, {color: muted})) +
    '<g data-cover-unit="decoded-text">' +
      group(0, mix(16, 0, r), r, rect(516, 447, 773, 114, 24, '#e7f3eb', '#bddace') + joinedText +
        label(1331, 517, 'UTF-8 解码', 32, {color: teal})) + '</g>' +
    group(0, 0, show, label(902, 619, '“智”的三个字节分在两个词元里，拼回之后才读成一个字', 32, {anchor: 'middle', color: gold})));
}

function test(data: TokenizerData, t: number, marks: number[]) {
  const [firstCount, question, switchAt, split, loneSpaces, countOnly, meaning, next] = marks;
  const before = data.examples.compact;
  const after = data.examples.spaced;
  const [beforeRun] = before.rows;
  const [afterRun] = after.rows;
  const withSpaces = step(t, switchAt, .8);
  const reveal = step(t, split, .8);
  const result = step(t, meaning);
  const seeCount = step(t, countOnly);
  const spacesFocus = step(t, loneSpaces) * (1 - seeCount);
  const shift = -24 * seeCount;
  const countShown = step(t, firstCount + .55, .3);
  const enterModel = step(t, next, .78);
  // These offsets align the five visible symbols across the two literal inputs.
  const previousIndex = [0, 1, null, 2, 3, null, 4];
  const formula = Array.from(before.text).map((symbol, index) =>
    label(900 + (index - 2) * mix(53, 106, withSpaces), 203, symbol, 94, {anchor: 'middle', mono: true, weight: 850})).join('');
  const spaceMarks = Array.from({length: 4}, (_, i) =>
    group(0, 0, withSpaces, label(900 + (i - 1.5) * 106, 193, '␣', 35,
      {anchor: 'middle', mono: true, color: gold}))).join('');
  const chips = afterRun.pieces.map((piece, i) => {
    const p = step(t, split + i * .07, .65);
    const index = previousIndex[i];
    const endX = 356 + 153 * i;
    if (index === null) return group(endX, 319 - (1 - p) * 40, p, card(piece, 128, spacesFocus, gold, enterModel));
    const prior = beforeRun.pieces[index];
    const width = mix(154, 128, p);
    const arrive = step(t, firstCount + index * .07, .55);
    const artwork = prior.text === piece.text ? card(piece, width, 0, teal, enterModel) :
      group(0, 0, 1 - p, card(prior, width, 0, blue)) + group(0, 0, p, card(piece, width, 0, teal, enterModel));
    return group(mix(474 + 175 * index, endX, p), 319 - (1 - arrive) * 28, arrive, artwork);
  }).join('');
  return stage('同一套规则，只改空格', beforeRun.encoding,
    group(0, shift, 1, formula + spaceMarks) +
    group(0, 0, step(t, question) * (1 - reveal), label(900, 270, '加上空格，词元数会变吗？', 36, {anchor: 'middle', color: gold})) +
    '<g data-cover-unit="space-count">' + group(-153 * enterModel, shift, 1, chips) +
    group(0, 0, countShown, label(mix(795, 752, reveal), 507, beforeRun.pieces.length, 59, {color: teal, weight: 850})) +
    group(0, mix(13, 0, reveal), reveal, label(794, 507, `→ ${afterRun.pieces.length}`, 59, {color: teal, weight: 850})) +
    group(0, 0, countShown, label(mix(846, 930, reveal), 507, '个 Token', 52, {color: teal, weight: 850})) + '</g>' +
    arrow(mix(1439, 1286, enterModel), 343, 1423, enterModel) +
    group(0, 0, step(t, next + .5, .28), rect(1438, 302, 181, 81, 20, '#244244') +
      label(1528, 355, '模型', 38, {color: '#fffdf5', anchor: 'middle', weight: 750})) +
    group(0, 0, spacesFocus, label(900, 577, '有两个空格，各自占一块', 33, {color: gold, anchor: 'middle'})) +
    group(0, mix(10, 0, seeCount), seeCount * (1 - result), label(900, 587, '同样的式子，加空格也会改变词元数', 36, {anchor: 'middle', color: teal})) +
    group(0, 0, result, label(900, 596, '想知道词元数量，用目标分词器数一遍', 39, {anchor: 'middle', weight: 760})));
}

// No dependency on React, a browser clock, or a video host. The caller supplies the time.
export function tokenizerSvg(data: TokenizerData, act: TokenizerAct, time: number, marks: number[]) {
  if (act === 'compare') return compare(data, time, marks);
  if (act === 'decode') return decode(data, time, marks);
  return test(data, time, marks);
}

const tokenizerPreview: {act: TokenizerAct; start: number; end: number; marks: number[]}[] = [
  {act: 'compare', start: 0, end: 9, marks: [.28, 1.2, 2.65, 3.4, 4.3, 5.3, 6.35, 7.14]},
  {act: 'decode', start: 9, end: 17, marks: [0, .65, 1.06, 1.75, 2.85, 4.45, 6.05]},
  {act: 'test', start: 17, end: 25, marks: [.18, .95, 1.9, 2.85, 4, 5.1, 6.1, 7.15]},
];

export const tokenizerPreviewDuration = tokenizerPreview[tokenizerPreview.length - 1].end;

export function tokenizerPreviewSvg(data: TokenizerData, seconds: number) {
  const current = tokenizerPreview.find(act => seconds < act.end) ?? tokenizerPreview[tokenizerPreview.length - 1];
  return tokenizerSvg(data, current.act, seconds - current.start, current.marks);
}
