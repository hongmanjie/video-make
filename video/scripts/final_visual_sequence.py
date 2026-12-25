"""Hash-bound final MP4 frame review when the agent cannot perceive playback.

Extraction never approves anything. Review every contact sheet and the full-size
evidence/phone frames before separately recording perceptual observations.
"""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from episode_paths import PROJECT_DIR, validate_date

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

def local_file(root, relative):
    p=(root/relative).resolve()
    return p if relative and not Path(relative).is_absolute() and p.is_relative_to(root.resolve()) and p.is_file() else None

def inspection_frames(timeline):
    frames=set()
    for cue in timeline['cues']:
        start,end=cue['startMs'],cue['endMs']
        frames.update((round(start*.03),round((start+end)*.015),round(end*.03)-1))
        for visual in cue.get('visuals') or []:
            a,b=visual['startMs'],visual['endMs']
            cut=round(a*.03)
            frames.update((cut-1,cut,cut+1,round((a+b)*.015),round(b*.03)-1))
        transition=(cue.get('motion') or {}).get('transition') or {}
        if transition:
            frames.update(round((start+offset)*.03) for offset in (transition['durationMs']/2,transition['durationMs']+100))
        for mark in cue.get('focusMarks') or []:
            frames.update(round((start+offset)*.03) for offset in (180,350,600) if start+offset<end)
    from follow_ending import phase_frames
    frames.update(phase_frames(timeline))
    from account_motion import phase_frames as account_phase_frames
    frames.update(account_phase_frames(timeline))
    return frames


def extraction_signature(video, numbers, ffmpeg):
    return hashlib.sha256(json.dumps({'videoSha256': sha(video), 'frames': numbers,
        'extractorSha256': sha(Path(__file__)), 'ffmpegSha256': sha(Path(ffmpeg)),
        'phoneSize': [960, 540], 'sheetSize': [1920, 864], 'jpegQuality': 96},
        sort_keys=True).encode()).hexdigest().upper()


def reusable_receipt(episode, receipt, signature, numbers):
    try:
        data = json.loads(receipt.read_text(encoding='utf-8'))
        if data.get('extractionSignature') != signature or data.get('fullDecodeCompleted') is not True:
            return False
        if [r.get('frame') for r in data.get('frames', [])] != numbers:
            return False
        if len(data.get('sheets', [])) != math.ceil(len(numbers) / 12):
            return False
        for row in data['frames'] + data['sheets']:
            path = local_file(episode, row.get('file', ''))
            if not path or row.get('sha256') != sha(path):
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def required_frames(timeline, captions):
    last = math.ceil(timeline['durationMs'] * .03) - 1
    frames = set(range(0, last + 1, 15)) | {last}
    frames.update(inspection_frames(timeline))
    for card in captions:
        frames.add(round((card['startMs'] + card['endMs']) * .015))
    for shot in timeline['cues']:
        start = math.ceil(shot['startMs'] * .03)
        frames.update((max(0, start - 1), min(last, start + 1)))
    return sorted(f for f in frames if 0 <= f <= last)


def select_expression(numbers):
    # A flat sum of hundreds of terms exceeds FFmpeg's expression parser depth.
    def combine(terms):
        if len(terms) == 1: return terms[0]
        middle = len(terms) // 2
        return f'({combine(terms[:middle])}+{combine(terms[middle:])})'
    if not numbers: raise ValueError('No review frames requested.')
    return combine([f'eq(n,{n})' for n in numbers])


def validate_sequence(episode, video, review, timeline, captions):
    errors = []
    if review.get('reviewMode') != 'frame-sequence' or review.get('fullWatchCompleted') is not False:
        return ['Frame-sequence review must be identified honestly; it is not a playback watch.']
    if not str(review.get('playbackUnavailableReason', '')).strip():
        errors.append('Record why playback perception was unavailable.')
    receipt = local_file(episode, review.get('sequenceReceipt', ''))
    if not receipt or review.get('sequenceReceiptSha256') != sha(receipt):
        return errors + ['Final frame-sequence receipt is missing or stale.']
    data = json.loads(receipt.read_text(encoding='utf-8'))
    if data.get('videoSha256') != sha(video):
        errors.append('Final sequence came from a different MP4.')
    if data.get('fullDecodeCompleted') is not True:
        errors.append('Final MP4 must decode completely without error.')
    rows = data.get('frames', [])
    if {r.get('frame') for r in rows} != set(required_frames(timeline, captions)):
        errors.append('Review must cover 0.5-second intervals, every caption, cut boundary and effect phase.')
    for row in rows + data.get('sheets', []):
        asset = local_file(episode, row.get('file', ''))
        if not asset or row.get('sha256') != sha(asset):
            errors.append('Final sequence image is missing or has changed.'); break
    expected = {s['file'] for s in data.get('sheets', [])}
    if not expected or set(review.get('reviewedSheets', [])) != expected:
        errors.append('Actually inspect and list every final contact sheet.')
    if review.get('sequencePerceptualViewing') != 'performed' or not str(review.get('sequenceObservations', '')).strip():
        errors.append('Frame extraction alone cannot approve visual quality.')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--force', action='store_true', help='Extract again even if current MP4 and every image hash match.')
    args = parser.parse_args()
    episode = PROJECT_DIR/validate_date(args.date)
    video = episode/'output'/f'final-ai-news-{args.date.replace("-", "")}.mp4'
    timeline = json.loads((episode/'public/cue.json').read_text(encoding='utf-8'))
    captions = json.loads((episode/'public/captions.json').read_text(encoding='utf-8'))
    if isinstance(captions, dict): captions = captions['captions']
    numbers = required_frames(timeline, captions)
    runtime = json.loads((PROJECT_DIR/'runtime.paths.json').read_text(encoding='utf-8-sig'))
    ffmpeg = runtime['ffmpegExecutable']
    out = episode/'qa/final-sequence'; out.mkdir(parents=True, exist_ok=True)
    receipt = out/'receipt.json'
    signature = extraction_signature(video, numbers, ffmpeg)
    if not args.force and reusable_receipt(episode, receipt, signature, numbers):
        print(json.dumps({'status': 'reused-pixels-not-approved', 'receipt': str(receipt)}))
        return
    select = select_expression(numbers)
    # Decode every input frame once, abort on any decode error, then select the
    # unchanged review samples. No frame limit stops decoding before EOF.
    subprocess.run([ffmpeg, '-v', 'error', '-xerror', '-i', str(video), '-map', '0:v:0', '-an', '-vf',
                    f"select='{select}',scale=960:540", '-fps_mode', 'vfr', '-y',
                    str(out/'sample-%04d.png')], check=True)
    rows = []
    for index, frame in enumerate(numbers, 1):
        target = out/f'sample-{index:04d}.png'
        if not target.is_file(): raise ValueError('Incomplete final sequence extraction.')
        rows.append({'frame':frame, 'file':target.relative_to(episode).as_posix(), 'sha256':sha(target)})
    sheets = []
    for offset in range(0, len(rows), 12):
        page = rows[offset:offset+12]
        image = Image.new('RGB', (1920, 864), '#dedede'); draw = ImageDraw.Draw(image)
        for index, row in enumerate(page):
            x, y = index % 4 * 480, index // 4 * 288
            with Image.open(episode/row['file']) as im: image.paste(im.resize((480,270), Image.Resampling.LANCZOS), (x, y+18))
            draw.text((x+3, y+3), f"{row['frame']/30:.3f}s / {row['frame']}", fill='black')
        target = out/f'sheet-{offset//12:02d}.jpg'
        image.save(target, quality=96)
        sheets.append({'file':target.relative_to(episode).as_posix(), 'sha256':sha(target)})
    data = {'version':1, 'status':'needs-review', 'videoSha256':sha(video),
            'extractionSignature': signature,
            'fullDecodeCompleted':True, 'frames':rows, 'sheets':sheets,
            'note':'Sampled visual sequence, not perceptual playback. Inspect all sheets; full-size inspection remains required for evidence.'}
    receipt.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'frames':len(rows), 'sheets':len(sheets), 'receipt':str(receipt)}))


if __name__ == '__main__': main()
