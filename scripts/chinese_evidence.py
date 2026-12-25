"""Chinese evidence presentation; original pixels and provenance remain intact."""
import copy,hashlib,re,math
from pathlib import Path
LEGACY_POLICY='chinese-evidence-v2'
POLICY='chinese-evidence-v3'
ARTICLE='article-body'
SHORT='short-text'
OVERLAY_MODE='source-overlay-translation'

def _number(value):return type(value) in {int,float} and math.isfinite(value)

def overlay_metadata_errors(media,key,public=None):
    """Validate editable translation layers, never repaint or approve the source."""
    value=media.get('viewerTextTreatment') or {}
    if value.get('mode')!=OVERLAY_MODE:return []
    errors=[]
    policy=value.get('policy',LEGACY_POLICY)
    article=policy==POLICY
    if article:
        if 'label' in value or not str(value.get('reason') or '').strip():
            errors.append(f'{key}: an article overlay has no visible label; retain the reason in metadata only.')
        if not is_article(media):
            errors.append(f'{key}: only a long English article body may receive a replacement layer.')
    elif policy!=LEGACY_POLICY or value.get('label')!='中文译制' or not str(value.get('reason') or '').strip():
        errors.append(f'{key}: invalid historical translation overlay policy, label or reason.')
    width,height=value.get('sourceWidth'),value.get('sourceHeight')
    if not all(type(n) is int and n>0 for n in (width,height)):
        errors.append(f'{key}: overlay needs the actual retained sourceWidth/sourceHeight in pixels.');return errors
    if not re.fullmatch('[0-9a-f]{64}',str(value.get('sourceAssetSha256',''))):
        errors.append(f'{key}: overlay needs the retained original source hash.')
    if public is not None:
        try:
            from PIL import Image
            asset=(Path(public)/media['asset']).resolve();asset.relative_to(Path(public).resolve())
            if hashlib.sha256(asset.read_bytes()).hexdigest()!=value.get('sourceAssetSha256'):
                raise ValueError('overlay source hash changed')
            with Image.open(asset) as image:
                if image.size!=(width,height):raise ValueError('overlay dimensions do not match the actual original')
        except (OSError,ValueError,KeyError,TypeError) as exc:errors.append(f'{key}: {exc}')
    if not article:
        errors.extend(fallback_attempt_errors(media,value.get('attempts'),key))
    regions=value.get('regions')
    if not isinstance(regions,list) or not regions:
        errors.append(f'{key}: overlay needs measured source-pixel text regions.');return errors
    all_text='\n'.join(str(r.get('chineseText','')) for r in regions if isinstance(r,dict))
    global_tokens=value.get('protectedTokens',[])
    if not isinstance(global_tokens,list) or any(not isinstance(t,str) or not t.strip() for t in global_tokens):
        errors.append(f'{key}: protectedTokens must be explicit source-bound strings.');global_tokens=[]
    for token in global_tokens:
        if token.casefold() not in all_text.casefold():errors.append(f'{key}: translation lost protected token {token!r}.')
    ids=set()
    protected_areas=value.get('protectedRegions',[])
    if not isinstance(protected_areas,list):
        errors.append(f'{key}: protectedRegions must be a list of measured data rectangles.');protected_areas=[]
    for index,region in enumerate(regions):
        p=f'{key} overlay region {index+1}'
        if not isinstance(region,dict):errors.append(p+': expected an object.');continue
        if not isinstance(region.get('id'),str) or not region['id'].strip() or region['id'] in ids:
            errors.append(p+': use a unique region id.')
        ids.add(str(region.get('id')))
        rect=[region.get(k) for k in ('x','y','width','height')]
        if not all(_number(n) for n in rect) or min(rect[2:])<=0 or min(rect[:2])<0 or rect[0]+rect[2]>width or rect[1]+rect[3]>height:
            errors.append(p+': rectangle must stay within the original source pixels.');continue
        placement=region.get('placement','replace')
        if article and (placement!='replace' or region.get('contentRole','body-text')!='body-text'):
            errors.append(p+': replace the original article body in place; no label, note, title, or legend layer.')
        elif not article and placement not in ('replace','margin-note'):
            errors.append(p+': invalid placement for a historical translation overlay.')
        source_text=str(region.get('sourceExcerpt','')).strip();text=str(region.get('chineseText','')).strip()
        if not source_text or not re.search('[\u4e00-\u9fff]',text):
            errors.append(p+': retain the actual source passage and faithful Chinese text.')
        tokens=region.get('protectedTokens',[])
        if not isinstance(tokens,list) or any(not isinstance(t,str) or not t.strip() for t in tokens):
            errors.append(p+': protectedTokens must be explicit model/number/unit/condition strings.');tokens=[]
        for token in tokens:
            if token.casefold() not in text.casefold():errors.append(p+f': translation lost protected token {token!r}.')
        role=region.get('contentRole','body-text')
        if role in {'numeric-data-cells','data-mark','data-values','axis-ticks'}:
            errors.append(p+': keep numeric cells, ticks and data marks as original pixels; translate their labels instead.')
        if media.get('contentKind') in {'chart','table'} and role not in {'title','axis-label','legend','text-label','footnote'}:
            errors.append(p+': chart/table overlay is limited to measured labels or explanation, never numeric data cells.')
        if media.get('contentKind') in {'chart','table'} and not re.search('[A-Za-z\u4e00-\u9fff]',source_text):
            errors.append(p+': a numeric-only cell is not a translatable label.')
        for field in ('backgroundColor','color'):
            color=region.get(field,region.get('textColor') if field=='color' else None)
            if not isinstance(color,str) or not re.fullmatch('#[0-9a-fA-F]{6}',color):
                errors.append(p+f': {field} must be an explicit opaque #RRGGBB color.')
        if not _number(region.get('fontSize')) or region['fontSize']<=0 or not str(region.get('fontFamily','')).strip():
            errors.append(p+': measure the real font and provide positive source-pixel fontSize/fontFamily.')
        if not _number(region.get('lineHeight',1.25)) or region.get('lineHeight',1.25)<=0:
            errors.append(p+': lineHeight must be a positive font-size multiplier.')
        padding=region.get('padding',0)
        if not _number(padding) or padding<0 or padding*2>=min(rect[2:]):
            errors.append(p+': padding must leave a non-empty text rectangle.')
        for area in protected_areas:
            if not isinstance(area,dict) or not all(_number(area.get(k)) for k in ('x','y','width','height')) or min(area['x'],area['y'])<0 or min(area['width'],area['height'])<=0 or area['x']+area['width']>width or area['y']+area['height']>height:
                errors.append(p+': protectedRegions must use measured source-pixel rectangles.');continue
            if max(rect[0],area['x'])<min(rect[0]+rect[2],area['x']+area['width']) and max(rect[1],area['y'])<min(rect[1]+rect[3],area['y']+area['height']):
                errors.append(p+': overlay overlaps a declared protected numeric/data region.')
    return errors

def overlay_in_retained_coordinates(media,view):
    """Map a validated local asset layer into the retained full-source pixels."""
    value=media.get('viewerTextTreatment') or {}
    if value.get('mode')!=OVERLAY_MODE:return None
    errors=overlay_metadata_errors(media,'source-focus overlay')
    if errors:raise ValueError('; '.join(errors))
    bounds=view['bounds'];result=copy.deepcopy(value)
    result.update(sourceAssetSha256=view['sourceSha256'],sourceWidth=view['sourceWidth'],sourceHeight=view['sourceHeight'])
    for region in result['regions']:
        region['x']+=bounds['x'];region['y']+=bounds['y']
    for region in result.get('protectedRegions',[]):
        region['x']+=bounds['x'];region['y']+=bounds['y']
    return result

def crop_overlay_treatment(media,crop,output_sha):
    """Rebase complete text modules only; never silently slice a sentence."""
    value=media.get('viewerTextTreatment') or {}
    if value.get('mode')!=OVERLAY_MODE:return copy.deepcopy(value) if value else None
    result=copy.deepcopy(value);kept=[]
    for region in result['regions']:
        x,y,w,h=(region[k] for k in ('x','y','width','height'))
        intersects=max(x,crop['x'])<min(x+w,crop['x']+crop['width']) and max(y,crop['y'])<min(y+h,crop['y']+crop['height'])
        inside=x>=crop['x'] and y>=crop['y'] and x+w<=crop['x']+crop['width'] and y+h<=crop['y']+crop['height']
        if intersects and not inside:
            raise ValueError(f"Crop cuts translated text module {region['id']}; retain the complete real module or change the existing crop, never cut a sentence or condition")
        if inside:
            region.update(x=x-crop['x'],y=y-crop['y'],review={'status':'needs-review','reason':'Inspect this new crop and phone frame.'})
            kept.append(region)
    result.update(sourceAssetSha256=output_sha,sourceWidth=crop['width'],sourceHeight=crop['height'],regions=kept)
    result['protectedRegions']=[{**r,'x':max(r['x'],crop['x'])-crop['x'],'y':max(r['y'],crop['y'])-crop['y'],
        'width':min(r['x']+r['width'],crop['x']+crop['width'])-max(r['x'],crop['x']),
        'height':min(r['y']+r['height'],crop['y']+crop['height'])-max(r['y'],crop['y'])}
        for r in result.get('protectedRegions',[]) if max(r['x'],crop['x'])<min(r['x']+r['width'],crop['x']+crop['width']) and max(r['y'],crop['y'])<min(r['y']+r['height'],crop['y']+crop['height'])]
    result['sourceExcerpt']='\n'.join(r['sourceExcerpt'] for r in kept)
    result['chineseText']='\n'.join(r['chineseText'] for r in kept)
    result['protectedTokens']=list(dict.fromkeys(t for r in kept for t in r.get('protectedTokens',[])))
    return result if kept else None

def focus_overlay(previous,parent,current,detail,public):
    """One full-source layer follows the same crop/zoom transform as the image."""
    p=previous.get('viewerTextTreatment') or {};c=current.get('viewerTextTreatment') or {}
    if p.get('mode')!=OVERLAY_MODE and c.get('mode')!=OVERLAY_MODE:return None
    for media in (previous,current):
        errors=overlay_metadata_errors(media,'source-focus overlay',public)
        if errors:raise ValueError('; '.join(errors))
    before=overlay_in_retained_coordinates(previous,parent);after=overlay_in_retained_coordinates(current,detail)
    layers=[v for v in (before,after) if v]
    def identity(region):return region['id'],region['x'],region['y'],region['width'],region['height']
    def comparable(region):return {k:v for k,v in region.items() if k not in {'review','measurement'}}
    target={identity(r):r for r in (after or {}).get('regions',[])}
    bounds=detail['bounds']
    for region in (before or {}).get('regions',[]):
        x,y,w,h=(region[k] for k in ('x','y','width','height'))
        intersects=max(x,bounds['x'])<min(x+w,bounds['x']+bounds['width']) and max(y,bounds['y'])<min(y+h,bounds['y']+bounds['height'])
        inside=x>=bounds['x'] and y>=bounds['y'] and x+w<=bounds['x']+bounds['width'] and y+h<=bounds['y']+bounds['height']
        if intersects and not inside:
            raise ValueError(f"Focus crop cuts translated module {region['id']}; retain the complete translated text and conditions")
        if inside and (identity(region) not in target or comparable(region)!=comparable(target[identity(region)])):
            raise ValueError('Detail drops or changes a visible Chinese overlay; carry the same complete translated module into the retained crop')
    combined=copy.deepcopy(layers[0]);regions={}
    for layer in layers:
        for region in layer['regions']:
            region_key=identity(region)
            if region_key in regions and comparable(regions[region_key])!=comparable(region):
                raise ValueError('Same source overlay changes text/style across the focus; use one consistent source translation')
            regions[region_key]=region
    if len({v.get('policy', LEGACY_POLICY) for v in layers})!=1:
        raise ValueError('Use the same overlay policy throughout a source focus.')
    combined['regions']=list(regions.values())
    return combined
def fallback_attempt_errors(media,attempts,key):
    """Use the existing attempt record; do not invent or repeat browser actions.

    A page being English or lacking a native Chinese alternate says nothing
    about whether its existing X/browser translation control is usable.
    This validates declared priority, not whether an AI genuinely saw the UI.
    """
    if not isinstance(attempts,list) or not attempts:
        return [f'{key}: record the actual applicable translation-channel result once; reuse an existing source observation, or honestly record missing tools.']
    invalid=[a for a in attempts if not isinstance(a,dict) or not a.get('method') or
        a.get('status') not in {'failed','unavailable','not-applicable'} or not str(a.get('observation','')).strip()]
    if invalid:
        return [f'{key}: use actual bounded translation observations; an available Chinese/translation view should be captured instead of using the fallback panel.']
    kind=media.get('contentKind')
    mode=(media.get('readability') or {}).get('mode')
    page_text=(kind in {'text','mixed'} or mode in {'text','mixed'}) and media.get('captureMethod') in {
        'browser-screenshot','browser-element-screenshot','selected-source-browser-capture'}
    channels={'x-native','x-native-translation','x-display-translation','browser','browser-translation'}
    if page_text and not any(a.get('method') in channels and a.get('status') in {'failed','unavailable'} for a in attempts):
        return [f'{key}: this is browser-captured text. Missing native Chinese is not a failed translation attempt. '
            'Use an actually observed X/browser translation control; if the connected browser exposes none, record that real capability limit once. '
            'Reuse the existing source observation; do not add a user checkpoint or invent UI actions.']
    return []

def validate_parallel_metadata(media,key,errors):
    value=media.get('viewerTextTreatment') or {}
    if value.get('mode')==OVERLAY_MODE:
        errors.extend(overlay_metadata_errors(media,key));return True
    if value.get('mode')!='parallel-translation':return False
    errors.append(f'{key}: separate translation panels are retired; place Chinese inside measured source-image regions instead.')
    if value.get('label')!='原文中译' or not value.get('sourceExcerpt') or not re.search('[\u4e00-\u9fff]{2}',str(value.get('chineseText',''))) or not re.fullmatch('[0-9a-f]{64}',str(value.get('sourceAssetSha256',''))):
        errors.append(f'{key}: separate Chinese translation needs actual source text, visible Chinese, label and retained-image hash.')
    errors.extend(fallback_attempt_errors(media,value.get('attempts'),key))
    return True

def parallel_translation(media,public,source_excerpt,chinese_text,attempts,reason,protected_tokens=()):
    raise ValueError('separate translation panels are retired; use measured in-place replacement for long article body text.')


def _source_language(media):
    strategy=media.get('translationStrategy') or {}
    return str(media.get('sourceLanguage') or (strategy.get('sourceLanguage') if isinstance(strategy,dict) else '') or '').lower()


def _is_text_image(media):
    kind=media.get('contentKind')
    reading=(media.get('readability') or {}).get('mode')
    return (media.get('kind')=='image' and kind not in {'chart','table','visual'} and
            reading not in {'chart','table'} and (kind in {'text','mixed'} or reading in {'text','mixed'}))


def is_article(media):
    return (_is_text_image(media) and _source_language(media) in {'en','mixed'} and
            media.get('sourceTextScope')==ARTICLE)


def check_article_media(media,public,key):
    treatment=media.get('viewerTextTreatment') or {}
    if treatment.get('mode'):
        if treatment.get('mode')!=OVERLAY_MODE or treatment.get('policy')!=POLICY:
            return [f'{key}: only unlabeled, in-place replacement of a long article body is allowed. Remove notes, panels and historical overlays.']
        return overlay_metadata_errors(media,key,public)
    if not _is_text_image(media) or _source_language(media) not in {'en','mixed'}:
        return []
    scope=media.get('sourceTextScope')
    if scope not in {ARTICLE,SHORT}:
        return [f'{key}: classify the actual English screenshot as sourceTextScope=article-body (long prose) or short-text (keep original).']
    if scope==SHORT:
        return []
    if re.search('[\u4e00-\u9fff]{4}',str(media.get('visibleChineseExcerpt') or '')) and media.get('translationMode')=='native':
        return []  # A source-authored Chinese edition is not a rendering overlay.
    reason=str(media.get('articleTranslationFallbackReason') or '').strip()
    if len(reason)>=12:
        return []  # Evidence remains real if the body cannot be safely covered.
    return [f'{key}: replace the long article body with faithful Chinese in the original text area, or record why it cannot be covered cleanly and keep original.']


def check_media(media,public,key,*,policy=None):
    treatment=media.get('viewerTextTreatment') or {}
    if (policy or treatment.get('policy'))==POLICY:
        return check_article_media(media,public,key)
    if (media.get('viewerTextTreatment') or {}).get('mode')==OVERLAY_MODE:
        return overlay_metadata_errors(media,key,public)
    if (media.get('viewerTextTreatment') or {}).get('mode')=='parallel-translation':
        return [f'{key}: separate white translation panels are retired; use replace or margin-note regions inside the source image.']
    strategy=media.get('translationStrategy') or {}
    lang=str(media.get('sourceLanguage') or (strategy.get('sourceLanguage') if isinstance(strategy,dict) else '') or '').lower()
    if lang not in {'en','mixed'}:return []
    treatment=media.get('viewerTextTreatment') or {}
    if media.get('translationMode') in {'native','browser-translated'} or media.get('translation') in {'x-native','page-native','browser'}:
        visible=media.get('visibleChineseExcerpt') or (strategy.get('visibleChineseExcerpt') if isinstance(strategy,dict) else '')
        return [] if re.search('[\u4e00-\u9fff]{2}',str(visible)) else [f'{key}: confirm the actually visible Chinese capture text; a translation label alone is insufficient.']
    # Product/model identifiers may stay original, but English statements must
    # have Chinese text actually rendered beside the retained source.
    if media.get('kind')=='video' and lang=='mixed' and treatment.get('mode')=='chinese-captioned-demo' and treatment.get('chineseText'):
        return []
    return [f'{key}: translate meaningful English evidence for Chinese viewers, including X. Prefer a real Chinese/translated capture; if genuinely unavailable, prepare a source-overlay-translation layer marked 中文译制 while retaining original pixels. Narration alone is insufficient.']

def check_content(content,episode):
    policy=content.get('CHINESE_EVIDENCE_POLICY')
    if policy not in {LEGACY_POLICY,POLICY}:return []
    errors=[]
    from visual_story_policy import shots
    for row in shots(content.get('CUE_DEFS') or []):
        errors.extend(check_media(row['media'],episode/'public',row['cueId'],policy=policy))
    return errors


def overlay_render_payload(media):
    """Render-affecting metadata only, so marking a review cannot stale itself."""
    value=media.get('viewerTextTreatment') or {}
    if value.get('mode')!=OVERLAY_MODE:return None
    keys=('id','x','y','width','height','chineseText','backgroundColor','color','textColor',
            'fontSize','lineHeight','fontWeight','fontFamily','padding','protectedTokens')
    return {'mode':OVERLAY_MODE,**({'policy':POLICY} if value.get('policy')==POLICY else {}),
        'sourceAssetSha256':value.get('sourceAssetSha256'),
        'sourceWidth':value.get('sourceWidth'),'sourceHeight':value.get('sourceHeight'),
        'regions':[{**{k:r.get(k) for k in keys},**({'placement':r['placement']} if r.get('placement')=='margin-note' else {})} for r in value.get('regions',[]) if isinstance(r,dict)]}
