"""Compare rendered edits on a common relative stage, excluding headline and subtitles."""
import argparse,json,subprocess,itertools
from pathlib import Path
import numpy as np

def inspect(path,ffmpeg='ffmpeg',start=None,duration=None):
    # Sample 5 fps. Normalize landscape formats to a common fractional area.
    raw=subprocess.check_output([ffmpeg,'-nostdin','-loglevel','error','-threads','3',*(['-ss',str(start)] if start is not None else []),*(['-t',str(duration)] if duration is not None else []),'-i',str(path),
        '-an','-vf','fps=5,scale=240:160:flags=area,crop=230:104:4:24,format=gray','-f','rawvideo','-'])
    a=np.frombuffer(raw,np.uint8).reshape(-1,104,230)
    change=[]
    for i in range(1,len(a),160):
        block=np.abs(a[i:i+160].astype(np.int16)-a[i-1:min(i+159,len(a)-1)])
        change.extend((block>22).mean(axis=(1,2)).tolist())
    x=np.array(change)
    if not len(x):raise ValueError('No sampleable motion')
    intervals=[];idx=0
    for still,g in itertools.groupby(x<.002):
        n=sum(1 for _ in g)
        if still and n>=10:intervals.append([idx/5,(idx+n)/5])
        idx+=n
    return dict(samples=len(x)+1,medianChangedPct=round(float(np.median(x))*100,3),
        aboveOnePct=round(float(np.mean(x>.01))*100,1),aboveTenPct=round(float(np.mean(x>.1))*100,1),
        minimalMotionPct=round(float(np.mean(x<.002))*100,1),quietIntervals=intervals,
        peaks=[round(i/5,1) for i in sorted(range(len(x)),key=lambda j:-x[j])[:10]])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('video');p.add_argument('--output',type=Path)
    args=p.parse_args()
    report=inspect(args.video)
    if args.output:args.output.write_text(json.dumps(report,indent=2),'utf8')
    print(json.dumps(report))
