"""Extract measured clean regions from an explicitly supplied edited video.

No OCR guess, watermark removal, source relabeling, narration synthesis or upload.
Use --classify-text to resolve the user's requested role before making a plan.
"""
from pathlib import Path
import argparse,hashlib,json,math,re,shutil,subprocess

ROOT=Path(__file__).resolve().parents[1]

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def classify(text):
    text=re.sub(r'\s+','',text)
    extracting=bool(re.search(r'采用视频中的素材开始制作|(?:截取|提取|截出|裁出|剪出).{0,24}(?:素材|纯净|中间画面)|(?:视频中|成片中|视频里).{0,18}(?:素材|去掉上下|截掉上下)|(?:他人|别人|博主).{0,10}(?:成片|视频).{0,12}(?:截取|取材|提取)',text))
    return {'role':'edited-reference' if extracting else 'direct-evidence',
            'action':'inspect time ranges and clean crop regions; extract moving footage first' if extracting else 'use the actual supplied evidence, with normal trim/crop as needed',
            'requiresUserApproval':False,'note':'Classification follows this task wording, not the MP4 extension. Preserve the actual origin; a crop is not an official original.'}

def validate_clip(row,info):
    v=next(s for s in info['streams'] if s['codec_type']=='video')
    end=float(row['endMs']);start=float(row['startMs']);duration=float(info['format']['duration'])*1000
    if not all(math.isfinite(x) for x in [start,end]) or start<0 or end<=start or end>duration+20:raise ValueError('Clip interval must fit the actual source')
    crop=row.get('crop')
    if not isinstance(crop,dict):raise ValueError('Measure an explicit clean crop on actual source frames')
    if any(type(crop.get(k)) is not int for k in ['x','y','width','height']):raise ValueError('Crop uses integer source pixels')
    x,y,w,h=[crop[k] for k in ['x','y','width','height']]
    if x<0 or y<0 or w<=0 or h<=0 or x+w>v['width'] or y+h>v['height']:raise ValueError('Crop leaves source pixels')
    if w%2 or h%2:raise ValueError('Use even crop dimensions for yuv420p without scaling')
    if any(not isinstance(row.get(k),str) or not row[k].strip() for k in ['claim','cleanRegionReason']):raise ValueError('Bind the actual claim and explain retained/removed context')
    return x,y,w,h

def extract(plan,ep,runtime):
    ep=Path(ep).resolve(strict=True);source=Path(plan['sourcePath']).resolve(strict=True)
    plan={**plan,'sourceSha256':str(plan.get('sourceSha256','')).lower()}
    if plan.get('role')!='edited-reference' or classify(plan.get('userDirection',''))['role']!='edited-reference':raise ValueError('This extraction plan needs the actual explicit user request to reuse inner footage')
    if sha(source)!=plan.get('sourceSha256'):raise ValueError('Original source changed or hash is missing')
    archive=ep/'input/video-sources/originals'/(plan['sourceSha256'][:16]+'-'+source.name)
    archive.parent.mkdir(parents=True,exist_ok=True)
    if archive.exists() and sha(archive)!=plan['sourceSha256']:raise ValueError('Archived supplied source changed; preserve the actual original')
    if not archive.exists():shutil.copy2(source,archive)
    info=json.loads(subprocess.check_output([runtime['ffprobeExecutable'],'-v','error','-show_streams','-show_format','-of','json',str(source)]))
    results=[]
    for row in plan['clips']:
        x,y,w,h=validate_clip(row,info)
        relative=Path(row['asset'])
        if relative.is_absolute() or relative.parts[:1]!=('assets',) or '..' in relative.parts or relative.suffix!='.mp4':raise ValueError('Output asset must be assets/...mp4')
        target=(ep/'public'/relative).resolve();target.relative_to((ep/'public').resolve())
        if target==source:raise ValueError('Never overwrite the original')
        receipt=target.with_suffix('.source.json')
        binding={'sourceSha256':plan['sourceSha256'],'startMs':row['startMs'],'endMs':row['endMs'],'crop':row['crop'],'audioMode':'mute','fps':30}
        if target.exists():
            old=json.loads(receipt.read_text(encoding='utf-8')) if receipt.is_file() else {}
            if old.get('inputs')==binding and old.get('assetSha256')==sha(target):
                # Reuse unchanged pixels, but bind the current request/claim;
                # never silently carry an earlier script's description forward.
                current={**old,'sourcePath':str(source),'archivedSource':archive.relative_to(ep).as_posix(),
                    'userDirection':plan['userDirection'],'claim':row['claim'],'cleanRegionReason':row['cleanRegionReason'],
                    'originalPublisher':plan.get('originalPublisher'),'originalUrl':plan.get('originalUrl')}
                if current!=old:
                    current['qualityReview']='needs-review';receipt.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                old=current
                write_source_review(ep,old,receipt);results.append(old);continue
            raise ValueError('Output already exists with different inputs; use a new descriptive filename')
        target.parent.mkdir(parents=True,exist_ok=True)
        temporary=target.with_name('.'+target.stem+'.extracting.mp4')
        try:
            subprocess.run([runtime['ffmpegExecutable'],'-hide_banner','-loglevel','error','-y','-i',str(source),'-ss',str(row['startMs']/1000),'-t',str((row['endMs']-row['startMs'])/1000),'-vf',f'crop={w}:{h}:{x}:{y},fps=30','-an','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-g','30','-movflags','+faststart',str(temporary)],check=True)
            temporary.replace(target)
        finally:
            if temporary.is_file():temporary.unlink()
        result={'version':1,'sourcePath':str(source),'archivedSource':archive.relative_to(ep).as_posix(),'sourceRole':'edited-reference','userDirection':plan['userDirection'],'inputs':binding,
                'asset':relative.as_posix(),'assetSha256':sha(target),'sourceType':'user-supplied-edited-video-excerpt',
                'claim':row['claim'],'cleanRegionReason':row['cleanRegionReason'],'originalPublisher':plan.get('originalPublisher'),
                'originalUrl':plan.get('originalUrl'),'qualityReview':'needs-review','originalFilePreserved':True,
                'note':'Cropped excerpt from the supplied edited video; not relabeled as official original footage. Inspect first/middle/last, local subtitles and visible branding; no synthetic cleanup.'}
        receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        write_source_review(ep,result,receipt);results.append(result)
    return results

def write_source_review(ep,result,receipt):
    # Existing choice/priority vocabulary describes video media, not official
    # provenance. sourceRole and the bound receipt preserve the edited origin.
    review={'choice':'original-video','selectionType':'original-video','viewerGoal':'demonstration',
        'sourceRole':'edited-reference-excerpt','reason':result['claim']+'；'+result['cleanRegionReason'],
        'extractionReceiptFile':receipt.relative_to(ep).as_posix(),'extractionReceiptSha256':sha(receipt)}
    path=receipt.with_name(receipt.name.replace('.source.json','.source-review.json'))
    path.write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def check_extraction_review(ep,review):
    """Bind a ready sourceMediaReview to the actual original, crop and MP4."""
    ep=Path(ep).resolve()
    receipt=(ep/review['extractionReceiptFile']).resolve();receipt.relative_to(ep)
    if sha(receipt)!=review.get('extractionReceiptSha256'):raise ValueError('Extraction receipt changed; register the actual current receipt hash')
    result=json.loads(receipt.read_text(encoding='utf-8'))
    if result.get('sourceType')!='user-supplied-edited-video-excerpt' or result.get('sourceRole')!='edited-reference':raise ValueError('Keep the actual edited-video origin')
    if review.get('sourceRole')!='edited-reference-excerpt' or review.get('choice')!='original-video' or review.get('selectionType')!='original-video':raise ValueError('Register the extracted moving footage and its edited origin, not a still or official-source claim')
    if classify(result.get('userDirection',''))['role']!='edited-reference':raise ValueError('Keep the actual request to extract inner footage')
    asset=(ep/'public'/result['asset']).resolve();asset.relative_to((ep/'public').resolve())
    original=(ep/result['archivedSource']).resolve();original.relative_to(ep)
    if sha(asset)!=result.get('assetSha256') or sha(original)!=result['inputs']['sourceSha256']:raise ValueError('Extracted video or archived original changed')
    if result['inputs'].get('audioMode')!='mute':raise ValueError('Keep source audio separate from narration')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--classify-text');p.add_argument('--plan');p.add_argument('--episode-dir');a=p.parse_args()
    if a.classify_text is not None:print(json.dumps(classify(a.classify_text),ensure_ascii=False))
    else:
        if not a.plan or not a.episode_dir:p.error('--plan and --episode-dir are required for extraction')
        r=json.loads((ROOT/'runtime.paths.json').read_text(encoding='utf-8-sig'))
        print(json.dumps(extract(json.loads(Path(a.plan).read_text(encoding='utf-8-sig')),a.episode_dir,r),ensure_ascii=False,indent=2))
