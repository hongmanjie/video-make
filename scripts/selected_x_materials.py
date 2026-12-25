"""A bounded production capture of one selected original post, not an account scan."""
from pathlib import Path
import hashlib,json,re
from urllib.parse import urlparse
from PIL import Image
def canonical_post(value):
    if not isinstance(value,str):return None
    parsed=urlparse(value)
    if parsed.scheme!='https' or (parsed.hostname or '').lower() not in {'x.com','www.x.com','twitter.com','www.twitter.com','mobile.x.com','mobile.twitter.com'}:return None
    match=re.fullmatch(r'/([A-Za-z0-9_]+)/status/(\d+)(?:/(?:photo|video)/\d+)?/?',parsed.path)
    return (match[1].lower(),match[2]) if match else None

METHOD='selected-source-browser-capture'
ORIGIN='production-selected-x-capture'
BASIS='selected-original-post-read'
def selected(source):return source.get('sourceOrigin')==ORIGIN and source.get('verificationBasis')==BASIS
def validate_translation(evidence,cue_id,errors):
    strategy=evidence.get('translationStrategy') or {}
    mode=evidence.get('translationMode')
    methods={'original':{'selected-original-post-read'},'native':{'native-chinese'},'browser-translated':{'x-native-translation','browser-translation'}}
    if mode not in methods or not isinstance(strategy,dict) or strategy.get('mode')!=mode or strategy.get('method') not in methods[mode]:
        errors.append(f'{cue_id}: preserve the actual selected original screenshot and record its language observation')
        return
    if mode!='original' and (strategy.get('visibleChinese') is not True or not re.search('[\u4e00-\u9fff]{2}',str(strategy.get('visibleChineseExcerpt','')))):
        errors.append(f'{cue_id}: record the actually captured Chinese translation, not a translation label')
    if strategy.get('sourceLanguage') not in {'en','zh','mixed','zh-CN'} or strategy.get('targetLanguage')!='zh-CN' or not isinstance(strategy.get('visibleChinese'),bool) or not isinstance(strategy.get('attempted'),bool) or not str(strategy.get('observation','')).strip():
        errors.append(f'{cue_id}: selected original needs actual language, observed text and honest translation attempt state')
    if not strategy.get('visibleChinese') and not str(strategy.get('fallbackReason','')).strip():
        errors.append(f'{cue_id}: explain why original-language evidence is kept; narration/captions must explain it')
def validate_receipt(evidence,source,asset,public,cue_id,errors):
    try:
        reference=evidence.get('selectedXCapture') or source.get('selectedXCapture') or {}
        receipt_path=(public/reference['receiptFile']).resolve();receipt_path.relative_to(public.resolve())
        receipt=json.loads(receipt_path.read_text(encoding='utf-8-sig'))
        original=(public/receipt['originalAsset']).resolve();original.relative_to(public.resolve())
        if not selected(source) or receipt.get('actor')!='production-ai' or receipt.get('accessScope')!='selected-original-post':raise ValueError('record the actual production capture; do not label it user/research supplied')
        if receipt.get('originalPostRead') is not True or not receipt.get('observedAt') or not str(receipt.get('visibleText','')).strip():raise ValueError('one real original-post observation is required')
        post=canonical_post(source.get('url'))
        if not post or canonical_post(receipt.get('sourceUrl'))!=post or canonical_post(evidence.get('captureUrl'))!=post or canonical_post(receipt.get('selectedPublicationUrl'))!=post:raise ValueError('bind the exact already selected post, not another post/account')
        if hashlib.sha256(original.read_bytes()).hexdigest()!=receipt.get('originalSha256'):raise ValueError('the retained original capture changed')
        with Image.open(original) as im:
            if list(im.size)!=receipt.get('originalDimensions'):raise ValueError('measure actual screenshot pixels; do not invent DPR/native dimensions')
        if evidence.get('assetRole','full')=='full' and hashlib.sha256(asset.read_bytes()).hexdigest()!=receipt.get('originalSha256'):raise ValueError('full source evidence differs from the retained original capture')
        if not str(receipt.get('selectionReason','')).strip() or not str(receipt.get('observationMethod','')).strip():raise ValueError('record why this exact post is selected and how it was actually observed')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        errors.append(f'{cue_id}: selected X capture: {exc}')
