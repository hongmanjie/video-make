"""Inspect/download a known video (including exact topic-related public X posts), or extract a local interval.

Discovery and editorial verification stay with the production AI. A successful
download creates a provenance receipt, never a factual or visual approval.
"""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse
from media_network import proxy_route

from episode_paths import PROJECT_DIR
from probe_media_quality import measure_media
from visual_v5 import sha
from targeted_x import seed_record

VENDOR = PROJECT_DIR.parent / 'tools/media-runtime'

def allowed_url(url, x_seed=None, match_reason=''):
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    if parsed.scheme not in ('http','https') or not host:
        raise ValueError('Use the actual HTTP(S) source URL; search separately.')
    if any(host == d or host.endswith('.'+d) for d in ('x.com','twitter.com','t.co','twimg.com')):
        if x_seed is not None:seed_record(x_seed,url,match_reason)
        elif not str(match_reason).strip() or (host in {'x.com','www.x.com','twitter.com','www.twitter.com'} and not re.search(r'/status/[0-9]+',parsed.path)):
            raise ValueError('Use one discovered exact public X status URL and explain how its footage fits this topic.')
    return url

def interval(start, end):
    if start is None and end is None:
        return None
    if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (start,end)) or not 0 <= start < end:
        raise ValueError('Provide both --start and --end in seconds, with 0 <= start < end.')
    return (start,end)

def runtime():
    sys.path.insert(0,str(VENDOR))
    try:
        import yt_dlp
        import imageio_ffmpeg
    except ImportError as error:
        raise RuntimeError('Install tools/media-requirements.txt into tools/media-runtime with the workflow Python.') from error
    bindir = PROJECT_DIR.parent / 'tools/media-bin'
    bindir.mkdir(parents=True,exist_ok=True)
    for source, name in ((Path(imageio_ffmpeg.get_ffmpeg_exe()),'ffmpeg.exe'),
            (next((PROJECT_DIR/'node_modules/.pnpm').glob('@remotion+compositor-win32-x64-msvc*/node_modules/@remotion/compositor-win32-x64-msvc/ffprobe.exe')),'ffprobe.exe')):
        dest=bindir/name
        if not dest.exists(): shutil.copy2(source,dest)
    return yt_dlp,bindir

def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--url')
    source.add_argument('--local',type=Path)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--name',required=True,help='Unique ASCII source/clip identifier; existing output is never overwritten.')
    p.add_argument('--download',action='store_true',help='Without this, inspect URL metadata only.')
    p.add_argument('--x-seed',type=Path,help='Actual user-provided tweet screenshot; enables only this exact X post video.')
    p.add_argument('--role',choices=['evidence','context'],default='evidence',help='Direct demonstration/evidence or thematic/context footage; keep actual attribution.')
    p.add_argument('--proxy',help='Explicit proxy URL; overrides system proxy discovery (getproxies can be stale/wrong in sandboxed shells).')
    p.add_argument('--start',type=float)
    p.add_argument('--end',type=float)
    p.add_argument('--reason',required=True,help='Why this source or selected interval fits the topic.')
    p.add_argument('--timeout',type=int,default=120,help='Bound the whole acquisition attempt, including FFmpeg network I/O.')
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if not a.worker:
        if a.timeout < 1: p.error('--timeout must be positive.')
        log_dir=a.output_dir.resolve();log_dir.mkdir(parents=True,exist_ok=True)
        (log_dir/'.logs').mkdir(exist_ok=True)
        log_file=log_dir/'.logs'/((a.name if re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',a.name) else 'acquisition')+'.worker.log')
        worker_log=log_file.open('wb')
        worker=subprocess.Popen([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),*sys.argv[1:],'--worker'],stdout=worker_log,stderr=subprocess.STDOUT,
            env=dict(os.environ,PYTHONUTF8='1',PYTHONIOENCODING='utf-8'),creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        try:
            code=worker.wait(timeout=a.timeout);worker_log.close()
            if code:print(log_file.read_text(encoding='utf-8',errors='replace')[-2500:],flush=True)
            else:print(json.dumps({'status':'completed','receipt':str(log_dir/(a.name+'.receipt.json')),'log':str(log_file)},ensure_ascii=False))
            raise SystemExit(code)
        except subprocess.TimeoutExpired:
            if os.name=='nt':
                subprocess.run(['taskkill','/PID',str(worker.pid),'/T','/F'],capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,check=False)
            else: worker.kill()
            worker.wait()
            if re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',a.name):
                a.output_dir.mkdir(parents=True,exist_ok=True)
                receipt_file=a.output_dir/(a.name+'.receipt.json')
                record=json.loads(receipt_file.read_text(encoding='utf-8')) if receipt_file.exists() else {'sourceUrl':a.url,'reason':a.reason}
                record.update(status='failed',error=f'Acquisition timed out after {a.timeout}s; choose another source or a still.',qualityReview='needs-review')
                receipt_file.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            raise SystemExit('Acquisition timed out; the attempt and its child processes have been stopped.')
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',a.name): p.error('Use an ASCII identifier for --name.')
    bounds=interval(a.start,a.end)
    if a.local and not bounds: p.error('Local extraction requires --start and --end.')
    if a.url: allowed_url(a.url,a.x_seed,a.reason)
    out=a.output_dir.resolve(); out.mkdir(parents=True,exist_ok=True)
    receipt_path=out/(a.name+'.receipt.json')
    if any(out.glob(a.name+'.*')): p.error('This name already exists. Use a new name to preserve the previous attempt.')
    receipt={'status':'started','sourceUrl':a.url,'reason':a.reason,'mediaRole':a.role,'purpose':'illustration' if a.role=='context' else 'evidence','discoveryScope':'exact-topic-related-source',
        'registeredAt':dt.datetime.now().astimezone().isoformat(),
        'sourceRangeSeconds':list(bounds) if bounds else None,
        'qualityReview':'needs-review','note':'Inspect actual source, selected motion and rendered phone preview. Metadata does not verify facts or first-party identity.'}
    if a.x_seed and a.url: receipt['targetedX']=seed_record(a.x_seed,a.url,a.reason)
    elif a.url:
        from targeted_x import post_id
        if post_id(a.url):receipt['targetedX']={'scope':'exact-topic-related-source','originalPostUrl':a.url,'matchReason':a.reason}
    try:
        yt_dlp,bindir=runtime()
        # yt-dlp's partial-download availability check runs without an instance;
        # it needs PATH as well as ffmpeg_location when using the Python API.
        os.environ['PATH']=str(bindir)+os.pathsep+os.environ.get('PATH','')
        if a.local:
            source_path=a.local.resolve(strict=True)
            info=measure_media(source_path)
            if bounds[1]*1000>info['durationMs']+50: raise ValueError('Clip exceeds local source duration.')
            target=out/(a.name+'.mp4')
            subprocess.run([str(bindir/'ffmpeg.exe'),'-v','error','-ss',str(bounds[0]),'-i',str(source_path),
                '-t',str(bounds[1]-bounds[0]),'-map','0:v:0','-an','-c:v','libx264','-crf','18',
                '-pix_fmt','yuv420p','-movflags','+faststart','-n',str(target)],check=True,timeout=300)
            receipt.update(sourceFile=str(source_path),sourceSha256=sha(source_path),status='downloaded')
        else:
            runtime_config=json.loads((PROJECT_DIR/'runtime.paths.json').read_text(encoding='utf-8-sig'))
            opts={'quiet':True,'noplaylist':True,'socket_timeout':15,'retries':1,'extractor_retries':1,
                'cachedir':False,'ffmpeg_location':str(bindir/'ffmpeg.exe'),
                'js_runtimes':{'node':{'path':runtime_config['nodeExecutable']}},
                'outtmpl':str(out/(a.name+'.%(ext)s')),'overwrites':False,
                'format':'bestvideo[height<=?1080][ext=mp4]/bestvideo[height<=?1080]/best[height<=?1080]',
                'merge_output_format':'mp4'}
            # Prefer the user's enabled Windows proxy over inherited shell
            # settings, and pass the same route to the downloader. Never log
            # credentials; an explicit --proxy always wins.
            proxy, route = proxy_route(a.proxy)
            receipt['networkRoute'] = route
            if proxy: opts['proxy']=proxy
            opts['external_downloader_args']={'ffmpeg_i':['-rw_timeout','15000000']}
            if bounds:
                opts['download_ranges']=yt_dlp.utils.download_range_func(None,[bounds])
                opts['force_keyframes_at_cuts']=True
            with yt_dlp.YoutubeDL(opts) as ydl:
                info=ydl.extract_info(a.url,download=False)
                if info.get('_type') in ('playlist','multi_video'): raise ValueError('Choose one actual video URL.')
                if info.get('is_live') or info.get('live_status')=='is_upcoming': raise ValueError('Replay is not ready; select another source or a still.')
                if bounds and info.get('duration') and bounds[1]>info['duration']+.05: raise ValueError('Clip exceeds source duration.')
                receipt['metadata']={k:info.get(k) for k in ('id','title','webpage_url','channel','channel_url','uploader','upload_date','duration','width','height','fps','license')}
                receipt['chapters']=info.get('chapters') or []
                receipt['subtitleLanguages']=list((info.get('subtitles') or {}).keys())
                receipt['automaticCaptionLanguages']=list((info.get('automatic_captions') or {}).keys())
                if a.download:
                    receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                    ydl.process_ie_result(info,download=True)
                    candidates=[f for f in out.glob(a.name+'.*') if f.suffix in ('.mp4','.webm','.mkv','.mov')]
                    if len(candidates)!=1: raise ValueError('Expected one completed video file.')
                    target=candidates[0]
                    receipt['status']='downloaded'
                else: receipt['status']='metadata-only'
        if receipt['status']=='downloaded':
            measured=measure_media(target)
            if measured['durationMs']<=0: raise ValueError('Downloaded video has no usable duration.')
            receipt.update(file=str(target),sha256=sha(target),measured=measured,
                localRangeMs=[0,measured['durationMs']])
            if bounds and abs(measured['durationMs']-(bounds[1]-bounds[0])*1000)>1000:
                raise ValueError('Downloaded section duration differs from requested range; inspect the source/cut.')
    except Exception as error:
        receipt.update(status='failed',error=str(error))
        raise
    finally:
        receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':receipt['status'],'receipt':str(receipt_path)},ensure_ascii=False))

if __name__=='__main__': main()
