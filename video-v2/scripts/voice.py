from pathlib import Path
import os,sys,json,hashlib,re,subprocess,difflib
import podcast_take as take
from podcast_reading import paragraph_breaks
from prepare_tts_chunks import pack
from spoken_aliases import spoken_sentences,SPOKEN_METRICS_A,SPOKEN_METRICS_B
from process_voiceover import final_audio_filter
from align_voiceover import normalized,normalized_with_spans,transcribe,align_reference,assess_asr_quality
from alignment_integrity import unsupported_phrases
root=Path(__file__).resolve().parents[1]
os.chdir(root)
home=(root/('tests' if '--test' in sys.argv else os.environ.get('VIDEO_V2_HOME','.'))).resolve()
if home!=root and home!=root/'tests' and home.parent!=root/'episodes':raise ValueError('Invalid episode')
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,obj):
 tmp=p.with_suffix('.tmp')
 tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
 tmp.replace(p)
def key(obj):return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
runtime=read(root/'runtime.paths.json')
cache=root/'work/cache'
cache.mkdir(exist_ok=True,parents=True)
for item in ['TEMP','TMP','TMPDIR','HF_HOME','MPLCONFIGDIR','NUMBA_CACHE_DIR','TORCH_HOME','CUDA_CACHE_PATH','XDG_CACHE_HOME']:
 os.environ[item]=str(cache)
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
inp=home/'input'
raw=(inp/'script.txt').read_text('utf-8-sig').strip()
if not raw or not normalized(raw):raise ValueError('请先放入完整口播 input/script.txt')
lines=[line.strip() for line in re.split(r'(?<=[。！？!?；])|\n+',raw) if line.strip()]
lines2=[]
for line in lines:
 while len(line)>240:
  cut=max(line.rfind(x,0,240) for x in '，、：, ')+1
  if not cut:raise ValueError('长句请在自然停顿处换行')
  lines2.append(line[:cut]);line=line[cut:]
 lines2.append(line)
# Preserve a previous production's selected route. Never inspect other episodes.
latest=take.LOCAL_PRESETS[-1]
current=home/'work/current.json'
upgrade='--upgrade-voice' in sys.argv
voiceOverride=next((inp/('voice'+s) for s in ['.wav','.mp3'] if (inp/('voice'+s)).is_file()),None)
prior_dir=None
prior_preset=None
previous={}
same=False
if current.is_file():
 prior=read(current)
 prior_dir=home/'work'/prior['folder']
 if prior_dir.resolve().parent!=(home/'work').resolve():raise ValueError("Invalid previous take")
 if (prior_dir/'voice.json').exists():
  previous=read(prior_dir/'voice.json')
  prior_preset=previous.get('preset')
  if (prior_dir/'alignment.json').exists():
   previous_alignment=read(prior_dir/'alignment.json')
   same=previous_alignment['text']==raw
  if home==root and not same:prior_preset=None
external=bool(voiceOverride)
target=take.settings(runtime,latest)
available=bool(prior_preset and prior_preset!='user' and not external and
               (prior_preset!=latest or previous.get('settings')!=target))
def status(active,pending):
 state=dict(current=active,latest=latest,upgradeAvailable=pending,external=external,
            latestSettings=key(target)[:16],currentSettings=key(previous.get('settings'))[:16] if previous.get('settings') else None)
 write(home/'qa/voice-status.json',state)
 print('VOICE',active,'/ latest',latest,('可升级，沿用旧版。主动升级用 --upgrade-voice --check' if pending else '外部原声' if external else ''))
if upgrade and available:print('VOICE UPGRADE',prior_preset,'->',latest)
else:status('user' if external else prior_preset or latest,available)
if '--voice-status' in sys.argv:sys.exit(0)
if upgrade and external:raise ValueError('已提供外部原声，禁止覆盖。请先确认是否移除本期 voice 文件')
if available and not upgrade and same:
 audio=prior_dir/'voice.mp3'
 if audio.is_file() and previous.get('sha')==previous_alignment.get('voiceHash')==take.digest(audio):
  print('保留已对齐的原配音',audio)
  sys.exit(0)
 raise ValueError('原配音或对齐记录不完整，请修复或主动升级')
preset=latest if upgrade or external or prior_preset in (None,'user') else prior_preset
if preset not in take.LOCAL_PRESETS or (available and not upgrade and previous.get('settings')!=take.settings(runtime,preset)):
 raise ValueError('旧版参数发生变化，请明确使用 --upgrade-voice 或恢复该版本')
podcast=preset==take.MAGIC_B
tts=spoken_sentences(lines2,[],policy=SPOKEN_METRICS_B if podcast else SPOKEN_METRICS_A)
if any(len(z)>360 for z in tts):raise ValueError('单句朗读超过 360 字')
breaks=paragraph_breaks(lines2) if podcast else set()
if podcast:
 offset=0
 for line_no,line in enumerate(lines2):
  start=raw.index(line,offset)
  if line_no and '\n' in raw[offset:start]:breaks.add(line_no)
  offset=start+len(line)
chunks=pack(lines2,tts,260,360,breaks,continuous=True,syllable_limit=130 if podcast else 360)
if podcast:
 for i,c in enumerate(chunks):c['boundaryMs']=take.boundary(i,len(chunks))
settings=take.settings(runtime,preset)
fingerprint=key([raw,tts,settings,take.digest(voiceOverride) if voiceOverride else '', chunks if podcast else 'magic-a-native-v1'])
work=home/'work'/fingerprint[:16];work.mkdir(parents=True,exist_ok=True)
write(work/'tts_chunks.json',chunks)
write(work/'directions.json',dict(narrationSha256=hashlib.sha256(raw.encode()).hexdigest(),preset=preset,sentences=[]))
files=[];jobs=[]
if voiceOverride:files=[voiceOverride]
else:
 for c in chunks:
  path=work/(c['chunkId']+'.wav'); files.append(path)
  if path.exists() and path.with_suffix('.json').exists():
   rec=read(path.with_suffix('.json'))
   if rec.get('boundaryMs')==c.get('boundaryMs') and rec['settings']==settings and rec['parameters']['text']==c['text'] and rec['outputSha256']==take.digest(path):continue
  jobs.append(dict(chunkId=c['chunkId'],text=c['text'],output=str(path),boundaryMs=c.get('boundaryMs')))
 if jobs:
  # Reuse a matching take from this workspace if only the downstream encoder changed.
  for c in jobs[:]:
   for record in work.parent.glob('*/tts-*.json'):
    r=read(record)
    wav=record.with_suffix('.wav')
    if r.get('boundaryMs')==c.get('boundaryMs') and r.get('parameters',{}).get('text')==c['text'] and r.get('settings')==settings and wav.is_file() and r.get('outputSha256')==take.digest(wav):
     import shutil
     target=Path(c['output'])
     if wav!=target:
      shutil.copyfile(wav,target);shutil.copyfile(record,target.with_suffix('.json'))
     jobs.remove(c);break
 if jobs:take.run(runtime,preset,work,jobs)
mp3=work/'voice.mp3'
receipt=work/'voice.json'
sources=[take.digest(f) for f in files]
if jobs or not mp3.exists() or not receipt.exists() or read(receipt).get('encoder')!='128k' or read(receipt)['sources']!=sources or read(receipt)['sha']!=take.digest(mp3):
 args=['ffmpeg','-v','error','-y']
 for file in files:args.extend(['-i',str(file)])
 filt=''.join('[%d:a]'%i for i in range(len(files)))+'concat=n=%s:v=0:a=1,'%len(files)+final_audio_filter(-16,-1.5,1.5)
 subprocess.run(args+['-filter_complex',filt,'-ar','48000','-c:a','libmp3lame','-b:a','128k',str(mp3)],check=True)
 write(receipt,dict(sha=take.digest(mp3),encoder='128k',sources=sources,preset='user' if voiceOverride else preset,settings=settings if not voiceOverride else None))
aligned=work/'alignment.json'
if not aligned.exists() or read(aligned)['voiceHash']!=take.digest(mp3):
 sys.path.insert(0,runtime['alignmentRuntime'])
 from faster_whisper import WhisperModel
 modelDir=next((Path(runtime['whisperModelRoot'])/'models--Systran--faster-whisper-small/snapshots').glob('*/model.bin')).parent
 model=WhisperModel(str(modelDir),device='cpu',compute_type='int8',local_files_only=True,cpu_threads=5)
 text,chars,words=transcribe(model,mp3)
 ref=normalized(''.join(tts))
 missing=unsupported_phrases(ref,text)
 if missing:
  alt=transcribe(model,mp3,carry_context=True)
  if len(unsupported_phrases(ref,alt[0]))<len(missing):text,chars,words=alt
 write(work/'asr.json',dict(text=text,words=words,reference=ref,missing=unsupported_phrases(ref,text),quality=assess_asr_quality(ref,text)))
 mapped,ratio=align_reference(ref,text,chars,.8)
 display,spans=normalized_with_spans(raw)
 stamps=[None]*len(raw)
 for tag,i,j,a,b in difflib.SequenceMatcher(None,display,ref,autojunk=False).get_opcodes():
  for idx in range(i,j):
   k=min(len(mapped)-1,a+int((idx-i)*(b-a)/max(1,j-i)))
   start,end=spans[idx]
   for x in range(start,end):
    if stamps[x]==None:stamps[x]=mapped[k][0]
 write(aligned,dict(text=raw,voiceHash=take.digest(mp3),similarity=ratio,ms=stamps,words=words,asr=text))
write(home/'work/current.json',dict(folder=work.name,hash=fingerprint))
previous=read(receipt)
status(previous['preset'],not external and previous['settings']!=target)
print('VOICE READY',work,read(aligned)['similarity'])
