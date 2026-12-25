"""Measure separated bar-chart panels with a shared horizontal legend on the original bitmap."""
from pathlib import Path
import argparse
import json
import unicodedata

import numpy as np
from PIL import Image

from episode_paths import resolve_episode_dir
from glyph_measurement import recognize, digest


def runs(mask, gap):
    idx = np.flatnonzero(mask)
    return [(int(p[0]), int(p[-1])+1) for p in np.split(idx,np.flatnonzero(np.diff(idx)>gap)+1) if len(p)]


def groups(mask, count):
    """Partition on the widest whitespace gutters. Never cut an inked row or column."""
    blocks = runs(mask, 1)
    if len(blocks)<count:
        raise ValueError('分栏有连线或缺乏独立留白。核对行列数或使用逐项量框。')
    cuts = sorted(sorted(range(1,len(blocks)), key=lambda i: blocks[i][0]-blocks[i-1][1],
                         reverse=True)[:count-1])
    return [(blocks[i][0],blocks[j-1][1]) for i,j in zip([0]+cuts,cuts+[len(blocks)])]


def ink_box(mask, x0,y0,x1,y1):
    ys,xs=np.nonzero(mask[y0:y1,x0:x1])
    if not len(ys):
        raise ValueError('未找到榜名、柱顶分数或图例，检查原图。')
    return [x0+int(min(xs)),y0+int(min(ys)),int(max(xs)-min(xs)+1),int(max(ys)-min(ys)+1)]


def panel_map(path, columns, rows, series, selected, ocr=True):
    if not (1<=columns<=12 and 1<=rows<=8 and 1<=selected<=series<=10):
        raise ValueError('核对行列和系列，编号从 1 开始。')
    with Image.open(path) as im:
        rgb = np.asarray(im.convert('RGB'))
    h,w = rgb.shape[:2]
    # The scoped format has a white background, spaced bar clusters and one bottom legend.
    ink=rgb.min(2)<224
    if np.mean(ink)>.56:
        raise ValueError('自动分格只用于白底、各榜留白分隔的柱状图。')
    bands = groups(ink.any(1),rows+1)
    lt,lb=bands[-1]
    if lt<.72*h or lb-lt>.12*h:
        raise ValueError('未找到底部单行共用图例。')
    legend=[[a,lt,b-a,lb-lt] for a,b in groups(ink[lt:lb].any(0),series)]
    # Confirm every swatch has its own label; do not silently split a name.
    if min(box[2] for box in legend) < (lb-lt)*2:
        raise ValueError('色块和系列名无法可靠分组，请核对系列数。')
    # Locate the measured swatch. It also identifies this series in each chart.
    chip = legend[selected-1]
    swatch = runs(ink[lt:lb,chip[0]:chip[0]+chip[2]].any(0),1)[0]
    color = rgb[(lt+lb)//2,chip[0]+swatch[1]//2].astype('int16')
    if min(color)>223:
        raise ValueError('选中系列没有可辨认的色块。')
    words=[]
    if ocr:
        try:
            words=[word for line in recognize(path)['lines'] for word in line['words']]
        except ValueError:
            pass  # The crop measurements still work without a local language pack.
    def label(box):
        x,y,bw,bh=box
        hits=[p for p in words if x-2<=p['x']+p['width']/2<=x+bw+2 and y-2<=p['y']+p['height']/2<=y+bh+2]
        return unicodedata.normalize('NFKC',''.join(p['text'] for p in sorted(hits,key=lambda p:p['x']))).replace('·','.')
    body=ink[:bands[-2][1]]
    cols=groups(body.any(0),columns)
    panels=[]
    for top,bottom in bands[:-1]:
        for left,right in cols:
            x,y,bw,bh=ink_box(ink,left,top,right,bottom)
            if bw < .48*w/columns or bh < .48*h/rows:
                raise ValueError('榜单的边界异常。核对每行每列，标题与整组柱都需保留。')
            # The first text band is the title, the next band above the matching bar is the score.
            titleEnd=runs(ink[y:y+bh,x:x+bw].any(1),max(1,round(bh*.012)))[0][1]
            title=ink_box(ink,x,y,x+bw,y+titleEnd)
            match=np.max(np.abs(rgb[y+titleEnd:y+bh,x:x+bw].astype('int16')-color),axis=2)<=10
            bars=runs(match.sum(0)>=max(2,round(bh*.009)),1)
            if len(bars)!=1 or bars[0][1]-bars[0][0]<.035*bw:
                raise ValueError(f'第 {len(panels)+1} 格找不到唯一同色柱。请分组测量。')
            l,r=bars[0]
            bar_y=y+titleEnd+int(np.flatnonzero(match[:,l:r].any(1))[0])
            gaps=[(a,b) for a,b in runs(ink[y+titleEnd:bar_y,x+l:x+r].any(1),max(1,round(bh*.009))) if b-a>=.025*bh]
            if not gaps:
                raise ValueError('柱顶分数无法与图形分开。')
            a,b=gaps[-1]
            # Include the full score, even if it slightly overhangs a bar.
            edge=max(1,int(bw/series*.49))
            mid=x+(l+r)//2
            score=ink_box(ink,max(x,mid-edge),y+titleEnd+a,min(x+bw,mid+edge),y+titleEnd+b)
            if score[3]>.14*bh or score[3]<.025*bh:
                raise ValueError('柱顶分数测量异常。')
            panels.append(dict(index=len(panels)+1,bounds=[x,y,bw,bh],title=title,score=score,
                               titleHint=label(title),scoreHint=label(score),glyphPx=min(title[3],score[3])))
    return dict(sourceSha256=digest(path),width=w,height=h,columns=columns,rows=rows,series=series,
                selected=selected,legend=legend,panels=panels)


def panel_view(spec, sw, sh, width, height, inset, *, controls_left=None):
    """Lay out intact score panel and unchanged swatch+name pairs. No generated chart labels."""
    from reading_director import rect
    data=spec['panel']
    x,y,w,h=rect(spec['contextPx'],sw,sh)
    if not isinstance(data,dict) or not data.get('sourceSha256') or not data.get('legend'):
        raise ValueError('分榜需要原图实测的底部图例。')
    for key in ('score','title'):
        a,b,c,d=rect(data[key],sw,sh)
        if not (x<=a and y<=b and a+c<=x+w and b+d<=y+h):
            raise ValueError('分榜会切掉榜名或得分。')
    chips=[rect(r,sw,sh) for r in data['legend']]
    if any(b<y+h for a,b,c,d in chips):
        raise ValueError('共用图例与分榜发生重叠。')
    # Preserve series order. Pick the fewest rows that fit at reading size.
    safe=width-inset*2
    row_h=max(r[3] for r in chips)
    for count in range(len(chips),0,-1):
        lines=[chips[k:k+count] for k in range(0,len(chips),count)]
        fit=min((safe-(len(line)-1)*30)/sum(r[2] for r in line) for line in lines)
        if fit*row_h>=36:
            break
    ls=min(fit,40/row_h,2.5)
    if controls_left is not None:
        # Keep each source chip intact. Keep the same row count, scaling only
        # if we can still read the legend in the mobile viewport.
        clear_width=2*(controls_left-width/2-4)
        quiet_fit=min((clear_width-(len(line)-1)*30)/sum(r[2] for r in line) for line in lines)
        ls=min(ls,max(30/row_h,quiet_fit))
    legend_h=(ls*row_h+10)*len(lines)+10
    plot_h=height-legend_h
    glyph=min(data['score'][3],data['title'][3])
    scale=min(safe/w,(plot_h-32)/h,2.5)
    if controls_left is not None:
        sx,_,score_w,_=data['score']
        center=sx+score_w/2-(x+w/2)
        # Budget the expanded ink, even when the last series is on the right.
        reach=max(w/2,center+score_w*(.76 if spec.get('scoreGlass',True) else .5))
        scale=min(scale,max(30/glyph,(controls_left-width/2-4)/reach))
    if ls*row_h<28 or glyph*scale<30-1e-6 or plot_h<height*.60:
        raise ValueError('该分榜与图例无法同时读清，请换高清原件或单项原图。')
    pieces=[]
    for i,line in enumerate(lines):
        left=(width-sum(r[2]*ls for r in line)-(len(line)-1)*30)/2
        for a,b,c,d in line:
            pieces.append(dict(x=a,y=b,width=c,height=d,left=left,top=plot_h+10+i*(ls*row_h+10),scale=ls))
            left+=c*ls+30
    return dict(bounds=dict(x=x,y=y,width=w,height=h),glyphPx=round(glyph*scale,2),scale=scale,
                panelLayout=dict(plotHeight=plot_h,scale=scale,legend=pieces,score=data['score'],selected=data['selected']),
                anchorText=spec['anchorText'],sentenceNumber=spec.get('sentenceNumber'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date')
    parser.add_argument('--episode-dir')
    parser.add_argument('--asset',required=True)
    for k in ('columns','rows','series','selected'):
        parser.add_argument('--'+k,type=int,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    from visual_v5 import local_file
    ep=resolve_episode_dir(args.episode_dir,args.date)
    source=local_file(ep/'public',args.asset)
    if not source:
        parser.error('使用本期 public 下的原件。')
    try:
        result=panel_map(source,args.columns,args.rows,args.series,args.selected)
    except ValueError as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for row in result['panels']:
        print(row['index'],row['titleHint'],row['scoreHint'],row['bounds'])
    print('核对原图上的榜名、得分和系列。OCR 只给提示。',args.output)


if __name__=='__main__':
    main()
