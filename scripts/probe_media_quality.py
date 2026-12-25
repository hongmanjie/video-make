"""Measure source media without pretending pixel counts prove perceived quality."""
import argparse
import hashlib
import json
import math
import subprocess
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from PIL import Image
from media_stage import CENTERED_PRESENTATION, CONTINUOUS_PRESENTATION, PAPER_PRESENTATION, CROP_SAFETY, FIXED, STAGE, cover_error, dimensions, episode_presentation, stage_scale
from episode_paths import PROJECT_DIR, resolve_episode_dir
from visual_v5 import local_file, sha
from evidence_presentation import scoped, validate_scope, observation_errors

@lru_cache(maxsize=128)
def _measure(path, modified, size):
    asset = Path(path)
    if asset.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.avif'}:
        with Image.open(asset) as im: width, height = im.size
        return {'kind':'image','width':width,'height':height}
    matches = sorted((PROJECT_DIR/'node_modules/.pnpm').glob('@remotion+compositor-win32-x64-msvc*/node_modules/@remotion/compositor-win32-x64-msvc/ffprobe.exe'))
    if len(matches) != 1: raise ValueError('Resolve the project Remotion ffprobe runtime before measuring video.')
    result = subprocess.run([str(matches[0]),'-v','error','-show_streams','-show_format','-of','json',str(asset)],capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
    data=json.loads(result.stdout)
    video=next((s for s in data.get('streams',[]) if s.get('codec_type')=='video'),None)
    if not video: raise ValueError('No decodable video stream.')
    width,height=int(video['width']),int(video['height'])
    rotation=next((s.get('rotation',0) for s in video.get('side_data_list',[]) if 'rotation' in s),0)
    if abs(int(rotation)) % 180 == 90: width,height=height,width
    try: fps=float(Fraction(video.get('avg_frame_rate','0')))
    except (ValueError,ZeroDivisionError): fps=0
    duration=float(video.get('duration') or data.get('format',{}).get('duration',0))
    return {'kind':'video','width':width,'height':height,'durationMs':round(duration*1000),'fps':fps}

def measure_media(asset):
    stat=asset.stat()
    return _measure(str(asset.resolve()),stat.st_mtime_ns,stat.st_size)

def quality_signature(media, presentation=1):
    payload={k:media.get(k) for k in ('asset','sourceId','purpose','relevance','contextLabel','fit','focus','imageEffect','trimStartMs','trimEndMs','callouts')}
    if presentation >= CENTERED_PRESENTATION:
        payload["stageGeometry"] = {'fixed':FIXED, 'slot':dimensions(presentation, media), 'cropSafety':CROP_SAFETY}
        payload['stageMatte'] = media.get('stageMatte')
        if presentation >= PAPER_PRESENTATION:
            payload['presentationVersion'] = presentation
        if media.get('attachmentReveal'):
            payload['attachmentReveal'] = media['attachmentReveal']
    elif presentation >= 6:
        from media_stage import PHONE_SAFE
        payload["stageGeometry"] = PHONE_SAFE
        if media.get('attachmentReveal'):
            payload['attachmentReveal'] = media['attachmentReveal']
    else:
        payload["stageGeometry"] = FIXED if presentation >= 5 else STAGE
    if presentation >= 5 and 'stageSubjectBounds' in media:
        payload['stageSubjectBounds'] = media['stageSubjectBounds']
    from emphasis_targets import style_signature
    style = style_signature(media)
    if style is not None: payload['emphasisStyle'] = style
    if media.get('annotationTargetPolicy'): payload['annotationTargetPolicy'] = media['annotationTargetPolicy']
    if media.get('focusPush'): payload['focusPush']=media['focusPush']
    if media.get('effectPreset'): payload['effectPreset']=media['effectPreset']
    for key in ('transition', 'readability', 'presentationPolicyVersion', 'evidenceView', 'displayEnlargementReason', 'cropLineage', 'targetedX', 'xCaptureLayout', 'scroll', 'textSelection', 'readFocus', 'textCards', 'playbackRate', 'videoSync'):
        if media.get(key) is not None: payload[key]=media[key]
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest().upper()

def display_geometry(width, height, fit='contain', presentation=1, media=None):
    if fit not in ('contain','cover'):
        raise ValueError('Use contain or cover; stretching media is not allowed.')
    scale = stage_scale({**(media or {}), 'fit':fit}, width, height, presentation)
    return {'scale':scale,'width':width*scale,'height':height*scale}


def overview_push_scales(plan, measured, presentation=1):
    # Match readmeCameraPose, including its source-pixel cap.
    width, height = dimensions(presentation)
    full, fit_x, fit_y = (.98, .98, .96) if presentation >= 6 else (.96, .94, .90)
    cap = 1.25
    if presentation >= 11:
        full = fit_x = fit_y = 1
        cap = 2
    bounds = plan['cameraBounds']
    overview = min(width * full / measured['width'], height * full / measured['height'], cap)
    settled = max(overview, min(width * fit_x / bounds['width'], height * fit_y / bounds['height'], cap))
    return overview, settled


def reading_scale(media, measured, presentation=1):
    width, height = dimensions(presentation, media)
    if 'readFocus' in media:
        from reading_director import focus_views
        return min(v['scale'] for v in focus_views(media,measured['width'],measured['height'],presentation))
    plan=media.get('textSelection')
    if plan:
        from text_selection import OVERVIEW_PRESETS, stacked_quote_geometry
        quotes = [row['lines'] for row in plan.get('selections', []) if row.get('layout') == 'stacked' and row.get('lines')]
        if quotes:
            return min(stacked_quote_geometry(lines, width)[0] for lines in quotes)
        b=plan.get('cameraBounds',{});w,h=b.get('width'),b.get('height')
        if not all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in (w,h)):
            raise ValueError('Text selection needs measured camera bounds')
        # Keep this identical to readmeCameraPose's settled source-pixel transform.
        if plan.get('preset') in OVERVIEW_PRESETS:
            return overview_push_scales(plan, measured, presentation)[1]
        if presentation >= 11:
            fit = min(width/w, height/h, 2)
            return max(min(width/measured['width'],height/measured['height'],2),fit) if plan.get('cameraMode')=='front' else fit
        if presentation >= PAPER_PRESENTATION and plan.get('cameraMode') == 'front':
            overview = min(width/measured['width'], height/measured['height'], 1.25)
            return max(overview, min(width*.98/w,height*.96/h,1.25))
        return min(width*.94/w,height*.74/h,1.25)
    if media.get('scroll'):
        from scroll_reading import column_bounds
        return width/column_bounds(media['scroll'],measured['width'])[1]
    return display_geometry(measured['width'],measured['height'],media.get('fit','contain'),presentation,media)['scale']

def validate_text_size(media, measured, prefix, errors, presentation=1):
    review=media.get('readability') or {}
    if not isinstance(review,dict): review={}
    is_text=media.get('contentKind') in ('text','chart','table') or review.get('mode')=='text'
    if not is_text: return
    if scoped(media) and (media.get("evidenceView") or {}).get("mode") == "overview": return
    if not isinstance(review,dict) or not str(review.get('targetText','')).strip():
        errors.append(f'{prefix}: record the actual targetText and measured sourceTextHeightPx for readable evidence.')
        return
    height=review.get('sourceTextHeightPx')
    if isinstance(height,bool) or not isinstance(height,(int,float)) or not math.isfinite(height) or not 0<height<=measured['height']:
        errors.append(f'{prefix}: measure sourceTextHeightPx on the actual key glyphs, not the line spacing.')
        return
    try:size=height*reading_scale(media,measured,presentation)
    except ValueError as exc:errors.append(f'{prefix}: {exc}');return
    if media.get('readFocus'):
        from reading_director import focus_views
        size = min(v['glyphPx'] for v in focus_views(media,measured['width'],measured['height'],presentation))
    if size<36 and scoped(media):
        quality = media.get('qualityReview') or {}
        if quality.get('keyTextLegible') is not True or not str(quality.get('readabilityReason', '')).strip():
            errors.append(f'{prefix}: key text is {size:.1f}px (preferred ≥36px); inspect actual phone output and record a concrete legibility finding, or choose a clearer detail.')
        return
    if size<36:
        errors.append(f'{prefix}: key text displays at {size:.1f}px; minimum 36px, prefer 40–48px. Use a readable source crop.')

def validate_media_quality(media, asset, episode, prefix, errors, presentation=1):
    if media.get('purpose') not in ('evidence','illustration') or media.get('relevance') not in ('direct','context'):
        errors.append(f'{prefix}: declare purpose=evidence/illustration and relevance=direct/context.')
    if media.get('relevance') == 'context' and media.get('purpose') != 'illustration':
        errors.append(f'{prefix}: contextual footage illustrates the topic; it cannot serve as direct fact evidence.')
    try: measured=measure_media(asset)
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        errors.append(f'{prefix}: cannot measure actual source media: {error}'); return
    width,height=measured['width'],measured['height']
    if width<=0 or height<=0:
        errors.append(f'{prefix}: source dimensions are invalid.'); return
    problem = cover_error(media, width, height, presentation)
    if problem:
        errors.append(f'{prefix}: {problem}')
    try: scale=reading_scale(media,measured,presentation)
    except ValueError as error:
        errors.append(f'{prefix}: {error}'); return
    validate_scope(media, episode, asset, prefix, errors)
    reviewed_video = (presentation >= CONTINUOUS_PRESENTATION and media.get('kind') == 'video'
                      and media.get('stageSubjectBounds'))
    measured_view = scoped(media) or media.get('textSelection') or reviewed_video
    if 'readFocus' in media:
        from reading_director import focus_views
        scale = max(v['scale'] for v in focus_views(media,width,height,presentation))
    if scale>1.001 and measured_view:
        if not str(media.get('displayEnlargementReason', '')).strip() or (media.get('qualityReview') or {}).get('magnificationInspected') is not True:
            errors.append(f'{prefix}: {scale:.2f}x display enlargement requires a reason and actual sharpness inspection; keep original pixels unchanged.')
    if scale>1.001 and not measured_view:
        errors.append(f'{prefix}: source pixels would be enlarged {scale:.2f}x; find a sharper original or replace this asset.')
    validate_text_size(media, measured, prefix, errors, presentation)
    review=media.get('qualityReview') or {}
    if not isinstance(review,dict): review={}
    if review.get('status')!='passed' or str(review.get('assetSha256','')).upper()!=sha(asset) or review.get('signature')!=quality_signature(media,presentation):
        errors.append(f'{prefix}: source/output quality review is missing or stale.')
    for key in ('nativeSharpnessPassed','outputSharpnessPassed','phonePreviewPassed','noCompressionArtifacts'):
        if review.get(key) is not True: errors.append(f'{prefix}: actual quality observation missing: {key}.')
    observation_errors(review, prefix, errors)
    frame=local_file(episode,review.get('renderedFrame',''))
    if not frame or str(review.get('renderedFrameSha256','')).upper()!=sha(frame):
        errors.append(f'{prefix}: quality review needs its actual rendered inspection frame.')
    if measured['kind']=='video':
        start,end=media.get('trimStartMs',0),media.get('trimEndMs')
        valid=all(isinstance(v,(int,float)) and math.isfinite(v) for v in (start,end))
        if not valid or not 0<=start<end<=measured['durationMs']+50:
            errors.append(f'{prefix}: select an explicit real video trim range within the source duration.')
        reviewed=review.get('reviewedRangeMs',[])
        if not isinstance(reviewed,list) or len(reviewed)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in reviewed) or (valid and not reviewed[0]<=start<end<=reviewed[1]):
            errors.append(f'{prefix}: review must cover the actual selected video segment.')
        if review.get('motionClarityPassed') is not True:
            errors.append(f'{prefix}: check motion clarity in the selected video, not just one still.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--date',required=True)
    parser.add_argument('--asset',required=True)
    args=parser.parse_args()
    episode=resolve_episode_dir(None,args.date)
    asset=local_file(episode/'public',args.asset)
    if not asset: raise SystemExit('Asset must be an existing file inside this episode/public.')
    measured=measure_media(asset)
    report={'asset':args.asset,'assetSha256':sha(asset),'status':'needs-review','measured':measured,
            'containScale':display_geometry(measured['width'],measured['height'],presentation=episode_presentation(episode))['scale'],
            'note':'Measurements only. Inspect the original, selected video segment and rendered phone preview before approving.'}
    out=episode/'data/media-quality'/f'{asset.stem}-{report["assetSha256"][:12]}.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
