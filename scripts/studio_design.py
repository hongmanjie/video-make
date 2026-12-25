"""Plan safe edge fills and spoken diagrams. Never invent a value or change the source."""
import math
import re

from PIL import Image, ImageChops
from media_stage import CENTERED_WIDTH, CENTERED_INSET, FIXED, PHONE_SAFE

W, H = FIXED['width'], FIXED['height']
METRIC = re.compile(r'(?<![\d.])(\d{1,7}(?:\.\d+)?)\s*(%|％|分|倍|秒|毫秒|美元|元|万|亿|GB|MB|ms|tok/s)$')

# Suggestions only. A producer checks meaning, the underlying shot and the unit.
ACTION = re.compile(r'看屏幕|点鼠标|动鼠标|敲键盘|语音打断|连按两下\s*Esc|点击确认|选择文件|输入指令|'
                    r'打开网页|读取文件|解析文档|调用工具|获取数据|生成代码|写代码|跑测试|运行测试|'
                    r'修复错误|提交代码|上传图片|生成图片|生成视频|下载文件|识别语音|生成字幕|'
                    r'实时画面流|语音输入|语音输出|提取关键帧|导出视频|检索资料|分析数据|生成报告',re.I)


def suggestions(sentences):
    result = []
    for number,sentence in enumerate(sentences,1):
        terms = [p for p in ACTION.findall(sentence) if sentence.count(p)==1]
        if len(terms)<2:
            continue
        terms=terms[-3:]
        style='keys' if any(re.search('打断|Esc|回车|接管',p,re.I) for p in terms) else 'flow'
        args=', '.join(repr(p) for p in terms)
        result.append(dict(sentenceNumber=number,phrases=terms,style=style,
                           example=f"clip = motion_card(clip, {number}, {args}, style='{style}', hold_ms=900)"))
    return result


def diagram(style, phrases):
    if style not in ('auto', 'flow', 'keys', 'compare') or not 2 <= len(phrases) <= 3:
        raise ValueError('motion_card 用 flow、keys 或 compare，同一句选 2–3 个依次出现的短语。')
    if any(not isinstance(p,str) or not p.strip() or len(p)>12 for p in phrases) or len(set(phrases)) != len(phrases):
        raise ValueError('动画短语需要互不重复，每个不超过 12 字。')
    if style == 'auto':
        style = 'keys' if any(re.search(r'键|鼠标|[Ee]sc|[Cc]trl|[Cc]md|回车|点击|指令',p) for p in phrases) else 'flow'
    result = {'style':style}
    if style == 'compare':
        hits = [METRIC.search(p) for p in phrases]
        if (not all(hits) or len({h[2].replace('％','%') for h in hits}) != 1 or
                any(not p[:h.start()].strip() or p[h.start()-1:h.start()] in ('-','−','+','~','至','到','约','超','<','>')
                    for p,h in zip(phrases,hits))):
            raise ValueError('compare 每项需带对象名和同单位非负实数，范围或不同口径请用普通文字卡。')
        values = [float(h[1]) for h in hits]
        if not max(values):
            raise ValueError('全零数据请用文字卡。')
        result['bars'] = [{'name':p[:h.start()].strip(),'value':p[h.start():], 'ratio':v/max(values)}
                          for p,h,v in zip(phrases,hits,values)]
    return result


def motion_card(source, sentence_number, *phrases, style="auto", hold_ms=1100):
    """Use on a stable clip. The timeline resolves every phrase on the aligned voice."""
    diagram(style,phrases)
    if type(sentence_number) is not int or sentence_number<1 or type(hold_ms) is not int or not 600<=hold_ms<=1800:
        raise ValueError('motion_card 句序从 1 开始，停留时间为 600–1800 毫秒。')
    spec=dict(sentenceNumber=sentence_number,phrases=list(phrases),motionStyle=style,holdMs=hold_ms)
    return {**source,'textCards':[*source.get('textCards',[]),spec]}


def measure(path, allow_zoom):
    """Only expand through verified uniform outside columns. Any ink limits both sides."""
    with Image.open(path) as source:
        if getattr(source,'is_animated',False) or source.width*source.height > 32_000_000:
            return None
        if ('transparency' in source.info or
                ('A' in source.getbands() and source.getchannel('A').getextrema()[0] < 255)):
            return None
        im = source.convert('RGB')
    w,h = im.size
    scale = min(CENTERED_WIDTH/w,H/h)
    if w*scale < CENTERED_WIDTH-0.01:
        return None
    # Estimate the background from the edges only. Never clone text into the bleed.
    samples = [im.getpixel((x,round((h-1)*i/16))) for x in (0,w-1) for i in range(17)]
    color = tuple(sorted(ch)[len(samples)//2] for ch in zip(*samples))
    flat = sum(max(abs(a-b) for a,b in zip(px,color)) <= 9 for px in samples) >= 27
    result = dict(width=CENTERED_WIDTH, height=round(h*scale,3), inkInset=0)
    if not flat:
        # Only broad colour bands. No reflected letters or invented UI at the edges.
        strip = max(1,min(8,w//80))
        result['edges'] = [['#%02x%02x%02x' % pixel for pixel in
                            im.crop((x,0,x+strip,h)).resize((1,16),Image.Resampling.BOX).getdata()]
                           for x in (0,w-strip)]
        return result
    result['paper'] = '#%02x%02x%02x' % color
    if allow_zoom:
        delta = ImageChops.difference(im,Image.new('RGB',im.size,color))
        bbox = delta.point([0 if k<=3 else 255 for k in range(256)]*3).getbbox()
        if bbox:
            inset = max(0,min(bbox[0],w-bbox[2])-2)
            scale = min(W/w,H/h,CENTERED_WIDTH/(w-2*inset))
            result.update(width=math.floor(w*scale+1e-6),inkInset=inset)
            result['height'] = h*result['width']/w
    return result


def build(timeline,public,control_safe=()):
    if not isinstance(control_safe,(list,tuple)) or not all(isinstance(a,str) for a in control_safe):
        raise ValueError('controlSafeAssets 填需要避开右侧按钮的横向原图路径列表。')
    shots = timeline.get('visualShots',[])
    motion = timeline.get('accountMotionPolicy') or {}
    fixed = {s[k] for s in motion.get('focusTransitions',[]) for k in ('id','previousId')}
    for switch in motion.get('imageTransitions',[]):
        if switch.get('preset','').find('attachment') >= 0:
            fixed.update([switch.get('id'),switch.get('previousId')])
    protected = [b for b in timeline.get('storyBeats',[]) if b['kind'] in ('aa-score','evidence-lift')]
    assets = {}
    for shot in shots:
        m = shot.get('media') or {}
        if (m.get('kind')!='image' or m.get('fit','contain')!='contain' or m.get('stageSubjectScale')
                or any(m.get(k) for k in ('scroll','textSelection','camera','focusPush','stageFill'))):
            continue
        asset = m['asset']
        fps = timeline.get('fps',30)
        # Only an explicitly selected plain still and its matching in-place lens
        # can share the player-safe transform. Keep camera moves in native space.
        locked = any(b['startFrame'] < shot['endMs']*fps/1000 and b['endFrame'] > shot['startMs']*fps/1000
                     and not (asset in control_safe and b['kind']=='evidence-lift'
                              and b['target']['asset']==asset and b.get('shotId')==shot['id'])
                     for b in protected)
        simple = not (locked or shot['id'] in fixed or m.get('callouts') or m.get('readFocus')
                      or m.get('cropLineage') or m.get('translationOverlay') or m.get('attachmentReveal')
                      or m.get('imageEffect','none') not in ('none',None) or m.get('viewerTextTreatment')
                      or m.get('focus','50% 50%') != '50% 50%')
        assets[asset] = assets.get(asset,True) and simple
    surfaces = {}
    for asset,simple in assets.items():
        path=(public/asset).resolve()
        path.relative_to(public.resolve())
        if path.is_file() and (plan:=measure(path,simple)):
            if asset in control_safe and simple:
                # Center the ink within the remaining column. The paper still fills the stage.
                usable=PHONE_SAFE['feedControlsLeft']-CENTERED_INSET-8
                plan.update(height=plan['height']*usable/plan['width'], width=usable,
                            offsetX=CENTERED_INSET+usable/2-W/2)
            surfaces[asset]=plan
    missing=[a for a in control_safe if 'offsetX' not in surfaces.get(a,{})]
    if missing:
        raise ValueError(f'{missing} 不是可独立调整的宽幅静图。复杂机位请在 read_focus 内重选完整区域。')
    return {'version':1,'surfaces':surfaces}


if __name__ == '__main__':
    import argparse
    import json
    from episode_content import load_namespace
    from episode_paths import resolve_episode_dir
    parser=argparse.ArgumentParser(description='查找适合演示的连续操作，不改稿、不生成媒体。')
    parser.add_argument('--date',required=True)
    root=resolve_episode_dir(None,parser.parse_args().date)
    content=load_namespace(root/'script/content.py')
    print(json.dumps(dict(episode=root.name,helperAvailable='motion_card' in content,
          suggested=suggestions(content['NARRATION_SENTENCES']),
          review='只选有解释价值的动作，clip 替换为本句素材。时间轴会核对词首、切镜、证据动作和声音。'),
          ensure_ascii=False,indent=2))

