"""Verify the actual landscape film and mux unchanged user speech at unity gain."""
import argparse,json,math,os,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import workflow as w

pa=argparse.ArgumentParser()
pa.add_argument('--episode',required=True)
pa.add_argument('--output-name')
pa.add_argument('--render-receipt',help='Read a staged render receipt within the episode')
args=pa.parse_args()
ep=w.episode(args.episode);p=w.read(ep/'production.json');w.review_inputs(p);w.require_motion_review(p,ep)
r=w.runtime();profile=w.read(w.ROOT/'src/series-profile.json');out=ep/'output'
receipt=w.local(ep,args.render_receipt) if args.render_receipt else out/'latest-review.json'
meta=w.read(receipt);raw=w.local(out,meta['file'])
qa=ep/'qa/export-landscape';qa.mkdir(parents=True,exist_ok=True)
audio=w.local(w.ROOT/'public',p['audio']['asset']);signature=w.signature(p)
if meta.get('inputSignature') not in w.film_input_signatures(p,ep):raise ValueError('Render receipt does not match the current composition')
if w.sha(audio)!=p['audio']['sha256']:raise ValueError('Supplied voice changed')
name=args.output_name or raw.name
if Path(name).name!=name or not name.endswith('.mp4'):raise ValueError('Use one local MP4 filename')
dest=out/name;temporary=out/(dest.stem+'.unity-voice.tmp.mp4')
def video_hash(f):
 return subprocess.check_output([r['ffmpegExecutable'],'-v','error','-i',str(f),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip()
picture_hash=video_hash(raw)
has_foley=any((s.get('shot') or {}).get('sound') for s in p.get('scenes',[]))
if has_foley:
 # Preserve Remotion's stereo narration + foley accent mix without re-encoding video.
 w.invoke([r['ffmpegExecutable'],'-v','error','-y','-i',raw,'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','copy','-movflags','+faststart',temporary])
 print('Preserved Remotion narration + foley stereo mix; video packets unchanged.',flush=True)
else:
 # Mapping the source WAV directly avoids any accidental player gain/speed.
 w.invoke([r['ffmpegExecutable'],'-v','error','-y','-i',raw,'-i',audio,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',temporary])
 print('Original user WAV muxed at speed 1.0 / gain 1.0; video packets unchanged.',flush=True)
if video_hash(temporary)!=picture_hash:raise ValueError('Audio mux altered the picture stream')
w.invoke([r['ffmpegExecutable'],'-v','error','-xerror','-i',temporary,'-f','null','-'])
print('Actual complete film decoded without errors.',flush=True)
info=json.loads(subprocess.check_output([r['ffprobeExecutable'],'-v','quiet','-show_streams','-show_format','-of','json',temporary],encoding='utf-8'))
video=next(s for s in info['streams'] if s['codec_type']=='video');sound=next(s for s in info['streams'] if s['codec_type']=='audio')
fps=profile['fps'];assert (video['width'],video['height'],video['r_frame_rate'])==(profile['width'],profile['height'],f'{fps}/1')
assert int(video['nb_frames'])==math.ceil(p['durationSeconds']*fps)
assert abs(float(info['format']['duration'])-p['durationSeconds'])<.15
expected={'color_space':'bt709','color_primaries':'bt709','color_transfer':'bt709','color_range':'tv','pix_fmt':'yuv420p'}
assert all(video.get(k)==v for k,v in expected.items()),'Actual video color metadata differs from profile'
def pcm(file):
 return np.frombuffer(subprocess.check_output([r['ffmpegExecutable'],'-v','error','-i',str(file),'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
original=pcm(audio);actual=pcm(temporary);fingerprints=[]
for start in (20,110,220,350):
 if start+4>p['durationSeconds']:continue
 a=original[start*24000:(start+4)*24000].astype(np.float64);b=actual[start*24000:(start+4)*24000].astype(np.float64)
 if has_foley:
  # Account for standard AAC priming delay (~20-50ms) when verifying Remotion's native stereo foley mix.
  pad=2400;s0=max(0,start*24000-pad);bw=actual[s0:(start+4)*24000+pad].astype(np.float64)
  ac=a-a.mean();an=np.linalg.norm(ac);best=-1.0
  for step,rng in ((16,range(0,len(bw)-len(a)+1,16)),(1,None)):
   offsets=rng if rng is not None else range(max(0,best_off-24),min(len(bw)-len(a)+1,best_off+25))
   for off in offsets:
    seg=bw[off:off+len(a)];sc=seg-seg.mean();c=float(np.dot(ac,sc)/(an*np.linalg.norm(sc)+1e-12))
    if c>best:best=c;best_off=off
  corr=best
 else:
  corr=float(np.corrcoef(a,b)[0,1])
 ratio=float(np.sqrt(np.mean(b*b)/np.mean(a*a)))
 fingerprints.append({'start':start,'correlation':corr,'rmsRatio':ratio})
 if has_foley:
  assert corr>.90 and .92<ratio<1.12,f'Actual foley-mixed export differs from supplied voice (start={start}, corr={corr:.4f}, ratio={ratio:.4f})'
 else:
  assert corr>.98 and .97<ratio<1.03,'Actual export differs from supplied voice'
peak=float(np.max(np.abs(actual)));assert peak<1 and np.isfinite(actual).all()
times=sorted(set([0,p['durationSeconds']-.1]+[round(t,3) for s in p['scenes'] for t in (s['start']+.2,(s['start']+s['end'])/2)]))
for t in times:
 w.invoke([r['ffmpegExecutable'],'-v','error','-y','-ss',str(t),'-i',temporary,'-frames:v','1',qa/f'film-{round(t*fps):05d}.png'])
contact=Image.new('RGB',(1440,math.ceil(len(times)/3)*294),'#d1ccc2');d=ImageDraw.Draw(contact)
for i,t in enumerate(times):
 im=Image.open(qa/f'film-{round(t*fps):05d}.png');im.thumbnail((480,270));x=i%3*480;y=i//3*294;contact.paste(im,(x,y));d.text((x+6,y+274),f'{t:.2f}s',fill='#202d3d')
contact.save(qa/'actual-film-contact.jpg',quality=93)

clock=w.read(w.ROOT/'src/llm-motion-clock.json')
def anchor(scene,beat,phrase=None):
 s=next(s for s in p['scenes'] if s['id']==scene);b=clock[scene]['beats'][beat];value=b['start']
 if phrase:
  index=b['normalized'].find(w.normalized(phrase))
  if index<0:raise ValueError('Motion check phrase missing from observed clock')
  value=b['chars'][index]
 return s['start']+value
if args.episode=='001-llm-generation':
 windows=[(1.1,'opening generation'),(anchor('encode','encode-10','嵌入层')+.2,'embedding lookup'),
 (anchor('candidate','candidate-08')+.2,'weighted sampling'),(anchor('grow','grow-03'),'token returns to context'),
 (anchor('training','training-05')+.25,'error updates parameters'),(anchor('inference','inference-02')+.2,'fixed parameters and context'),
 (anchor('recall','recall-03','接回上下文'),'recap appends selected token')]
else:
 windows=[(s['start']+.5,s['id']) for s in p['scenes']]
trajectory=Image.new('RGB',(1440,len(windows)*204),'#d1ccc2');td=ImageDraw.Draw(trajectory);motion_metrics=[]
for j,(start,label) in enumerate(windows):
 start=min(start,p['durationSeconds']-1.3)
 data=subprocess.check_output([r['ffmpegExecutable'],'-v','error','-ss',str(start),'-i',temporary,'-an','-frames:v',str(math.ceil(fps*1.2)),'-vf','scale=576:324','-f','rawvideo','-pix_fmt','rgb24','-'])
 frames=np.frombuffer(data,dtype=np.uint8).reshape(-1,324,576,3)
 # No fps filter: adjacent frames retain the actual native 60fps.
 field=frames[:,79:256,18:558].astype(np.int16);paper=np.array([239,233,220],dtype=np.int16)
 mask=np.max(np.abs(field-paper),axis=3)>60;foreground=np.where(mask[:,:,:,None],field,paper)
 changes=np.mean(np.max(np.abs(foreground[1:]-foreground[:-1]),axis=3)>12,axis=(1,2))
 motion_metrics.append({'start':start,'label':label,'decodedNativeFrames':len(frames),'fpsResampled':False,'foregroundChangedFractionMax':float(changes.max()),'foregroundChangedFractionMedian':float(np.median(changes))})
 for i in range(12):
  frame=min(len(frames)-1,round(i*fps/10));im=Image.fromarray(frames[frame]).crop((18,79,558,256));im.thumbnail((240,80));x=i%6*240;y=(j*2+i//6)*102;trajectory.paste(im,(x,y));td.text((x+5,y+82),f'{label[:18]} {start+frame/fps:.2f}',fill='#202d3d')
trajectory.save(qa/'actual-native-trajectories.jpg',quality=93)
corner=Image.open(qa/'film-00000.png').convert('RGB').getpixel((5,5))
assert signature==w.signature(p),'Source changed during final verification'
os.replace(temporary,dest)
result={'status':'automated-export-checks-passed-visual-samples-pending','file':str(dest),'sha256':w.sha(dest),'bytes':dest.stat().st_size,'durationSeconds':float(info['format']['duration']),'sourceVoiceDurationSeconds':p['durationSeconds'],'dimensions':[video['width'],video['height']],'fps':video['r_frame_rate'],'frames':video['nb_frames'],'videoCodec':video['codec_name'],'audioCodec':sound['codec_name'],'color':{k:video.get(k) for k in expected},'backgroundCornerRgb':corner,'fullFileDecode':'passed','videoStreamUnchangedByAudioMux':True,'sourceVoiceSha256':p['audio']['sha256'],'narrationSha256':w.text_hash(p),'alignmentSha256':p['audio']['alignmentSha256'],'currentInputSignature':signature,'audioGain':1.0,'audioSpeed':1.0,'audioPeakDbFS':20*math.log10(peak),'samplesAtOrAboveFullScale':int(np.sum(np.abs(actual)>=1)),'originalAudioFingerprints':fingerprints,'nativeFrameMotionSamples':motion_metrics,'synthesisInvoked':False,'subjectiveFullListening':'not-performed','publicationApproval':False,'visualSamples':['qa/export-landscape/actual-film-contact.jpg','qa/export-landscape/actual-native-trajectories.jpg'],'automatedStaticHoldFlags':w.read(ep/'qa/motion-proof/hold-analysis.json')['longHolds']}
w.write(qa/'verification.json',result)
opening=out/f'{p["title"]}-横屏开头30秒.mp4'
w.invoke([r['ffmpegExecutable'],'-v','error','-y','-i',dest,'-t','30','-c','copy','-movflags','+faststart',opening])
subtitle=w.write_episode_subtitles(ep,p)
meta.update(file=dest.name,dimensions=result['dimensions'],fps=fps,verification='qa/export-landscape/verification.json',status='complete-local-delivery-not-publication-approval');w.write(out/'latest-review.json',meta)
w.write(out/'latest-production.json',{'episode':p['id'],'file':dest.name,'openingFile':opening.name,'subtitleFile':subtitle.name,'subtitleSha256':w.sha(subtitle),'sha256':result['sha256'],'bytes':result['bytes'],'dimensions':result['dimensions'],'fps':fps,'durationSeconds':result['durationSeconds'],'inputSignature':signature,'verificationFile':'qa/export-landscape/verification.json','status':result['status'],'publicationApproval':False})
print(json.dumps({k:result[k] for k in ['file','durationSeconds','dimensions','frames','audioPeakDbFS','originalAudioFingerprints']},ensure_ascii=False))
