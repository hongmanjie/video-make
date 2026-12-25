"""Render the design study with deterministic interface sounds, separate from voice QA."""
import sys, json, math, os, random, subprocess, wave
from pathlib import Path
from array import array
from studio_validation import validate_chat, validate_exchange

root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'runtime.paths.json').read_text('utf-8-sig'))
study='exchange' if '--exchange' in sys.argv else 'studio'
demo=json.loads((root/'examples'/f'{study}.json').read_text('utf-8-sig'))
out=root/'qa/studio-restart' if study=='studio' else root/'qa/studio-restart/exchange'
out.mkdir(exist_ok=True, parents=True)
rate=48000
track=array('f',[0])*round(rate*demo['durationSeconds'])
noise=random.Random(17)

def sound(at, freq, end, length, gain, click=0):
    pos=round(at*rate)
    for i in range(min(len(track)-pos,int(length*rate))):
        t=i/rate
        phase=math.tau*t*(freq+(end-freq)*t/(2*length))
        wave_value=math.sin(phase)+.22*math.sin(phase*2)+noise.uniform(-1,1)*click
        track[pos+i]+=gain*min(1,t/.002)*math.exp(-5*t/length)*wave_value

for scene in demo['scenes']:
    if scene['kind']=='mac-exchange':
        validate_exchange(scene,{},False)
        for cue,event in zip(scene['motionCues'],scene['exchange']['events']):
            start=scene['start']+cue['at']
            sound(start,380,1100,.39,.105)
            sound(start+.82,230,95,.25,.17,.18)
            if event['lost']:
                sound(start+1.67,480,130,.32,.13)
            else:
                sound(start+2.05,660,660,.32,.13)
                sound(start+2.12,990,990,.33,.1)
        continue
    validate_chat(scene,{},False)
    start,send,reply,show,change=[scene['start']+c['at'] for c in scene['motionCues']]
    for i,char in enumerate(scene['chat']['prompt']):
        sound(start+(i+1)*(send-start)*.83/len(scene['chat']['prompt']),noise.randrange(420,620),180,.065,.075,.72)
    for t in (send,show,change):
        sound(t,810,370,.09,.14,.4)
    sound(send+.045,390,1020,.32,.13)
    sound(reply,750,720,.17,.08)
    sound(show+.06,280,770,.51,.09,.22)
    for t in (show+.62,change+.83):
        sound(t,670,660,.34,.115)
        sound(t+.065,990,990,.39,.085)

with wave.open(str(out/'interface.wav'),'wb') as stream:
    stream.setparams((1,2,rate,0,'NONE',''))
    stream.writeframes(array('h',(round(32767*max(-1,min(1,x))) for x in track)).tobytes())

chrome=os.getenv('REMOTION_BROWSER_EXECUTABLE') or cfg['chromeExecutable']
def run(*args):
    subprocess.run([str(a) for a in args],cwd=root,check=True)
run(cfg['nodeExecutable'],root/'node_modules/@remotion/cli/remotion-cli.js','render','src/index.ts','StudioChat' if study=='studio' else 'StudioExchange',out/'preview.mp4',
    '--browser-executable='+chrome,'--concurrency=4','--timeout=120000','--crf=17','--color-space=bt709','--overwrite')
run(cfg['ffmpegExecutable'],'-v','error','-y','-i',out/'preview.mp4','-i',out/'interface.wav','-map','0:v','-map','1:a',
    '-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
    '-c:a','aac','-b:a','192k','-movflags','+faststart',out/'mac-studio.mp4')
run(cfg['nodeExecutable'],'-e',"require('./scripts/verify-video-color.cjs').verifyVideoColor(process.argv[1])",out/'mac-studio.mp4')
run(cfg['ffmpegExecutable'],'-v','error','-xerror','-i',out/'mac-studio.mp4','-f','null','-')
print(out/'mac-studio.mp4')
