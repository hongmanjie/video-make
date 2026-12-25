from PIL import Image, ImageDraw, ImageFilter, ImageFont
from functools import lru_cache
import os
import re
from math import ceil
from pathlib import Path
@lru_cache(64)
def font(size,weight=720,sans=False):
    env='V5_SANS' if sans else 'V5_SERIF'
    filename=('NotoSansSC' if sans else 'NotoSerifSC')+'-VF.ttf'
    f=ImageFont.truetype(os.environ.get(env,str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/filename)),size)
    f.set_variation_by_axes([weight])
    return f

@lru_cache(64)
def label(text,sz,base,highlight,sans=False):
    f=font(sz,sans=sans)
    tw=round(f.getlength(text.replace('*','')))
    if tw>906:raise ValueError(f'字幕过宽 {tw}px，先断句再排字 {text}')
    im=Image.new('RGBA',(tw+66,round(sz*1.98)))
    d=ImageDraw.Draw(im);x=33
    for i,part in enumerate(text.split('*')):
        d.text((x,im.height//2),part,font=f,anchor='lm',fill=highlight if i%2 else base,
               stroke_width=2,stroke_fill='#130f15d8')
        x+=f.getlength(part)
    shadow=Image.new('RGBA',im.size)
    shadow.paste((0,0,0,220),(0,5),im.getchannel('A').filter(ImageFilter.GaussianBlur(6)))
    return Image.alpha_composite(shadow,im)

def center(row):
    return row.get('y', 160 if row.get('lane')=='focus' else 1176)


def audit(plan):
    """Validate simultaneous text and return editing prompts on the source clock."""
    active=[]
    warnings=[]
    last=0
    fps=plan['fps']
    for row in plan['cues']:
        a,b=row['startMs'],row['endMs']
        text=row['text']
        lines=text.split('\n')
        lane=row.get('lane','main')
        delay=row.get('delay',230)
        size=row.get('size',57)
        if not last<=a<b<=plan['duration']*1000 or delay<0:
            raise ValueError('字幕需按出现时间排列，检查起止与延迟 '+text)
        last=a
        if lane not in ('main','focus') or len(lines)>2 or any(
                not s.replace('*','').strip() or s.count('*')%2 for s in lines):
            raise ValueError('检查字幕轨道、空行、行数和重音 '+text)
        y=center(row)
        height=size*(.6+.71*(len(lines)-1))
        if size<48 or not 124<=y<=1250 or y-height<0 or y+height>1440:
            raise ValueError('检查字号与字幕安全区 '+text)
        active=[r for r in active if r['endMs']>a]
        for r in active:
            if r.get('lane','main')==lane or len(lines)+len(r['text'].splitlines())>2:
                raise ValueError('字幕重叠，同屏只允许上下各一行 '+text)
            if abs(center(r)-y)<height+.6*r.get('size',57)+24:
                raise ValueError('上下字幕位置过近 '+text)
        active.append(row)
        reveal=a+(len(lines)-1)*delay
        if b-reveal<780:
            raise ValueError('最后一行来不及阅读 '+text)
        evidence=row.get('evidenceMs')
        if evidence is not None and not 0<=evidence<=reveal:
            raise ValueError('结论早于画面证据，检查 evidenceMs 或推迟最后一行 '+text)
        def chars(s):
            return len(re.sub(r'[\s*，。？！、：；「」…]', '', s))
        # Include fading and the second line's actual wait, even at non-integer fps.
        def pace(s,start):
            first=ceil((start+(0 if a==0 else 54))*fps/1000-1e-8)
            stop=ceil((b-65)*fps/1000-1e-8)
            return chars(s)*fps/max(1,stop-first)
        speed=max(pace(text,a),pace(lines[-1],reveal))
        stamp=f'{a/1000:.2f}s '+text.replace('\n',' / ')
        if speed>7:
            warnings.append(f'{stamp}　最快 {speed:.1f} 字/秒，试删字或提早出第二行')
        if text.count('*')>2:
            warnings.append(stamp+'　多处重音，试只留一个变化量')
        if len(active)>1:
            other=active[0]
            if a-other['startMs']<400:
                warnings.append(stamp+'　两处同时起字，试先指方向再解释')
            combined=pace(other['text']+text,other['startMs']) if other['endMs']<=b else (
                1000*(chars(other['text'])+chars(text))/(other['endMs']-other['startMs']))
            if combined>7:
                warnings.append(stamp+'　上下两行合读偏快，试让其中一句退场')
    return warnings


class TextTrack:
    def __init__(self,score):
        self.lines=score['cues']
        for row in self.lines:
            for line in row['text'].splitlines(): self.ink(row,line)
    def ink(self,c,s):
        return label(s,c.get('size',57),'#fffaf1',c.get('color','#ffda86'),c.get('sans',False))
    def paint(self,im,t):
        ms=t*1000;scale=im.width/1080
        for c in self.lines:
            start=c['startMs'];end=c['endMs']
            if not start<=ms<end: continue
            lines=c['text'].splitlines();sz=c.get('size',57)
            for j,line in enumerate(lines):
                dt=ms-start-j*c.get('delay',230)
                if dt<0:continue
                alpha=min(1,(dt+35)/178,(end-ms)/129)
                if start==0:alpha=min(1,(end-ms)/129)
                pos=center(c)+(j-(len(lines)-1)/2)*sz*1.42
                a=self.ink(c,line)
                if scale!=1:a=a.resize((round(a.width*scale),round(a.height*scale)),Image.Resampling.LANCZOS)
                mask=a.getchannel('A')
                if alpha<1:mask=mask.point(lambda i:i*alpha)
                im.paste(a,((im.width-a.width)//2,round((pos+10*(1-alpha)**2)*scale-a.height/2)),mask)
        return im
