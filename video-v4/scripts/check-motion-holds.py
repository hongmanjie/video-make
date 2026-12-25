"""Locate unchanged teaching regions; this is a diagnostic, not an aesthetic score."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np
import workflow as w
import director,foreground_study
pa=argparse.ArgumentParser()
pa.add_argument('--episode',required=True)
pa.add_argument('--video',required=True)
pa.add_argument('--draft',action='store_true',help='Inspect the design timeline and write a draft-only report')
args=pa.parse_args()
ep=w.episode(args.episode)
lesson_file='lesson.json' if args.draft else 'production.json'
p=w.read(ep/lesson_file)
r=w.runtime()
file=Path(args.video).resolve()
info=json.loads(subprocess.check_output([r['ffprobeExecutable'],'-v','quiet','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(file)]))['streams'][0]
wide=info['width']>info['height'];crop=[18,79,540,177] if wide else [20,100,230,280];x,y,cw,ch=crop
scale='576:324' if wide else '270:480'
raw=subprocess.check_output([r['ffmpegExecutable'],'-hide_banner','-loglevel','error','-i',str(file),'-vf',f'fps=5,scale={scale},crop={cw}:{ch}:{x}:{y}','-pix_fmt','rgb24','-f','rawvideo','-'])
pixels=np.frombuffer(raw,dtype=np.uint8).reshape(-1,ch,cw,3).astype(np.int16)
# Faint ASCII motion must never pass the teaching-motion gate. Its maximum ink
# contrast is <40; only substantially darker/colored foreground objects count.
paper=np.array([239,233,220],dtype=np.int16)
foreground=np.max(np.abs(pixels-paper),axis=3)>60
# Remove antialiased edges: changing paper under a stationary glyph can otherwise
# flip a few boundary pixels and falsely count as teaching motion.
core=np.zeros_like(foreground)
interior=foreground[:,1:-1,1:-1].copy()
for dy in range(3):
 for dx in range(3):interior &= foreground[:,dy:ch-2+dy,dx:cw-2+dx]
core[:,1:-1,1:-1]=interior
foreground=core
a=np.where(foreground[:,:,:,None],pixels,paper)
delta=np.max(np.abs(a[1:]-a[:-1]),axis=3);changed=np.mean(delta>12,axis=(1,2));runs=[];start=None
for i,value in enumerate(np.append(changed,1)):
 if value<.00045:
  if start is None:start=i/5
 elif start is not None:
  end=i/5;limit=2.8 if start<25 else 4.8
  if end-start>=limit:
   s=next((s for s in p['scenes'] if s['start']<=start<s['end']),p['scenes'][-1]);runs.append({'start':round(start,2),'end':round(end,2),'duration':round(end-start,2),'scene':s['id']})
  start=None
out=ep/('qa/visual-preview/draft-hold-analysis.json' if args.draft else 'qa/motion-proof/hold-analysis.json')
report={'timingSource':p['timingSource'],'video':str(file),'videoSha256':w.sha(file),'sampleFps':5,'crop':crop,'analysisCanvas':[576,324] if wide else [270,480],'foregroundContrastThreshold':60,'foregroundCoreNeighborhood':[3,3],'pixelThreshold':12,'changedFractionThreshold':.00045,'longHolds':runs,'scope':'Fixed headline, changing captions, footer and faint ASCII background excluded; antialiased foreground edges removed. Review flags semantically; decoration alone does not count as teaching motion.'}
if p.get('direction')=='cinema':
    metric=foreground_study.inspect(file,r['ffmpegExecutable'])
    report['direction']={'metrics':metric,'flags':director.concerns(p,metric)}
    print(json.dumps(report['direction']['flags'],ensure_ascii=False))
w.write(out,report)
print(json.dumps({'frames':len(a),'longHolds':runs,'report':str(out)},ensure_ascii=False))
