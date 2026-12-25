"""Render review frames without selecting an episode or claiming release approval."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import math
import hashlib
import uuid
from PIL import Image, ImageDraw
from episode_paths import PROJECT_DIR, resolve_episode_dir
from select_episode import provision_shared_fonts
from visual_v5 import sha, local_file


def inspection_frames(timeline, cut_boundaries=False):
    """Show the motion as well as the settled evidence; times are local effects, not speech estimates."""
    maximum = max(0, math.ceil(timeline['durationMs'] / 1000 * 30) - 1)
    frames = {0, maximum}
    shots = timeline.get('visualShots') or timeline['cues']
    for index, shot in enumerate(shots):
        media = shot.get('media') or {}
        old = (shots[index-1].get('media') or {}) if index else {}
        start, end = shot['startMs'], shot['endMs']
        frames.add(round((start + end) / 2 * .03))
        frames.add(math.ceil(start * .03))
        video_handoff = index > 0 and (media.get('kind') == 'video' or old.get('kind') == 'video') and media != old
        if cut_boundaries or video_handoff:
            # Match JavaScript's global rounded cut, and inspect both sides.
            cut = math.floor(start * .03 + .5)
            frames.update((cut - 1, cut, cut + 1))
        offsets = []
        push = media.get('focusPush') or {}
        if push:
            duration = push.get('durationMs', 700)
            offsets.extend((duration / 2, duration + 100))
        for mark in media.get('callouts') or []:
            delay, draw = mark.get('startMs', 0), mark.get('drawMs', 0)
            offsets.extend((delay, delay + draw / 2, delay + draw + 150))
        for offset in offsets:
            if 0 <= offset < end - start:
                frames.add(round((start + offset) * .03))
    from follow_ending import phase_frames
    frames.update(phase_frames(timeline))
    from account_motion import phase_frames as account_phase_frames
    frames.update(account_phase_frames(timeline))
    from text_selection import phase_frames as text_selection_frames
    frames.update(text_selection_frames(timeline))
    from story_beats import phase_frames as beat_frames
    frames.update(beat_frames(timeline))
    from scroll_reading import phase_frames as reading_frames
    frames.update(reading_frames(timeline))
    from reading_director import phase_frames as focus_frames
    frames.update(focus_frames(timeline))
    return sorted({max(0, min(maximum, frame)) for frame in frames})


def contact_sheets(episode, out, results, *, tall_phone=False, editor=False):
    """Phone-size overview for batch viewing; full-size evidence stays available."""
    from mobile_framing import FEED_SIZE, editor_preview, feed_preview
    tall_phone = tall_phone or editor
    width, height = FEED_SIZE if tall_phone else (390, 693)
    row_height = height + 22
    image_key = 'file' if tall_phone else 'phonePreview'
    prefix = 'douyin-editor-sheet' if editor else 'douyin-feed-sheet' if tall_phone else 'sheet'
    sheets = []
    for offset in range(0, len(results), 12):
        page = results[offset:offset + 12]
        canvas = Image.new('RGB', (4 * width, 3 * row_height), '#dedede')
        draw = ImageDraw.Draw(canvas)
        for index, row in enumerate(page):
            x, y = index % 4 * width, index // 4 * row_height
            with Image.open(episode / row[image_key]) as im:
                canvas.paste(editor_preview(im) if editor else feed_preview(im) if tall_phone else im, (x, y + 22))
            draw.text((x + 3, y + 3), f"{row['frame']/30:.3f}s / {row['frame']}", fill='black')
        target = out / f'{prefix}-{offset//12:02d}.jpg'
        canvas.save(target, quality=96)
        sheets.append({'file': target.relative_to(episode).as_posix(), 'sha256': sha(target)})
    return sheets


def inspection_signature(episode, props):
    paths = [props, PROJECT_DIR/'remotion.config.ts', PROJECT_DIR/'package.json',
             PROJECT_DIR/'references/emphasis-style.json',
             PROJECT_DIR/'references/media-stage.json',
             PROJECT_DIR/'pnpm-lock.yaml', PROJECT_DIR/'runtime.paths.json', Path(__file__),
             PROJECT_DIR/'scripts/render_stills_batch.cjs', PROJECT_DIR/'scripts/render_public_bundle.cjs',
             PROJECT_DIR/'scripts/mobile_framing.py', PROJECT_DIR/'references/phone-crop-safety.json']
    paths += [p for p in (PROJECT_DIR/'src').rglob('*') if p.is_file()]
    paths += [p for p in (episode/'public').rglob('*') if p.is_file()]
    values = {str(p):sha(p) if p.is_file() else None for p in paths}
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def prepare(episode):
    read = lambda name: json.loads((episode / 'public' / name).read_text(encoding='utf-8'))
    timeline, topic, captions = read('cue.json'), read('topic.json'), read('captions.json')
    if not timeline.get('cues') or timeline.get('durationMs', 0) <= 0:
        raise ValueError('Build the aligned timeline before inspection.')
    if not local_file(episode / 'public', timeline.get('audioFile', '')):
        raise ValueError('Inspection requires the actual final audio.')
    for shot in timeline.get('visualShots', []):
        if not local_file(episode / 'public', shot.get('media', {}).get('asset', '')):
            raise ValueError('Inspection source asset is missing.')
    # Deliberately no selection, release approval or synthetic quality records.
    out = episode / 'qa' / 'inspection'
    out.mkdir(parents=True, exist_ok=True)
    props = out / 'props.json'
    payload = json.dumps({'studyTimeline':timeline, 'studyTopic':topic,
                          'studyCaptions':captions, 'annotationInspection':True}, ensure_ascii=False).encode('utf-8')
    if not props.is_file() or props.read_bytes() != payload:
        props.write_bytes(payload)
    return timeline, props, out


def reusable_summaries(episode, out, previous, frames):
    if previous.get('status') != 'needs-review' or [item['frame'] for item in previous.get('frames', [])] != frames:
        return False
    for index, row in enumerate(previous['frames']):
        phone = out/f'frame-{frames[index]:05d}-phone.png'
        if row.get('phonePreview') != phone.relative_to(episode).as_posix() or not phone.is_file() or sha(phone) != row.get('phoneSha256'):
            return False
    count = math.ceil(len(frames)/12)
    for key, prefix in [('sheets', 'sheet'), ('douyinFeedSheets', 'douyin-feed-sheet'),
                        ('douyinEditorSheets', 'douyin-editor-sheet')]:
        records = previous.get(key, [])
        if len(records) != count:
            return False
        for i, row in enumerate(records):
            sheet = out/f'{prefix}-{i:02d}.jpg'
            if row.get('file') != sheet.relative_to(episode).as_posix() or not sheet.is_file() or sha(sheet) != row.get('sha256'):
                return False
    return True


def main():
    from voiceover_pipeline import atomic_json

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--frames', help='Comma-separated frame numbers; default shot starts/midpoints plus motion phases and final frame.')
    parser.add_argument('--force', action='store_true', help='Re-render unchanged inspection frames.')
    args=parser.parse_args()
    episode=resolve_episode_dir(None,args.date)
    from workflow_integrity import require
    require(episode)
    provision_shared_fonts(episode)
    timeline, props, out=prepare(episode)
    frames=(list(dict.fromkeys(int(value) for value in args.frames.split(','))) if args.frames else
            inspection_frames(timeline, cut_boundaries=True))
    fingerprint=inspection_signature(episode,props)
    receipt=out/'frames.json'
    try:
        previous=json.loads(receipt.read_text(encoding='utf-8'))
        if not isinstance(previous, dict):
            previous = {}
    except (OSError,ValueError):
        previous={}
    if previous.get('renderSignature') != fingerprint:
        previous = {}
    cached = {r['frame']:r for r in previous.get('cachedFrames',previous.get('frames',[]))}
    pending=[]
    for frame in frames:
        if not 0<=frame<math.ceil(timeline['durationMs']/1000*30):
            raise ValueError('Inspection frame is outside the actual timeline.')
        target=out/f'frame-{frame:05d}.png'
        record=cached.get(frame,{})
        if args.force or not target.is_file() or record.get('sha256') != sha(target):
            pending.append({'frame':frame,'output':str(target)})
            cached.pop(frame, None)
    if not pending and reusable_summaries(episode, out, previous, frames):
        print(f'REUSE {len(frames)} inspection frames and phone sheets; no files rewritten.', flush=True)
        return
    rendered = set()
    if pending:
        runtime=json.loads((PROJECT_DIR/'runtime.paths.json').read_text(encoding='utf-8-sig'))
        node=runtime['nodeExecutable']
        env=dict(os.environ, AI_TOPIC_DATE=args.date)
        env['PATH']=str(Path(node).parent)+os.pathsep+env.get('PATH','')
        job=out/'batch-job.json'
        batch_path=out/'batch-timing.json'
        job_id=uuid.uuid4().hex
        atomic_json(job, {'jobId':job_id,'publicDir':str(episode/'public'),'bundleDir':str(out/'bundle'),
            'props':str(props),'frames':pending,'renderSignature':fingerprint,'receipt':str(batch_path)})
        process=subprocess.run([node,str(PROJECT_DIR/'scripts/render_stills_batch.cjs'),str(job)],
            cwd=PROJECT_DIR,env=env,check=False)
        if inspection_signature(episode,props) != fingerprint:
            raise RuntimeError('Inspection inputs changed during rendering; do not use its frames.')
        try: batch=json.loads(batch_path.read_text(encoding='utf-8'))
        except (OSError,ValueError): batch={}
        if batch.get('jobId') == job_id and batch.get('renderSignature') == fingerprint:
            expected = {r['frame']: Path(r['output']) for r in pending}
            for item in batch.get('frames',[]):
                target = expected.get(item['frame'])
                if target and target.is_file() and item.get('sha256') == sha(target):
                    cached[item['frame']] = {'frame':item['frame'],'file':target.relative_to(episode).as_posix(),'sha256':item['sha256']}
                    rendered.add(item['frame'])
        if process.returncode or len(rendered) != len(pending):
            atomic_json(receipt, {'status':'needs-review','renderSignature':fingerprint,
                'frames':[],'cachedFrames':list(cached.values()),'note':'Interrupted batch; verified pixels only, not visual approval.'})
            raise RuntimeError(f'Inspection incomplete: exit={process.returncode}, verified new frames={len(rendered)}/{len(pending)}')
    results=[]
    for frame in frames:
        target=out/f'frame-{frame:05d}.png'
        phone=target.with_name(target.stem+'-phone.png')
        record=cached[frame]
        if not phone.is_file() or record.get('phoneSha256') != sha(phone):
            with Image.open(target) as original:
                original.resize((390,693),Image.Resampling.LANCZOS).save(phone)
            record['phoneSha256'] = sha(phone)
        record['phonePreview'] = phone.relative_to(episode).as_posix()
        results.append(record)
    sheets = contact_sheets(episode, out, results)
    mobile_sheets = contact_sheets(episode, out, results, tall_phone=True)
    atomic_json(receipt, {'status':'needs-review','frames':results,
        'cachedFrames':list(cached.values()),'sheets':sheets,'douyinFeedSheets':mobile_sheets,
        'douyinEditorSheets':contact_sheets(episode,out,results,editor=True),
        'renderSignature':fingerprint,'timelineSha256':sha(episode/'public/cue.json'),
        'note':'Rendered pixels only; inspect images before recording quality results.'})


if __name__=='__main__':
    from render_workspace import shared_render_lock
    with shared_render_lock(PROJECT_DIR):
        main()
