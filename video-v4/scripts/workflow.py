"""video-v4: latest-script locks, local voice, observed timing and release checks.

The design JSON is the only narration source. Nothing here approves its own pixels,
subjective voice quality, factual claims, or a user decision.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,math,os,re,shutil,struct,subprocess,sys,unicodedata
from pathlib import Path
import topics,director
from studio_validation import validate_chat, validate_exchange

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_TEACHING_PROFILE='references/voice-profile-longcheng-v31-fixed-107.json'
COVER_SIZES={(1920,1080),(1440,1080),(1080,1440),(1080,1920)}
COVER_ONLY_INPUTS={'src/SeriesCover.tsx','src/current-cover.json'}
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def normalized(v):return ''.join(c for c in v.lower() if unicodedata.category(c).startswith(('L','N')))
def text_hash(p):return hashlib.sha256(''.join(x['text'] for x in p['narration']).encode()).hexdigest()
def local(base,relative):
    p=(Path(base)/relative).resolve();p.relative_to(Path(base).resolve());return p
def episode(v):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,70}',v):raise ValueError('Use an episode ID, e.g. 002-tokenization')
    return local(ROOT/'episodes',v)
def invoke(args,**kw):subprocess.run([str(x) for x in args],check=True,**kw)
def runtime():return read(ROOT/'runtime.paths.json')

def create_episode(ep, episode_id, title, pitch=None):
    if not re.fullmatch(r'\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*',episode_id):
        raise ValueError('Use an episode ID such as 002-tokenization')
    if not topics.valid_title(title):
        raise ValueError('Supply a short product name or 4–5 Chinese characters')
    ep.mkdir(parents=True,exist_ok=False)
    for folder in ('input','data','script','public','output/covers','qa','history'):
        (ep/folder).mkdir(parents=True)
    write(ep/'lesson.json',{
        'version':2,'stage':'desktop','direction':'cinema','closeUp':True,'id':episode_id,'title':title,'durationSeconds':180,
        'voiceRoute':'voxcpm2-local','voiceProfile':DEFAULT_TEACHING_PROFILE,
        'timingSource':'editorial-estimate','state':'outline',
        'scriptReview':{'required':True,'status':'draft','reviewedNarrationSha256':None,'confirmationEvidence':None},
        'learningGoal':'','misconception':'','audience':'第一次接触本题的观众','nextLesson':'',
        'teaching':{'subject':'','definition':'','mechanism':'','extension':'','outcome':''},
        'orders':[],'sources':[],'scenes':[],'narration':[],
        'motionPolicy':{'required':True,'reference':'references/continuous-teaching-motion.md',
                        'openingMustDemonstrate':True,'staticHoldReviewRequired':True},
    })
    write(ep/'data/shot-brief.json',director.brief(pitch or {'question':title}))
    if pitch:
        write(ep/'pitch.json',{k:v for k,v in pitch.items() if k not in ('resume','active','status')})

def start_episode(course, pitch):
    ep = episode(pitch['lessonId'])
    if pitch['resume']:
        if not (ep/'lesson.json').is_file():
            raise ValueError('Restore the registered lesson.json before resuming')
        course['activeTopic']=pitch['topicId']
    else:
        if not pitch['ready']:
            raise ValueError('Develop this knowledge entry into an independent pitch in curriculum/pitches.json first')
        topics.register(course,pitch['lessonId'],pitch['title'],pitch)
        create_episode(ep,pitch['lessonId'],pitch['title'],pitch)
    save_index(course)
    return ep

def save_index(course):
    target=ROOT/'curriculum/course.json'
    temp=target.with_suffix('.json.tmp')
    write(temp,course)
    temp.replace(target)

def write_episode_subtitles(ep, production):
    """Write an SRT from the actual narration intervals already checked for export."""
    def stamp(seconds):
        hours, remainder = divmod(round(seconds*1000), 3600000)
        minutes, remainder = divmod(remainder, 60000)
        seconds, millis = divmod(remainder, 1000)
        return f'{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}'

    path = ep/'output'/f"{production['title']}-字幕.srt"
    rows = [
        f"{i}\n{stamp(beat['start'])} --> {stamp(beat['end'])}\n{beat['text']}\n"
        for i,beat in enumerate(production['narration'],1)
    ]
    content = '\n'.join(rows)
    if not path.is_file() or path.read_text(encoding='utf-8-sig') != content:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(content,encoding='utf-8-sig')
    return path


def delivery_covers(ep, production):
    directory = ep/'output/covers'
    manifest = read(directory/'covers.json')
    if manifest['episode']!=production['id']:
        raise ValueError('Cover manifest belongs to a different episode')
    if len(manifest['files'])!=len(COVER_SIZES):
        raise ValueError('The delivery requires four individual cover PNGs')

    sizes = set()
    files = []
    for image in manifest['files']:
        name = image['file']
        if Path(name).name!=name or Path(name).suffix.lower()!='.png':
            raise ValueError('Cover entries must be standalone PNG filenames')
        file = local(directory,name)
        with file.open('rb') as handle:
            header = handle.read(24)
        if len(header)!=24 or header[:8]!=b'\x89PNG\r\n\x1a\n' or header[12:16]!=b'IHDR':
            raise ValueError('A listed cover is not a PNG: '+name)
        size = struct.unpack('>II',header[16:24])
        if size!=(image['width'],image['height']) or sha(file)!=image['sha256']:
            raise ValueError('Cover bytes or dimensions changed: '+name)
        sizes.add(size)
        files.append(f'covers/{name}')
    if sizes!=COVER_SIZES:
        raise ValueError('Cover set is missing a deliverable aspect ratio')
    return files


def record_episode_delivery(ep, production):
    review_inputs(production)
    require_motion_review(production,ep)
    output = ep/'output'
    manifest_file = output/'latest-production.json'
    manifest = read(manifest_file)
    check_file = local(ep,manifest['verificationFile'])
    verification = read(check_file)
    movie = local(output,manifest['file'])
    if (manifest.get('inputSignature') not in film_input_signatures(production,ep)
        or verification.get('currentInputSignature')!=manifest.get('inputSignature')
        or verification.get('fullFileDecode')!='passed'
        or verification.get('exportedSamplesInspected') is not True
        or sha(movie)!=verification.get('sha256')
        or manifest.get('sha256')!=verification.get('sha256')):
        raise ValueError('Inspect the current exported MP4 and record its results before delivery')
    covers = delivery_covers(ep,production)
    course_file = ROOT/'curriculum/course.json'
    course = read(course_file)
    entry = next((item for item in course['episodes'] if item['lessonId']==production['id']),None)
    if entry is None:
        raise ValueError('Missing production registration in curriculum/course.json')

    subtitle = write_episode_subtitles(ep,production)
    manifest.pop('coverArchive',None)
    manifest.update(
        status='complete-local-delivery',subtitleFile=subtitle.name,subtitleSha256=sha(subtitle),
        coverDirectory='covers',coverManifestFile='covers/covers.json',coverFiles=covers,
        sourceVoiceSha256=production['audio']['sha256'],
        alignmentSha256=production['audio']['alignmentSha256'],
    )
    entry.pop('coverArchive',None)
    entry.update(
        status='produced-for-user-review',productionComplete=True,
        videoFile=movie.relative_to(ROOT).as_posix(),
        subtitleFile=subtitle.relative_to(ROOT).as_posix(),
        coverDirectory=(output/'covers').relative_to(ROOT).as_posix(),
        deliveryManifest=manifest_file.relative_to(ROOT).as_posix(),
        qaFile=check_file.relative_to(ROOT).as_posix(),
        durationSeconds=manifest['durationSeconds'],
        videoSettings=dict(zip(('width','height'),manifest['dimensions']),fps=manifest['fps']),
    )
    if manifest.get('openingFile'):
        opening = local(output,manifest['openingFile'])
        if not opening.is_file():
            raise ValueError('The exported opening preview is missing')
        entry['openingFile'] = opening.relative_to(ROOT).as_posix()
    write(manifest_file,manifest)
    if course.get('activeTopic')==entry.get('topicId'):
        course.pop('activeTopic',None)
    save_index(course)
    print(json.dumps({
        'episode':production['id'],'output':str(output),'video':str(movie),
        'subtitles':str(subtitle),'covers':[str(output/f) for f in covers],
    },ensure_ascii=False,indent=2))

def teaching_review(p):
    """Show the actual explanation in reading order. Never mark writing as approved."""
    if p.get('version') != 2 and 'teaching' not in p:
        return ''
    markers=p.get('teaching')
    if not isinstance(markers,dict):
        raise ValueError('新稿缺少 lesson.teaching，见 references/narration-style.md')
    rows=p['narration']
    index={row['id']:i for i,row in enumerate(rows)}
    fields=('definition','mechanism','extension','outcome')
    for key in fields:
        if not isinstance(markers.get(key),str) or markers[key] not in index:
            raise ValueError(f'teaching.{key} 要指向本稿真实旁白 ID，见 references/narration-style.md')
    d,m,x,o=(index[markers[k]] for k in fields)
    if not d<m<x<o:
        raise ValueError('按旁白顺序标注是什么、正常原理、例子加深、由此得出的答案。')
    def lines(a,b):
        return ''.join(row['text'] for row in rows[a:b])
    name=markers.get('subject')
    if not isinstance(name,str) or not normalized(name) or normalized(name) not in normalized(lines(0,d+1)):
        raise ValueError('开场要说出 teaching.subject 里的主题短名，definition 指向解释完用途的那句。')
    head=lines(0,d+1)
    prompts=[]
    if rows[d]['end']>30:
        prompts.append('到开场约 30 秒仍未讲完它的用途，先检查能否把正常例子提前。')
    terms=list(dict.fromkeys(re.findall(r'[A-Za-z][A-Za-z0-9_.+-]*|\d{3,}',head)))
    if len(terms)>=4:
        prompts.append('开头有多处英文或数字（'+'、'.join(terms)+'）。逐个核对第一次听的人是否需要先听懂这些词。')
    parts=[('开场能听出它是哪类东西、帮谁做了什么吗？',0,d+1),
           ('正常情况下，谁拿到什么、根据什么做决定、结果怎样回来？',d+1,m+1),
           ('什么新问题值得往下讲？能用上面的原理预测结果吗？',x,o),
           ('结果怎样印证或修正预测？能解释到什么范围？',o,len(rows))]
    if x>m+1:
        parts.insert(2,('中间这段是不是后面例子所必需的？',m+1,x))
    sections=[f'## {title}\n\n{lines(start,end)}' for title,start,end in parts]
    return '\n\n'.join([f'# {name} 口播自查','只听旁白，从头读。下面按锚点摘出原句，需由编辑判断能否听懂。',
                        *prompts,*sections,'本稿 SHA256 '+text_hash(p)])+'\n'


def validate(p):
    if p.get('stage','classic') not in ('classic','desktop'):raise ValueError('Use desktop or classic stage')
    if not topics.valid_title(p.get('title')):raise ValueError('Use a short product name or 4–5 Chinese characters')
    if not p.get('learningGoal') or not p.get('misconception'):raise ValueError('Bind one learning goal and one misconception')
    if p.get('timingSource') not in ('editorial-estimate','audio-aligned'):raise ValueError('Declare observed or estimated timing honestly')
    if type(p.get('closeUp',False))!=bool or p.get('closeUp') and p.get('direction')!='cinema':raise ValueError('closeUp requires cinema direction')
    if 'direction' in p and p['direction']!='cinema':raise ValueError('Use cinema direction or omit for legacy layouts')
    sources={s['id'] for s in p['sources']}
    if not sources or any(not s.get('supports') or not s.get('checkedAt') or not s.get('url','').startswith('https://') for s in p['sources']):raise ValueError('Primary sources need exact URLs, supported claims and checked dates')
    scenes=p['scenes'];beats=p['narration'];duration=p['durationSeconds']
    if not scenes or not beats or not 60<=duration<=600:raise ValueError('Complete a coherent few-minute lesson before production')
    if len({s['id'] for s in scenes})!=len(scenes) or len({b['id'] for b in beats})!=len(beats):raise ValueError('Scene and beat IDs must be unique')
    for seq,label in [(scenes,'scenes'),(beats,'narration')]:
        at=0
        for x in seq:
            if not math.isfinite(x['start']) or not math.isfinite(x['end']) or x['start']<at-.025 or x['end']<=x['start'] or x['end']>duration+.025:raise ValueError('Invalid or overlapping '+label+' intervals')
            if label=='scenes' and abs(x['start']-at)>.025:raise ValueError('Scene timeline has an unexplained gap')
            at=x['end']
        if label=='scenes' and abs(at-duration)>.025:raise ValueError('Scene duration does not cover the lesson')
    scene_ids={s['id'] for s in scenes};beat_ids={b['id'] for b in beats}
    for s in scenes:
        if not s.get('purpose') or not s.get('visualChange') or not s.get('anchorText') or not set(s.get('sourceIds',[]))<=sources or not s.get('sourceIds'):raise ValueError('Every scene needs a causal visual change and actual claim sources')
        owned={b['id'] for b in beats if b['visualAnchor']==s['id']}
        cues=s.get('motionCues',[])
        if not owned or not cues or any(c['beatId'] not in owned for c in cues):raise ValueError('Motion cues must bind narration in the same scene')
        if any(c['at']<0 or (i and c['at']<=cues[i-1]['at']) for i,c in enumerate(cues)):raise ValueError('Design motion cues must progress monotonically')
        director.validate_shot(ROOT,s,{b['id']:b['start'] for b in beats},p['timingSource']=='audio-aligned',p.get('closeUp',False))
        if s.get('kind')=='mac-exchange':
            validate_exchange(s,{b['id']:b['start'] for b in beats},p['timingSource']=='audio-aligned')
        if s.get('kind')=='mac-chat':
            validate_chat(s,{b['id']:b['start'] for b in beats},p['timingSource']=='audio-aligned')
        mapping=s.get('motionMap',[])
        if any(i and (m['actual']<=mapping[i-1]['actual'] or m['design']<mapping[i-1]['design']) for i,m in enumerate(mapping)):raise ValueError('Actual motion mapping runs backwards')
    for b in beats:
        if not b.get('text','').strip() or len(b['text'])>44 or b['visualAnchor'] not in scene_ids:raise ValueError('Caption beat needs a short semantic phrase and an actual scene')
        owner=next(s for s in scenes if s['id']==b['visualAnchor'])
        if b['start']<owner['start']-.025 or b['end']>owner['end']+.025:raise ValueError('Narration falls outside its visual scene')
    if not beat_ids:raise ValueError('No actual narration')
    teaching_review(p)
    for o in p.get('orders',[]):
        if not isinstance(o['amount'],(int,float)) or not math.isfinite(o['amount']) or o['amount']<0:raise ValueError('Invalid synthetic order data')
    return p

def require_script_review(p):
    review=p.get('scriptReview',{})
    if review.get('required') and (review.get('status')!='confirmed' or review.get('reviewedNarrationSha256')!=text_hash(p) or not review.get('confirmationEvidence')):
        raise ValueError('Full narration must be presented for user revision and confirmed before synthesis; a general production request is not this confirmation')

def require_current_script(p,latest):
    if text_hash(p)!=text_hash(latest):raise ValueError('Production audio uses an earlier narration; wait for the current full-script review, then synthesize and align the confirmed text')
    require_lock(latest)

def require_lock(p):
    require_script_review(p)
    lock=p.get('approval',{})
    if lock.get('narrationSha256')!=text_hash(p) or not lock.get('authorizationNote'):raise ValueError('Latest narration is not bound to actual user confirmation; never synthesize an earlier draft')

def narration_chunks(p):
    """Caption boundaries are not breath boundaries: prefer complete sentences."""
    chunks=[];pending=[];indices=[]
    def flush():
        if pending:chunks.append({'chunkId':f'tts-{len(chunks)+1:02d}','text':''.join(pending),'displayText':''.join(pending),'sentenceIndexes':indices.copy(),'chapters':[p['narration'][indices[0]]['visualAnchor']]});pending.clear();indices.clear()
    for i,b in enumerate(p['narration']):
        boundary=bool(pending and re.search(r'[。！？!?][”’」』）)]?$',pending[-1]))
        if pending and (b['visualAnchor']!=p['narration'][indices[0]]['visualAnchor'] or (boundary and len(''.join(pending)+b['text'])>155)):flush()
        pending.append(b['text']);indices.append(i)
        if len(''.join(pending))>=155 and re.search(r'[。！？!?][”’」』）)]?$',b['text']):flush()
    flush()
    splits=set(p.get('voiceChunking',{}).get('breakBeforeBeatIds',[]))
    if not splits:return chunks
    repaired=[]
    for chunk in chunks:
        groups=[[]]
        for index in chunk['sentenceIndexes']:
            if groups[-1] and p['narration'][index]['id'] in splits:groups.append([])
            groups[-1].append(index)
        for j,group in enumerate(groups):
            text=''.join(p['narration'][i]['text'] for i in group)
            repaired.append({**chunk,'chunkId':chunk['chunkId']+(('-'+chr(97+j)) if len(groups)>1 else ''),'text':text,'displayText':text,'sentenceIndexes':group})
    # Legacy prefix isolation must not split words for the adopted native model.
    if load_voice_profile(p).get('engine')=='voxcpm2-local':return repaired
    isolated=[]
    for chunk in repaired:
        prefix=next((v for v in p.get('voiceChunking',{}).get('isolatePrefixes',[]) if chunk['text'].startswith(v) and len(v)<len(chunk['text'])),None)
        if not prefix:isolated.append(chunk);continue
        for suffix,text,start,end in [('lead',prefix,0,len(prefix)),('body',chunk['text'][len(prefix):],len(prefix),len(chunk['text']))]:
            isolated.append({**chunk,'chunkId':chunk['chunkId']+'-'+suffix,'text':text,'displayText':text,'parentChunkTextRange':[start,end],'partialCaptionCoverage':True})
    return isolated

def prepare(ep,p):
    validate(p)
    if p.get('voiceRoute')=='fish-teaching-115' and p.get('audioInput',{}).get('mode')!='user-provided':
        import teaching_voice
        write(ep/'input/fish-plan.json',dict(speed=teaching_voice.SPEED,route=teaching_voice.ROUTE,chunks=teaching_voice.plan(p)))
    profile=load_voice_profile(p);seed=profile.get('generation',{}).get('seed',451830)
    import explainer_voice
    if explainer_voice.selected(profile) and p.get('audioInput',{}).get('mode')!='user-provided':
        local_manifest=explainer_voice.manifest(p,profile)
    else:
        local_manifest={'version':1,'voiceId':profile['voiceId'],'ttsPreset':'video-v4','inferenceSpeed':1.0,'controlInstruction':profile['controlInstruction'],'seedBase':seed,'seedStrategy':'fixed','seedLock':seed,'seedOverrides':{},'chunks':narration_chunks(p)}
    write(ep/'input/tts_chunks.json',local_manifest)
    (ep/'script').mkdir(exist_ok=True)
    (ep/'script/content.py').write_text('NARRATION_SENTENCES = '+repr([b['text'] for b in p['narration']])+'\nALIGNMENT_MIN_SIMILARITY = 0.90\n',encoding='utf-8')
    write(ep/'data/prepared.json',{'narrationSha256':text_hash(p),'beatIds':[b['id'] for b in p['narration']]})
    if review:=teaching_review(p):
        (ep/'data/teaching-review.md').write_text(review,encoding='utf-8')
    (ep/'旁白初稿.md').write_text('# '+p['title']+'｜旁白预览\n\n此文件由 lesson.json 生成；唯一制作正文是 lesson.json 的 narration。改稿后先更新 JSON，再 prepare，禁止拿旧稿合成。\n\n'+'\n\n'.join(''.join(b['text'] for b in p['narration'] if b['visualAnchor']==s['id']) for s in p['scenes'])+'\n',encoding='utf-8')

def apply_alignment(p,a,duration):
    """Retiming uses observed sentence starts; decorative cues never force new cuts."""
    require_lock(p)
    if a.get('referenceText')!=normalized(''.join(b['text'] for b in p['narration'])):raise ValueError('Alignment belongs to a different narration')
    if a.get('referenceAsrSimilarity',0)<.90:raise ValueError('Real alignment similarity is below the threshold')
    rows=a.get('sentences',[])
    if len(rows)!=len(p['narration']):raise ValueError('Alignment must cover every current narration beat')
    last=-1
    for i,r in enumerate(rows):
        if r.get('index')!=i or r['startMs']<last or r['endMs']<=r['startMs'] or r['endMs']>duration*1000+50:raise ValueError('Invalid, unordered or out-of-audio observed boundaries')
        last=r['startMs']
    result=copy.deepcopy(p);oldscenes=copy.deepcopy(p['scenes']);bybeat={b['id']:i for i,b in enumerate(p['narration'])}
    for i,b in enumerate(result['narration']):
        start=rows[i]['startMs']/1000;end=min(rows[i]['endMs']/1000,rows[i+1]['startMs']/1000 if i+1<len(rows) else duration)
        if end<=start:raise ValueError('Adjacent beats have ambiguous shared ASR starts; resegment captions without changing the approved narration')
        b.update(start=start,end=end)
    for si,s in enumerate(result['scenes']):
        owned=[i for i,b in enumerate(p['narration']) if b['visualAnchor']==s['id']]
        first,last=owned[0],owned[-1];start=0 if si==0 else rows[first]['startMs']/1000
        end=rows[last+1]['startMs']/1000 if last+1<len(rows) else duration
        points=[{'actual':0,'design':0}]
        for cue in s['motionCues']:
            t=rows[bybeat[cue['beatId']]]['startMs']/1000-start
            if t>points[-1]['actual']+.001:points.append({'actual':t,'design':cue['at']})
        points.append({'actual':end-start,'design':oldscenes[si]['end']-oldscenes[si]['start']})
        s.update(start=start,end=end,motionMap=points)
    result.update(durationSeconds=duration,timingSource='audio-aligned',state='production-pending-review')
    result['timingNotes']='Caption ends are bounded by the next observed start and actual file end; no character-duration estimates are used.'
    return validate(result)

def load_voice_profile(p):
    # Unmarked historical lessons keep their original profile.
    name=p.get('voiceProfile','references/voice-profile.json')
    profile=read(local(ROOT,name))
    if name==DEFAULT_TEACHING_PROFILE:
        import longcheng_take
        if profile['voiceId']!=longcheng_take.VOICE_ID or p.get('voiceRoute','voxcpm2-local')!='voxcpm2-local':
            raise ValueError('Longcheng requires the selected voice and voxcpm2-local route')
    return profile

def voice_plan(p):
    profile=load_voice_profile(p);r=runtime();base=Path(profile['assetRoot'])
    def asset(key):
        a=profile['assets'][key];file=local(base,a['path']);data=file.read_bytes() if a['hashMode']=='file' else file.read_text(encoding='utf-8').strip().encode()
        if hashlib.sha256(data).hexdigest()!=a['sha256']:raise ValueError('Voice asset changed: '+key)
        return file
    reference=asset('reference')
    from tts_engine import validate_locked_parameters
    validate_locked_parameters(r,'video-v4',reference=reference,profile=profile)
    # Keep source transcript/instructions as provenance; GPT-SoVITS uses the registered audio/transcript prompt.
    asset('transcript');asset('instruction')
    args=[r['ttsPython'],'-B','-u','-X','utf8',r['ttsGenerator'],'--preset','video-v4','--model',r['ttsModel'],'--ref-audio',reference]
    return profile,args


def voice(ep,p,dry=False):
    if p.get('audioInput',{}).get('mode')=='user-provided':
        # A supplied finished voice takes priority over the project's default engine.
        if dry:print('User audio selected; no speech synthesis or processing will run.');return
        return align(ep,p)
    fallback=None
    route=p.get('voiceRoute','voxcpm2-local')
    if route not in ('fish-teaching-115','voxcpm2-local'):
        raise ValueError('Unknown voiceRoute')
    if route=='fish-teaching-115':
        import teaching_voice
        if dry:
            print(json.dumps(dict(mode='dry-run',route=route,speed=teaching_voice.SPEED,
                groups=len(teaching_voice.plan(p)),voiceId=load_voice_profile(p)['voiceId']),ensure_ascii=False))
            return
        require_lock(p)
        prepare(ep,p)
        fallback=teaching_voice.run(ep,p,load_voice_profile(p),runtime(),write,sha)
        if fallback is None:return align(ep,p)
        print('WARNING: Fish unavailable. Using local VoxCPM2 for the whole lesson:',fallback,flush=True)
    import explainer_voice
    profile=load_voice_profile(p)
    if explainer_voice.selected(profile):
        if dry:
            manifest=explainer_voice.manifest(p,profile)
            print(json.dumps(dict(mode='dry-run',route='voxcpm2-local',voiceId=profile['voiceId'],
                preset=manifest['ttsPreset'],groups=len(manifest['chunks']),
                referenceSpeed=profile.get('referenceSpeed',1.0),postprocessSpeed=1.0)))
            return
        require_lock(p)
        if fallback is None:prepare(ep,p)
        explainer_voice.run(ep,p,profile,runtime(),write,fallback)
        return align(ep,p)
    prepare(ep,p);r=runtime();profile,args=voice_plan(p)
    model_speed=float(profile.get('inferenceSpeed',profile.get('defaultSpeed',1.1)));speed=float(profile.get('postprocessSpeed',1.0));gain=float(profile.get('defaultVolumeGain',1.5))
    if model_speed!=1.0 or speed!=1.0 or profile.get('speedMode')!='instruction':raise ValueError('video-v4 requires official native speed instruction / postprocess 1.0x')
    if not .5<=speed<=2 or not .1<=gain<=5:raise ValueError('Voice speed/gain outside supported range')
    cmd=args+['--episode-dir',ep]
    if dry:
        print(json.dumps({'mode':'validated-local-voice-only-no-synthesis','voiceId':profile['voiceId'],'speed':model_speed,'modelSpeed':model_speed,'postprocessSpeed':speed,'gain':gain,'narrationSha256':text_hash(p),'command':[str(x) for x in cmd]},ensure_ascii=False,indent=2));return
    require_lock(p);invoke(cmd,env=dict(os.environ,VOXCPM_TTS_CONFIG=r['ttsConfig']))
    chunks=read(ep/'input/tts_chunks.json')['chunks'];out=ep/'input/processed_voice_chunks';out.mkdir(parents=True,exist_ok=True)
    for c in chunks:
        src=ep/'input/raw_voice_chunks'/(c['chunkId']+'.wav');dst=out/src.name;record=dst.with_suffix('.json');bind={'sourceSha256':sha(src),'speed':speed,'modelSpeed':model_speed,'gain':gain,'voiceId':profile['voiceId']}
        from tts_engine import prepare_acronym_flow
        src,flow=prepare_acronym_flow(src,out/'.acronym-flow',r);bind['processingInputSha256']=sha(src)
        if dst.exists() and record.exists() and read(record).get('inputs')==bind and read(record).get('outputSha256')==sha(dst):continue
        invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-y','-i',src,'-af',f'loudnorm=I=-16:TP=-1.5:LRA=9,volume={gain},alimiter=limit=0.97:level=false','-ar','24000','-c:a','pcm_s16le',dst]);write(record,{'inputs':bind,'outputSha256':sha(dst),'acronymFlow':flow})
    concat=out/'concat.txt';concat.write_text('\n'.join("file '"+str(out/(c['chunkId']+'.wav')).replace('\\','/').replace("'","'\\''")+"'" for c in chunks),encoding='utf-8')
    audio=ep/'public/voiceover/final_voice.mp3';audio.parent.mkdir(parents=True,exist_ok=True)
    invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',concat,'-c:a','libmp3lame','-q:a','2',audio])
    invoke([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-i',audio,'-f','null','-'])
    write(ep/'data/voice-source.json',{'voiceId':profile['voiceId'],'profileSha256':sha(local(ROOT,p.get('voiceProfile','references/voice-profile.json'))),'audioSha256':sha(audio),'engine':r['ttsEngine'],'fallbackReason':fallback,'automaticEmotion':False,'emotionMode':'speaker-reference','speechPrecision':'bf16','cloudSynthesis':False,'speed':model_speed,'modelSpeed':model_speed,'postprocessSpeed':speed,'effectiveSpeed':None,'speedMode':'instruction','speedTarget':profile['speedTarget'],'controlInstruction':profile['controlInstruction'],'speedRatioGuaranteed':False,'gain':gain})
    align(ep,p)


def align(ep,p):
    if p.get('audioInput',{}).get('mode')=='user-provided':
        a=p['audioInput'];source=local(ep/'public',a['asset'])
        if sha(source)!=a['sourceSha256']:raise ValueError('User-provided audio changed')
        return invoke([runtime()['workflowPython'],'-B',ROOT/'scripts/import-user-audio.py','--episode',p['id'],'--source',source,'--authorization',a.get('authorization','User selected this finished audio for the current episode')])
    require_lock(p);prepare(ep,p);r=runtime();models=sorted(Path(r['whisperModelRoot']).glob('models--Systran--faster-whisper-small/snapshots/*'))
    if not models:raise ValueError('Cached alignment model missing; do not download a replacement blindly')
    env=dict(os.environ,PYTHONPATH=str(r['alignmentRuntime'])+os.pathsep+os.environ.get('PYTHONPATH',''))
    from tts_engine import gpu_stage
    with gpu_stage(r,'video-v4 alignment'):
        invoke([r['workflowPython'],r['aligner'],'--episode-dir',ep,'--model',models[-1]],env=env)
    audio=ep/'public/voiceover/final_voice.mp3';bound=ep/'public/voiceover/final_voice-boundaries.json';a=read(bound)
    if a.get('audioSha256','').lower()!=sha(audio):raise ValueError('Audio hash differs from actual alignment')
    duration=float(json.loads(subprocess.check_output([r['ffprobeExecutable'],'-v','quiet','-show_entries','format=duration','-of','json',audio],encoding='utf-8'))['format']['duration'])
    result=apply_alignment(p,a,duration);dest=ROOT/'public/episodes'/p['id']/'voiceover';dest.mkdir(parents=True,exist_ok=True)
    for src in (audio,bound):shutil.copy2(src,dest/src.name)
    result['audio']={'asset':f'episodes/{p["id"]}/voiceover/final_voice.mp3','sha256':sha(audio),'alignmentFile':f'episodes/{p["id"]}/voiceover/{bound.name}','alignmentSha256':sha(bound)}
    write(ep/'production.json',result);write(ROOT/'src/current-lesson.json',result)

def signature(p):
    h=hashlib.sha256(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    course_file=ROOT/'curriculum/course.json'
    episodes=read(course_file)['episodes'] if course_file.is_file() else []
    profile_file=ROOT/'src/series-profile.json'
    profile=read(profile_file) if profile_file.is_file() else {}
    episode_meta=next((entry for entry in episodes if entry['lessonId']==p.get('id')),{})
    preset=episode_meta.get('asciiMotion')
    motion=preset if preset in ('reference2','seekbuddy') else profile.get('asciiMotion','reference2')
    for folder in ('src','public/fonts'):
        for f in sorted((ROOT/folder).rglob('*')):
            name=f.relative_to(ROOT).as_posix()
            if motion!='seekbuddy' and name in ('src/design-study/SeekBuddyAscii.tsx','src/design-study/ascii-seekbuddy-field.json'):
                continue
            if name not in COVER_ONLY_INPUTS and f.is_file() and f.suffix in ('.ts','.tsx','.json','.svg','.css','.ttf','.woff','.woff2'):
                h.update(name.encode())
                h.update(f.read_bytes())
    if course_file.is_file():
        # Delivery paths/status do not alter pixels. Identity changes do.
        identities=[{k:e.get(k) for k in ('number','lessonId','title','module')} for e in episodes if e['lessonId']==p.get('id')]
        h.update(json.dumps(identities,ensure_ascii=False,sort_keys=True).encode())
    for f in sorted({f for s in p.get('scenes',[]) for f in director.assets(ROOT,s,p.get('closeUp',False))}):
        h.update(f.relative_to(ROOT.resolve()).as_posix().encode())
        h.update(f.read_bytes())
    if p.get('stage')=='desktop':return h.hexdigest()
    background_name='ascii-seekbuddy-density.bin' if motion=='seekbuddy' else 'ascii-reference-density.bin'
    background=ROOT/'public/design-study'/background_name
    if background.is_file():h.update(background.read_bytes())
    return h.hexdigest()

def film_input_signatures(p,ep):
    """Accept earlier receipts for an explicitly verified equivalent film."""
    current=signature(p)
    migration_file=ep/'qa/film-input-signature-migration.json'
    if migration_file.is_file():
        migration=read(migration_file)
        equivalent={migration['filmOnly'],*(item['fingerprint'] for item in migration.get('equivalentFilmSignatures',[]))}
        if migration.get('episode')==p.get('id') and current in equivalent:
            return {*equivalent,migration['legacy']}
    return {current}

def review_inputs(p):
    validate(p);require_lock(p)
    if p['timingSource']!='audio-aligned':raise ValueError('Design timing cannot be exported as an audio-aligned release')
    require_current_script(p,read(episode(p['id'])/'lesson.json'))
    a=p.get('audio',{})
    for key,digest in [('asset','sha256'),('alignmentFile','alignmentSha256')]:
        f=local(ROOT/'public',a.get(key,''))
        if not f.is_file() or sha(f)!=a.get(digest):raise ValueError('Actual audio/alignment changed or is missing')
    bound=read(local(ROOT/'public',a['alignmentFile']))
    if bound.get('audioSha256','').lower()!=a['sha256'] or bound.get('referenceText')!=normalized(''.join(b['text'] for b in p['narration'])):raise ValueError('Audio, confirmed narration and observed alignment are not bound together')
    return True

def release(p,ep):
    review_inputs(p)
    require_motion_review(p,ep)
    proof=read(ep/'release-review.json')
    if proof.get('inputSignature') not in film_input_signatures(p,ep) or not all(proof.get(k) is True for k in ('factualReview','layoutReview','motionReview','audioReview')) or not proof.get('evidenceFiles'):raise ValueError('Actual current-version fact, layout, motion and audio review is incomplete')
    for evidence in proof['evidenceFiles']:
        if not local(ep,evidence).is_file():raise ValueError('Review evidence file missing')
    return True

def require_motion_review(p,ep):
    """The rendered proof and observations must belong to this exact visual revision."""
    if not p.get('motionPolicy',{}).get('required',p.get('id')!='001-who-acts'):return
    proof=read(ep/'qa/motion-review.json')
    signatures=film_input_signatures(p,ep)
    if proof.get('inputSignature') not in signatures or proof.get('status')!='passed':raise ValueError('Current animation review is missing or stale; render and inspect continuous motion before exporting')
    plan=read(ep/'motion-plan.json')
    if plan.get('narrationSha256')!=text_hash(p) or proof.get('planSha256')!=sha(ep/'motion-plan.json'):raise ValueError('The animation plan belongs to a different script or review')
    if [s.get('id') for s in plan.get('scenes',[])]!=[s['id'] for s in p['scenes']]:raise ValueError('Motion plan must cover the actual episode in order')
    if len(proof.get('sceneObservations',[]))!=len(p['scenes']):raise ValueError('Review actual changes in each scene, including the opening')
    source=read(ep/'qa/motion-proof/source.json')
    if source.get('inputSignature') not in signatures:raise ValueError('Continuous proof was rendered from an older visual revision')
    diagnostic=read(ep/'qa/motion-proof/hold-analysis.json')
    if sha(local(ep,'qa/motion-proof/continuous-5fps.mp4'))!=diagnostic.get('videoSha256'):raise ValueError('Motion diagnostic belongs to a different movie')
    if p.get('direction')=='cinema':director.review(proof,diagnostic)
    resolved={(v.get('start'),v.get('end')) for v in proof.get('holdResolutions',[]) if v.get('reason')}
    if any((v['start'],v['end']) not in resolved for v in diagnostic.get('longHolds',[])):raise ValueError('Inspect and resolve each long static hold before export')
    for f in proof.get('evidenceFiles',[]):
        if not local(ep,f).is_file():raise ValueError('Motion review evidence missing')
    if not proof.get('evidenceFiles') or not proof.get('continuousSampleInspected'):raise ValueError('Static pictures alone do not establish animation quality')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['direct','next','topics','start','create','check','prepare','lock','sync','voice','align','validate-release','validate-review','validate-motion','deliver']);parser.add_argument('--topic');parser.add_argument('--idea');parser.add_argument('--all',action='store_true');parser.add_argument('--episode');parser.add_argument('--title');parser.add_argument('--note');parser.add_argument('--reviewed-sha256');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    if args.idea is not None and (args.action not in ('next','start') or not args.topic or not args.title or not args.idea.strip()):
        parser.error('For a custom idea supply next/start --idea "用户原题" --topic unique-slug --title 主题短名')
    if args.all and args.action!='topics':parser.error('--all is for topics')
    if args.topic and args.action not in ('next','start'):parser.error('--topic is for next/start')
    if args.action in ('next','topics','start'):
        if args.episode or (args.title and not args.idea):parser.error('Use --topic for next/start, or create --episode ... --title ...')
        course=read(ROOT/'curriculum/course.json')
        pool=topics.catalog(ROOT)
        if args.idea:
            topics.propose(course,pool,args.topic,args.title,args.idea)
        options=topics.choices(course,pool)
        if args.action=='topics':
            rows=[{k:p[k] for k in ('topicId','question','score','ready','status','active')} for p in options if args.all or p['ready'] or p['resume']]
            print(json.dumps(rows,ensure_ascii=False,indent=2))
            return
        target=topics.choose(options,args.topic)
        if not target:
            if args.action=='start':raise ValueError('Develop another independent pitch first')
            print(json.dumps({'nextEpisode':None,'nextAction':'Add a pitch to curriculum/pitches.json'}))
            return
        if target.get('resume'):
            saved=episode(target['lessonId'])/'pitch.json'
            if saved.is_file():
                pitch=read(saved)
                if pitch.get('topicId')==target['topicId']:
                    for key in ('userIdea','origin','ready','question','firstFrame','experiment','takeaway','viewerTest','visual'):
                        if pitch.get(key):target[key]=pitch[key]
        if args.action=='start':
            ep=start_episode(course,target)
            print(('Resumed ' if target['resume'] else 'Created ')+str(ep))
        print(json.dumps({'nextEpisode':target,'shotBrief':director.brief(target),'entrypoint':str(ROOT/'START-HERE.md'),
            'nextAction':('先读 shotBrief.teaching。按用户原题写清是什么、怎么工作、例子怎样加深。核验后 prepare，读审稿摘录再交完整旁白。' if args.action=='start' else
                          ('./scripts/run.ps1 start --topic '+target['topicId']+(' --title '+args.title+' --idea "'+args.idea+'"' if args.idea else '') if target['ready'] or target['resume'] else '先补齐 curriculum/pitches.json 的独立策划卡。'))},ensure_ascii=False,indent=2))
        return
    if not args.episode:
        if args.action!='check':
            parser.error('Specify --episode from curriculum/course.json')
        args.episode=read(ROOT/'src/current-lesson.json')['id']
    ep=episode(args.episode)
    if args.action=='create':
        if ep.exists():raise ValueError('Episode already exists; resume it')
        course=read(ROOT/'curriculum/course.json')
        if not re.fullmatch(r'\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*',args.episode):
            raise ValueError('Use NNN-slug')
        pitch=topics.catalog(ROOT).get(args.episode[4:])
        topics.register(course,args.episode,args.title,pitch)
        create_episode(ep,args.episode,args.title,pitch)
        save_index(course)
        print(f'Created {ep}. Fill lesson.json with the complete draft before production.')
        return
    if args.action=='direct':
        p=read(ep/'lesson.json')
        out=ep/'data/shot-options.json'
        write(out,director.outline(p))
        print(out)
        return
    p=read(ep/('production.json' if args.action in ('validate-release','validate-review','validate-motion','deliver') else 'lesson.json'))
    validate(p)
    if args.action=='check':print(json.dumps({'status':'structure-valid-not-release-approved','narrationSha256':text_hash(p),'inputSignature':signature(p),'timing':p['timingSource'],'scenes':len(p['scenes'])},ensure_ascii=False,indent=2))
    elif args.action=='prepare':
        prepare(ep,p)
        if 'teaching' in p:
            print((ep/'data/teaching-review.md').read_text(encoding='utf-8'))
    elif args.action=='lock':
        if not args.note:raise ValueError('Record actual user approval evidence; this command does not grant authorization')
        if p.get('scriptReview',{}).get('required'):
            if args.reviewed_sha256!=text_hash(p):raise ValueError('Supply --reviewed-sha256 for the full narration actually confirmed by the user; this flag does not create approval')
            p['scriptReview'].update(status='confirmed',reviewedNarrationSha256=text_hash(p),confirmationEvidence=args.note)
        p['approval']={'narrationSha256':text_hash(p),'authorizationNote':args.note};write(ep/'lesson.json',p);prepare(ep,p)
    elif args.action=='sync':write(ROOT/'src/current-lesson.json',p)
    elif args.action=='voice':voice(ep,p,args.dry_run)
    elif args.action=='align':align(ep,p)
    elif args.action=='validate-release':release(p,ep);print('Current release inputs and recorded review validated')
    elif args.action=='validate-review':review_inputs(p);print('Actual text/audio/alignment verified for user review; this is not final publication approval')
    elif args.action=='validate-motion':require_motion_review(p,ep);print('Current continuous animation review verified')
    elif args.action=='deliver':record_episode_delivery(ep,p)

if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,KeyError) as e:print(str(e),file=sys.stderr);sys.exit(1)
