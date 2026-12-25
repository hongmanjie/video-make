"""Real PCM measurements and SRT from observed boundaries, without human-listening claims."""
import argparse,json,subprocess,hashlib,math,sys
from pathlib import Path
import numpy as np
import workflow as w
parser=argparse.ArgumentParser();parser.add_argument('episode');args=parser.parse_args()
ep=w.episode(args.episode);p=w.read(ep/'production.json');w.review_inputs(p);r=w.runtime()
audio=w.local(w.ROOT/'public',p['audio']['asset'])
pcm=np.frombuffer(subprocess.check_output([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-i',str(audio),'-ac','1','-ar','24000','-f','f32le','-']),dtype='<f4')
if not len(pcm) or not np.isfinite(pcm).all():raise ValueError('Decoded PCM invalid')
peak=float(np.max(np.abs(pcm)));rms=float(np.sqrt(np.mean(pcm.astype(np.float64)**2)))
w.write_episode_subtitles(ep,p)
bound=w.read(w.local(w.ROOT/'public',p['audio']['alignmentFile']))
result={'status':'automated-signal-and-content-check','episode':p['id'],'audioSha256':w.sha(audio),'durationSeconds':len(pcm)/24000,'peakLinear':peak,'peakDbFS':20*math.log10(peak),'rmsLinear':rms,'samplesAtOrAboveFullScale':int(np.sum(np.abs(pcm)>=1)),
 'captionCount':len(p['narration']),'referenceAsrSimilarity':bound['referenceAsrSimilarity'],'asrQuality':bound['asrQuality'],'voiceSource':w.read(ep/'data/voice-source.json'),
 'subjectiveListening':'not-performed','scope':'Actual audio decoded; exact approved reference and audio hashes checked; ASR omissions/insertions/repetitions checked. These are not human listening or voice similarity certification.'}
w.write(ep/'qa/audio-current/audio-check.json',result);print(json.dumps({k:result[k] for k in ['durationSeconds','peakDbFS','samplesAtOrAboveFullScale','captionCount','referenceAsrSimilarity']},ensure_ascii=False))
