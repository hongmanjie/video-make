"""Pick one local song per episode, loop it if needed, and retain the SFX stem."""
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

RATE = 48000
FADE = 1.5
EXT = {'.wav', '.flac', '.mp3', '.m4a', '.aac', '.ogg', '.opus'}
AUTO, REQUEST = '轮换', '仅指定'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    with tempfile.NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False) as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(f.name, path)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def songs(root):
    library = root/'music'
    index = library/'order.json'
    order = read(index) if index.exists() else []
    files = {}
    for group in (AUTO, REQUEST):
        for p in (library/group).glob('*'):
            if p.is_file() and p.suffix.lower() in EXT and not p.name.startswith('.'):
                if p.name in files:
                    raise ValueError(f'两个分类中存在同名音乐，请区分文件名 {p.name}')
                files[p.name] = p
    return sorted(files.values(), key=lambda p: (
        order.index(p.name) if p.name in order else len(order), p.name.casefold()))


def automatic(path):
    return path.parent.name == AUTO and '抒情' not in path.name


def history(root, omit=''):
    return [read(p) for p in (root/'episodes').glob('*/music.json') if p.parent.name != omit]


def next_song(files, previous):
    choices = [f for f in files if automatic(f)]
    if not choices:
        raise ValueError('轮换目录没有可用歌曲。不会自动选用仅指定曲目。')
    last = sorted((r for r in previous if r['mode']=='auto'), key=lambda r:r['slot'], reverse=True)
    for record in last:
        for i, f in enumerate(choices):
            if f.name == record['song']:
                return choices[(i+1) % len(choices)]
    return choices[0]


def list_songs(root):
    files = songs(root)
    for f in files:
        print(AUTO if automatic(f) else REQUEST, f.name)
    if any(automatic(f) for f in files):
        print('下期默认', next_song(files, history(root)).name)


def choose(root, episode, request=None):
    files = songs(root)
    pick = episode/'music.json'
    old = read(pick) if pick.is_file() else None
    if old and old['episode'] != episode.name:
        raise ValueError('歌曲记录与本期不符。')
    if old and not request:
        path = next((f for f in files if f.name == old['song']), None)
        if (not path or sha(path) != old['sha256'] or
                (old['mode']=='auto' and not automatic(path))):
            raise ValueError('原曲已移动、移出轮换或内容变化。请恢复原曲或按本期要求用 track 重新选曲。')
        return path,old
    prior = history(root,episode.name)
    slot = old['slot'] if old else max((r['slot'] for r in prior),default=0)+1
    if not request or request=='auto':
        path = next_song(files,[r for r in prior if r['slot'] < slot])
        mode = 'auto'
    else:
        matches = [p for p in files if request in (p.name,p.stem)]
        if len(matches)!=1:
            raise ValueError('请用 library 查看可选曲目，按完整文件名指定。')
        path,mode = matches[0],'requested'
    record = dict(episode=episode.name,mode=mode,slot=slot,song=path.name,sha256=sha(path))
    write(pick,record)
    return path,record


def loop(source, frames, rate=RATE):
    """Constant power overlap. The overlap is included in the duration calculation."""
    count = len(source)
    if not count or frames<1:
        raise ValueError('音轨或目标时长为空')
    fade = min(round(FADE*rate), count//2)
    if frames<=count:
        return source[:frames].copy(), []
    if fade<2:
        raise ValueError('音乐太短，无法交叉淡化')
    output = np.empty((frames,2),'f4')
    output[:count] = source
    angle = np.linspace(0, np.pi/2, fade,dtype='f4')[:,None]
    outgoing, incoming = np.cos(angle), np.sin(angle)
    joins = []
    end = count
    while end < frames:
        start = end-fade
        joins.append([start/rate,end/rate])
        output[start:end] = output[start:end]*outgoing + source[:fade]*incoming
        new_end = min(start+count,frames)
        output[end:new_end] = source[fade:new_end-start]
        end = new_end
    return output,joins


def decode(ffmpeg,path):
    result = subprocess.run([ffmpeg,'-nostdin','-v','error','-i',str(path),'-map','0:a:0',
                             '-ac','2','-ar',str(RATE),'-f','f32le','pipe:1'],
                            check=True,stdout=subprocess.PIPE)
    return np.frombuffer(result.stdout,'<f4').reshape(-1,2)


def loudness(ffmpeg,path):
    result = subprocess.run([ffmpeg,'-nostdin','-hide_banner','-i',str(path),'-map','0:a:0',
                             '-af','ebur128=framelog=verbose','-f','null','-'],
                            check=True,stderr=subprocess.PIPE)
    values = re.findall(rb'I:\s+([-\d.]+) LUFS', result.stderr)
    if not values or float(values[-1])<-60:
        raise ValueError(f'请检查曲目响度 {path}')
    return float(values[-1])


def protect_music(song,fx,limit=.79):
    """Keep the music bus independent. Reserve headroom on the FX bus alone."""
    if song.shape!=fx.shape or not np.isfinite(fx).all() or not np.isfinite(song).all():
        raise ValueError('音轨尺寸或采样异常')
    # Any track-only safety trim is constant and identical with and without FX.
    music_scale=min(1.,(limit-.01)/max(1e-9,float(np.abs(song).max())))
    bed=song*music_scale
    # Largest stereo-linked FX gain for each sample, considering polarity.
    room=limit-np.sign(fx)*bed
    allowed=np.minimum(1.,room/np.maximum(1e-10,np.abs(fx))).min(axis=1)
    # Smooth the *FX* control signal over 5 ms blocks, strictly under the bound.
    step=RATE//200
    gains=np.minimum.reduceat(allowed,np.arange(0,len(bed),step))
    guard=np.minimum(np.r_[1.,gains],np.r_[gains,1.])
    for distance in range(1,13):
        if distance>=len(guard):break
        guard[distance:]=np.minimum(guard[distance:],np.r_[1.,gains][:-distance]+distance/12)
    envelope=np.interp(np.arange(len(bed)),np.arange(len(guard))*step,guard).astype('f4')
    info=dict(musicSha256=hashlib.sha256(bed.tobytes()).hexdigest(),
              musicPeakScale=music_scale,fxMinimumScale=float(envelope.min()),
              fxProtectedSeconds=round(float(np.sum(envelope<.9999))/RATE,4))
    return bed+fx*envelope[:,None],info


def mix(root, folder, plan, effects, ffmpeg, draft=False):
    from studio.timeline import Timeline
    clock=Timeline.from_plan(plan)
    prefix='draft-' if draft else ''
    song,selection = choose(root,folder)
    qa=folder/'qa'
    path=qa/(prefix+'score.wav')
    fx_path=qa/(prefix+'effects.wav')
    n=round(plan['duration']*RATE)
    effects(plan,fx_path)
    fx=decode(ffmpeg,fx_path)
    if len(fx)!=n:
        raise ValueError('音效时长应与 duration 一致')
    if (folder/'sound.json').exists():
        from studio.foley import assemble
        fx=fx+assemble(plan,folder,ffmpeg,draft)
        subprocess.run([ffmpeg,'-v','error','-nostdin','-y','-f','f32le','-ar',str(RATE),'-ac','2',
                        '-i','pipe:0','-c:a','pcm_f32le',str(fx_path)],input=fx.tobytes(),check=True)
    fx=clock.fit_effects(fx,RATE)
    n=len(fx)
    raw=decode(ffmpeg,song)
    samples,joins=loop(raw,n)
    measured=loudness(ffmpeg,song)
    trim=plan.get('musicGainDb',0)
    if not -24<=trim<=6:raise ValueError('检查 musicGainDb，范围 -24 到 +6 dB')
    samples *= 10**((min(15,-15.5-measured)+trim)/20)
    if plan.get('musicDips'):
        print('忽略旧版 musicDips，音乐保持独立。')
    tail=min(n,round(FADE*RATE))
    samples[-tail:] *= np.cos(np.linspace(0,np.pi/2,tail,dtype='f4'))[:,None]
    samples,protection=protect_music(samples,fx)
    tmp=qa/(prefix+'mix-temp.wav')
    subprocess.run([ffmpeg,'-v','error','-nostdin','-y','-f','f32le','-ar',str(RATE),'-ac','2',
                    '-i','pipe:0',
                    '-c:a','pcm_s24le',str(tmp)],input=samples.tobytes(),check=True)
    if len(decode(ffmpeg,tmp))!=n:
        raise ValueError('混音时长错误')
    tmp.replace(path)
    record=dict(**selection, duration=n/RATE, sourceDuration=len(raw)/RATE,
                crossfades=joins, tailFade=tail/RATE, sourceLUFS=measured,
                 turn=clock.report(), intertitle=None, dips=[], musicGainDb=trim, **protection,
                 effectsSha256=sha(fx_path), mixSha256=sha(path))
    write(qa/(prefix+'mix.json'),record)
    print('音乐',song.name,'循环衔接',joins,'时长',n/RATE)
    return path
