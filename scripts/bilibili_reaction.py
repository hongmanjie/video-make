"""Download a short, public Bilibili reaction with its actual source metadata."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode, urlsplit

from acquire_visual_media import probe, run, sha, tools

POLICY = 'bilibili-only-v1'
VIEW = re.compile(r'/video/(BV[A-Za-z0-9]{10})/?')


def video_id(url):
    if not isinstance(url, str):
        raise ValueError('Use the actual Bilibili BV video page.')
    p = urlsplit(url)
    match = VIEW.fullmatch(p.path)
    if (p.scheme != 'https' or p.netloc.lower() not in ('www.bilibili.com', 'bilibili.com')
            or not match or p.query or p.fragment):
        raise ValueError('Use https://www.bilibili.com/video/BV.../ with no tracking or playlist.')
    return match[1]


def source_plan(plan):
    if not isinstance(plan, dict) or plan.get('version') != 2:
        raise ValueError('New fun reactions require a Bilibili section plan (version 2).')
    ident = video_id(plan.get('sourceUrl'))
    for key in ('query', 'memeName', 'visibleMoment'):
        if not isinstance(plan.get(key), str) or not plan[key].strip() or len(plan[key]) > 200:
            raise ValueError(f'Bilibili reaction needs the actual {key}.')
    start, end = plan.get('sourceStartMs'), plan.get('sourceEndMs')
    if type(start) is not int or type(end) is not int or start < 0 or not 400 <= end-start <= 8000:
        raise ValueError('Enter the measured 0.4–8 second Bilibili source section as integer milliseconds.')
    crop = plan.get('crop')
    if crop is not None and (not isinstance(crop, list) or len(crop) != 4
                             or any(type(v) is not int or v < 0 or v % 2 for v in crop) or min(crop[2:]) < 120):
        raise ValueError('Use even source pixels [x,y,width,height] and retain the full gesture.')
    return ident


def register(episode, name, plan, timeout=75):
    from prepare_reaction_clip import paths, read_motion, PROFILE
    ident = source_plan(plan)
    relative = f'editorial/{name}.mp4'
    target, receipt = paths(episode, relative)
    if receipt.is_file():
        existing = read_motion(episode, relative, require_bilibili=True)
        if existing['bilibili']['plan'] == plan:
            return existing
        raise ValueError('This name is already bound to another Bilibili range. Choose a new name.')
    start, end = plan['sourceStartMs'], plan['sourceEndMs']
    folder = (episode / 'input/editorial' / name).resolve()
    if not folder.is_relative_to(episode.resolve() / 'input/editorial'):
        raise ValueError('Reaction scratch must stay inside this episode.')
    folder.mkdir(parents=True, exist_ok=False)
    runtime = tools()
    url = f'https://www.bilibili.com/video/{ident}/'
    search = 'https://search.bilibili.com/all?' + urlencode({'keyword': plan['query']})
    dst = folder / 'section.%(ext)s'
    try:
        run([runtime['ytdlp'], '--ignore-config', '--no-playlist', '--no-overwrites', '--socket-timeout',
             '12', '--retries', '0', '--extractor-retries', '0', '--fragment-retries', '0',
             '--ffmpeg-location', str(Path(runtime['ffmpeg']).parent), '--download-sections',
             f'*{start/1000:.3f}-{end/1000:.3f}', '--force-keyframes-at-cuts',
             '-f', 'bv[vcodec^=avc1][height<=720]/bv[height<=720]/best[height<=720]',
             '--write-info-json', '--no-progress', '-o', str(dst), url], timeout)
        info = json.loads((folder/'section.info.json').read_text(encoding='utf-8'))
        title, creator = info.get('title'), info.get('uploader')
        if (video_id(info.get('webpage_url')) != ident or not title or not creator
                or round(info.get('section_start', -1)*1000) != start
                or round(info.get('section_end', -1)*1000) != end):
            raise ValueError('Downloaded metadata does not match the Bilibili post/range.')
        sources = [p for p in folder.glob('section.*') if p.suffix.lower() in ('.mp4','.webm','.mkv')]
        if len(sources) != 1:
            raise ValueError('Bilibili did not return exactly one complete source section.')
        source = sources[0]
        measured = probe(source, runtime)
        crop = plan.get('crop')
        if crop is not None and (crop[0]+crop[2] > measured['width'] or crop[1]+crop[3] > measured['height']):
            raise ValueError(f'Crop lies outside downloaded {measured["width"]}×{measured["height"]} source.')
        staged = folder/'trimmed.mp4'
        vf = 'fps=30,pad=ceil(iw/2)*2:ceil(ih/2)*2'
        if crop:
            x,y,w,h = crop
            vf = f'crop={w}:{h}:{x}:{y},' + vf
        run([runtime['ffmpeg'], '-v', 'error', '-i', str(source), '-map', '0:v:0', '-an', '-vf', vf,
             '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-n', str(staged)])
        output = probe(staged, runtime)
        if abs(output['durationMs'] - (end-start)) > 85:
            raise ValueError('Downloaded section duration differs from the selected public source range.')
        hashes = run([runtime['ffmpeg'], '-v', 'error', '-xerror', '-i', str(staged), '-map',
                      '0:v:0', '-an', '-f', 'framemd5', '-'], 45)
        changed = len({line.rsplit(',',1)[-1].strip() for line in hashes.splitlines() if line and not line.startswith('#')})
        if changed < 2:
            raise ValueError('Selected Bilibili section has no real movement.')
        attribution = {'title': title, 'creator': creator, 'license': info.get('license') or '原页未标独立转载许可',
                       'licenseUrl': url}
        acquisition = {'status': 'downloaded', 'sourcePage': url, 'searchPage': search, 'BV': ident,
                       'file': source.relative_to(episode).as_posix(), 'originalSha256': sha(source),
                       'usedSourceRangeMs': [start, end], 'metadataTitle': title, 'metadataCreator': creator}
        path = folder/'acquisition.receipt.json'
        path.write_text(json.dumps(acquisition, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        if target.exists():
            raise ValueError('An unbound editorial clip already exists at this name.')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staged, target)
        row = {'profile': PROFILE, 'purpose': 'illustration', 'asset': relative, 'sha256': sha(target),
               'sourcePage': url, 'credit': attribution, 'acquisitionReceipt': path.relative_to(episode).as_posix(),
               'bilibili': {'policy': POLICY, 'searchPage': search, 'BV': ident, 'plan': plan},
               'sourceCodec': measured['codec'], 'durationMs': output['durationMs'], 'width': output['width'],
               'height': output['height'], 'distinctFrames': changed, 'silent': True, 'looped': False}
        receipt.write_text(json.dumps(row, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        return row
    except Exception as exc:
        (folder/'failure.json').write_text(json.dumps({'status':'failed','sourcePage':url,'searchPage':search,
            'rangeMs':[start,end],'error':str(exc)}, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
        raise


def verify(episode, row):
    bili = row.get('bilibili') or {}
    plan = bili.get('plan')
    ident = source_plan(plan)
    if bili.get('policy') != POLICY or ident != video_id(row['sourcePage']) or bili.get('BV') != ident:
        raise ValueError('Reaction is not bound to its actual Bilibili post.')
    search = 'https://search.bilibili.com/all?' + urlencode({'keyword': plan['query']})
    expected = (episode/'input/editorial'/Path(row['asset']).stem/'acquisition.receipt.json').resolve()
    declared = (episode/row['acquisitionReceipt']).resolve()
    if declared != expected or not declared.is_relative_to(episode.resolve()) or bili.get('searchPage') != search:
        raise ValueError('Retain the actual Bilibili search and acquisition receipts.')
    value = json.loads(declared.read_text(encoding='utf-8-sig'))
    original = (episode/value['file']).resolve()
    if (value.get('status') != 'downloaded' or value.get('BV') != ident or value.get('searchPage') != search
            or value.get('sourcePage') != row['sourcePage']
            or value.get('usedSourceRangeMs') != [plan['sourceStartMs'], plan['sourceEndMs']]
            or not original.is_relative_to(expected.parent) or sha(original) != value.get('originalSha256')
            or value.get('metadataTitle') != row['credit']['title'] or value.get('metadataCreator') != row['credit']['creator']):
        raise ValueError('Actual Bilibili post, creator or source slice changed.')
