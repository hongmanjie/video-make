"""Small synthesized accents and local demonstrations. Never writes an episode."""
import argparse,json,math,subprocess,wave
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
qa=root/'qa/direction-lab'
rate=48000
fx=root/'public/models/desk-audio'
cfg=json.loads((root/'runtime.paths.json').read_text('utf-8-sig'))
ff=cfg['ffmpegExecutable']
def run(*args):
    subprocess.run(args,check=True,cwd=root)

def tones():
    rng=np.random.default_rng(403)
    fx.mkdir(parents=True,exist_ok=True)
    for name,hz,tail,length,gain,noise in [
        ('click',970,370,.086,.088,.5),('key',482,215,.062,.061,.62),
        ('lock',640,270,.137,.092,.25),('tick',664,611,.112,.067,.11),
        ('lift',315,899,.31,.046,.08),('fall',470,90,.32,.062,.15),
        ('cup',1630,1620,.43,.061,.015),('snap',194,94,.27,.089,.28),
        ('success',784,784,.31,.051,0),('confirm',988,988,.35,.047,0)]:
        t=np.arange(round(rate*length))/rate
        osc=2*math.pi*(hz*t+(tail-hz)*t*t/(2*length))
        raw=np.sin(osc)+noise*rng.standard_normal(t.shape)*np.exp(-t*37)
        if name=='cup':
            raw+=.36*np.sin(osc*1.493)+.24*np.sin(osc*2.611)+1.3*np.sin(osc*.138)*np.exp(-t*80)
        y=raw*gain*np.minimum(1,t/.002)*np.exp(-5*t/length)
        with wave.open(str(fx/(name+'.wav')),'wb') as f:
            f.setparams((1,2,rate,0,'NONE',''))
            f.writeframes(np.rint(y*32767).astype('<i2').tobytes())

def mix(sample):
    lens=sample=='time-lens'
    src=qa/'props.json' if lens else root/'examples/director.json'
    lesson=json.loads(src.read_text('utf-8-sig'))['lesson']
    silent=qa/('props' if lens else 'director')/'silent.mp4'
    dst=qa/('preview.mp4' if lens else 'workbench.mp4')
    n=round(rate*lesson['durationSeconds'])
    track=np.zeros(n)
    events=json.loads((root/'src/landscape/director/accents.json').read_text('utf-8-sig'))
    for scene in lesson['scenes']:
        for i,offset,sound in events.get(scene['kind'],[]):
            if i>=len(scene['motionCues']):continue
            start=scene['start']+scene['motionCues'][i]['at']
            a=round((start+offset)*rate)
            with wave.open(str(fx/(sound+'.wav')),'rb') as f:
                data=np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.
            if a<n:track[a:a+len(data)]+=data[:n-a]
    if lens:
        take=root/'public/episodes/003-native-audio-video/voiceover/final_voice.mp3'
        voice=np.frombuffer(subprocess.check_output([ff,'-loglevel','error','-ss','247.1','-t','33.46','-i',str(take),'-ac','1','-ar',str(rate),'-f','f32le','-']),np.float32)
        assert len(voice)==n
        track+=voice
    else:track*=1.68
    print(dst.name,'peak',abs(track).max())
    assert abs(track).max()<.99
    pcm=dst.with_suffix('.wav')
    with wave.open(str(pcm),'wb') as f:
        f.setparams((1,2,rate,0,'NONE',''))
        f.writeframes(np.rint(track*32767).astype('<i2').tobytes())
    run(ff,'-loglevel','error','-y','-i',silent,'-i',pcm,'-map','0:v','-map','1:a','-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-c:a','aac','-b:a','192k','-movflags','+faststart',dst)
    run(cfg['nodeExecutable'],'scripts/verify-video-color.cjs',dst)
    run(ff,'-loglevel','error','-xerror','-i',dst,'-f','null','-')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--tones',action='store_true')
    cli.add_argument('--sample',choices=['time-lens','director','both'])
    args=cli.parse_args()
    if args.tones:tones()
    if args.sample in ('time-lens','both'):mix('time-lens')
    if args.sample in ('director','both'):mix('director')
