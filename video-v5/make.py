import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parent/'tools/video-v5-runtime')]
import argparse,json,re,shutil,subprocess,time,importlib.util
from PIL import Image,ImageDraw
from studio.words import TextTrack,audit
from studio import soundtrack
from studio.timeline import Timeline
def path_for(name,study=False):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*',name):raise ValueError('期号请用英文、数字或短横线')
    return ROOT/('studies' if study else 'episodes')/name
def edition_for(folder,name):
    """Keep an alternate cut, its timeline and review under the original episode."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*',name):
        raise ValueError('版本名请用英文、数字或短横线')
    version=folder/'editions'/(folder.name+'-'+name)
    if not (version/'film.json').is_file():
        raise ValueError(f'找不到本期版本 {version.name}')
    return version

def load(folder,entry):
    p=folder/(entry+'.py')
    spec=importlib.util.spec_from_file_location('_v5_'+entry,p)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def read(folder):
    plan=json.loads((folder/'film.json').read_text(encoding='utf8'))
    if plan['id']!=folder.name or plan['duration']<=0:
        raise ValueError('检查本期 id 与 duration')
    if not plan['shots'] or not all(0<=t<plan['duration'] for t in [*plan['shots'],plan['cover']]):
        raise ValueError('请填写 shots，抽看和封面时间应在原片范围内')
    clock=Timeline.from_plan(plan)
    samples={clock.output(t) for t in plan['shots']}
    if clock.turn is None:
        if len(samples)<4:
            raise ValueError('纯知识 shots 至少选出异常、机制、对照、验证四个不同画面。')
    elif sum(f<clock.cut for f in samples)<3 or not any(f>=clock.cut for f in samples):
        raise ValueError('shots 至少标出前段的起因、变化、结果三个不同画面，和后段对应的动作。')
    for warning in audit(plan):print('复查原时间',warning)
    return plan,TextTrack(plan)
def paint(film,words,t):return words.paint(film.frame(t),t)
def cover_image(film,words,plan,t):
    """Optional cover-only copy. Existing projects use their exact video frame."""
    if 'coverText' not in plan:return paint(film,words,t)
    row=dict(y=158,size=82,sans=True)
    row.update(plan['coverText'])
    row.update(startMs=0,endMs=2400,delay=0)
    still=dict(plan,duration=2.4,cues=[row])
    audit(still)
    return TextTrack(still).paint(film.frame(t),0)
def contact(files,path,w=270,cols=4):
    h=round(w*4/3)
    sheet=Image.new('RGB',(cols*w,((len(files)+cols-1)//cols)*(h+24)),'#101217')
    d=ImageDraw.Draw(sheet)
    for j,(ts,f) in enumerate(files):
        im=f() if callable(f) else Image.open(f)
        x=j%cols*w;y=j//cols*(h+24)
        sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+h+4),f'{ts:.2f} s')
    sheet.save(path,quality=93)
def binary(name):
    p=os.environ.get('V5_'+name.upper()) or shutil.which(name)
    if not p:raise SystemExit('需设置可执行程序 '+name)
    return p
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['new','check','sheet','motion','still','cover','takes','sound','render','qa','ideas','library','track','remix'])
    parser.add_argument('id',nargs='?')
    parser.add_argument('--at',type=float);parser.add_argument('--draft',action='store_true')
    parser.add_argument('--knowledge',action='store_true',help='独立的纯知识演示，适用于 ideas 和 new')
    parser.add_argument('--study',action='store_true',help='读取 studies 下的独立视觉试验，不建期、不选曲')
    parser.add_argument('--clean',action='store_true',help='sheet 或 motion 暂时隐藏共享字幕')
    parser.add_argument('--span',type=float,help='motion 无声试拍秒数，从 --at 指定的成片秒数开始')
    start=parser.add_mutually_exclusive_group()
    start.add_argument('--idea',default='',help='题库代号或完整选题')
    start.add_argument('--front',default='',help='前半段的现象、原理或方向')
    parser.add_argument('--back',default='',help='后半段想表达的道理、经历或情绪')
    parser.add_argument('--track',help='用户指定的音乐文件名，auto 恢复轮换')
    parser.add_argument('--edition',help='使用本期 editions 下的独立版本，原版不加该参数')
    args=parser.parse_args()
    if args.study and (args.action not in ('check','still','sheet','motion','cover','qa') or args.edition):
        parser.error('视觉试验仅用于 check、still、sheet、motion、cover 或 qa')
    if args.knowledge and (args.action not in ('new','ideas') or args.back):
        parser.error('纯知识只用于 ideas 或 new，不搭配 --back')
    if args.clean and args.action not in ('sheet','motion'):parser.error('--clean 仅用于 sheet 或 motion')
    if args.span is not None and args.action!='motion':parser.error('--span 仅用于 motion')
    if args.edition is not None and args.action in ('new','ideas','track','library'):
        parser.error('版本仅用于已有期号的制作和检查')
    if (args.front or args.back) and args.action!='new':parser.error('用 new 创建带有前半段或后半段方向的新期')
    if args.track and args.action not in ('track','new'):parser.error('用 track 期号 --track 曲名 指定本期音乐')
    if args.action=='library':return soundtrack.list_songs(ROOT)
    if args.action=='ideas' or args.action=='new':
        import topics
        return topics.run(args)
    if not args.id:parser.error('请指定期号')
    folder=path_for(args.id,args.study)
    if args.edition is not None:
        folder=edition_for(folder,args.edition)
    sys.path.insert(0,str(folder))
    if args.action=='track':
        if not (folder/'film.json').is_file():parser.error('先建期')
        print(soundtrack.choose(ROOT,folder,args.track)[1])
        return
    if args.action=='takes':
        from studio.foley import inspect_takes
        return inspect_takes(folder,binary('ffmpeg'))
    p,words=read(folder)
    out=folder/'output';qa=folder/'qa';qa.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
    file=(qa/'draft.mp4' if args.draft else out/(folder.name+'.mp4'))
    clock=Timeline.from_plan(p)
    fps=p['fps'];total=clock.total;dims=(p['width'],p['height'])
    if args.draft:dims=(540,720)
    if args.action=='check':
        if (folder/'sound.json').is_file():
            from studio.foley import assemble
            assemble(p,folder,binary('ffmpeg'),check=True)
        print(p['title'],total,'frames',len(p['cues']),'cues',clock.duration,'s')
        if clock.turn is not None:print('生活段标记（连续播放）',clock.report())
        else:print('纯知识演示，直接验证，无转场插帧')
        if not p['cues']:print('无共享字幕，请确认画面或场内文字能单独说明条件。')
        return
    if args.action=='qa':
        import verify
        if args.study:
            file=qa/(('draft-' if args.draft else '')+f'motion-0-{total}.mp4')
            if not file.exists():parser.error('先用 motion --study --span 指定覆盖全片的时长')
            return verify.run(p,file,qa,study_size=dims)
        return verify.run(p,file,qa)
    if args.action in ('sound','render','remix'):
        if args.action=='remix':
            # Preserve the H.264 stream. Replace the old mix rather than adding it.
            if not file.is_file():parser.error('先 render 本期画面')
            meta=json.loads(subprocess.check_output([binary('ffprobe'),'-v','error','-select_streams','v:0',
                 '-show_entries','stream=duration,nb_frames,width,height','-of','json',str(file)]))['streams'][0]
            if (int(meta['nb_frames'])!=total or abs(float(meta['duration'])-clock.duration)>.5/fps or
                (meta['width'],meta['height'])!=dims):parser.error('视频配置已变，请重新 render')
        track=soundtrack.mix(ROOT,folder,p,load(folder,'effects').effects,binary('ffmpeg'),draft=args.draft)
        if args.action=='sound':return
        if args.action=='remix':
            tmp=qa/('audio-update-'+file.name)
            subprocess.run([binary('ffmpeg'),'-v','error','-nostdin','-y','-i',str(file),'-i',str(track),
                '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k',
                '-movflags','+faststart',str(tmp)],check=True)
            tmp.replace(file)
            return
    film=load(folder,'scene').Film(p,dims)
    def get(f):
        t=clock.seconds_at(f)
        return film.frame(t) if args.clean else paint(film,words,t)
    prefix=('draft-' if args.draft else '')+('clean-' if args.clean else '')
    cover=clock.output(p['cover'])
    if args.action=='cover':
        if args.draft:parser.error('正式封面请不用 --draft')
        cover_image(film,words,p,clock.seconds_at(cover)).save(out/'cover.png');return
    if args.action=='sheet':
        contact([(f/fps,lambda f=f:get(f)) for f in clock.samples(p['shots'])],
                qa/(prefix+'sheet.jpg'))
        return
    if args.action=='still':
        get(cover if args.at is None else int(args.at*fps+1e-8)).save(qa/('still-'+str(args.at)+'.png'));return
    first=0
    if args.action=='motion':
        first=int((args.at or 0)*fps+1e-8)
        if (args.at or 0)<0 or first>=total or (args.span is not None and args.span<=0):
            parser.error('试拍起点应在成片内，时长须为正')
        total=min(total,first+max(1,round((args.span or 4)*fps)))
        file=qa/f'{prefix}motion-{first}-{total}.mp4'
        inputs=[]
    else:
        inputs=['-i',str(track)]
    temp=qa/('render-'+file.stem+'.mp4')
    cmd=[binary('ffmpeg'),'-hide_banner','-loglevel','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%dims,'-r',str(fps),'-i','pipe:0',*inputs,'-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',str(temp)]
    t0=time.perf_counter()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        try:
            for f in range(first,total):
                im=get(f)
                if im.size!=dims or im.mode!='RGB':raise ValueError('画面必须是指定尺寸的 RGB')
                proc.stdin.write(im.tobytes())
                if f%150==0:print(f,total,round(time.perf_counter()-t0,1),flush=True)
        finally:proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('ffmpeg 出错，保留之前成片')
    temp.replace(file)
    if args.action=='render' and not args.draft:
        cover_image(film,words,p,clock.seconds_at(cover)).save(out/'cover.png')
    print(file,flush=True)
if __name__=='__main__':main()
