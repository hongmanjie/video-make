"""Local sound design. No voice processing, recording, or network calls."""
import argparse, math, subprocess, wave, hashlib, json, shutil
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
rate=48000
presets=['key-low','key-mid','key-high','mouse','double','send','slide','paper','arrival','lock-in','focus','window']
def save(dst,sound,peak):
    y=np.asarray(sound,dtype=np.float64)
    if len(y)<rate*.025 or len(y)>rate*2 or not np.all(np.isfinite(y)):raise ValueError('Use a 25 ms to 2 s accent')
    y=y-np.mean(y)
    y[:24]*=np.linspace(0,1,24)
    y[-240:]*=np.linspace(1,0,240)
    if np.max(abs(y))<.0001:raise ValueError('Silent effect')
    dst.parent.mkdir(exist_ok=True,parents=True)
    with wave.open(str(dst),'wb') as stream:
        stream.setparams((1,2,rate,0,'NONE',''))
        stream.writeframes(np.rint(32767*peak*y/np.max(abs(y))).astype('<i2').tobytes())

def synth(name,seed=73,pitch=1.):
    rng=np.random.default_rng(seed+presets.index(name))
    t=np.arange(round(rate*.94))/rate
    def noise(low,high):
        freq=np.fft.rfftfreq(len(t),1/rate)
        s=np.fft.rfft(rng.normal(size=len(t)))
        return np.fft.irfft(s*np.exp(-(freq/high)**4)*(1-np.exp(-(freq/low)**4)))
    def note(f,d,start=0,attack=.00075,end=None):
        x=np.maximum(0,t-start)
        phase=f*x if end is None else f*x+(end-f)*x*x/(2*d)
        return np.sin(2*np.pi*pitch*phase)*np.exp(-x/d)*(1-np.exp(-x/attack))
    def tap(start,weight,speed=1):
        env=np.maximum(0,t-start)
        snap=noise(1700,8300)*np.exp(-env/.0055)*(t>=start)
        body=noise(270,1470)*np.exp(-env/.012)*(t>=start)
        return weight*(.81*snap+.98*body+note(548*speed,.005,start)*.18+note(196*speed,.012,start)*.13+note(2940*speed,.003,start)*.117)
    def air(pos,width,freq):
        return noise(130,freq)*np.exp(-((t-pos)/width)**2)
    if name.startswith('key'):
        speed={'key-low':.68,'key-mid':1.,'key-high':1.24}[name]
        y=tap(.001,1,speed)+tap(.041,.33,speed*1.39)+.38*note(148*speed,.019)
        return y[:5100]
    if name in ['mouse','double']:
        y=tap(.001,1,1.96)+tap(.046,.55,2.2)
        if name=='double':y+=tap(.129,.94,1.94)+tap(.174,.46,2.1)
        return y[:13200]
    if name=='slide':
        return (.83*air(.136,.075,840)+.21*air(.182,.079,2540)+.063*note(180,.127,.044,.039,59))[:20160]
    if name=='send':
        return (air(.091,.058,2010)+.042*note(346,.087,.017,.009,689)+.015*note(700,.097,.042,.02,860))[:27200]
    if name=='paper':
        y=air(.151,.11,3841)*(.32+.23*np.sin(120*t)+.25*np.sin(192*t))
        for i in range(36):
            at=rng.uniform(.014,.26)
            y+=air(at,.0015,6300)*rng.uniform(.06,.28)
        return (y+tap(.253,.27,.78))[:19360]
    if name=='arrival':
        return .75*note(783.99,.145,0,.004)+.62*note(1174.66,.18,.109,.006)+.12*note(2349.32,.104,.11,.003)+.16*note(1568,.081,.003)
    if name=='focus':
        return (note(670,.039,0,.003,541)+.32*note(1152,.023,.008)+tap(.002,.41,1.36))[:12000]
    if name=='lock-in':
        return (tap(.0,1,.6)+tap(.074,.42,1.5)+note(194,.062,.014,.005,96)*.51)[:15840]
    return (air(.109,.087,1060)+.048*note(243,.067,.006,.017,418)+.14*tap(.17,1,.67))[:18720]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bank',action='store_true')
    p.add_argument('--episode');group=p.add_mutually_exclusive_group()
    group.add_argument('--preset',choices=presets);group.add_argument('--file',type=Path)
    p.add_argument('--source');p.add_argument('--credit');p.add_argument('--use')
    p.add_argument('--pitch',type=float,default=1.);p.add_argument('--seed',type=int,default=73)
    p.add_argument('--cue',type=int,default=0);p.add_argument('--offset',type=float,default=0)
    args=p.parse_args()
    if args.bank:
        for name in presets:save(root/'public/models/foley'/f'{name}.wav',synth(name),.2)
        return
    import workflow as w
    if not args.episode or not(args.preset or args.file):p.error('Choose an episode and a local file or synthesis preset')
    ep=w.episode(args.episode)
    if not (ep/'lesson.json').is_file():raise ValueError('Missing episode')
    if not .5<=args.pitch<=2 or args.cue<0 or not math.isfinite(args.offset) or args.offset<0:raise ValueError('Check pitch, cue and offset')
    if args.file:
        if not all(v and v.strip() for v in [args.source,args.credit,args.use]):p.error('Record source, credit and usage terms')
        raw=subprocess.check_output([w.runtime()['ffmpegExecutable'],'-v','error','-nostdin','-protocol_whitelist','file,pipe','-i',str(args.file.resolve(strict=True)),'-t','2.1','-vn','-ar',str(rate),'-ac','1','-f','f32le','-'])
        y=np.frombuffer(raw,np.float32)
        digest=w.sha(args.file)
        archive=ep/'input'/'effects'/(digest+args.file.suffix)
        archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():shutil.copyfile(args.file,archive)
        record=dict(source=args.source,credit=args.credit,use=args.use,sha256=digest)
    else:
        y=synth(args.preset,args.seed,args.pitch)
        record=dict(source='local synthesis',credit='video-v4',use='original',preset=args.preset,pitch=args.pitch,seed=args.seed)
    key=hashlib.sha256(y.tobytes()).hexdigest()[:20]
    rel='effects/'+key+'.wav'
    save(ep/'public'/rel,y,.2)
    path='episodes/'+args.episode+'/'+rel
    dst=root/'public'/path;dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ep/'public'/rel,dst)
    event=dict(cue=args.cue,offset=args.offset,src=path,gain=.5)
    w.write(ep/'data'/('sound-'+key+'.json'),dict(**record,event=event,duration=len(y)/rate))
    print(json.dumps(event,ensure_ascii=False))
if __name__=='__main__':main()
