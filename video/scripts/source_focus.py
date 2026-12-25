"""Connect a real source overview to its retained exact-pixel detail, once then hold."""
from pathlib import Path
import hashlib,json,math
from PIL import Image

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def lineage(media,public):
    value=media.get('cropLineage')
    if isinstance(value,str):
        path=(public/value).resolve();path.relative_to(public.resolve())
        value=json.loads(path.read_text(encoding='utf-8-sig'))
    return value if isinstance(value,dict) else None
def retained_view(media,public):
    asset=(public/media['asset']).resolve();asset.relative_to(public.resolve())
    crop=lineage(media,public)
    if not crop:
        with Image.open(asset) as im:w,h=im.size
        return {'sourceAsset':media['asset'],'sourceSha256':sha(asset),'sourceWidth':w,'sourceHeight':h,
                'bounds':{'x':0,'y':0,'width':w,'height':h}}
    source_asset=crop.get('derivedFromAsset') or crop.get('sourceAsset')
    if not source_asset:return None
    rect=crop.get('crop')
    # Legacy capture receipts are still valid evidence but are not a normalized
    # pixel focus plan. Do not make an unrelated old image a new workflow gate.
    if not isinstance(rect,dict) or not all(k in rect for k in ('x','y','width','height')):return None
    source=(public/source_asset).resolve();source.relative_to(public.resolve())
    if sha(source)!=str(crop.get('sourceSha256','')).lower():raise ValueError('Source focus parent hash mismatch')
    x,y,w,h=(rect[k] for k in ('x','y','width','height'))
    if not all(type(n) is int for n in (x,y,w,h)) or min(w,h)<=0:raise ValueError('Source focus needs exact integer pixel bounds')
    with Image.open(source) as original,Image.open(asset) as part:
        if (crop.get('sourceWidth'),crop.get('sourceHeight'))!=original.size or x<0 or y<0 or x+w>original.width or y+h>original.height:raise ValueError('Source focus bounds do not match retained original')
        if part.size!=(w,h) or part.convert('RGBA').tobytes()!=original.crop((x,y,x+w,y+h)).convert('RGBA').tobytes():raise ValueError('Source focus detail must use the retained exact original pixels')
        sw,sh=original.size
    if crop.get('cropSha256') and sha(asset)!=str(crop['cropSha256']).lower():raise ValueError('Source focus crop hash mismatch')
    return {'sourceAsset':source_asset,'sourceSha256':sha(source),'sourceWidth':sw,'sourceHeight':sh,'bounds':dict(rect)}
def visual_key(cue, visual, index):
    value=visual.get('id')
    return str(value) if value is not None and str(value) else f"{cue['id']}-visual-{index}"
def image_or_video(media):
    # A subshot owns its media; never inherit the parent's unrelated evidence.
    media=dict(media or {})
    video=Path(str(media.get('asset',''))).suffix.lower() in {'.mp4','.webm','.mov','.m4v'}
    media['kind']='video' if video else media.get('kind') or 'image'
    return media
def windows(timeline):
    if timeline.get('visualShots'):
        return [(s['id'],s['startMs'],s['endMs'],image_or_video(s.get('media'))) for s in timeline['visualShots']]
    result=[]
    for cue in timeline.get('cues',[]):
        if cue.get('visuals'):
            for index,visual in enumerate(cue['visuals']):
                result.append((visual_key(cue,visual,index),visual.get('startMs',cue['startMs']),
                    visual.get('endMs',cue['endMs']),image_or_video(visual.get('media'))))
        else:
            result.append((cue['id'],cue['startMs'],cue['endMs'],
                image_or_video(cue.get('videoMedia') or cue.get('evidence') or cue.get('media'))))
    return result
def focus_translation_layout(media):
    treatment=media.get('viewerTextTreatment') or {}
    if treatment.get('mode')!='parallel-translation':return 'plain'
    return 'caption-band' if treatment.get('layout')=='caption-band' else 'parallel-panel'
def focus_viewport(timeline, current_id, media):
    # SourceFocus is rendered inside the current cue's actual split/wide slot.
    from daily_layout import evidence_slot, LEGACY
    cue=next((item for item in timeline.get('cues',[]) if item.get('id')==current_id or
        any(visual_key(item,visual,index)==current_id for index,visual in enumerate(item.get('visuals') or []))),{})
    width,height=evidence_slot({
        'layoutProfile':timeline.get('layoutProfile',media.get('layoutProfile',LEGACY)),
        'visualLayout':cue.get('visualLayout',media.get('visualLayout','split')),
    })
    if focus_translation_layout(media)=='parallel-panel':
        # Exact renderSource(sw,sh) allocation in src/EvidenceTranslation.tsx.
        # SourceImage recurses into this source panel before drawing SourceFocus.
        horizontal=width>height*1.45
        padding=28 if horizontal else 22
        return (width*.40 if horizontal else width-padding*2,
                height-padding*2 if horizontal else height*.38)
    return width,height
def planned(timeline,episode):
    public=episode/'public';result=[];entries=windows(timeline)
    for previous,current in zip(entries,entries[1:]):
        pid,ps,pe,pm=previous;cid,cs,ce,cm=current
        if not pm.get('asset') or not cm.get('asset') or pm.get('kind','image')!='image' or cm.get('kind','image')!='image':continue
        if pm['asset']==cm['asset'] or not (cm.get('cropLineage') or pm.get('cropLineage')) or abs(cs-pe)>100:continue
        parent=retained_view(pm,public);detail=retained_view(cm,public)
        if not parent or not detail or parent['sourceSha256']!=detail['sourceSha256'] or parent['bounds']==detail['bounds']:continue
        inward=all(detail['bounds'][k]>=parent['bounds'][k] for k in ('x','y')) and all(
            detail['bounds'][k]+detail['bounds'][side]<=parent['bounds'][k]+parent['bounds'][side]
            for k,side in (('x','width'),('y','height')))
        width,height=focus_viewport(timeline,cid,cm)
        # A split/wide layout change moves the source slot itself. SourceFocus
        # only interpolates within one slot, so let that layout cut normally.
        if focus_translation_layout(pm)!=focus_translation_layout(cm):continue
        if focus_viewport(timeline,pid,pm)!=(width,height):continue
        contain=lambda bounds:min(width/bounds['width'],height/bounds['height'])
        # Retaining every comparison column can keep the full source width.
        # Judge the real rendered zoom, not independent crop side ratios.
        pointer=inward and contain(detail['bounds'])/contain(parent['bounds'])>1.08
        duration=min(950 if pointer else 650,math.floor((ce-cs)*(.30 if pointer else .20)))
        if duration<200:continue
        result.append({'id':cid,'previousId':pid,'startMs':cs,'durationMs':duration,
            **{key:detail[key] for key in ('sourceAsset','sourceSha256','sourceWidth','sourceHeight')},
            'fromBounds':parent['bounds'],'toBounds':detail['bounds'],
            'previousAssetSha256':sha(public/pm['asset']),'assetSha256':sha(public/cm['asset']),
            'preset':'pointer-select-focus-v2' if pointer else 'same-source-focus-v1',
            **({'selectionEndProgress':.42,'pointerRole':'editorial-source-selection'} if pointer else {})})
        from chinese_evidence import focus_overlay
        overlay=focus_overlay(pm,parent,cm,detail,public)
        if overlay:result[-1]['translationOverlay']=overlay
    return result
def phase_frames(timeline):
    fps=timeline.get('fps',30);result=set()
    for item in (timeline.get('accountMotionPolicy') or {}).get('focusTransitions',[]):
        phases=(0,.12,.17,.32,.42,.6,.8,1) if item.get('preset')=='pointer-select-focus-v2' else (0,.25,.5,.75,1)
        result.update(round((item['startMs']+item['durationMs']*t)*fps/1000) for t in phases)
    return result
