"""Create a source-hashed side-turn/text-selection fragment from measured pixels."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
from glyph_measurement import prepare, required, verify_rows
from media_stage import PAPER_PRESENTATION, episode_presentation
from text_selection import SUBJECT_VIEWPORT_PRESET, TEXT_PRESET, metadata_errors, pixel_rect, x_viewport_plan


def measured_target(args, source):
    if args.measurement:
        report = json.loads(args.measurement.read_text(encoding='utf-8-sig'))
        lines = report.get('lines')
        if report.get('asset') != args.asset or not isinstance(lines, list) or not lines:
            raise ValueError('Use the measurement file for this exact selected source asset.')
    else:
        lines = prepare(source, [{'text': args.target_text}])
    if errors := verify_rows(source, lines):
        raise ValueError('\n'.join(errors))
    text = '\n'.join(line['text'] for line in lines)
    if args.target_text and args.target_text != text:
        raise ValueError('Target text must reproduce every measured line.')
    if len(lines) == 1:
        line = lines[0]
        ink = line['bounds']
        box = dict(x=ink['x']-1, y=ink['y']-1, width=ink['width']+2, height=ink['height']+2)
        return {**line, 'bounds':box, 'textBounds':ink}, ink['height']
    if args.treatment != 'lift':
        raise ValueError('Use one source line per drag, or lift the complete measured multi-line phrase.')
    bounds = [line['bounds'] for line in lines]
    x, y = min(b['x'] for b in bounds), min(b['y'] for b in bounds)
    right = max(b['x'] + b['width'] for b in bounds)
    bottom = max(b['y'] + b['height'] for b in bounds)
    return {'text':text, 'bounds':dict(x=x, y=y, width=right-x, height=bottom-y),
            'lines':lines}, min(b['height'] for b in bounds)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--episode-dir',type=Path,required=True);p.add_argument('--asset',required=True);p.add_argument('--source-id',required=True)
    p.add_argument('--target-text', help='Exact visible text. Omit when using a saved measurement.')
    target = p.add_mutually_exclusive_group()
    target.add_argument('--bounds', type=pixel_rect, help='Manual pixel bounds for reproducing older episodes.')
    target.add_argument('--measurement', type=Path, help='Output JSON from evidence:measure-text.')
    p.add_argument('--camera-bounds',type=pixel_rect,help='Complete source view in pixels. A front-facing view defaults to the entire screenshot in current episodes.')
    p.add_argument('--text-height',type=float,help='Actual glyph height for older manual selections.')
    p.add_argument('--side',choices=['left','right'],default='right');p.add_argument('--reason',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--blur-context',action='store_true',help='Keep the real selected text sharp; soften surrounding content during the drag.')
    p.add_argument('--blur-reason',help='Why this one complete quote can stand on its own while the dense surroundings soften.')
    p.add_argument('--front',action='store_true',help='Settle into a front-facing crop instead of tilting the screenshot.')
    overview=p.add_mutually_exclusive_group()
    overview.add_argument('--full-x',action='store_true',help='First push from the full X interface to the complete post in --camera-bounds.')
    overview.add_argument('--subject-push',action='store_true',help='First show an entire tall/wide screenshot, then push to the complete subject in --camera-bounds.')
    p.add_argument('--treatment',choices=('selection','lift','select-lift'),default='selection',
                   help='Choose drag or glass lift. Combined treatment is for archived edits.')
    p.add_argument('--lines',type=Path,help='For a multi-line lift, JSON list of exact text/bounds rows in source pixels.')
    p.add_argument('--stacked-quote',action='store_true',
                   help='Arrange exact measured source phrases in a large glass reading view. Requires --measurement and --treatment lift.')
    p.add_argument('--text-bounds',type=pixel_rect,help='Complete measured glyph rectangle when --bounds includes extra padding.')
    a=p.parse_args();public=a.episode_dir/'public';source=(public/a.asset).resolve()
    presentation = episode_presentation(a.episode_dir)
    if presentation >= 6 and a.treatment == 'select-lift':
        p.error('Choose one treatment for this phrase: selection or lift.')
    if not source.is_relative_to(public.resolve()):raise ValueError('Asset must stay within episode public')
    with Image.open(source) as im:sw,sh=im.size
    from media_stage import EDITORIAL_PRESENTATION
    if presentation >= EDITORIAL_PRESENTATION:
        a.front = True
    if a.camera_bounds is None:
        if (presentation < PAPER_PRESENTATION or a.full_x or a.subject_push or
                not (a.front or a.treatment == 'lift')):
            p.error('Supply --camera-bounds for the complete source view.')
        a.camera_bounds = dict(x=0,y=0,width=sw,height=sh)
    if not a.measurement and not a.target_text:
        p.error('Supply exact --target-text or a measurement file.')
    if a.bounds:
        if required(a.episode_dir):
            p.error('This episode requires source-pixel measurements. Use --measurement or omit --bounds for local OCR.')
        if not a.text_height or not 0 < a.text_height <= sh:
            p.error('Specify the actual key glyph height for this older manual selection.')
        row = {'text':a.target_text, 'bounds':a.bounds}
        text_height = a.text_height
        if a.lines:
            if a.treatment != 'lift':
                p.error('--lines is for a lifted whole text block')
            row['lines'] = json.loads(a.lines.read_text(encoding='utf-8-sig'))
        else:
            row['textBounds'] = a.text_bounds or a.bounds
    else:
        if a.text_bounds or a.lines or a.text_height is not None:
            p.error('Measured targets derive text bounds, lines and height directly from source pixels.')
        row, text_height = measured_target(a, source)
    if a.stacked_quote:
        if presentation >= 7:
            p.error('Use a complete original-position lift. Frame the original lines to leave room around the phrase.')
        if not a.measurement or a.treatment != 'lift' or len(row.get('lines', [])) < 2:
            p.error('Use --stacked-quote with --measurement, --treatment lift and at least two measured source phrases.')
        row['layout'] = 'stacked'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if a.full_x:
        plan = x_viewport_plan(a.asset, digest, sw, sh, a.camera_bounds, presentation=presentation)
    elif a.subject_push:
        plan = x_viewport_plan(a.asset, digest, sw, sh, a.camera_bounds, preset=SUBJECT_VIEWPORT_PRESET,
                               presentation=presentation)
    else:
        plan = {'preset':TEXT_PRESET,'sourceAsset':a.asset,'sourceSha256':digest,
                'sourceWidth':sw,'sourceHeight':sh,'side':a.side,'cameraBounds':a.camera_bounds,
                'cameraStartMs':0,'cameraDurationMs':720,'selections':[]}
    row.update(id='source-text-1', startMs=plan['cameraStartMs']+plan['cameraDurationMs']+340,
               durationMs=360 if presentation >= PAPER_PRESENTATION and a.treatment == 'lift' else 700)
    plan['selections'].append(row)
    media={'kind':'image','asset':a.asset,'sourceId':a.source_id,'imageWidth':sw,'imageHeight':sh,'fit':'contain','contentKind':'text','whyThisFrame':a.reason,
           'readability':{'mode':'text','presentation':'static','targetText':row['text'],'sourceTextHeightPx':text_height},
           'textSelection':plan}
    if a.stacked_quote:media['displayEnlargementReason']=a.reason
    if a.full_x:media['xCaptureLayout']='full-interface'
    if a.blur_context:
        if presentation >= 7 and not (a.blur_reason or '').strip():
            p.error('--blur-context needs --blur-reason for the current layout.')
        media['textSelection'].update(attention='blur-context', contextHoldMs=640,
                                     **({'attentionReason':a.blur_reason} if a.blur_reason else {}))
    if a.front or a.treatment!='selection':media['textSelection']['cameraMode']='front'
    if a.treatment!='selection':row['treatment']=a.treatment
    errors=metadata_errors(media,public=public,require_complete=True,presentation=presentation)
    if errors:raise ValueError('\n'.join(errors))
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(media,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'output':str(a.output),'sourceSha256':media['textSelection']['sourceSha256'],'qualityReview':'needs-rendered-inspection'},ensure_ascii=False))
if __name__=='__main__':main()
