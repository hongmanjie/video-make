"""Local editor for saved Sound takes. No network or model calls at render time."""
import json
import numpy as np
from .soundtrack import RATE,decode,sha,write


def schedule(plan,row):
    ref=row['at']
    times=plan.get('events',{}).get(ref) if isinstance(ref,str) else ref
    if not isinstance(times,list):times=[times]
    if not times or any(not isinstance(t,(int,float)) or not 0<=t<plan['duration'] for t in times):
        raise ValueError(f'检查声音事件 {ref}')
    return times


def landmarks(src,limit=12):
    """Find possible attacks at 5 ms resolution. The editor chooses by ear."""
    step=RATE//200
    n=len(src)//step
    if not n:return []
    power=np.mean(src[:n*step].reshape(n,-1)**2,axis=1,dtype='f8')
    history=np.r_[np.zeros(16),np.cumsum(power)]
    prev=(history[15:-1]-history[:-16])/15
    # Prefer high local contrast at audible levels. Suppress nearby echoes.
    strength=np.maximum(0,np.sqrt(power)-np.sqrt(prev))
    picks=[]
    for i in np.argsort(-strength):
        if strength[i]<max(1e-5,.04*strength.max()) or len(picks)>=limit:break
        if all(abs(i-k)>=40 for k in picks):picks.append(int(i))
    return [i/200 for i in sorted(picks)]


def inspect_takes(folder,ffmpeg):
    root=(folder/'sound').resolve()
    report={}
    for p in sorted(root.glob('*.wav')):
        if not p.resolve().is_relative_to(root):raise ValueError('声音素材越界')
        src=decode(ffmpeg,p)
        marks=landmarks(src)
        report[p.stem]=dict(duration=len(src)/RATE,sha256=sha(p),attacks=marks)
        print(p.stem,round(len(src)/RATE,3),'秒，候选起音',marks)
    if not report:raise ValueError('请先把本期 Sound 原件存入 sound 文件夹')
    (folder/'qa').mkdir(exist_ok=True)
    write(folder/'qa'/'takes.json',report)


def assemble(plan,folder,ffmpeg,draft=False,*,check=False):
    score=json.loads((folder/'sound.json').read_text(encoding='utf8'))
    root=(folder/'sound').resolve()
    sources={}
    log=[]
    output=np.zeros((round(plan['duration']*RATE),2),'f4')
    for row in score['clips']:
        name=row['take']
        if name not in sources:
            p=(root/(name+'.wav')).resolve()
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError('缺少本期声音素材 '+name)
            digest=sha(p)
            if score.get('sha256',{}).get(name,digest)!=digest:
                raise ValueError('声音文件已改变，请重新试听并核对裁切 '+name)
            sources[name]=decode(ffmpeg,p),digest
        src,digest=sources[name]
        start,end=row['trim']
        anchor=row.get('anchor',start)
        speed=row.get('speed',1)
        db=row['peakDb']
        pan=row.get('pan',0)
        left,right=row.get('fade',[.004,.03])
        if not (0<=start<=anchor<end<=len(src)/RATE and .25<=speed<=4 and
                -80<=db<=0 and -1<=pan<=1 and 0<=left and 0<=right and left+right<=(end-start)/speed):
            raise ValueError('检查音效裁切、同步点、增益、声像或淡变 '+name)
        clip=src[round(RATE*start):round(RATE*end)].copy()
        if speed!=1:
            idx=np.arange(0,len(clip),speed)
            clip=np.stack([np.interp(idx,np.arange(len(clip)),ch) for ch in clip.T],1).astype('f4')
        if len(clip)<2:raise ValueError('声音区间过短 '+name)
        for length,view in [(left,clip),(right,clip[::-1])]:
            n=round(length*RATE)
            if n:view[:n]*=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
        peak=np.max(np.abs(clip))
        if peak<1e-6:raise ValueError('声音区间无信号 '+name)
        clip*=10**(db/20)/peak
        # Retain stereo width and attenuate the far side only.
        clip*=np.sqrt([1-max(0,pan),1+min(0,pan)])
        for t in schedule(plan,row):
            i=round((t-(anchor-start)/speed)*RATE)
            a=max(i,0)
            b=min(i+len(clip),len(output))
            if b<=a:raise ValueError('声音落在片外 '+name)
            output[a:b]+=clip[a-i:b-i]
            log.append(dict(take=name,event=row['at'],start=a/RATE,end=b/RATE,
                            sync=t,sourceAnchor=anchor,peakDb=db,pan=pan,speed=speed))
    if check:
        print('声音素材',len(sources),'落点',len(log))
        return output
    prefix='draft-' if draft else ''
    write(folder/'qa'/(prefix+'foley.json'),dict(
        sha256={n:d for n,(_,d) in sources.items()},clips=log,
        peakDb=round(20*np.log10(max(1e-8,float(np.max(np.abs(output))))),2)))
    return output
