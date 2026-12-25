"""Inspect the real shot mix and source pixel budget; never auto-approve visual QA."""
import argparse
from collections import Counter
import json
import subprocess
from pathlib import Path
from PIL import Image
from media_stage import CENTERED_PRESENTATION, CONTINUOUS_PRESENTATION, EDITORIAL_PRESENTATION, PAPER_PRESENTATION, CROP_SAFETY, FIXED, dimensions
from episode_paths import PROJECT_DIR, resolve_episode_dir
from probe_media_quality import display_geometry, measure_media, validate_text_size
from visual_v5 import local_file, sha


def motion_inventory(timeline):
    from story_sounds import sound_events
    from text_selection import SUBJECT_VIEWPORT_PRESET, X_VIEWPORT_PRESET, spans
    from x_source_framing import first_full_x_shots
    shots = timeline.get('visualShots', [])
    media = [shot.get('media') or {} for shot in shots]
    account = timeline.get('accountMotionPolicy') or {}
    runs = spans(shots, timeline.get('fps', 30), timeline.get('editorialMotionVersion') == 1)
    plans = [run['plan'] for run in runs]
    intro_shots = (first_full_x_shots(shots, canonical=True)
                   if timeline.get('presentationVersion', 1) >= CONTINUOUS_PRESENTATION else shots)
    intro_ids = {shot.get('id') for shot in intro_shots}
    selections = [plan for plan in plans if any(row.get('treatment', 'selection') != 'lift' for row in plan['selections'])]
    beats = timeline.get('storyBeats') or []
    return {
        'opening': ((shots[0].get('readingMoves') or [{}])[0].get('preset') if shots else None)
                   or (account.get('openingImage') or {}).get('preset'),
        'readingActions': dict(Counter(move['preset'] for s in shots for move in s.get('readingMoves',[])
                                       if move['id']==s['id'])),
        'imageSwitches': dict(Counter(row['preset'] for row in account.get('imageTransitions') or [])),
        'sourceFocus': dict(Counter(row['preset'] for row in account.get('focusTransitions') or [])),
        'markedShots': dict(Counter(row.get('effectPreset') or 'manual' for row in media if row.get('callouts'))),
        'textSelections': dict(Counter(row.get('attention') or row['preset'] for row in selections)),
        'xViewportPushes': sum(run['plan'].get('preset') == X_VIEWPORT_PRESET and run['shotIds'][0] in intro_ids
                               for run in runs),
        'xReadingPushes': [shot['id'] for shot, row in zip(shots, media)
                           if shot.get('id') in intro_ids and row.get('xCaptureLayout') == 'full-interface' and
                           (row.get('scroll') or {}).get('overviewMs', 0) > 0],
        'subjectViewportPushes': sum(plan.get('preset') == SUBJECT_VIEWPORT_PRESET for plan in plans),
        'textLifts': dict(Counter(target['treatment'] for row in plans for target in row['selections']
                                  if target.get('treatment') in ('lift','select-lift'))),
        'evidenceTextLifts': [{'id': row['id'], 'shot': row['shotId'], 'startFrame': row['startFrame'],
                               'endFrame': row['endFrame'],
                               **({'region': row['target']['bounds']} if row['target'].get('region')
                                  else {'rows': len(row['target']['lines'])}),
                               **({'attention':row['attention']} if row.get('attention') else {})}
                              for row in beats if row['kind'] == 'evidence-lift'],
        'scrollShots': sum(bool(row.get('scroll')) for row in media),
        'storyBeats': dict(Counter(row['kind'] for row in beats)),
        'parameterCards': sum(len(row['labels']) for row in beats if row.get('variant') == 'parameters'),
        'textCards': sum(len(row['labels']) for row in beats if row.get('variant') == 'text'),
        'aaScoreLenses': [{'shot': row['shotId'], 'model': row['target']['model'], 'score': row['target']['score'],
                          'startFrame': row['startFrame'], 'mentionFrame': row['mentionFrame']}
                         for row in beats if row['kind'] == 'aa-score'],
        'bodySounds': dict(Counter(event['sound'] for event in sound_events(beats))),
    }


def avoidable_document_push_gaps(plan, measured, presentation, settled_scale):
    # The settled subject push centers cameraBounds without clamping to the source.
    # An axis shorter than the viewport at this scale has natural contain margins.
    bounds = plan['cameraBounds']
    viewport_width, viewport_height = dimensions(presentation)
    axes = (
        ('x', 'width', 'left', 'right', viewport_width),
        ('y', 'height', 'top', 'bottom', viewport_height),
    )
    gaps = {}
    for position, length, leading, trailing, viewport in axes:
        projected = measured[length] * settled_scale
        if projected < viewport:
            continue
        center = bounds[position] + bounds[length] / 2
        origin = viewport / 2 - center * settled_scale
        edge_space = ((leading, origin), (trailing, viewport - origin - projected))
        for edge, space in edge_space:
            if space > CROP_SAFETY['edgeReservePx']:
                gaps[edge] = round(space)
    return gaps


def audit(episode, timeline, previews=False):
    presentation = timeline.get('presentationVersion', 1)
    width, height = dimensions(presentation)
    stage_width = FIXED['width'] if presentation >= CENTERED_PRESENTATION else width
    records=[]
    document_push_warnings=[]
    measured_assets={}
    video_ms=footage_ms=context_ms=0
    shots=timeline.get('visualShots',[])
    output=episode/'qa/media-inspection'
    if previews: output.mkdir(parents=True,exist_ok=True)
    for index,shot in enumerate(shots):
        media=shot.get('media') or {}
        slot_width, slot_height = dimensions(presentation, media)
        asset=local_file(episode/'public',media.get('asset',''))
        duration=shot['endMs']-shot['startMs']
        row={'shot':shot.get('id',str(index)), 'asset':media.get('asset'), 'durationMs':duration, 'warnings':[]}
        if not asset:
            row['warnings'].append('Missing source asset.');records.append(row);continue
        try:
            if asset not in measured_assets:
                measured_assets[asset]=(measure_media(asset),sha(asset))
            measured,asset_hash=measured_assets[asset]
            geometry=display_geometry(measured['width'],measured['height'],media.get('fit','contain'),presentation,media)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            row['warnings'].append(str(error));records.append(row);continue
        row.update(measured=measured,display=geometry,assetSha256=asset_hash)
        if presentation >= CENTERED_PRESENTATION:
            row['viewport'] = {'left':(stage_width-slot_width)/2, 'width':slot_width, 'height':slot_height}
        row['emphasis'] = media.get('effectPreset') or ('custom' if
            media.get('focusPush') or media.get('callouts') or media.get('imageEffect','none') != 'none' else 'none')
        if shot.get('readingMoves'):
            row.update(emphasis='readFocus', readingMoves=shot['readingMoves'])
        if media.get('textSelection'):
            from probe_media_quality import reading_scale
            from text_selection import SUBJECT_VIEWPORT_PRESET
            plan = media['textSelection']
            scale = reading_scale(media, measured, presentation)
            row.update(emphasis=plan['preset'], settledScale=scale)
            if (presentation >= EDITORIAL_PRESENTATION and plan['preset'] == SUBJECT_VIEWPORT_PRESET
                    and media.get('contentKind') in ('text', 'mixed')):
                gaps = avoidable_document_push_gaps(plan, measured, presentation, scale)
                if gaps:
                    row['settledSourceGapsPx'] = gaps
                    edges = ', '.join(f'{edge} {pixels}px' for edge, pixels in gaps.items())
                    message = (f"{row['shot']} ({shot['startMs']/1000:.2f}s): settled document push leaves "
                               f"blank stage beyond the source ({edges}). Inspect the phone frame and reframe "
                               "the complete reading block, or use a held reading column. Keep full lines.")
                    row['warnings'].append(message)
                    document_push_warnings.append(message)
        if media.get('contentKind') in ('text','table','chart') and geometry['height'] < height * .15:
            row['warnings'].append('Very thin evidence strip: inspect for timestamp-only or mixed-post fragments; prefer a complete relevant module. This is an editorial warning, not a pixel pass.')
        if not shot.get('readingMoves') and duration < 1500 and media.get('contentKind') in ('text','table','chart'):
            row['warnings'].append('Short reading shot: use only as a previously explained flashback; otherwise hold the same relevant source across the narration.')
        for mark in media.get('callouts') or []:
            begin, draw = mark.get('startMs'), mark.get('drawMs')
            if all(isinstance(v,(int,float)) for v in (begin,draw)) and begin+draw >= duration:
                row['warnings'].append('Emphasis has no settled reading hold before the shot ends; simplify the treatment or keep this source across the paragraph.')
        if geometry['scale']>1.001: row['warnings'].append('Display enlargement: inspect actual output and phone sharpness; original pixels must remain unchanged.')
        validate_text_size(media,measured,row['shot'],row['warnings'],presentation)
        if measured['kind']=='video':
            video_ms+=duration
            if (presentation >= CONTINUOUS_PRESENTATION and not media.get('stageSubjectBounds')
                    and geometry['height'] < height * .78):
                row['warnings'].append('Wide source has room to grow. Measure the complete action and text across the selected range to use the widest safe view.')
            if media.get('purpose') == 'illustration' and media.get('relevance') == 'context':
                context_ms+=duration
            row.update(trimStartMs=media.get('trimStartMs',0), resumedFrom=media.get('resumeFrom'))
            if media.get('footageType') in ('demo','person','event','scene','webpage-scroll'): footage_ms+=duration
            # An explicit None means "whole clip", so fall back like an absent key.
            start=media.get('trimStartMs') or 0
            end=media.get('trimEndMs') or measured['durationMs']
            if not media.get('loop') and duration>end-start+50: row['warnings'].append('Shot outlasts selected footage; choose a longer segment or cut before it freezes.')
            if not 0<=start<end<=measured['durationMs']+50: row['warnings'].append('Invalid source trim.')
            if previews:
                ffmpeg=next((PROJECT_DIR/'node_modules/.pnpm').glob('@remotion+compositor-win32-x64-msvc*/node_modules/@remotion/compositor-win32-x64-msvc/ffmpeg.exe'))
                samples=[]
                usable=min(end-start,duration)
                for sample,fraction in enumerate((.1,.5,.9)):
                    dest=output/f'{index:02d}-source-{sample}.png'
                    at=(start+usable*fraction)/1000
                    subprocess.run([str(ffmpeg),'-v','error','-ss',str(at),'-i',str(asset),'-frames:v','1','-y',str(dest)],capture_output=True,check=True,timeout=30)
                    samples.append(dest)
                source_preview=samples[1]
                row['sampleFrames']=[p.relative_to(episode).as_posix() for p in samples]
        else:
            source_preview=asset
        if previews:
            with Image.open(source_preview) as original:
                # Contact preview only, not a claim about the full rendered video.
                original=original.convert('RGB')
                scale=geometry['scale']
                original=original.resize((round(original.width*scale),round(original.height*scale)),Image.Resampling.LANCZOS)
                background = media.get('stageMatte') or ('#f4f1e9' if presentation >= PAPER_PRESENTATION else 'white' if presentation >= 5 else (10,17,32))
                stage=Image.new('RGB',(stage_width,height),background)
                stage.paste(original,((stage_width-original.width)//2,(height-original.height)//2))
                preview=output/f'{index:02d}-source-phone.png'
                stage.resize((390,round(390*height/stage_width)),Image.Resampling.LANCZOS).save(preview)
            row['sourcePhonePreview']=preview.relative_to(episode).as_posix()
        if previews and shot.get('readingMoves') and shot['readingMoves'][0]['id']==row['shot']:
            row['settledSourcePreviews']=[]
            from mobile_framing import SIDE_CROP
            with Image.open(asset) as original:
                for n,move in enumerate(shot['readingMoves']):
                    box=move['toBounds']
                    x,y,bw,bh=(box[k] for k in ('x','y','width','height'))
                    layout=move.get('panelLayout') or {}
                    scale=layout.get('scale',min(stage_width/bw,height/bh))
                    size=round(bw*scale),round(bh*scale)
                    panel=original.convert('RGB').resize(size,Image.Resampling.LANCZOS,box=(x,y,min(original.width,x+bw),min(original.height,y+bh)))
                    canvas=Image.new('RGB',(stage_width,height),'white' if layout else '#f4f1e9')
                    canvas.paste(panel,((stage_width-size[0])//2,round((layout.get('plotHeight',height)-size[1])/2)))
                    for piece in layout.get('legend',[]):
                        x,y,w,h,s=(piece[k] for k in ('x','y','width','height','scale'))
                        label=original.crop((x,y,x+w,y+h)).convert('RGB')
                        canvas.paste(label.resize((round(w*s),round(h*s)),Image.Resampling.LANCZOS),
                                     (round(piece['left']),round(piece['top'])))
                    dest=output/f'{index:02d}-focus-{n+1}-phone.png'
                    canvas.crop((SIDE_CROP,0,stage_width-SIDE_CROP,height)).resize((390,324),Image.Resampling.LANCZOS).save(dest)
                    row['settledSourcePreviews'].append(dest.relative_to(episode).as_posix())
        records.append(row)
    total=timeline['durationMs']
    emphasis_count=sum(r.get('emphasis','none') != 'none' for r in records)
    suggestions=list(document_push_warnings)
    if timeline.get('readingDirectorVersion') == 1:
        from reading_director import audit as reading_report
        suggestions.extend(reading_report(timeline)['warnings'])
    from visual_direction_policy import check_direction, editorial_views
    topic_file = episode/'public/topic.json'
    topic = json.loads(topic_file.read_text(encoding='utf-8')).get('topic', {}) if topic_file.is_file() else {}
    direction_errors = check_direction(episode, topic, [{'id':s.get('id'), 'media':s.get('media')} for s in shots])
    if shots and editorial_views(topic):
        suggestions.append('At the settled phone size, check what the eye goes to first, whether the needed text and context are readable, and whether each move improves reading. Hold, reframe or cut directly when clearer.')
    elif shots and not emphasis_count:
        suggestions.append('Use a measured preset on the first/key text evidence. For episodes since 2026-09-29 this is checked before render; all-video/visual episodes need no added text image.')
    from episode_content import load_namespace
    content_path = episode/'script/content.py'
    content = load_namespace(content_path) if content_path.is_file() else {}
    if shots and not video_ms:
        from topic_motion_search import ACTIVE_POLICY, context_search_suggestions
        if content.get('MOTION_SEARCH_POLICY') == ACTIVE_POLICY:
            suggestions.extend(context_search_suggestions(episode, content))
        else:
            suggestions.append('Look for the same-work original for a claim about actions/results. For setup or transitions, consider a related earlier launch or demo as contextual footage and return to exact evidence on the claim.')
    from story_beats import PLAN as BEATS
    beats = timeline.get('storyBeats') or []
    if (episode / BEATS).is_file() and not beats:
        suggestions.append('Review the opening, first evidence handoff and each turn of the explanation. Add an anchored reaction, progressive labels or a soft sound only where it helps; see story-beat-workflow.md.')
    motions = motion_inventory(timeline)
    from topic_image_motion import image_reentries, review_reentries
    try:
        reentries = image_reentries(timeline, episode/'public')
        if presentation >= EDITORIAL_PRESENTATION and reentries:
            reentries = review_reentries(timeline, reentries, content.get('NARRATION_SENTENCES') or [])
            suggestions.extend(
                f"{row['returnShotId']}（{row['atMs']/1000:.2f} 秒）{row['reviewHint']}"
                for row in reentries if row.get('reviewHint')
            )
    except (OSError, ValueError, TypeError) as exc:
        reentries = []
        suggestions.append('Check the saved source/crop before reviewing returns to this still: '+str(exc))
    if reentries and presentation >= CONTINUOUS_PRESENTATION:
        returning = ', '.join(f"{row['returnShotId']} at {row['atMs']/1000:.2f}s" for row in reentries)
        suggestions.append('Group each original still and its crops into one passage. Use a return for a specific comparison or payoff: '+returning)
    elif any(not row['reason'] for row in reentries):
        suggestions.append('A still or its exact-pixel crop returns within the reading window. Keep one continuous view and move within the source where useful. Give any intentional evidence return its concrete imageReentryReason.')
    switches = motions['imageSwitches']
    if sum(switches.values()) >= 3 and len(switches) == 1:
        suggestions.append('The same switch repeats across this timeline. Use the effects library to keep adjacent proof readable, and choose a snap/cut or a same-source hold where the narration calls for it.')
    by_kind = lambda shot: (shot.get('media') or {}).get('kind')
    handoffs = [{'from': a.get('id'), 'to': b.get('id'), 'atMs': b['startMs'],
                 'direction': f'{by_kind(a)}→{by_kind(b)}'} for a, b in zip(shots, shots[1:])
                if by_kind(a) != by_kind(b) and 'video' in (by_kind(a), by_kind(b))]
    return {'status':'inspection-required','timelineSha256':sha(episode/'public/cue.json'),
        **({'evidenceStage': {'width':stage_width,'height':height}} if presentation >= 5 else {}),
        **({'readingViewport': {'left':(stage_width-width)/2, 'width':width,'height':height}} if presentation >= CENTERED_PRESENTATION else {}),
        'videoHandoffs': handoffs, 'motionInventory': motions, 'imageReentries': reentries,
        'movingReactionCount':sum(bool(row.get('motion')) for row in beats),
        'durationMs':total,'shotCount':len(shots),'videoDurationMs':video_ms,'videoShare':round(video_ms/total,3),
        'contextVideoDurationMs':context_ms,
        'emphasisShotCount':emphasis_count,'editorialSuggestions':suggestions,'directionErrors':direction_errors,
        'storyBeats':[{k: row[k] for k in ('id', 'kind', 'startFrame', 'endFrame', 'reason')} for row in beats],
        'classifiedFootageDurationMs':footage_ms,'note':'Video share is diagnostic, not a quota. Webpage scrolling is not product/demo footage. Pixel measurements and sample frames do not certify perceived sharpness or motion.',
        'shots':records}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--date',required=True)
    parser.add_argument('--previews',action='store_true')
    args=parser.parse_args()
    episode=resolve_episode_dir(None,args.date)
    timeline=json.loads((episode/'public/cue.json').read_text(encoding='utf-8'))
    result=audit(episode,timeline,args.previews)
    dest=episode/'qa/visual-plan-audit.json';dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:result[key] for key in ('status','shotCount','videoShare','classifiedFootageDurationMs')},ensure_ascii=False))
    for suggestion in result['editorialSuggestions']: print('EDITORIAL: '+suggestion)
    for error in result['directionErrors']: print('FIX BEFORE RENDER: '+error)
    print(dest)


if __name__=='__main__': main()
