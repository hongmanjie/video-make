"""Build temporal review sheets from the actual proof and native stills."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import workflow as w
pa=argparse.ArgumentParser();pa.add_argument('--episode',required=True);args=pa.parse_args()
ep=w.episode(args.episode);p=w.read(ep/'production.json');r=w.runtime()
proof=ep/'qa/motion-proof/continuous-5fps.mp4';source=w.read(ep/'qa/motion-proof/source.json')
if source['inputSignature'] not in w.film_input_signatures(p,ep):raise ValueError('Render the current proof first')
out=ep/'qa/landscape-r5';out.mkdir(exist_ok=True,parents=True)
raw=subprocess.check_output([r['ffmpegExecutable'],'-v','error','-i',str(proof),'-an','-f','rawvideo','-pix_fmt','rgb24','-'])
pw,ph=source['dimensions'];frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,ph,pw,3)
sheets=[]
for page in range((len(p['scenes'])+1)//2):
 contact=Image.new('RGB',(1440,4*294),'#d2cbc0');d=ImageDraw.Draw(contact)
 for row,s in enumerate(p['scenes'][page*2:page*2+2]):
  for j,fraction in enumerate([.03,.2,.37,.54,.71,.9]):
   t=s['start']+(s['end']-s['start'])*fraction
   im=Image.fromarray(frames[min(len(frames)-1,round(t*5))]);im=im.resize((480,270))
   x=j%3*480;y=(row*2+j//3)*294;contact.paste(im,(x,y));d.text((x+8,y+274),f"{s['id']} / {t:.2f}s",fill='#202d3d')
 target=out/f'phase-{page+1}.jpg';contact.save(target,quality=92);sheets.append(str(target.relative_to(ep)))
# Dense consecutive states reveal causality better than end-state thumbnails.
if args.episode=='001-llm-generation':
 windows=[(0,'opening input and generation'),(6,'model support removed'),(23,'spoken input revealed'),(92,'embedding lookup'),(162.5,'weighted sampling'),(208.8,'token feedback'),(260,'parameter update'),(285.5,'fixed parameters and growing context'),(336,'external evidence'),(358,'generation recap')]
else:
 windows=[(s['start']+.3,s['id']) for s in p['scenes']]
for page in range((len(windows)+1)//2):
 contact=Image.new('RGB',(1440,4*294),'#d2cbc0');d=ImageDraw.Draw(contact)
 for row,(start,label) in enumerate(windows[page*2:page*2+2]):
  for j in range(6):
   t=start+j*.4;im=Image.fromarray(frames[min(len(frames)-1,round(t*5))]).resize((480,270))
   x=j%3*480;y=(row*2+j//3)*294;contact.paste(im,(x,y));d.text((x+8,y+274),f'{label} / {t:.1f}s',fill='#202d3d')
 target=out/f'flow-{page+1}.jpg';contact.save(target,quality=92);sheets.append(str(target.relative_to(ep)))
native=w.read(out/'frames.json')['frames']
for page in range((len(native)+5)//6):
 contact=Image.new('RGB',(1440,2*427),'#d2cbc0');d=ImageDraw.Draw(contact)
 for j,entry in enumerate(native[page*6:page*6+6]):
  im=Image.open(out/entry['file']).convert('RGB');im.thumbnail((720,405))
  x=j%2*720;y=j//2*427
  # Six frames occupy three rows; extend below for full native-state sheets.
  if j==0 and contact.height!=3*427:contact=Image.new('RGB',(1440,3*427),'#d2cbc0');d=ImageDraw.Draw(contact)
  contact.paste(im,(x,y));d.text((x+8,y+407),f"{entry['seconds']:.2f}s / native {entry['frame']}",fill='#202d3d')
 target=out/f'native-{page+1}.jpg';contact.save(target,quality=93);sheets.append(str(target.relative_to(ep)))
w.write(out/'sample-manifest.json',{'inputSignature':w.signature(p),'proofSha256':w.sha(proof),'phaseSampleMethod':'Six chronological states per scene, full duration proof','denseSampleMethod':'Consecutive 0.4s samples in ten semantic-action windows; not full real-time playback','nativeFrames':native,'sheets':sheets,'status':'generated-not-yet-visually-reviewed'})
print(json.dumps({'sheets':sheets},ensure_ascii=False))
