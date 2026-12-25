"""Collect actual page attachments and topic video leads. No automatic factual or visual approval."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
from urllib.parse import quote, urlsplit

from acquire_visual_media import acquire, is_x, public_url, sha, tools, utc
from episode_paths import PROJECT_DIR, resolve_episode_dir
from topic_motion_search import receipt


def key(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:16]


def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run(script, args):
    cmd = [sys.executable,'-X','utf8',str(PROJECT_DIR/'scripts'/script),*args]
    result = subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',timeout=70)
    if result.returncode:
        raise ValueError(result.stderr[-900:] or result.stdout[-900:])
    return json.loads(result.stdout)


def search(episode, platform, query):
    """Preserve the exact returned result list, including empty searches and failures."""
    folder = episode/'input/media-discovery'/('search-'+key(platform+':'+query))
    path = folder/'discovery.receipt.json'
    if path.exists():
        return path
    url = {'youtube':'https://www.youtube.com/results?search_query=',
           'bilibili':'https://search.bilibili.com/all?keyword='}[platform] + quote(query)
    record = dict(sourceUrl=url,observedAt=utc(),query=query,status='inspected',
                  method='video-search',candidateApproval='unreviewed',candidates=[])
    try:
        result = run('search_topic_videos.py',['--source',platform,'--limit','5','--query',query])
        for item in result['candidates']:
            if urlsplit(item['url']).scheme not in ('http','https'):
                continue
            record['candidates'].append(dict(kind='video',observedFrom=platform+' search',
                **{k:item.get(k) for k in ('url','title','durationSeconds','uploader')}))
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as exc:
        result = {'error':str(exc)}
        record.update(status='failed',error=str(exc),candidates=[])
    raw = folder/'snapshot.json'
    save(raw,result)
    save(path,dict(record,snapshotFile=raw.name,snapshotSha256=sha(raw)))
    return path


def shortlist(rows):
    """Favor animation and original playable files. Keep alternatives and page provenance."""
    kinds = ('animated-image','video','player-or-interactive','image')
    seen = set()
    for name, obs in rows:
        if obs['status']!='inspected':
            continue
        # HTML may expose the same GIF as both img@src and serialized animation.
        for candidate in sorted(obs['candidates'], key=lambda c: c.get('kind')=='image'):
            url = candidate['url']
            if urlsplit(url).path.lower().endswith(('.gif','.apng')):
                candidate = {**candidate,'kind':'animated-image'}
            if url in seen or candidate.get('kind') not in kinds:
                continue
            seen.add(url)
            path = urlsplit(url).path.lower()
            direct = (obs.get('method')!='video-search' and not is_x(url)
                      and not is_x(obs['sourceUrl']) and candidate['kind'] in kinds[:2]
                      and path.endswith(('.mp4','.mov','.webm','.gif','.apng')))
            yield dict(**candidate,sourcePage=obs['sourceUrl'],receiptFile=name,
                       direct=direct,priority=(0 if direct else 4) + kinds.index(candidate['kind']))


def fetch_attachment(episode, row, goal):
    """Use the existing acquisition contract for one original cycle and no guessed URLs."""
    folder = episode/'input/media-acquisition'/('auto-'+key(row['sourcePage']+' '+row['url']+' '+goal))
    plan = dict(version=1,sourceUrl=row['sourcePage'],mediaRole='context',viewerGoal=goal,
                routes=[dict(method='direct-file',url=row['url'],observedFrom=row['observedFrom'])])
    path = folder/'acquisition.receipt.json'
    if path.is_file() and json.loads(path.read_text(encoding='utf8')).get('status')=='failed':
        return dict(status='failed',attemptFile=path.relative_to(episode).as_posix())
    result = acquire(plan,folder,timeout=65)
    if result['status']!='downloaded':
        return dict(status=result['status'],attemptFile=path.relative_to(episode).as_posix())
    data = result['measured']
    preview = folder/'preview.jpg'
    subprocess.run([tools()['ffmpeg'],'-loglevel','error','-y','-i',result['file'],
        '-vf',f"fps=6000/{data['durationMs']},scale=320:200:force_original_aspect_ratio=decrease,"
              "pad=320:200:(ow-iw)/2:(oh-ih)/2,tile=3x2",'-frames:v','1',str(preview)],
        check=True,capture_output=True,timeout=45)
    # Keep the original and the receipt in input/. Copy only the decoded one-pass MP4.
    filename = 'scout-'+result['sha256'][:16]+'.mp4'
    target = episode/'public/assets'/filename
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        with target.open('xb') as dest, Path(result['file']).open('rb') as source:
            shutil.copyfileobj(source,dest)
    if sha(target) != result['sha256']:
        raise ValueError('待选视频与原下载件哈希不符，请检查 '+str(target))
    return dict(status='downloaded',assetName=filename,trimEndMs=data['durationMs'],
                receiptFile=path.relative_to(episode).as_posix(),
                preview=preview.relative_to(episode).as_posix() if preview.is_file() else None,
                measured=data,file=Path(result['file']).relative_to(episode).as_posix())


def collect(episode, urls, query, platforms, count):
    rows, failures = [], []
    for url in dict.fromkeys(urls):
        try:
            args = ['--date',episode.name,'--url',public_url(url),'--name','page-'+key(url)]
            if is_x(url):
                args.extend(['--match-reason',query])
            result = run('discover_source_media.py',args)
            name = Path(result['receipt']).relative_to(episode).as_posix()
            rows.append((name,receipt(episode,name)))
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            failures.append(dict(source=url,error=str(exc)))
    for platform in platforms:
        name = search(episode,platform,query).relative_to(episode).as_posix()
        rows.append((name,receipt(episode,name)))
    candidates = sorted(shortlist(rows), key=lambda row:row['priority'])
    for row in [r for r in candidates if r['direct']][:count]:
        try:
            row['acquisition'] = fetch_attachment(episode,row,query)
            if row['acquisition']['status']=='failed':
                failures.append(dict(source=row['url'],attemptFile=row['acquisition']['attemptFile']))
        except (ValueError,KeyError,OSError,subprocess.SubprocessError) as exc:
            failures.append(dict(source=row['url'],error=str(exc)))
    # Unopened search leads are not inspected evidence. Keep the raw search lists
    # out of the per-attachment editorial decision and proof receipt fields.
    leads = [name for name,r in rows if r.get('method')=='video-search']
    files = [name for name,_ in rows if name not in leads]
    files.extend(r['acquisition']['receiptFile'] for r in candidates
                 if (r.get('acquisition') or {}).get('status')=='downloaded')
    failures += [dict(source=r['sourceUrl'],error=r['error']) for _,r in rows if r['status']=='failed']
    return dict(query=query,status='needs-review',receiptFiles=files,searchFiles=leads,
                candidates=candidates,failures=failures,
                nextStep='先看 preview.jpg 和原片，确认主体、动作、清晰度、可用片段及出处。搜索结果只作线索。'
                         '入选后按实际 cueId 登记到 visual_story_plan，旧版或二创限作 context。')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--date',required=True)
    p.add_argument('--query',required=True,help='只用公开产品名和任务关键词，不传私有文案')
    p.add_argument('--url',action='append',default=[],help='已核准的发布页，可多次传入')
    p.add_argument('--pages-only',action='store_true')
    p.add_argument('--fetch',type=int,choices=range(4),default=2,help='最多预取几个同页直链动图或短片')
    args=p.parse_args()
    episode = resolve_episode_dir(None,args.date)
    if not (episode/'script/content.py').is_file() or not args.query.strip():
        p.error('需要完整期号和公开主题关键词。')
    if args.pages_only and not args.url:
        p.error('--pages-only 需要 --url。')
    platforms = [] if args.pages_only else ['youtube','bilibili']
    report=collect(episode,args.url,args.query,platforms,args.fetch)
    out=episode/'qa'/('media-scout-'+key(json.dumps(vars(args),sort_keys=True))+'.json')
    save(out,report)
    print(out)
    print(json.dumps({**report,'candidates':report['candidates'][:10]},ensure_ascii=False,indent=2))
    if not report['candidates']:
        print('没有可用线索，换实测关键词、同题官网或已核实的具体 X 帖。')


if __name__=='__main__':
    main()
