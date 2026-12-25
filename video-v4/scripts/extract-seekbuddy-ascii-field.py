"""Measure the SeekBuddy recording's moving character opacity for video-v4."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
X, Y = 300, 45
COLS, ROWS = 202, 61
PITCH_X, PITCH_Y = 8, 16
FPS = 24
OVERLAP = 54
UI_BOUNDS = (
    (863, 208, 1366, 307),  # heading
    (1434, 208, 1605, 336),  # mascot
    (573, 290, 1650, 495),  # composer, shadow and keyboard hint
    (907, 497, 1325, 916),  # suggested prompts, including their shadows
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_opacity(source, ffmpeg):
    # Keep a 4×8 luma cell after area filtering the measured 8×16 pixel grid.
    cell_w, cell_h = PITCH_X // 2, PITCH_Y // 2
    width, height = COLS * cell_w, ROWS * cell_h
    filters = f'fps={FPS},crop={width * 2}:{height * 2}:{X}:{Y},scale={width}:{height}:flags=area'
    command = [ffmpeg, '-v', 'error', '-i', str(source), '-map', '0:v:0', '-vf', filters,
               '-pix_fmt', 'gray', '-f', 'rawvideo', '-']
    frames = []
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        while True:
            raw = process.stdout.read(width * height)
            if not raw:
                break
            blocks = np.frombuffer(raw, dtype=np.uint8).reshape(ROWS, cell_h, COLS, cell_w)
            cells = blocks.transpose(0, 2, 1, 3).reshape(ROWS, COLS, cell_w * cell_h)
            order = np.partition(cells, (5, 26), axis=-1)
            frames.append(order[..., -5:].mean(axis=-1) - order[..., :5].mean(axis=-1))
        if process.wait() or len(frames) < (13 * FPS + OVERLAP):
            raise ValueError('Expected the full 18-second SeekBuddy reference recording')
    return np.asarray(frames, np.float32)


def soften(array, axes, repeats=1):
    kernel = (1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16)
    for _ in range(repeats):
        for axis in axes:
            a = np.moveaxis(array, axis, -1)
            padding = ((0, 0),) * (a.ndim - 1) + ((2, 2),)
            padded = np.pad(a, padding, mode='edge')
            length = a.shape[-1]
            array = np.moveaxis(sum(weight * padded[..., i:i + length] for i, weight in enumerate(kernel)), -1, axis)
    return array


def complete_field(frames):
    x = X + (np.arange(COLS) + .5) * PITCH_X
    y = Y + (np.arange(ROWS) + .5) * PITCH_Y
    xx, yy = np.meshgrid(x, y)
    valid = xx < (X + COLS * PITCH_X - 12)
    for x1, y1, x2, y2 in UI_BOUNDS:
        valid &= ~((xx >= x1) & (xx <= x2) & (yy >= y1) & (yy <= y2))

    # Suppress transient cursor/codec outliers before measuring the large waves.
    peak = float(np.percentile(frames[:, valid], 99.3))
    clipped = np.minimum(frames, peak * 1.10)
    weights = soften(valid.astype(np.float32), (0, 1), repeats=3)
    visible = soften(clipped * valid, (1, 2), repeats=3) / np.maximum(.001, weights)
    visible = soften(visible, (0,))

    # Fit smooth spatial modes over the visible wave bands and continue those
    # bands through the masked regions. The source UI never enters the field.
    kx, ky = np.arange(12), np.arange(9)
    cos_x = np.cos(np.pi * ((np.arange(COLS) + .5) / COLS)[:, None] * kx)
    cos_y = np.cos(np.pi * ((np.arange(ROWS) + .5) / ROWS)[:, None] * ky)
    basis = np.einsum('ri,cj->rcij', cos_y, cos_x).reshape(ROWS, COLS, -1).astype(np.float32)
    sample = (weights[::2, ::2] > .99)
    observed = basis[::2, ::2][sample]
    penalty = .003 + .013 * ((ky[:, None] / ky[-1]) ** 2 + (kx / kx[-1]) ** 2) ** 2
    regularizer = np.diag(penalty.ravel()).astype(np.float32) * len(observed)
    fit = np.linalg.solve(observed.T @ observed + regularizer, observed.T @ visible[:, ::2, ::2][:, sample].T)
    estimate = (basis.reshape(-1, len(kx) * len(ky)) @ fit).T.reshape(frames.shape)
    mix = np.clip((weights - .22) / .69, 0, 1)
    mix = mix ** 2 * (3 - 2 * mix)
    field = estimate * (1 - mix) + visible * mix
    return field, valid, peak


def loop_segment(field, visible):
    # Prefer boundaries whose broad shapes already agree. A short eased blend
    # joins their motion without letting the endpoint flash through.
    signatures = field[:, ::3, ::4][:, visible[::3, ::4]]
    options = []
    for start in range(0, 2 * FPS, 4):
        for period in range(12 * FPS, len(field) - start - OVERLAP - 1, 4):
            first = signatures[start:start + OVERLAP:4]
            tail = signatures[start + period:start + period + OVERLAP:4]
            distance = np.mean((first - tail) ** 2)
            score = distance * (1 + .14 * (15 - period / FPS))
            options.append((score, start, period))
    _, start, period = min(options)
    return field[start:start + period + OVERLAP + 1], start, period


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--data', type=Path, default=ROOT / 'public/design-study/ascii-seekbuddy-density.bin')
    parser.add_argument('--metadata', type=Path, default=ROOT / 'src/design-study/ascii-seekbuddy-field.json')
    args = parser.parse_args()
    ffmpeg = json.loads((ROOT / 'runtime.paths.json').read_text(encoding='utf-8-sig'))['ffmpegExecutable']
    measured = read_opacity(args.source, ffmpeg)
    field, valid, peak = complete_field(measured)
    available = field[:, valid]
    black, white = np.percentile(available, (1, 99.5))
    packed_loop, start, period = loop_segment(field, valid)
    packed = np.round(255 * np.clip((packed_loop - black) / (white - black), 0, 1)).astype(np.uint8)
    args.data.parent.mkdir(parents=True, exist_ok=True)
    args.data.write_bytes(packed.tobytes())
    meta = {
        'asset': 'design-study/ascii-seekbuddy-density.bin',
        'sourceFile': args.source.name,
        'sourceSha256': digest(args.source),
        'sourceCrop': [X, Y, COLS * PITCH_X, ROWS * PITCH_Y],
        'cols': COLS, 'rows': ROWS, 'fps': FPS, 'frames': len(packed),
        'pitchX': PITCH_X, 'pitchY': PITCH_Y,
        'loopFrames': period, 'crossfadeFrames': OVERLAP, 'sourceStartFrame': start,
        'bytes': packed.size, 'sha256': digest(args.data),
        'visibleCellFraction': round(float(valid.mean()), 4),
        'measuredCellContrast': {key: round(float(value), 3) for key, value in
                                 zip(('floor', 'ceiling', 'transientClamp'), (black, white, peak * 1.10))},
        'method': 'Luma contrast on a fixed glyph grid. Smooth cosine continuation through the excluded UI. Fresh deterministic glyphs at playback.',
    }
    args.metadata.parent.mkdir(parents=True, exist_ok=True)
    args.metadata.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
