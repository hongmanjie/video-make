"""Measure a source-aligned Chinese translation layer without repainting evidence.

Prepare an unlabeled replacement of the long English article body.
Plan: sourceMedia (sourceTextScope=article-body), regions, reason, fontFile,
and optional outputBundle. Historical plans may declare chinese-evidence-v2.
Regions use native source-pixel rectangles and explicit sourceExcerpt/chineseText,
protectedTokens, backgroundColor, color, fontFamily, fontSize and contentRole.
No source image, episode code, narration or visual approval is written.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageFont

from chinese_evidence import LEGACY_POLICY, OVERLAY_MODE, POLICY as ARTICLE_POLICY, check_media
from episode_paths import resolve_episode_dir
from prepare_source_focus import atomic_write, json_bytes, output_lock, safe_path, sha, sha_bytes

POLICY='prepare-source-overlay-v1'


def wrap_text(text,font,width,protected_tokens):
    protected='|'.join(re.escape(t) for t in sorted(protected_tokens,key=len,reverse=True))
    pattern=(f'(?:{protected})|' if protected else '')+r'\n|[A-Za-z0-9][A-Za-z0-9._+%$/,:-]*|[^\S\n]+|.'
    tokens=re.findall(pattern,text)
    lines=[];current=''
    for token in tokens:
        if token=='\n':lines.append(current.rstrip());current='';continue
        if current and font.getlength(current+token)>width:
            lines.append(current.rstrip());current=token.lstrip()
        else:current+=token
    if current or not lines:lines.append(current.rstrip())
    return lines


def measured_region(region,font_file):
    result=copy.deepcopy(region)
    text=str(result.get('chineseText','')).strip()
    if not text:raise ValueError('Each region needs real Chinese text')
    width,height=(result.get(key) for key in ('width','height'))
    if not all(type(n) in {int,float} and math.isfinite(n) and n>0 for n in (width,height)):
        raise ValueError('Each region needs measured positive width/height')
    padding=result.setdefault('padding',0)
    line_height=result.setdefault('lineHeight',1.25)
    requested=result.get('fontSize')
    if not all(type(n) in {int,float} and math.isfinite(n) and n>0 for n in (requested,line_height)) or type(padding) not in {int,float} or not math.isfinite(padding) or padding<0:
        raise ValueError('Use positive requested source-pixel fontSize/lineHeight and non-negative padding')
    available_width,available_height=width-2*padding,height-2*padding
    if min(available_width,available_height)<=0:raise ValueError('Padding leaves no real text area')
    protected=result.setdefault('protectedTokens',[])
    if not isinstance(protected,list) or any(not isinstance(t,str) or not t.strip() for t in protected):
        raise ValueError('protectedTokens are explicit source-bound model/number/unit/condition strings')
    font=ImageFont.truetype(str(font_file),max(1,math.ceil(requested)))
    lines=wrap_text(text,font,available_width,protected)
    measured_width=max((font.getlength(line) for line in lines),default=0)
    measured_height=len(lines)*requested*line_height
    if measured_width>available_width or measured_height>available_height:
        raise ValueError(f"Chinese text does not fit the explicitly requested {requested}px font in {available_width}x{available_height}px "
            f"(requires {measured_width:.1f}x{measured_height:.1f}px). Enlarge the complete real text module, faithfully shorten without losing "
            "numbers/units/conditions, or use a larger faithful source crop; do not shrink to unreadable text or add a margin note.")
    result.update(fontSize=requested,lines=lines,review={'status':'needs-review',
        'reason':'Font metrics are objective preparation only; inspect faithful coverage and actual source/output/phone readability.'},
        measurement={'method':'Pillow-FreeType','fontFileSha256':sha(font_file),'requestedFontSize':requested,
            'availableWidth':available_width,'availableHeight':available_height,
            'textWidth':measured_width,'textHeight':measured_height,'lineCount':len(lines)})
    return result


def prepare(episode,plan,force=False):
    episode=Path(episode).resolve()
    if not isinstance(plan,dict) or not isinstance(plan.get('sourceMedia'),dict):
        raise ValueError('Use an actual complete sourceMedia dictionary')
    source=plan['sourceMedia'];media=copy.deepcopy(source)
    if source.get('kind','image')!='image':raise ValueError('Overlay preparation supports retained image evidence, not reconstructed video frames')
    if source.get('translationMode') in {'native','browser-translated'} or source.get('translation') in {'x-native','page-native','browser'}:
        raise ValueError('Use the already captured native/browser-translated Chinese source; do not relabel an available real translation as fallback')
    asset=safe_path(episode,'public/'+str(source.get('asset','')),('public','assets'))
    font_file=Path(str(plan.get('fontFile',''))).resolve()
    if not asset.is_file() or not font_file.is_file():raise ValueError('Provide the real retained image and an installed fontFile; do not invent measurements')
    if not isinstance(plan.get('regions'),list) or not plan['regions']:
        raise ValueError('Measure complete source text modules in regions')
    with Image.open(asset) as image:
        width,height=image.size
        if getattr(image,'n_frames',1)!=1:raise ValueError('Use a retained single image')
    regions=[measured_region(region,font_file) for region in plan['regions']]
    policy=plan.get('policy',ARTICLE_POLICY)
    if policy not in {ARTICLE_POLICY,LEGACY_POLICY}:
        raise ValueError('Unsupported translation overlay policy')
    style={'policy':ARTICLE_POLICY} if policy==ARTICLE_POLICY else {'label':'中文译制','attempts':copy.deepcopy(plan.get('attempts'))}
    treatment={'mode':OVERLAY_MODE,**style,'sourceAssetSha256':sha(asset),
        'sourceWidth':width,'sourceHeight':height,'regions':regions,
        'sourceExcerpt':'\n'.join(str(r.get('sourceExcerpt','')) for r in regions),
        'chineseText':'\n'.join(r['chineseText'] for r in regions),
        'protectedTokens':list(dict.fromkeys(t for r in regions for t in r.get('protectedTokens',[]))),
        'protectedRegions':copy.deepcopy(plan.get('protectedRegions',[])),
        'reason':plan.get('reason','')}
    media.update(kind='image',imageWidth=width,imageHeight=height,viewerTextTreatment=treatment)
    # A source-layer translation is editorial, never a site-supplied Chinese capture.
    media['translationMode']='original'
    for key in list(media):
        if key.endswith('Review'):
            media[key]={'status':'needs-review','reason':'Inspect the new Chinese layer and source/data visibility in the existing visual review.'}
    media['qualityReview']={'status':'needs-review','reason':'Objective font fitting does not approve phone readability.'}
    errors=check_media(media,episode/'public','overlay preparation')
    if errors:raise ValueError('; '.join(errors))
    output=safe_path(episode,plan.get('outputBundle','data/translation-overlays/'+asset.stem+'.json'),('data',))
    if output==Path(plan.get('planFile','__no_plan__')).resolve():raise ValueError('Do not overwrite the input plan')
    request={'policy':POLICY,'helperSha256':sha(Path(__file__)),
        'validatorSha256':sha(Path(__file__).with_name('chinese_evidence.py')),
        'sourceSha256':sha(asset),'fontFileSha256':sha(font_file),'plan':plan}
    request_hash=sha_bytes(json_bytes(request))
    bundle={'policy':POLICY,'requestSha256':request_hash,'status':'prepared-needs-visual-review','media':media,
        'sourceUnmodified':True,'diagnostics':[
            'For current articles, replace complete body blocks in their original text area and match the source typesetting; no visible label or margin note.',
            'Background masks and Chinese text are editable render layers; original file/hash and exact source wording are retained.',
            'Source-pixel font metrics are measured. Existing visual inspection must verify faithful text, complete units/conditions, protected data and actual phone readability.',
            'Use prepare_source_focus for a derived view so translated modules are retained whole and rebased with the real source pixels.']}
    encoded=json_bytes(bundle);status='prepared'
    lock=safe_path(episode,'data/translation-overlays/.locks/'+sha_bytes(str(output).encode())+'.lock',('data',))
    with output_lock(lock):
        if output.exists():
            if output.read_bytes()==encoded:status='reused'
            elif not force:raise ValueError('Existing overlay bundle has different inputs/content; use a new outputBundle or explicit --force')
        if status!='reused':atomic_write(output,encoded)
    return {'status':status,'bundle':str(output),'asset':source['asset'],'sourceSha256':sha(asset),
            'regions':len(regions),'reviewStatus':'needs-review'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--episode-dir');target.add_argument('--date')
    parser.add_argument('--plan',required=True);parser.add_argument('--force',action='store_true')
    args=parser.parse_args()
    try:
        plan_path=Path(args.plan).resolve();plan=json.loads(plan_path.read_text(encoding='utf-8-sig'))
        plan['planFile']=str(plan_path)
        print(json.dumps(prepare(resolve_episode_dir(args.episode_dir,args.date),plan,args.force),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError) as error:parser.exit(2,f'prepare_translation_overlay: {error}\n')


if __name__=='__main__':main()
