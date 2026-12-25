"""Shot suggestions, local material checks and review prompts, independent of TTS."""
import json,math,re
from pathlib import Path

CHOICES=[
 (r'创始|发明|作者|人物|物体|电脑|手机|芯片|机器人|硬件|设备|主机|接口|Mac|显卡|相机|发布会|实验室|键盘','source-plate','查同一型号、年代或人物的真实原图并核对出处，跟讲述从物体推到可验证细节。'),
 (r'软件|窗口|客户端|按钮|界面|操作|设置|网页|浏览器|按下|邮箱|输入框|对话框|编辑器|控制台','source-plate','查当前平台官方截图或本机实际界面。逐状态截取，标出点击处和最小字高，设置 capture。'),
 (r'邮件|草稿|送达|收件箱','mail-route','把助手的回复变成真实状态检查，跟同一封信走到收件端。'),
 (r'帧|声画|慢放|采样率|瞬间|回看','time-lens','只换一次采样条件，展示原动作、漏掉的区间和放大的回放。'),
 (r'截图|原图|照片|表格|图表|榜|原文|数据集|论文|文档|新闻','photo-focus','带原件入场，框出完整上下文再推近。保留必要的单位和图例。'),
 (r'命令|终端|报错|日志|运行|脚本|异常|代码|调试','terminal-run','用最小输入复现失败，指出具体错误，改一个条件再跑。'),
 (r'分层|层|堆叠|缓存|模块|拆解|结构|分块|架构','layer-model','保持层次不变，拉开结构，只取出有变化的一层。'),
 (r'回执|重复|重试|请求|订单|付款|丢失|收据','mac-exchange','用同一个请求标识跟踪接收、处理和返回，区分实际状态。'),
 (r'负载均衡|并发|代理|转发|分流|路由|网关|队列|请求|响应|连接|事件循环','flow-network','用 CameraRig + Flow 画出连续拓扑与实时流动数据包，先全景后推近内部机制。'),
 (r'比喻|餐厅|前台|楼房|房间|历史|诞生|2002|当年|发明|起源','paper-analogy','切换 paper 暖米纸皮肤，用生活实体比喻或史料卡建立直觉，再落回真实系统。'),
 (r'助手|回复|对话|邮件|聊天|回答|输入|提示词|发送','mac-chat','从真实问题打字开始，答案出现后立刻展示可验证的后果。'),
]
KINDS={'source-plate','mail-route','photo-focus','terminal-run','layer-model','time-lens'}

def hunt(text):
    rows=[]
    if re.search(r'截图|软件|工具栏|窗口|界面|软件|聊天|邮箱|浏览器|编辑器|控制台|网页|设置|点击|双击|菜单|侧栏|草稿|回收站|按钮|App',text,re.I):
        rows.append(dict(type='interface',task='对照本机或最新官方图，记录平台、版本或查阅日。逐状态取图或照真实控件和布局重建。模拟内容标明示意。'))
    if re.search(r'设计者|创始|发明|作者|人物|出生|CEO|教授|公司|手机|物体|硬件|相机|芯片|主机|仪器|接口|开发者|机器人|实验室|发布会|[A-Z][a-z]+ [A-Z][a-z]+|[A-Za-z]+[- ]?\d+',text):
        rows.append(dict(type='photo',task='先查具体对象官方媒体库、作者页、博物馆或可复用图库，核对人名、原始出处、型号和用途。'))
    return rows

def suggest(text):
    hits=[{'kind':k,'try':desc} for pattern,k,desc in CHOICES if re.search(pattern,text)]
    return hits or [{'kind':'custom','try':'给这句里的对象画出前后两态。需要新结构时接入自定义 SVG、Canvas 或逐帧模型。'}]

def brief(pitch):
    subject=' '.join(str(pitch.get(k,'')) for k in ['question','firstFrame','experiment','visual'])
    path=Path(__file__).resolve().parents[1]/'curriculum/shot-ideas.json'
    ideas=json.loads(path.read_text('utf-8-sig')) if path.exists() else {}
    return {'teaching':{
          'topic':pitch.get('userIdea') or pitch.get('question') or pitch.get('title'),
          'start':'系统/概念全景科普先交 10 行以内“四幕骨架卡”确认：① 30 秒内立住是什么与痛点 → ② 核心能力按需求升级 → ③ 拆开底层原理 → ④ 进阶场景与边界收束。单点机制题再走单变量对照实验。',
          'develop':'不要为凑微实验砍掉最本质的核心原理。用 CameraRig 连续推拉、mist/ink/paper 三套皮肤和实时数据流把因果演出来。新名词在需要时就地讲清。',
          'anchors':'在 lesson.teaching 里填口播中的主题短名 subject，以及 definition、mechanism、extension、outcome 四处实际旁白 ID。prepare 后通读 data/teaching-review.md。',
          'guide':'references/narration-style.md'},
      'ideas':ideas.get(pitch.get('topicId'),[]),'subject':pitch.get('question',''),'opening':pitch.get('firstFrame',''),
      'singleChange':pitch.get('experiment',''),'candidates':suggest(subject),'research':hunt(subject),'default':'先通读整稿列出所有具名人物、实物、软件和动作音。逐项查找真实素材，不能只依赖关键词命中。',
      'review':['首帧里观众能直接看到什么？','只听开头，能说出本期在讲什么、用来做什么吗？','哪一处改变条件后，结果也跟着变？','静音时能看出结论吗？'],
      'guide':'references/shot-direction.md','examples':['examples/device.json','examples/director.json','examples/time-lens.json','examples/mail-route.json'],
      'gallery':'qa/interface-lab/index.html','references':'qa/direction-lab/index.html','materialGuide':'references/interface-and-sound.md'}

def outline(p):
    rows=[]
    for s in p['scenes']:
        parts=[b for b in p['narration'] if b['visualAnchor']==s['id']]
        lines=[]
        for b in parts:
            lines.append({'id':b['id'],'at':b['start'],'text':b['text'],'options':suggest(b['text']),'research':hunt(b['text'])})
        rows.append({'id':s['id'],'current':s.get('kind'),'duration':round(s['end']-s['start'],3),
                     'goal':s.get('visualChange'),'beats':lines})
    return {'timingSource':p['timingSource'],'guide':'references/shot-direction.md','scenes':rows}

def media(root,path):
    if not isinstance(path,str) or not path or '\\' in path or any(x in path for x in '?#%:') or Path(path).is_absolute():
        raise ValueError('Use a plain relative public file name')
    base=(root/'public').resolve()
    f=(base/path).resolve()
    f.relative_to(base)
    if not f.is_file():raise ValueError('Missing shot media '+path)
    return f

def assets(root,s,close_up=False):
    shot=s.get('shot',{})
    if s.get('kind')=='photo-focus':
        for item in shot['photos']:yield media(root,item['src'])
    if s.get('kind')=='time-lens':
        for path in shot['track']['frames']:yield media(root,path)
    if s.get('kind')=='source-plate':
        for item in shot['plates']:yield media(root,item['src'])
    if shot.get('sound') is False:return
    if 'sfx' in shot:
        for event in shot['sfx']:yield media(root,event['src'])
        return
    if close_up:
        yield from sorted((root/'public/models/foley').glob('*.wav'))
    if shot.get('sound') or close_up:
        sounds=json.loads((root/'src/landscape/director/accents.json').read_text('utf-8-sig'))
        for _,_,sound in sounds.get(s.get('kind'),[]):yield media(root,'models/desk-audio/'+sound+'.wav')

def number(x):
    return type(x) in (int,float) and math.isfinite(x)

def validate_shot(root,scene,beats,aligned,close_up=False):
    kind=scene.get('kind')
    cfg=scene.get('shot',{})
    def require(test,msg):
        if not test:raise ValueError(scene['id']+' / '+str(kind)+' · '+msg)
    def line(value,units=25):
        return isinstance(value,str) and value.strip() and value.isprintable() and sum(1 if ord(ch)>127 else .61 for ch in value)<=units
    require(isinstance(cfg,dict) and cfg.get('look','mist') in ('mist','ink','paper') and type(cfg.get('sound',False))==bool,'Check look and sound')
    if 'sfx' in cfg:
        import wave
        fx=cfg['sfx']
        require(isinstance(fx,list) and cfg.get('sound',True),'sfx requires sound and a list')
        cues=scene['motionCues']
        times=[beats[c['beatId']]-scene['start'] if aligned else c['at'] for c in cues]+[scene['end']-scene['start']]
        for event in fx:
            require(isinstance(event,dict) and type(event.get('cue'))==int and 0<=event['cue']<len(cues),'Invalid sound cue')
            i=event['cue']
            require(number(event.get('offset')) and 0<=event['offset']<times[i+1]-times[i] and number(event.get('gain')) and 0<event['gain']<=1,'Check sound offset and gain')
            file=media(root,event.get('src'))
            require(file.suffix.lower()=='.wav','Import the sound with desk-foley.py')
            try:
                with wave.open(str(file),'rb') as stream:
                    require(stream.getframerate()==48000 and stream.getnchannels()==1 and stream.getsampwidth()==2 and 1200<=stream.getnframes()<=96000,'Use short mono PCM 48 kHz')
            except (wave.Error,EOFError) as err:raise ValueError('Invalid custom sound') from err
    if kind not in KINDS:return
    from PIL import Image
    def aspect(src):
        file=media(root,src)
        with Image.open(file) as im:
            require(im.format in ('PNG','JPEG','WEBP') and not getattr(im,'is_animated',False),'Use a static frame, PNG/JPEG/WebP')
            return im.width/im.height
    if kind=='source-plate':
        rows=cfg.get('plates')
        require(isinstance(rows,list) and rows and type(cfg.get('capture',False))==bool,'Supply plates and a boolean capture flag')
        for row in rows:
            require(isinstance(row,dict) and all(isinstance(row.get(k),str) and row[k].strip() for k in ('credit','source','use')),'Record the source, author and use of each real photo or screenshot')
            require(number(row.get('aspect')) and abs(aspect(row.get('src'))-row['aspect'])<.003,'Wrong source aspect')
            with Image.open(media(root,row['src'])) as img:width,height=img.size
            points=row.get('points')
            require(isinstance(points,list) and len(points)<=5 and all(isinstance(pt,list) and len(pt)==2 and all(number(v) and 0<=v<=1 for v in pt) for pt in points),'Check the pin coordinates')
            require('label' not in row or line(row['label'],10 if row.get('labelPlace')=='right' else 12),'Use a short callout')
            require(not row.get('still') or row.get('from')==row.get('to'),'Keep reference portraits stationary')
            require(not cfg.get('capture') or not row.get('textFree'),'A screenshot must include a measured minimum glyph')
            for key in ['from','to']:
                box=row.get(key)
                require(isinstance(box,list) and len(box)==4 and all(number(v) for v in box),'Supply normalized view rectangles')
                x,y,w,h=box
                require(min(x,y)>=0 and min(w,h)>0 and x+w<=1.000001 and y+h<=1.000001,'Source view beyond photo')
                mul=min(1640/(width*w),710/(height*h))
                for u,v in points:
                    require(abs(u-x-w/2)*mul*width<760 and abs(v-y-h/2)*mul*height<291,'Keep every marker visible in both source views')
                if cfg.get('capture') or 'minGlyph' in row:
                    require(number(row.get('minGlyph')) and 0<row['minGlyph']<=height and mul*row['minGlyph']>=48,'Text below 48px. Take a tighter view, larger UI or a second shot')
        minimum=[.66,1.57]*len(rows)
    elif kind=='photo-focus':
        photos=cfg.get('photos')
        require(isinstance(photos,list) and photos,'Supply shot.photos')
        for pic in photos:
            require(isinstance(pic,dict) and number(pic.get('aspect')),'Supply source width / height')
            require(abs(aspect(pic.get('src'))-pic['aspect'])<.003,'Wrong image aspect')
            roi=pic.get('focus')
            require(isinstance(roi,list) and len(roi)==4 and all(number(v) for v in roi),'Provide normalized [x,y,width,height]')
            x,y,w,h=roi
            require(min(x,y)>=0 and min(w,h)>0 and x+w<=1.000001 and y+h<=1.000001,'Focus leaves the source image')
            require('label' not in pic or line(pic['label'],32),'Shorten label')
            if close_up:
                require(pic.get('textFree') is True or number(pic.get('minGlyph')),'Measure photo text or mark a text-free photo')
                if pic.get('textFree') is not True:
                    with Image.open(media(root,pic['src'])) as im:
                        require(pic['minGlyph']*min(1640/im.width,666/im.height)>=48,'Overview has small print. Use source-plate with tighter views')
        minimum=[.76,1.98]*len(photos)
    elif kind=='mail-route':
        mail=cfg.get('mail')
        require(cfg.get('look','mist')=='mist' and isinstance(mail,dict) and line(mail.get('reply'),10) and line(mail.get('to'),5) and line(mail.get('subject'),12),'Use mist with a short reply, recipient and subject')
        if close_up:
            require(line(mail['subject'],8) and line(mail.get('body','请准时参加。'),10) and line(mail.get('prompt','发邮件给'+mail['to']+'，'+mail['subject']+'。'),23) and line(mail.get('sender','发件人'),5),'Keep the visible mail fields short and legible')
        minimum=[3.3,2.2,2.23,1.29,2.81] if close_up else [1,1.55,1.65,1.29,1.67]
    elif kind=='terminal-run':
        sh=cfg.get('shell')
        require(isinstance(sh,dict) and all(line(sh.get(k),31) for k in ('name','command','changed','result')),'Use short, complete terminal input and output')
        rows=sh.get('output')
        require(isinstance(rows,list) and 1<=len(rows)<=4 and all(line(row,34) for row in rows),'Use 1–4 output rows')
        require(type(sh.get('highlight'))==int and 0<=sh['highlight']<len(rows),'Invalid error row index')
        minimum=[.7,1.1,.7,.75]
    elif kind=='layer-model':
        sh=cfg.get('stack')
        require(isinstance(sh,dict) and line(sh.get('detail'),15) and line(sh.get('title'),22),'Give one layer a concise explanation')
        rows=sh.get('layers')
        require(isinstance(rows,list) and 2<=len(rows)<=5 and all(line(v,13) for v in rows),'Use 2–5 short layer names')
        require(type(sh.get('active'))==int and 0<=sh['active']<len(rows),'Invalid layer index')
        minimum=[.76,.85,1.18,.77]
    else:
        track=cfg.get('track')
        require(isinstance(track,dict) and line(track.get('subject'),16) and line(track.get('hint'),18),'Name the experiment and the replay')
        times=[track.get(k) for k in ('before','start','end','after','duration')]
        require(all(number(v) for v in times) and 0<=times[0]<times[1]<times[2]<times[3]<=times[4],'Expected before < start < end < after <= duration')
        a,b,c,d,_=times
        interval=track.get('review',[b,c])
        require(isinstance(interval,list) and len(interval)==2 and all(number(v) for v in interval) and a<=interval[0]<=b and c<=interval[1]<=d,'Review must contain event within the sample gap')
        require(abs(sum(interval)-b-c)<.00001,'The replay samples are centered on the event')
        frames=track.get('frames')
        require(isinstance(frames,list) and len(frames)>=3,'Supply ordered with-event and without-event frames')
        require(all(abs(aspect(f)-1.6)<.003 for f in frames),'Time lens expects 8:5 frames with action inside the central 76% height')
        minimum=[.9,4.1,2.59,1.93,3.14,2.97,1.75,1.89,5.32]
    cues=scene['motionCues']
    times=[beats[c['beatId']]-scene['start'] if aligned else c['at'] for c in cues]
    require(len(times)==len(minimum),f'Expected {len(minimum)} narration cues')
    for t,end,needed,cue in zip(times,times[1:]+[scene['end']-scene['start']],minimum,cues):
        require(number(t) and t>=-.025 and end-t>=needed-.001,f"Leave {needed}s for {cue['beatId']} before next action")

def concerns(lesson,metric):
    flags=[]
    for s in lesson['scenes']:
        if s['end']-s['start']>24:
            flags.append({'key':'layout:'+s['id'],'at':s['start'],'ask':'同一场景超过 24 秒。哪几个动作改变了画面的主角和构图？'})
    for a,b in metric['quietIntervals']:
        if a<5 or b-a>=4.8:
            flags.append({'key':f'quiet:{a:.1f}-{b:.1f}','at':a,'ask':'读图还是等待？写明观众要找的对象和下一次变化。'})
    if metric['aboveOnePct']<12:
        flags.append({'key':'small-motion','at':0,'ask':'全片大部分变化很小。静音缩小观看，检查是否只有指针、波形或角标在动。'})
    if lesson.get('closeUp'):
        flags.append({'key':'phone','at':0,'ask':'看完整手机尺寸检查片。记录最密集镜头、图内字和字幕能否读清。'})
        flags.append({'key':'sound','at':0,'ask':'复听旁白和音效混合轨，核对按键、结果、音量和停顿。'})
        if any(s.get('kind') in ('mac-chat','mail-route','source-plate','terminal-run','photo-focus') for s in lesson['scenes']):
            flags.append({'key':'sources','at':0,'ask':'说明对照的真实界面、实物照片出处和哪些内容是模拟。'})
    return flags

def review(proof,diagnostic):
    check=diagnostic.get('direction')
    if not isinstance(check,dict) or 'flags' not in check:raise ValueError('Run check-motion-holds.py on this proof with shot diagnostics')
    notes=proof.get('directionNotes',{})
    for key in ['opening','result']+[item['key'] for item in check['flags']]:
        if not isinstance(notes.get(key),str) or not notes[key].strip():
            raise ValueError('Review the actual proof. Describe visible object and change in directionNotes.'+key)

