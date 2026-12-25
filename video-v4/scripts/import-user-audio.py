"""Import a finished user voice without gain, speed changes, synthesis or ASR guesses."""
import argparse,copy,hashlib,importlib.util,json,os,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
import workflow as w
parser=argparse.ArgumentParser();parser.add_argument('--episode',required=True);parser.add_argument('--source',required=True);parser.add_argument('--authorization',required=True);args=parser.parse_args()
ep=w.episode(args.episode);p=w.read(ep/'lesson.json');w.validate(p);w.require_lock(p)
old_path=ep/'production.json'
if old_path.exists():
 old=w.read(old_path);key=old.get('audio',{}).get('sha256','unbound')[:16];history=ep/'history'/('before-audio-import-'+key)
 for file,target in [(old_path,history/'production.json')]+[(w.local(w.ROOT/'public',old['audio'][k]),history/Path(old['audio'][k]).name) for k in ('asset','alignmentFile') if old.get('audio',{}).get(k)]:
  if file.exists() and not target.exists():target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
src=Path(args.source).resolve()
if src.suffix.lower() not in ('.wav','.mp3','.m4a','.flac'):raise ValueError('Expected a local speech audio file')
digest=w.sha(src);dest=ep/'public/voiceover'/('user-'+digest[:16]+src.suffix.lower());dest.parent.mkdir(parents=True,exist_ok=True)
if src!=dest:shutil.copy2(src,dest)
if w.sha(dest)!=digest:raise ValueError('Imported bytes changed')
w.prepare(ep,p);r=w.runtime()
observation=ep/'data/alignment_observation.json';a=w.read(observation) if observation.exists() else {}
if a.get('audioSha256')!=digest:
 models=sorted(Path(r['whisperModelRoot']).glob('models--Systran--faster-whisper-small/snapshots/*'))
 if not models:raise ValueError('Cached ASR model missing')
 # The shared aligner always stores the actual observation, including on text mismatch.
 cmd=[r['workflowPython'],'-B',r['aligner'],'--episode-dir',str(ep),'--audio-file','voiceover/'+dest.name,'--boundary-file',dest.stem+'-boundaries.json','--model',str(models[-1])]
 completed=subprocess.run(cmd,env=dict(os.environ,PYTHONPATH=r['alignmentRuntime']+os.pathsep+os.environ.get('PYTHONPATH','')))
 a=w.read(observation)
 if a.get('audioSha256')!=digest:raise ValueError('ASR did not observe this imported audio')
sys.path.insert(0,str(Path(r['sharedAligner']).parent))
spec=importlib.util.spec_from_file_location('v4_audio_alignment',r['sharedAligner']);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
ref=w.normalized(''.join(b['text'] for b in p['narration']));quality=mod.assess_asr_quality(ref,a['asrText'])
if quality['status']!='passed':
 w.write(ep/'qa/user-audio-reference-mismatch.json',quality)
 raise ValueError('The current draft does not match the supplied finished speech. Inspect the saved ASR; do not synthesize over it.')
mapped,similarity=mod.align_reference(ref,a['asrText'],a['words'],.90)
rows=[];offset=0
for i,b in enumerate(p['narration']):
 n=len(w.normalized(b['text']));rows.append({'index':i,'startMs':mapped[offset][0],'endMs':mapped[offset+n-1][1],'alignmentConfidence':round(similarity,4)});offset+=n
bound=dest.with_name(dest.stem+'-boundaries.json')
payload={'version':3,'audioFile':'voiceover/'+dest.name,'audioSha256':digest,'method':'faster-whisper timestamped ASR plus exact user reference sequence alignment','model':a['model'],'referenceAsrSimilarity':round(similarity,4),'minimumSimilarity':.9,'referenceText':ref,'referenceCharTimings':[{'startMs':s,'endMs':e} for s,e in mapped],'sentences':rows,'asr':{'text':a['asrText'],'words':a['words']},'asrQuality':quality}
w.write(bound,payload)
duration=float(json.loads(subprocess.check_output([r['ffprobeExecutable'],'-v','quiet','-show_entries','format=duration','-of','json',dest],encoding='utf-8'))['format']['duration'])
p['audioInput']={'mode':'user-provided','asset':'voiceover/'+dest.name,'sourceSha256':digest,'gain':1,'speed':1,'authorization':args.authorization};w.write(ep/'lesson.json',p)
result=w.apply_alignment(p,payload,duration);public=w.ROOT/'public/episodes'/p['id']/'voiceover';public.mkdir(parents=True,exist_ok=True)
for f in (dest,bound):shutil.copy2(f,public/f.name)
result['audio']={'asset':f'episodes/{p["id"]}/voiceover/{dest.name}','sha256':digest,'alignmentFile':f'episodes/{p["id"]}/voiceover/{bound.name}','alignmentSha256':w.sha(bound)}
w.write(ep/'production.json',result);w.write(w.ROOT/'src/current-lesson.json',result)
w.write(ep/'data/voice-source.json',{'engine':'user-provided-minimax-audio','source':str(src),'audioSha256':digest,'sourceSha256':digest,'voiceLabel':'温暖闺蜜（用户成音）','synthesisInvoked':False,'speed':1.0,'gain':1.0,'originalBytesPreserved':True,'authorization':args.authorization,'importedAt':datetime.now(timezone.utc).isoformat()})
w.review_inputs(result);print(json.dumps({'status':'user-audio-imported-and-observed','duration':duration,'similarity':similarity,'captionCount':len(rows),'audioSha256':digest,'synthesisInvoked':False},ensure_ascii=False))
