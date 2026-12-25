"""Read actual encoded streams. Measurements don't claim that anybody watched the film."""
from pathlib import Path
from fractions import Fraction
import subprocess,re,json,hashlib
from PIL import Image
from studio.timeline import Timeline

def select_frames(frames):
    """Keep FFmpeg expression depth logarithmic, even with dense storyboard sampling."""
    runs=[]
    for f in sorted(set(frames)):
        if runs and f==runs[-1][1]+1:
            runs[-1][1]=f
        else:
            runs.append([f,f])
    parts=[f'eq(n\\,{a})' if a==b else f'between(n\\,{a}\\,{b})' for a,b in runs]
    if not parts:
        raise ValueError('审看帧不能为空')
    while len(parts)>1:
        parts=[f'({parts[i]}+{parts[i+1]})' if i+1<len(parts) else parts[i]
               for i in range(0,len(parts),2)]
    return parts[0]

def comparison_frames(plan,clock):
    """Four frames per row, in reading order. Keep adjacent frames at the story marker."""
    rows=[[clock.output(s) for s in (0,.5,1,3)]]
    if clock.turn is not None:
        rows.append([max(0,clock.cut-round(.75*clock.fps)),clock.cut-1,
                     clock.cut,min(clock.total-1,clock.cut+round(.75*clock.fps))])
    else:
        unique=sorted(set(clock.output(s) for s in plan['shots']))
        rows.append([unique[round((len(unique)-1)*i/3)] for i in range(4)])
    for cue in plan['cues']:
        if 'evidenceMs' not in cue:continue
        evidence=cue['evidenceMs']
        reveal=cue['startMs']+cue.get('delay',230)*('\n' in cue['text'])
        rows.append([clock.output(ms/1000) for ms in (
            max(0,evidence-250),evidence,reveal+200,cue['endMs']-200)])
    rows.append([max(0,clock.total-1-round(s*clock.fps)) for s in (3,1.5,.5,0)])
    return rows

def run(plan,file,qa,study_size=None):
    from make import binary,contact
    clock=Timeline.from_plan(plan)
    fps=clock.fps;duration=clock.duration
    def run_bin(name,*args):
        return subprocess.run([binary(name),*args],check=True,capture_output=True)
    meta=json.loads(run_bin('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)).stdout)
    video=next(s for s in meta['streams'] if s['codec_type']=='video')
    sound=next((s for s in meta['streams'] if s['codec_type']=='audio'),None)
    if study_size and sound:raise ValueError('无声试拍文件不应有音轨')
    if not study_size and not sound:raise ValueError('正式成片或草稿缺少音轨')
    w,h=video['width'],video['height']
    expected=study_size or ((plan['width'],plan['height']) if file.parent.name=='output' else (540,720))
    assert (w,h)==expected and Fraction(video['avg_frame_rate'])==fps
    if (int(video['nb_frames'])!=clock.total or abs(float(video['duration'])-duration)>=.5/fps or
        (sound and abs(float(sound['duration'])-duration)>=.065)):
        raise ValueError('成片时间线不符。检查 mode、turn 和时长，旧片请先用 --draft 预览。')
    meters=['-af','ebur128=peak=true:framelog=verbose'] if sound else []
    info=run_bin('ffmpeg','-hide_banner','-xerror','-i',str(file),'-vf',
                 'blackdetect=d=0.35:pix_th=0.055,freezedetect=n=-52dB:d=1.2',
                 *meters,'-f','null','-').stderr.decode(errors='replace')
    report={'path':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
            'dimensions':[w,h],'frames':int(video['nb_frames']),'fps':fps,
            'videoDuration':float(video['duration']),'audioDuration':float(sound['duration']) if sound else None,
            'audioCodec':sound['codec_name'] if sound else None,'audioChannels':sound['channels'] if sound else 0,
            'integratedLUFS':float(re.findall(r'I:\s+([-\d.]+) LUFS',info)[-1]) if sound else None,
            'peakDbTP':float(re.findall(r'Peak:\s+([-\d.]+) dBFS',info)[-1]) if sound else None,
            'alerts':[l for l in info.splitlines() if 'black_start:' in l or 'freeze_start:' in l],
            'scope':'Full stream decode, measurements and sampled pictures only'}
    if sound and report['peakDbTP']>-.5:report['alerts'].append('Check peak')
    times=plan['shots']+[(c['startMs']+c['endMs'])*.0005 for c in plan['cues']]
    frames=clock.samples(times)
    rows=comparison_frames(plan,clock)
    seam = [] if clock.turn is None else list(range(max(0,clock.cut-4),min(clock.total,clock.cut+4)))
    decode_frames=sorted(set(frames).union(seam,*rows))
    expr=select_frames(decode_frames)
    raw=run_bin('ffmpeg','-loglevel','error','-i',str(file),'-vf','select='+expr+',scale=270:360','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-').stdout
    size=270*360*3
    assert len(raw)==len(decode_frames)*size,'有指定的审看帧超出成片范围'
    offsets={f:i*size for i,f in enumerate(decode_frames)}
    def picture(f):
        pos=offsets[f]
        return Image.frombytes('RGB',(270,360),raw[pos:pos+size])
    report['mode']=plan.get('mode','story')
    report['intertitle']=None
    report['turn']=clock.report()
    report['seamFrames']=seam
    prefix='draft-' if file.name.startswith('draft') and file.parent==qa else ''
    if seam:
        contact([(f/fps,lambda f=f:picture(f)) for f in seam],qa/f'{prefix}seam.jpg')
    report['comparisonFrames']=rows
    contact([(f/fps,lambda f=f:picture(f)) for row in rows for f in row],qa/f'{prefix}compare.jpg')
    for i in range(0,len(frames),12):
        files=[(frames[j]/fps,lambda j=j:picture(frames[j])) for j in range(i,min(i+12,len(frames)))]
        contact(files,qa/f'{prefix}watch-{i//12:02}.jpg')
    report['sampleFrames']=frames
    (qa/(prefix+'decode.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))
    if report['alerts']:print('请检查以上时间点，保留有意的留白。')
