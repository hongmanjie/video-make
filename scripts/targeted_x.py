"""Source-bound X video intake: supplied screenshot or exact discovered post receipt."""
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import re
import json

def post_id(url):
    p=urlparse(str(url))
    if p.scheme not in ('http','https') or (p.hostname or '').lower() not in ('x.com','www.x.com','twitter.com','www.twitter.com','mobile.twitter.com'):
        return None
    m=re.fullmatch(r'/[A-Za-z0-9_]+/status/(\d+)(?:/video/\d+)?/?',p.path)
    return m.group(1) if m else None

def seed_record(path, url, reason):
    p=Path(path).resolve()
    if not post_id(url): raise ValueError('Use the exact original X post URL, not a profile/search/CDN URL.')
    if not p.is_file() or p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
        raise ValueError('Bind the actual user-supplied tweet screenshot with --x-seed.')
    if not str(reason).strip(): raise ValueError('Explain how the located post matches the supplied screenshot.')
    return {'seedFile':str(p),'seedSha256':hashlib.sha256(p.read_bytes()).hexdigest().upper(),
            'originalPostUrl':url,'matchReason':reason,'scope':'user-seeded-original-video'}

def validate_targeted_x(media, episode, errors, prefix):
    record=media.get('targetedX') or {}
    if not isinstance(record,dict): record={}
    if episode is None:
        errors.append(f'{prefix}: targeted X video needs its actual episode/source binding.'); return
    root=Path(episode).resolve()
    if record.get('scope')=='exact-topic-related-source':
        try:
            if not str(record.get('matchReason','')).strip() or not post_id(record.get('originalPostUrl')) or post_id(record['originalPostUrl'])!=post_id(media.get('captureUrl')):
                raise ValueError('bind the actual exact post and explain its topic relevance')
            receipt=(root/str(record.get('receiptFile',''))).resolve()
            if not receipt.is_relative_to(root) or not receipt.is_file():raise ValueError('retain the actual download receipt inside the episode')
            value=json.loads(receipt.read_text(encoding='utf-8-sig'))
            asset=(root/'public'/str(media.get('asset',''))).resolve()
            if not asset.is_relative_to(root/'public') or not asset.is_file():raise ValueError('retain the downloaded asset inside public')
            if value.get('status')!='downloaded' or post_id(value.get('sourceUrl'))!=post_id(media.get('captureUrl')) or str(value.get('sha256','')).lower()!=hashlib.sha256(asset.read_bytes()).hexdigest():
                raise ValueError('the completed receipt must bind this exact source post and file hash')
            if value.get('mediaRole')=='context' and (media.get('purpose')!='illustration' or media.get('relevance')!='context'):
                raise ValueError('context footage remains illustration/context, not direct factual proof')
        except (ValueError,OSError,TypeError) as exc:errors.append(f'{prefix}: {exc}')
        return
    path=(root/str(record.get('seedFile',''))).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        errors.append(f'{prefix}: targeted X video must retain the user screenshot inside this episode.'); return
    try: expected=seed_record(path,media.get('captureUrl'),record.get('matchReason',''))
    except ValueError as e: errors.append(f'{prefix}: {e}'); return
    if expected['seedSha256'] != str(record.get('seedSha256','')).upper() or not post_id(record.get('originalPostUrl')) or post_id(record['originalPostUrl']) != post_id(media.get('captureUrl')):
        errors.append(f'{prefix}: targeted X seed hash or original post binding changed.')
