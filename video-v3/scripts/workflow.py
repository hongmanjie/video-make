"""Small video-v3 workflow. Preview is separate from an approved, audio-aligned release."""
from __future__ import annotations
import argparse,ast,copy,hashlib,json,math,os,re,shutil,subprocess,sys,tempfile,unittest,unicodedata
from pathlib import Path
from datetime import datetime,timezone,date
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def runtime():return read(ROOT/'runtime.paths.json')
def local(root,relative):
    path=(root/relative).resolve();path.relative_to(root.resolve());return path
def episode(value):
    path=Path(value);path=path.resolve() if path.is_absolute() else local(ROOT,value)
    path.relative_to(ROOT.resolve())
    if not (path/'project.json').is_file():raise ValueError('Missing actual episode project.json: '+str(path))
    return path
def invoke(args,**kw):subprocess.run([str(x) for x in args],check=True,**kw)
def draft_path(ep):return ep/'script/旁白稿.md'
def export_draft(ep,p):
    target=draft_path(ep)
    if target.exists():return
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('# '+p['name']+' 旁白稿\n\n'+'\n\n'.join('## '+s['id']+'\n\n'+s.get('narration','') for s in p['scenes'] if s.get('narration'))+'\n',encoding='utf-8')
def current(ep):
    p=read(ep/'project.json');export_draft(ep,p)
    blocks={}
    for block in re.split(r'^##\s+',draft_path(ep).read_text(encoding='utf-8'),flags=re.M)[1:]:
        ident,_,body=block.partition('\n');blocks[ident.strip()]=body.strip()
    for scene in p['scenes']:
        if scene.get('narration'):
            if not blocks.get(scene['id']):raise ValueError('Draft missing nonempty scene '+scene['id'])
            scene['narration']=blocks[scene['id']]
    return p
def enrich_images(ep,p):
    cache_file=ep/'input/image-dimensions.json';cache=read(cache_file) if cache_file.exists() else {}
    for scene in p['scenes']:
        m=scene.get('media')
        if not m or m['kind'] not in {'image','video'}:continue
        key=m['sha256']+(':'+m['kind'])
        if key not in cache:
            info=json.loads(subprocess.check_output([runtime()['ffprobeExecutable'],'-v','error','-select_streams','v:0','-show_entries','stream=width,height:format=duration','-of','json',str(local(ep/'public',m['asset']))],encoding='utf-8'))
            stream=info['streams'][0]
            cache[key]={'width':stream['width'],'height':stream['height']}
            if m['kind']=='video':cache[key]['durationMs']=round(float(info['format']['duration'])*1000)
        m['imageWidth'],m['imageHeight']=cache[key]['width'],cache[key]['height']
        if m['kind']=='video':m['sourceDurationMs']=cache[key]['durationMs']
    write(cache_file,cache)
def valid_bounds(b,width,height):
    return all(isinstance(b.get(k),(int,float)) and math.isfinite(b[k]) for k in ('x','y','width','height')) and b['x']>=0 and b['y']>=0 and b['width']>0 and b['height']>0 and b['x']+b['width']<=width+.01 and b['y']+b['height']<=height+.01
def validate(p,public):
    errors=[];sources={s['id'] for s in p['sources']}
    if p['cover']['prefix']!='Github推荐':errors.append('Cover first line is fixed Github推荐')
    if not p['scenes'] or p['scenes'][0]['type']!='intro':errors.append('Start with the GitHub introduction')
    expected='Github开源项目推荐，'+p['name']+'——'+p['tagline']
    opening=''.join(s.get('narration','') for s in p['scenes'] if s['type']=='intro')
    expected+='，这是一个'+p.get('openingDescription','')+'的开源项目'
    if not p.get('openingDescription') or opening.rstrip('。.!！')!=expected:errors.append('Opening must use '+expected)
    order={'intro':0,'example':1,'mechanism':2}
    if [order[s['type']] for s in p['scenes']]!=sorted(order[s['type']] for s in p['scenes']):errors.append('Use intro, available examples, then mechanism; empty examples skip directly')
    if not any(s['type']=='mechanism' for s in p['scenes']):errors.append('Supply a source-backed mechanism')
    nodes={n['id'] for n in p['mechanism']['nodes']};edges={e['id'] for e in p['mechanism']['edges']}
    for node in p['mechanism']['nodes']:
        if not 0<=node['x']<=1 or not 0<=node['y']<=1:errors.append('Node outside diagram')
    for edge in p['mechanism']['edges']:
        if edge['from'] not in nodes or edge['to'] not in nodes:errors.append('Unknown edge node')
    for item in p['mechanism']['nodes']+p['mechanism']['edges']+p['scenes']:
        if not item.get('sourceIds') or not set(item['sourceIds'])<=sources:errors.append(item['id']+': bind actual sourceIds')
    for s in p['scenes']:
        media=s.get('media')
        if s.get('previewDurationMs',0)<=0:errors.append(s['id']+': preview needs a positive duration')
        if s.get('audioMode')=='source-only':
            if s.get('narration'):errors.append(s['id']+': source-only insert has no simultaneous narration')
            if not media or media.get('kind')!='video':errors.append(s['id']+': source-only insert needs an actual video')
        elif not s.get('narration','').strip():errors.append(s['id']+': supply narration or an explicit source-only video insert')
        if s['type'] in {'intro','example'} and not media:errors.append(s['id']+': use actual source screenshot/video, never a substitute title card')
        case=s.get('caseStudy')
        if s['type']=='example':
            if not case:errors.append(s['id']+': example needs a concrete caseStudy, not an illustration montage')
            else:
                if not all(str(case.get(k,'')).strip() for k in ('authorName','authorHandle','description','sourceUrl','evidenceSourceId')):errors.append(s['id']+': describe who did what with actual source and visible result')
                parsed_case=urlparse(str(case.get('sourceUrl','')))
                author=case.get('authorHandle','')
                post=re.fullmatch(r'/([A-Za-z0-9_]{1,15})/status/([0-9]+)/?',parsed_case.path)
                if parsed_case.scheme!='https' or parsed_case.hostname not in {'x.com','www.x.com','twitter.com','www.twitter.com'} or not post:errors.append(s['id']+': case source must be an original X author status URL, never add an X logo to another source')
                if not re.fullmatch(r'[A-Za-z0-9_]{1,15}',author) or (post and author.casefold()!=post.group(1).casefold()):errors.append(s['id']+': authorHandle must match the X source account exactly, without @ or translated aliases')
                if any(ch in str(case.get('authorName','')) for ch in (chr(10),chr(13))):errors.append(s['id']+': keep author display name and handle in separate fields')
                emphasis=case.get('emphasis',[])
                if not isinstance(emphasis,list) or len(emphasis)>2 or any(not isinstance(x,str) or not x.strip() or x not in case.get('description','') for x in emphasis):errors.append(s['id']+': use at most two actual description phrases for emphasis')
                sid=case.get('evidenceSourceId')
                if sid not in s['sourceIds'] or sid not in sources or next((x['url'] for x in p['sources'] if x['id']==sid),None)!=case.get('sourceUrl'):errors.append(s['id']+': case evidence must bind its original source URL and scene sourceIds')
                if case.get('attribution') not in {'author-reported','project-authored','self-recorded'}:errors.append(s['id']+': state actual case attribution')
                role=case.get('mediaRole')
                if role not in {'demo-video','result-screenshot','interaction-recording'}:errors.append(s['id']+': cases need original demos, results or real recordings; no illustrative icons')
                if media and ((role=='result-screenshot')!=(media.get('kind')=='image')):errors.append(s['id']+': case media role must match the actual image/video')
        elif case:errors.append(s['id']+': caseStudy belongs to example scenes')
        if media:
            path=local(public,media['asset'])
            if not path.is_file() or sha(path)!=media.get('sha256'):errors.append(s['id']+': missing or stale real media')
            if media.get('sourceId') not in sources:errors.append(s['id']+': unknown media source')
            if media['kind']=='image':
                w,h=media.get('imageWidth',0),media.get('imageHeight',0)
                for annotation in media.get('annotations',[]):
                    if not valid_bounds(annotation.get('bounds',{}),w,h):errors.append(s['id']+': annotation outside actual source pixels')
                    if annotation.get('kind') not in {'marker','ring','underline'} or annotation.get('startMs',-1)<0 or annotation.get('durationMs',0)<=0:errors.append(s['id']+': invalid source annotation timing/kind; README intros use readmeIntro')
                if media.get('repoSpotlight'):errors.append(s['id']+': retired repository lift opener; use readmeIntro whole-page camera and horizontal text selection')
                intro=media.get('readmeIntro')
                if s['type']=='intro' and not intro:errors.append(s['id']+': use source-bound readmeIntro for camera-first README opening')
                if intro:
                    if intro.get('preset')!='readme-text-drag-v1' or intro.get('side') not in {'left','right'}:errors.append(s['id']+': choose the README text-drag preset and left/right side')
                    if intro.get('sourceAsset')!=media['asset'] or intro.get('sourceSha256')!=media['sha256'] or (intro.get('sourceWidth'),intro.get('sourceHeight'))!=(w,h):errors.append(s['id']+': readmeIntro must bind this actual source image/hash/dimensions')
                    cb=intro.get('cameraBounds',{})
                    if not valid_bounds(cb,w,h):errors.append(s['id']+': README camera outside actual source pixels')
                    camera_end=intro.get('cameraStartMs',-1)+intro.get('cameraDurationMs',0)
                    if intro.get('cameraStartMs',-1)<0 or intro.get('cameraDurationMs',0)<=0:errors.append(s['id']+': invalid README camera timing')
                    rows=intro.get('selections',[])
                    if not rows:errors.append(s['id']+': supply actual README text selections')
                    previous_end=camera_end
                    for row in rows:
                        b=row.get('bounds',{})
                        if not valid_bounds(b,w,h):errors.append(s['id']+': README selection outside actual source pixels')
                        if valid_bounds(cb,w,h) and valid_bounds(b,w,h) and not (b['x']>=cb['x'] and b['y']>=cb['y'] and b['x']+b['width']<=cb['x']+cb['width'] and b['y']+b['height']<=cb['y']+cb['height']):errors.append(s['id']+': camera must keep the complete selected phrase')
                        if not row.get('text','').strip() or row.get('durationMs',0)<=0 or row.get('startMs',-1)<previous_end:errors.append(s['id']+': move camera first, then drag actual text in narration order')
                        previous_end=row.get('startMs',0)+row.get('durationMs',0)
                    if media.get('focus'):errors.append(s['id']+': README text drag and chart box-focus are different treatments; do not stack them')
                focus=media.get('focus')
                if focus:
                    if focus.get('sourceAsset')!=media['asset'] or focus.get('sourceSha256')!=media['sha256'] or (focus.get('sourceWidth'),focus.get('sourceHeight'))!=(w,h):errors.append(s['id']+': focus must bind this actual source image/hash/dimensions')
                    if not all(valid_bounds(focus.get(k,{}),w,h) for k in ('fromBounds','toBounds')):errors.append(s['id']+': focus outside source image')
                    if focus.get('startMs',-1)<0 or focus.get('durationMs',0)<=0:errors.append(s['id']+': invalid focus timing')
                transition=media.get('transition')
                if transition and (transition.get('preset')!='stack-cover-up-v1' or transition.get('durationMs',760)<=0):errors.append(s['id']+': use the image-only stack-cover-up-v1 preset')
            if media['kind']=='video':
                if media.get('trimStartMs',0)<0 or media.get('trimEndMs',0)<=media.get('trimStartMs',0) or media.get('speed',1)<=0:errors.append(s['id']+': declare actual complete clip range/speed')
                if media.get('sourceDurationMs') and media.get('trimEndMs',0)>media['sourceDurationMs']:errors.append(s['id']+': chosen case range exceeds actual source video')
                if media.get('audioMode')=='source-only' and s.get('audioMode')!='source-only':errors.append(s['id']+': source audio requires its own narration-free insert')
                if media.get('audioMode')=='source-only' and media.get('speed',1)!=1:errors.append(s['id']+': accelerated visuals must mute source voice or use an independently prepared audio track')
        if s['type']=='mechanism':
            beat=s.get('beat') or {}
            if not beat.get('nodes') or not set(beat['nodes'])<=nodes or not set(beat.get('edges',[]))<=edges:errors.append(s['id']+': bind narration to existing nodes/edges')
            visual=beat.get('visual') or {};mode=visual.get('mode')
            if mode not in {'unpack','hub','dispatch','evidence','resolve'}:errors.append(s['id']+': choose an explicit mechanism visual mode; see motion-system.md')
            for field in ('input','hub','output'):
                if visual.get(field) and visual[field] not in nodes:errors.append(s['id']+': visual '+field+' must reference an actual current-project node')
            if not set(visual.get('members',[]))<=nodes:errors.append(s['id']+': visual members must reference actual current-project nodes')
            required={'unpack':['input'],'hub':['input','hub'],'evidence':['input','output'],'resolve':['input','output'],'dispatch':['input','output']}.get(mode,[])
            if any(not visual.get(k) for k in required):errors.append(s['id']+': bind required visual roles '+','.join(required))
            for item in visual.get('items',[]):
                if not item.get('sourceIds') or not set(item['sourceIds'])<=sources:errors.append(s['id']+': visual item needs actual sourceIds')
            if len(visual.get('items',[]))>(6 if mode=='hub' else 3):errors.append(s['id']+': split excess animated items into another semantic beat')
    if errors:raise ValueError('\n'.join(errors))
def sentences(p):
    result=[];owners=[]
    for s in p['scenes']:
        if not s.get('narration'):continue
        for part in re.split(r'(?<=[。！？!?])',s['narration']):
            if part.strip():result.append(part.strip());owners.append(s['id'])
    return result,owners
def prepared(ep):
    p=current(ep);enrich_images(ep,p);validate(p,ep/'public');texts,owners=sentences(p)
    chunks=[];pending=[];idx=[]
    def flush():
        if pending:chunks.append({'chunkId':f'tts-{len(chunks)+1:02d}','text':''.join(pending),'displayText':''.join(pending),'sentenceIndexes':idx.copy(),'chapters':[owners[idx[0]]]});pending.clear();idx.clear()
    for i,text in enumerate(texts):
        if pending and (owners[i]!=owners[idx[0]] or len(''.join(pending)+text)>130):flush()
        pending.append(text);idx.append(i)
    flush()
    write(ep/'input/tts_chunks.json',{'version':1,'voiceId':'weekly-ai-b-icl','ttsPreset':'video-v3','inferenceSpeed':1.0,'controlInstruction':read(ROOT/'references/voice-profile.json')['controlInstruction'],'seedBase':42,'seedStrategy':'fixed','seedLock':42,'seedOverrides':{},'chunks':chunks})
    (ep/'script/content.py').write_text('NARRATION_SENTENCES = '+repr(texts)+'\nALIGNMENT_MIN_SIMILARITY = 0.90\n',encoding='utf-8')
    write(ep/'data/prepared.json',{'draftSha256':sha(draft_path(ep)),'preparedAtUtc':now(),'sentenceToScene':owners,'sentences':texts,'chunks':len(chunks)})
    return p
def check_lock(ep):
    lock=read(ep/'data/narration-lock.json')
    if lock.get('draftSha256')!=sha(draft_path(ep)):raise ValueError('Latest draft differs from the actual user-confirmed draft; use the latest explicit confirmation, never an older text')
def normalized(value):
    return ''.join(c for c in value.lower() if c.isalnum() or 'CJK' in unicodedata.name(c,'') or unicodedata.category(c).startswith(('L','N')))
def append_follow_ending(ep,timeline):
    # This independent tail starts after all narration and source-only inserts.
    for relative in ('branding/account-avatar.png','sounds/follow-dingdong.wav'):
        source=ROOT/'public'/relative; target=ep/'public'/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        if source.resolve()!=target.resolve() and (not target.is_file() or sha(target)!=sha(source)):shutil.copy2(source,target)
    content_end=timeline.get('contentDurationMs',timeline['durationMs']) if timeline.get('followEnding',{}).get('version',0)>=2 else timeline['durationMs']
    start=math.ceil(content_end*.03)*1000/30
    timeline['contentDurationMs']=content_end
    timeline['followEnding']={'version':2,'startMs':start,'endMs':start+3600,'contentEndMs':content_end,
        'tapMs':start+1466.6666666667,'avatarAsset':'branding/account-avatar.png',
        'avatarSha256':sha(ep/'public/branding/account-avatar.png'),'soundAsset':'sounds/follow-dingdong.wav',
        'soundSha256':sha(ep/'public/sounds/follow-dingdong.wav'),'soundDurationMs':1456,'soundVolume':.6}
    timeline['durationMs']=start+3600
    return timeline

def preview(ep,p):
    at=0;scenes=[]
    for s in p['scenes']:
        duration=s['previewDurationMs'];scenes.append({**s,'startMs':at,'endMs':at+duration});at+=duration
    props={'project':p,'timeline':{'preview':True,'durationMs':at,'scenes':scenes,'captions':[]}}
    append_follow_ending(ep,props['timeline']);write(ep/'data/preview-props.json',props);return props
def build(ep,p):
    check_lock(ep);proof=read(ep/'data/prepared.json')
    if proof['draftSha256']!=sha(draft_path(ep)):raise ValueError('Prepare the latest confirmed draft before building')
    alignment=read(ep/'public/voiceover/final_voice-boundaries.json');boundaries=alignment['sentences']
    if len(boundaries)!=len(proof['sentences']):raise ValueError('Use actual complete aligned audio, not character-duration estimates')
    if alignment.get('audioSha256','').lower()!=sha(ep/'public/voiceover/final_voice.mp3'):raise ValueError('Audio changed after alignment or its actual hash is missing')
    # The existing aligner v3 binds the whole reference text and sentence index;
    # it deliberately does not repeat text in every boundary row.
    if alignment.get('referenceText')!=normalized(''.join(proof['sentences'])):raise ValueError('Aligned text differs from latest confirmed narration')
    for i,(expected,b) in enumerate(zip(proof['sentences'],boundaries)):
        if b.get('index')!=i or ('text' in b and b['text']!=expected):raise ValueError('Aligned sentence order/text differs from the current draft')
        if b['startMs']<0 or b['endMs']<=b['startMs']:raise ValueError('Invalid observed sentence interval')
    total=json.loads(subprocess.check_output([runtime()['ffprobeExecutable'],'-v','quiet','-show_entries','format=duration','-of','json',str(ep/'public/voiceover/final_voice.mp3')],encoding='utf-8'))['format']['duration']
    total=float(total)*1000;owners=proof['sentenceToScene'];at=0;scenes=[];captions=[]
    for s in p['scenes']:
        if s.get('audioMode')=='source-only':
            m=s['media'];duration=(m['trimEndMs']-m.get('trimStartMs',0))/m.get('speed',1);scenes.append({**s,'startMs':at,'endMs':at+duration});at+=duration;continue
        indices=[i for i,o in enumerate(owners) if o==s['id']]
        if not indices:raise ValueError('Narrated scene lacks observed audio boundaries: '+s['id'])
        first,last=indices[0],indices[-1];a=0 if first==0 else boundaries[first]['startMs'];b=boundaries[last+1]['startMs'] if last+1<len(boundaries) else total
        if b<=a:raise ValueError('Invalid observed scene interval')
        scenes.append({**s,'startMs':at,'endMs':at+b-a,'narrationStartMs':a,'narrationEndMs':b})
        for i in indices:
            row=boundaries[i];captions.append({'sceneId':s['id'],'text':proof['sentences'][i],'startMs':at+max(0,row['startMs']-a),'endMs':at+min(b,row['endMs'])-a})
        at+=b-a
    props={'project':p,'timeline':{'preview':False,'durationMs':at,'audioFile':'voiceover/final_voice.mp3','narrationSha256':proof['draftSha256'],'scenes':scenes,'captions':captions}}
    append_follow_ending(ep,props['timeline']);write(ep/'data/props.json',props);return props
def voice(ep,dry_run=False):
    p=prepared(ep)
    if not dry_run:check_lock(ep)
    r=runtime();profile=read(ROOT/'references/voice-profile.json');base=Path(profile['assetRoot'])
    for key in ('reference','transcript','instruction','audition','negative'):
        asset=profile['assets'][key];path=base/asset['path'];raw=path.read_bytes() if asset['hashMode']=='file' else path.read_text(encoding='utf-8').strip().encode('utf-8')
        if hashlib.sha256(raw).hexdigest()!=asset['sha256']:raise ValueError('Locked B-voice asset changed: '+key)
    asset=lambda key:base/profile['assets'][key]['path']
    model_speed=float(profile.get('inferenceSpeed',1.2));speed=float(profile.get('postprocessSpeed',1.0));gain=float(profile.get('defaultVolumeGain',1.5))
    if model_speed!=1.0 or speed!=1.0 or profile.get('speedMode')!='instruction':raise ValueError('video-v3 requires official native speed instruction / postprocess 1.0x')
    from tts_engine import validate_locked_parameters
    validate_locked_parameters(r,'video-v3',reference=asset('reference'),profile=profile)
    command=[r['ttsPython'],'-B','-u','-X','utf8',r['ttsGenerator'],'--preset','video-v3','--episode-dir',str(ep),'--model',r['ttsModel'],'--ref-audio',str(asset('reference'))]
    if dry_run:
        print(json.dumps({'status':'validated-no-synthesis','command':command,'speed':model_speed,'modelSpeed':model_speed,'postprocessSpeed':speed,'gain':gain,'seed':42},ensure_ascii=False,indent=2));return
    # This imports the isolated engine only; it never calls v2 episode selection/rendering.
    invoke(command,env=dict(os.environ,VOXCPM_TTS_CONFIG=r['ttsConfig']));manifest=read(ep/'input/tts_chunks.json');out=ep/'input/processed_voice_chunks';out.mkdir(parents=True,exist_ok=True)
    for c in manifest['chunks']:
        source=ep/'input/raw_voice_chunks'/(c['chunkId']+'.wav');target=out/(c['chunkId']+'.wav')
        from tts_engine import prepare_acronym_flow
        source,flow=prepare_acronym_flow(source,out/'.acronym-flow',r)
        bind={'sourceSha256':sha(source),'speed':speed,'modelSpeed':model_speed,'gain':gain,'policy':'native-model-speed-20261030'};record=target.with_suffix('.json')
        if target.exists() and record.exists() and read(record).get('inputs')==bind and read(record).get('outputSha256')==sha(target):continue
        invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-y','-i',source,'-af',f'loudnorm=I=-16:TP=-1.5:LRA=9,volume={gain},alimiter=limit=0.97:level=false','-c:a','pcm_s16le',target]);write(record,{'inputs':bind,'outputSha256':sha(target),'acronymFlow':flow})
    # Paths are passed as data to ffmpeg, never assembled into a shell command.
    concat=out/'concat.txt';concat.write_text('\n'.join("file '"+str(out/(c['chunkId']+'.wav')).replace('\\','/').replace("'","'\\''")+"'" for c in manifest['chunks']),encoding='utf-8')
    final=ep/'public/voiceover/final_voice.mp3';final.parent.mkdir(parents=True,exist_ok=True)
    invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',concat,'-c:a','libmp3lame','-q:a','2',final])
    invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-i',final,'-f','null','-'])
    write(ep/'data/audio_analysis.json',{'audioFile':str(final),'audioSha256':sha(final),'speed':model_speed,'modelSpeed':model_speed,'postprocessSpeed':speed,'effectiveSpeed':None,'speedMode':'instruction','speedTarget':profile['speedTarget'],'controlInstruction':profile['controlInstruction'],'speedRatioGuaranteed':False,'gain':gain,'seed':42,'engine':r['ttsEngine'],'automaticEmotion':False,'emotionMode':'speaker-reference','speechPrecision':'bf16','subjectiveListening':'not-performed-by-script','note':'Decode and alignment cannot certify naturalness or speaker identity; inspect actual voice in the normal internal review.'})
    # Use installed Whisper and its actual cached small model; no model download.
    model_dirs=sorted(Path(r['whisperModelRoot']).glob('models--Systran--faster-whisper-small/snapshots/*'))
    selected_model=Path(r['alignmentModel']) if r.get('alignmentModel') else (model_dirs[-1] if model_dirs else None)
    if selected_model is None or not all((selected_model/name).is_file() for name in ('model.bin','config.json','tokenizer.json')):raise ValueError('Selected cached alignment model is incomplete; do not download a replacement blindly')
    align=Path(r['alignmentRuntime'])
    env=dict(os.environ,PYTHONPATH=str(align)+os.pathsep+os.environ.get('PYTHONPATH',''))
    from tts_engine import gpu_stage
    with gpu_stage(r,'video-v3 alignment'):
        invoke([r['workflowPython'],r['aligner'],'--episode-dir',ep,'--model',selected_model],env=env)
    build(ep,p)
def create(args):
    date.fromisoformat(args.date[:10])
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:-(?:[2-9]|[1-9][0-9]+))?',args.date):raise ValueError('Use YYYY-MM-DD or YYYY-MM-DD-2')
    ep=local(ROOT,args.date)
    if ep.exists():raise ValueError('Episode already exists; resume it instead of replacing it')
    url=urlparse(args.repo);parts=url.path.strip('/').split('/')
    if url.hostname!='github.com' or len(parts)!=2:raise ValueError('Use the actual https://github.com/owner/repo URL')
    shutil.copytree(ROOT/'template',ep,ignore=shutil.ignore_patterns('data','output'))
    p=read(ep/'project.json')
    if args.repo.rstrip('/')!='https://github.com/morluto/rea':
        p.update(name=args.name or parts[1],tagline=args.tagline or '用几个字说明作用',openingDescription='用一句话说明实际作用',repoUrl=args.repo,owner=parts[0],repo=parts[1]);p['sources']=[];p['mechanism']={'nodes':[],'edges':[]}
        p['scenes']=[{'id':'intro','type':'intro','title':p['name'],'narration':'Github开源项目推荐，'+p['name']+'——'+p['tagline']+'，这是一个'+p['openingDescription']+'的开源项目。','previewDurationMs':8000,'sourceIds':[]}]
        # Keep unused template originals as references; the new scene plan has
        # no REA media binding and cannot validate until its real assets arrive.
        draft_path(ep).unlink(missing_ok=True)
    write(ep/'project.json',p);export_draft(ep,p);print('Created '+str(ep)+'. Acquire real repo evidence and author mechanism before preparation.')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['doctor','create','prepare','lock','voice','build','validate','test']);parser.add_argument('--episode',default='template');parser.add_argument('--date');parser.add_argument('--repo');parser.add_argument('--name');parser.add_argument('--tagline');parser.add_argument('--instruction');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    if args.action=='doctor':
        r=runtime();missing=[k for k in ('nodeExecutable','chromeExecutable','speakerEvaluationPython','speakerEvaluationModel','workflowPython','ffmpegExecutable','ffprobeExecutable','ttsPython','ttsModel','ttsGenerator','ttsConfig','ttsDoctor','ttsWebuiLauncher','alignmentModel','aligner') if not Path(r[k]).exists()]
        for path in ('node_modules/remotion/package.json','public/fonts/SmileySans-Oblique.woff2','public/fonts/NotoSansSC-VF.ttf','references/voice-profile.json','src/FollowEnding.tsx','src/SeriesBackground.tsx','public/branding/account-avatar.png','public/sounds/follow-dingdong.wav','references/follow-ending.md','references/capture-cleanliness.md','scripts/clean_production_cache.ps1'):
            if not (ROOT/path).is_file():missing.append(path)
        print(json.dumps({'project':str(ROOT),'status':'passed' if not missing else 'missing-dependencies','missing':missing},ensure_ascii=False,indent=2));return bool(missing)
    if args.action=='test':
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(str(ROOT/'scripts'),'test_*.py'))
        if result.wasSuccessful():invoke([runtime()['nodeExecutable'],'--test',ROOT/'scripts/test-image-transition.cjs',ROOT/'scripts/test-readme-intro.cjs'])
        return not result.wasSuccessful()
    if args.action=='create':create(args);return 0
    ep=episode(args.episode)
    if args.action=='lock':
        if not args.instruction or not args.instruction.strip():raise ValueError('Record the actual explicit user instruction confirming this latest draft, never invent one')
        prepared(ep);write(ep/'data/narration-lock.json',{'draftSha256':sha(draft_path(ep)),'instruction':args.instruction,'recordedAtUtc':now()});print('Bound latest draft to supplied user confirmation');return 0
    if args.action=='voice':voice(ep,args.dry_run);return 0
    p=prepared(ep) if args.action=='prepare' else current(ep);validate(p,ep/'public')
    if args.action=='build':build(ep,p)
    else:preview(ep,p)
    print(json.dumps({'status':'prepared-needs-visual-review','episode':str(ep),'scenes':len(p['scenes']),'examples':sum(s['type']=='example' for s in p['scenes'])},ensure_ascii=False))
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as error:raise SystemExit(str(error))
