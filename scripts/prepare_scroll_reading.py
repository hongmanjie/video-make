"""Prepare real-pixel long screenshot reading patches; never changes script/audio/QA."""
from pathlib import Path
import argparse,hashlib,json,math
from PIL import Image
from attachment_reveal import RECT, contains
from media_stage import dimensions, episode_presentation
from scroll_reading import column_bounds


def nonnegative(value, name):
    if type(value) not in (int,float) or not math.isfinite(value) or value < 0:
        raise ValueError(f'{name} must be finite nonnegative milliseconds.')
    return value


def measured_target(row, column_x, column_width, height, visible, margin):
    target = row.get('targetBounds')
    if target is None:
        return None
    if (not isinstance(target, dict) or not all(type(target.get(k)) is int for k in RECT) or
            min(target['width'],target['height']) <= 0 or
            not contains({'x':column_x,'y':0,'width':column_width,'height':height},target) or
            target['height'] + 2*margin > visible):
        raise ValueError('Measure one complete paragraph that fits inside the reading viewport.')
    return target

def prepare(ep,plan):
    ep=Path(ep).resolve(strict=True);public=ep/'public';source=(public/plan['asset']).resolve();source.relative_to(public.resolve())
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    if digest!=str(plan.get('sourceSha256','')).lower():raise ValueError('Measure the retained original; source hash changed or missing')
    with Image.open(source) as image:w,h=image.size
    presentation = episode_presentation(ep)
    width,height=dimensions(presentation)
    overview = nonnegative(plan.get('overviewMs',0),'overviewMs')
    if ('column' in plan or overview) and presentation < 5:
        raise ValueError('The measured reading column and overview use the current fixed 4:3 stage.')
    column_x, column_width = column_bounds(plan,w)
    visible=height/width*column_width;maximum=h-visible
    if maximum<=24/width*column_width:raise ValueError('This source fits normally; use an unchanged contain image')
    margin = 8*column_width/width
    rows=[]
    previous_end = None
    for index,row in enumerate(plan['segments']):
        a = row.get('fromY',0 if previous_end is None else previous_end)
        if type(a) not in (int,float) or not math.isfinite(a) or not 0 <= a <= maximum:
            raise ValueError('Choose forward/held viewports in actual source pixels.')
        target = measured_target(row,column_x,column_width,h,visible,margin)
        b = row.get('toY')
        if target:
            target_end = target['y'] + target['height']
            min_stop = target_end + min(margin,h-target_end) - visible
            max_stop = target['y'] - min(margin,target['y'])
        if b is None and target:
            b = a if min_stop <= a <= max_stop else min(maximum,max_stop,max(a,min_stop,target['y']-visible*.26))
        if b is None:
            raise ValueError('Supply toY in source pixels or measure the complete targetBounds.')
        if not all(type(n) in {int,float} and math.isfinite(n) and 0<=n<=maximum for n in (a,b)) or b<a:raise ValueError('Choose forward/held viewports in actual source pixels; keep the complete key statement visible')
        if 'column' in plan and previous_end is not None and a != previous_end:
            raise ValueError('Start each reading segment where the previous one stopped to avoid a jump.')
        if target and not min_stop <= b <= max_stop:
            raise ValueError('This stop cuts the target; move toY so the entire paragraph and its edges are visible.')
        if not row.get('cueIds') or not row.get('reason'):raise ValueError('Bind existing cueIds and the concrete reading goal; one viewport may span many sentences')
        intro = overview if index == 0 else 0
        hold_start = nonnegative(row.get('holdStartMs',intro),'holdStartMs')
        hold_end = nonnegative(row.get('holdEndMs',0),'holdEndMs')
        if b != a and hold_start < intro:
            raise ValueError('The initial hold must cover the full overview push before scrolling.')
        scroll = {'from':a/maximum,'to':b/maximum,'holdStartMs':hold_start,'holdEndMs':hold_end}
        if 'column' in plan:
            scroll['column'] = {'x':column_x,'width':column_width}
        if intro:
            scroll['overviewMs'] = intro
        rows.append({'cueIds':row['cueIds'],'reason':row['reason'],'mediaPatch':{'asset':plan['asset'],'kind':'image','fit':'contain','focus':'50% 50%','imageWidth':w,'imageHeight':h,'imageEffect':'none','camera':None,'focusPush':None,'callouts':[],
            'cropLineage':None,'presentationPolicyVersion':2,'evidenceView':{'mode':'full','claim':row['reason']},'qualityReview':None,'annotationReview':None,
            'scroll':scroll,'textSelection':None,'whyThisFrame':row['reason']},
            'visibleSourceHeight':visible,'fromY':a,'toY':b,'sourceSha256':digest,'qualityReview':'needs-review',
            'note':'Apply to the retained source media and preserve its provenance and translation. Set readability.presentation=scroll and measure marks in full-source coordinates after the view settles.'})
        previous_end = b
    return {'version':1,'sourceAsset':plan['asset'],'sourceSha256':digest,'segments':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--episode-dir',required=True);p.add_argument('--plan',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    result=prepare(a.episode_dir,json.loads(Path(a.plan).read_text(encoding='utf-8-sig')));out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'output':str(out),'segments':len(result['segments']),'ttsRequests':0}))
