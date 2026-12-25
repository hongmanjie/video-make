"""Create a fresh production unit. Recommendations are editable seeds, never old scripts."""
from pathlib import Path
import json
def run(args):
    from make import ROOT,path_for
    knowledge=getattr(args,'knowledge',False)
    pool=json.loads((ROOT/('knowledge.json' if knowledge else 'ideas.json')).read_text(encoding='utf8'))
    existing=list((ROOT/'episodes').glob('*/film.json'))
    reserved={json.loads(p.read_text(encoding='utf8')).get('seed') for p in existing}
    ideas=[v for v in pool if v['id'] not in reserved]
    if args.action=='ideas':
        for v in ideas:print(v['id'],v['question'],'\n ',v['mechanism'],'→',v['verify' if knowledge else 'callback'])
        if not ideas:print('当前方向已用完。按 AGENTS.md 从身边的反常现象再找三个。')
        return
    direct=args.idea.strip()
    front=getattr(args,'front','').strip()
    back=getattr(args,'back','').strip()
    if knowledge and back:raise ValueError('纯知识不搭配 --back')
    entry=None
    if direct:
        entry=next((v for v in pool if v['id']==direct),None)
    elif not (front or back):
        entry=next(iter(ideas),None)
        if not entry:raise SystemExit('先按 AGENTS.md 设计新题，用 --idea 写入。')
    title=entry['question'] if entry else front or direct or '待从前半段现象拟题'
    slug=args.id
    if not slug:
        nums=[int(p.parent.name.split('-')[0]) for p in existing if p.parent.name.split('-')[0].isdigit()]
        slug=f"{max(nums+[0])+1:03}-"+(entry['id'] if entry else 'custom')
    folder=path_for(slug)
    folder.mkdir(parents=True,exist_ok=False)
    from studio.soundtrack import choose
    try:
        _,music=choose(ROOT,folder,getattr(args,'track',None))
    except (OSError,ValueError):
        if not any(folder.iterdir()):folder.rmdir()
        raise
    print('本期用歌',music['song'])
    def put(name,text):(folder/name).write_text(text,encoding='utf8')
    p=dict(id=slug,seed=entry['id'] if entry else None,title=title,
           mode='knowledge' if knowledge else 'story',duration=26 if knowledge else 54,
           width=1080,height=1440,fps=48,cover=2,cues=[],shots=[],events={})
    if not knowledge:p['turn']=30
    if front or back:
        p['brief']={'front':front or (title if direct else ''),'back':back}
    put('film.json',json.dumps(p,indent=2,ensure_ascii=False))
    if knowledge:
        seed=('## 演示候选，先核验再定稿\n\n'+'\n'.join('- '+entry[k] for k in ['visual','mechanism','verify','check'])
              if entry else '## 指定方向\n\n'+title)
    elif front or back:
        seed=('## 本期指定方向\n\n- 前半段　'+(p['brief']['front'] or '从人物的具体动作反推合适的现象，再拟不剧透的标题。')
              +'\n- 后半段　'+(back or '从前面的因果关系找一个日常场景，让观众看见谁做了什么。')
              +'\n\n保留用户指定部分，缺的一侧由制作 AI 补齐。先看导演手册。')
    elif entry:
        seed='## 备选思路，核验后可以全换\n\n'+'\n'.join('- '+entry[k] for k in ['visual','mechanism','story','callback','check'])
    else:
        seed='按用户题目独立设计。'
    ending="""### 复验

哪个细节平时被遮住了？先让观众押一次。锁住机位和尺度，只改一个条件，记录两次结果。最后撤掉辅助线，在原装置上试配、叠合、反例或再跑一遍，让观众自己判断。shots 至少标异常、机制、对照、验证四帧。不加生活段或转场。""" if knowledge else """### 从现象接到生活

哪一个动作在后半段有了第二种意思？谁在什么地方做了什么？同一个量由谁承担？把显得亲切但换题也成立的结尾删掉。遮住最后一句，观众会怎么理解这个动作？

在 shots 填起因、变化、结果和人物回应。画出三帧并排看，依次是前段结果、后段第一帧、改变判断的新证据。写出视线坐标、方向和保留下来的细节。可以让原物继续动，第一句人话先落在原物上，再换场。在 film.json 用 turn 标出意义开始变化的时刻。画面和声音连续，不加过渡提示语。"""
    junction='撤去辅助线后的复验，改变条件后的结果' if knowledge else '转折前后连续八帧，视线和动作能否接上'
    put('story.md',f"""# {title}

{seed}

## 本期大纲

- 首帧哪个动作值得追？观众会猜什么？什么时候能亲眼推翻或确认？
- 改什么、保持什么？写出可复算的例子、资料链接、简化和失效条件。
- 这期最值得回看的半秒发生了什么？换一次视角或保留一条痕迹能揭开什么？

{ending}

## 动画分镜与试做

先读[动画最低标准](../../references/animation-quality.md)和[六片拆解](../../references/six-films.md)。以下表格按实际动作增删。先做最难的一段，用 motion --clean 试拍，再决定哪些地方缺字。

- 第一秒有什么变化，前三秒观众能猜什么？
- 做近景时哪处构造、受力关系、数据或操作可以验证原理？按什么依据校对？
- 画面里第一眼看哪？主体与背景用什么明暗、材质和层次分开？手机上怎么读清关键细节？

| 原片秒 | 动作与视线落点 | 新证据出现时刻 | 短句与出字时刻，或留白 | 声音 |
| --- | --- | --- | --- | --- |
| | | | | |

## 制作

本期歌曲由 music.json 记录。用代码建模和动画。先画关键帧，按因果安排时间，再把观众需要读的短句写进 film.json。按[声音工作流](../../references/sound.md)为本期生成 Sound 拟音和环境，试听起音后对准 events。哪一步撤掉声音更能看清动作？来源和授权留在本页。审看与修改记入 qa/review.md。
""")
    (folder/'qa').mkdir(exist_ok=True)
    put('qa/review.md',f"""# {slug} 成片审看

按[动画最低标准](../../../references/animation-quality.md)逐项核实。记录实际播放秒数，注明草稿或成片。把空栏换成所见问题、修改和复查结果，未查看的写明范围。不要预填通过。

| 检查项 | 文件与时间 | 实际看到或听到的内容 | 修改及复查 |
| --- | --- | --- | --- |
| 首秒动作、前三秒的悬念 | | | |
| 起因、变化、结果，对照证据和细节 | | | |
| 最快动作逐帧，接触、遮挡、惯性、无闪跳 | | | |
| 手机尺寸的焦点、光影、层次、关键字与读完时间 | | | |
| {junction} | | | |
| 同一段有字和无字对看，哪一行抢答或重复 | | | |
| 静音看因果、片尾去掉结论是否成立 | | | |
| 同步音效、音乐交接和尾音 | | | |
| 实际 MP4 解码、时间线核对、警告复查、看听范围 | | | |
""")
    put('scene.py',"""# self.size 是目标像素，t 是 film.json 原片秒数。每次取帧都从相同初始条件计算。
class Film:
    def __init__(self,plan,size):
        self.size=size
    def frame(self,t):
        raise NotImplementedError('按本期大纲设计画面，返回 PIL.Image，RGB 模式')
""")
    (folder/'sound').mkdir()
    put('sound.json',json.dumps(dict(clips=[],sha256={}),indent=2))
    put('sound-prompts.json','{}\n')
    put('effects.py',"""# 引擎会在这个空白底轨上叠加 sound.json 的拟音。歌曲由引擎单独处理。
from studio.audio import Mix
def effects(plan,path):
    Mix(plan['duration']).save(path)
""")
    print(str(folder),title)
    print('下一步阅读 story.md，先试拍关键动作。'+('纯知识直接做复验。' if knowledge else '用 turn 标记审看点，直接衔接两段。'))
