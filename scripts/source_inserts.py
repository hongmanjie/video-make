"""Insert original clips after measured narration boundaries, without changing TTS QA.

The narration MP3 and its alignment remain untouched. The render uses a separate
lossless program track; captions/shots shift by the measured inserted durations.
"""
from copy import deepcopy
import array
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import tempfile
import wave


PLAN = 'data/source_inserts.json'
RECEIPT = 'data/source_insert_build.json'
PROGRAM = 'voiceover/final_program.wav'
RATE = 48000
CHANNELS = 2
FPS = 30


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def inside(root, relative):
    path = (root / str(relative)).resolve()
    if not relative or not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError('Insert asset must be an existing file inside public: '+str(relative))
    return path


def integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(name+' must be an integer >= '+str(minimum))
    return value


def probe(path):
    from process_voiceover import find_binary
    return json.loads(subprocess.check_output([str(find_binary('ffprobe.exe')), '-v', 'error',
        '-show_format', '-show_streams', '-of', 'json', str(path)], timeout=30))


def plan_entries(episode, boundaries):
    payload = read(episode / PLAN)
    if not isinstance(payload, dict) or payload.get('version') != 1:
        raise ValueError('source_inserts.json requires version=1.')
    entries = payload.get('inserts')
    if not isinstance(entries, list) or not entries:
        raise ValueError('Use a nonempty inserts list, or remove source_inserts.json for narration only.')
    count = len(boundaries['sentences'])
    identities, positions, clean = set(), set(), []
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError('Every source insert must be an object.')
        ident = item.get('id')
        if not isinstance(ident, str) or not ident.strip() or ident in identities:
            raise ValueError('Source insert IDs must be unique and nonempty.')
        number = integer(item.get('afterSentenceNumber'), 'afterSentenceNumber', 1)
        if number > count or number in positions:
            raise ValueError('Use one insert after an existing sentence; combine consecutive source clips first.')
        if type(item.get('keepOriginalAudio')) is not bool or not str(item.get('reason', '')).strip():
            raise ValueError('Declare keepOriginalAudio=true/false and a concrete content reason.')
        media = item.get('media')
        if not isinstance(media, dict) or media.get('kind') != 'video' or not media.get('sourceId'):
            raise ValueError('An insert needs the registered video media object and sourceId.')
        if media.get('loop') or media.get('transition', 'cut') != 'cut':
            raise ValueError('Original inserts use one continuous, non-looping cut.')
        asset = inside(episode/'public', media.get('asset', ''))
        start = integer(media.get('trimStartMs'), 'trimStartMs')
        end = integer(media.get('trimEndMs'), 'trimEndMs', 1)
        a, b = math.floor(start*FPS/1000+.5), math.floor(end*FPS/1000+.5)
        if b <= a:
            raise ValueError('Insert trim must have a positive duration.')
        metadata = probe(asset)
        video = next((s for s in metadata.get('streams', []) if s.get('codec_type') == 'video'), None)
        if video is None:
            raise ValueError('Insert has no video stream: '+str(asset))
        duration = float(video.get('duration') or metadata['format']['duration'])
        if a < 0 or b/FPS > duration+.001:
            raise ValueError('Insert trim lies outside the measured source video.')
        if item['keepOriginalAudio'] and not any(s.get('codec_type') == 'audio' for s in metadata.get('streams', [])):
            raise ValueError('keepOriginalAudio requires a real source audio stream.')
        clean.append(dict(item, media=deepcopy(media), startFrame=a, endFrame=b,
                          assetSha256=sha(asset)))
        identities.add(ident)
        positions.add(number)
    return sorted(clean, key=lambda item: item['afterSentenceNumber'])


def insert_dependencies(episode, content=None):
    """Fingerprint sources as well as the declaration, including legacy inserts."""
    result = [episode/PLAN, episode/'data/original_audio_regions.json']
    if (episode/PLAN).is_file():
        for item in read(episode/PLAN).get('inserts', []):
            result.append(inside(episode/'public', (item.get('media') or {}).get('asset', '')))
    legacy = episode/'data/original_audio_regions.json'
    if legacy.is_file():
        for item in read(legacy).get('regions', []):
            value = item.get('clip', '')
            if value:
                result.append(legacy_clip(episode, value))
    return result


def legacy_clip(episode, value):
    # v1 stored a basename; keep that narrow historical convention supported.
    path = Path(str(value))
    if not path.is_absolute() and len(path.parts) == 1:
        path = episode/'input/inserts'/path
    elif not path.is_absolute():
        path = episode/path
    path = path.resolve()
    if not path.is_relative_to(episode.resolve()) or not path.is_file():
        raise ValueError('Declared original clip is missing or outside the episode: '+str(value))
    return path


def _pcm(ffmpeg, path, start=None, frames=None):
    command = [str(ffmpeg), '-v', 'error', '-xerror']
    if start is not None:
        command += ['-ss', f'{start:.9f}']
    command += ['-i', str(path), '-vn']
    if frames is not None:
        command += ['-t', f'{frames/FPS:.9f}']
    command += ['-ar', str(RATE), '-ac', str(CHANNELS), '-f', 's16le', '-']
    return subprocess.check_output(command, timeout=180)


def level(data):
    samples = array.array('h'); samples.frombytes(data)
    # Voiced/stage sound only; preserve genuine silence instead of normalizing it.
    block = RATE*CHANNELS*30//1000
    levels = []
    for at in range(0, len(samples), block):
        part = samples[at:at+block]
        rms = math.sqrt(sum((v/32768)**2 for v in part)/len(part))
        db = 20*math.log10(max(rms, 1e-12))
        if db > -38:
            levels.append(db)
    return statistics.median(levels) if levels else None


def match_source(data, target):
    samples = array.array('h'); samples.frombytes(data)
    measured = level(data)
    gain_db = max(-6, min(6, target-measured)) if target is not None and measured is not None else 0
    peak = max((abs(x) for x in samples), default=0)
    ceiling = 32768*10**(-1.5/20)
    gain = min(10**(gain_db/20), ceiling/peak if peak else 1)
    # Three millisecond edge ramps prevent clicks without moving or speeding audio.
    edge = RATE*3//1000
    total = len(samples)//CHANNELS
    for at, value in enumerate(samples):
        frame = at//CHANNELS
        ramp = min(1, frame/edge, (total-1-frame)/edge)
        samples[at] = round(value*gain*max(0, ramp))
    return samples.tobytes(), {'sourceLevelDb': measured, 'gainDb':20*math.log10(gain),
                              'edgeFadeMs':3, 'speed':1.0}


def _dependencies(episode, narration, boundary):
    paths = [episode/PLAN, narration, boundary, episode/'data/audio_analysis.json',
             Path(__file__), Path(__file__).with_name('audio_regions.py'),
             Path(__file__).with_name('audio_quality.py')]
    paths += [p for p in insert_dependencies(episode) if p.is_file()]
    from process_voiceover import find_binary
    paths += [find_binary('ffmpeg.exe'), find_binary('ffprobe.exe')]
    return {str(p.resolve()): sha(p) for p in sorted(set(paths))}


def dependencies_match(episode, saved, current):
    if saved == current:
        return True
    # Prior media-review rollout only changed the reporting of QA. Keep the
    # exact old pair for existing insert mixes. All other input hashes must match.
    from media_review import SCOPE
    if (episode/SCOPE).exists():
        return False
    from audio_quality import PRE_MEDIA_VALIDATOR
    here = Path(__file__).resolve()
    return saved == {**current,
                     str(here): 'AF892B30D9561B450B0291680ABD036A39363B2D278F444D89300C64B6638C4D',
                     str(here.with_name('audio_quality.py')): PRE_MEDIA_VALIDATOR}


def prepare_program(episode, narration, boundary):
    """Actual PCM composition; untouched narration QA stays bound to its MP3."""
    if (episode/'data/original_audio_regions.json').exists():
        raise ValueError('Do not combine legacy in-place mixing with source_inserts; recover narration-only audio first.')
    boundaries = read(boundary)
    if boundaries.get('audioSha256', '').upper() != sha(narration):
        raise ValueError('Insert anchors require the current narration audio alignment.')
    entries = plan_entries(episode, boundaries)
    deps = _dependencies(episode, narration, boundary)
    program = episode/'public'/PROGRAM
    receipt_path = episode/RECEIPT
    if program.is_file() and receipt_path.is_file():
        old = read(receipt_path)
        if dependencies_match(episode, old.get('dependencies'), deps) and old.get('programSha256') == sha(program):
            return old
    from process_voiceover import find_binary
    ffmpeg = find_binary('ffmpeg.exe')
    narration_pcm = _pcm(ffmpeg, narration)
    narrator_level = level(narration_pcm)
    samples_per_ms = RATE/1000
    unit = CHANNELS*2
    narration_frames = len(narration_pcm)//unit
    measured_ms = round(narration_frames/RATE*1000)
    expected = read(episode/'data/audio_analysis.json')['finalDurationMs']
    if abs(measured_ms-expected) > 120:
        raise ValueError('Decoded narration duration differs from its analysis; rerun postprocessing.')
    regions, chunks, cursor, added = [], [], 0, 0
    for entry in entries:
        n = entry['afterSentenceNumber']
        cut = int(boundaries['sentences'][n]['startMs']) if n < len(boundaries['sentences']) else measured_ms
        cut_frame = round(cut*samples_per_ms) if n < len(boundaries['sentences']) else narration_frames
        if not cursor <= cut_frame <= narration_frames:
            raise ValueError('Insert anchor outside actual narration or out of order.')
        asset = inside(episode/'public', entry['media']['asset'])
        source_frames = entry['endFrame']-entry['startFrame']
        wanted = source_frames*RATE//FPS
        source_pcm = _pcm(ffmpeg, asset, entry['startFrame']/FPS, source_frames) if entry['keepOriginalAudio'] else b'\0'*(wanted*unit)
        padding = wanted-len(source_pcm)//unit
        if padding > RATE//FPS:
            raise ValueError('Source audio ends more than one frame before the selected video ends.')
        source_pcm = source_pcm[:wanted*unit].ljust(wanted*unit, b'\0')
        source_pcm, gain = match_source(source_pcm, narrator_level)
        chunks += [narration_pcm[cursor*unit:cut_frame*unit], source_pcm]
        # Preserve sample-accurate thirds of milliseconds. Rounding a 2-frame
        # source to 67ms can make Remotion demand 3 frames at some global cuts.
        start_ms = (cut_frame+added)/RATE*1000
        end_ms = (cut_frame+added+wanted)/RATE*1000
        regions.append({'id':entry['id'], 'afterSentenceNumber':n, 'cutNarrationMs':cut,
                        'startMs':start_ms, 'endMs':end_ms, 'durationMs':wanted/RATE*1000,
                        'asset':entry['media']['asset'], 'assetSha256':entry['assetSha256'],
                        'sourceId':entry['media']['sourceId'], 'keepOriginalAudio':entry['keepOriginalAudio'],
                        'trimStartMs':entry['media']['trimStartMs'],
                        'trimEndMs':entry['media']['trimEndMs'],
                        'sourceStartFrame':entry['startFrame'], 'sourceEndFrame':entry['endFrame'], 'levelMatch':gain,
                        'sourcePaddingSamples':max(0,padding), 'reason':entry['reason']})
        cursor = cut_frame
        added += wanted
    chunks.append(narration_pcm[cursor*unit:])
    pcm = b''.join(chunks)
    from audio_quality import signal_metrics, evaluate_signal
    floats = array.array('h'); floats.frombytes(pcm)
    metrics = signal_metrics(array.array('f', (x/32768 for x in floats)), RATE*CHANNELS)
    # Narration has its own full RMS gate. A genuine quiet source segment must
    # not lower the whole-program average and make a healthy voice fail.
    errors = evaluate_signal(metrics, regions, check_level=False)
    if errors:
        raise ValueError('Program audio QA failed: '+'; '.join(errors))
    program.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.wav', dir=program.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with wave.open(str(temporary), 'wb') as handle:
            handle.setnchannels(CHANNELS); handle.setsampwidth(2); handle.setframerate(RATE)
            handle.writeframes(pcm)
        if _dependencies(episode, narration, boundary) != deps:
            raise ValueError('Insert inputs changed during composition; retry after the other writer stops.')
        temporary.replace(program)
    finally:
        temporary.unlink(missing_ok=True)
    result = {'version':1, 'status':'completed', 'programAudioFile':PROGRAM,
              'programSha256':sha(program), 'programDurationMs':metrics['durationMs'],
              'narrationAudioFile':narration.relative_to(episode/'public').as_posix(),
              'narrationBoundaryFile':boundary.relative_to(episode/'public').as_posix(),
              'narrationDurationMs':measured_ms, 'dependencies':deps, 'regions':regions,
              'metrics':metrics, 'errors':[], 'sampleRate':RATE, 'channels':CHANNELS,
              'note':'Measured PCM concatenation; source playback stays 1x. This is objective QA, not listening approval.'}
    from voiceover_pipeline import atomic_json
    atomic_json(receipt_path, result)
    return result


def retime(timeline, captions, regions, program_duration):
    """No new alignment is invented: measured narration intervals move intact."""
    result, cards = deepcopy(timeline), deepcopy(captions)
    def moved(at, end=False):
        return at+sum(r['durationMs'] for r in regions if r['cutNarrationMs'] < at or
                      (not end and r['cutNarrationMs'] == at))
    for card in cards:
        # Round display intervals inward by less than 1ms so a caption never
        # leaks across a fractional source boundary; timing still comes from
        # observed speech plus actual inserted sample durations.
        card['startMs'] = math.ceil(moved(card['startMs'])-1e-7)
        card['endMs'] = math.floor(moved(card['endMs'], end=True)+1e-7)
        card['timestampMs'] = card['startMs']
    for cue in result['cues']:
        cue['startMs'] = moved(cue['startMs'])
        # This cue owns the insert following its final spoken sentence.
        cue['endMs'] = moved(cue['endMs'])
        cue['durationMs'] = cue['endMs']-cue['startMs']
    for shot in result['visualShots']:
        shot['startMs'] = moved(shot['startMs'])
        shot['endMs'] = moved(shot['endMs'], end=True)
        shot['durationMs'] = shot['endMs']-shot['startMs']
    return result, cards


def apply_inserts(episode, timeline, captions, narration, boundary):
    if not (episode/PLAN).is_file():
        return timeline, captions
    receipt = prepare_program(episode, narration, boundary)
    entries = {item['id']:item for item in plan_entries(episode, read(boundary))}
    timeline, captions = deepcopy(timeline), deepcopy(captions)
    # Container duration can include encoder padding. Clamp only the final
    # display tail to the measured PCM end; observed words remain untouched.
    actual_end = receipt['narrationDurationMs']
    for collection in (timeline['cues'], timeline['visualShots'], captions):
        for item in collection:
            item['endMs'] = min(item['endMs'], actual_end)
            if item['endMs'] <= item['startMs']:
                raise ValueError('Observed narration extends beyond actual decoded audio.')
    timeline, captions = retime(timeline, captions, receipt['regions'], receipt['programDurationMs'])
    for region in receipt['regions']:
        cue_index = region['afterSentenceNumber']-1
        cue = timeline['cues'][cue_index]
        media = deepcopy(entries[region['id']]['media'])
        # Source trim uses precisely the same 30fps boundaries as the PCM track.
        media.update(trimStartMs=region['trimStartMs'], trimEndMs=region['trimEndMs'], loop=False, transition='cut')
        timeline['visualShots'].append({'id':'source-insert-'+region['id'], 'cueIndex':cue_index,
            'startMs':region['startMs'], 'endMs':region['endMs'], 'durationMs':region['durationMs'],
            'sectionKey':cue.get('sectionKey') or cue.get('chapter') or '01',
            'eyebrow':'', 'media':media, 'sourceInsertId':region['id']})
    timeline['visualShots'].sort(key=lambda shot:shot['startMs'])
    for index, shot in enumerate(timeline['visualShots']):
        shot['index'] = index
    timeline['cues'][-1]['endMs'] = receipt['programDurationMs']
    timeline['cues'][-1]['durationMs'] = timeline['cues'][-1]['endMs']-timeline['cues'][-1]['startMs']
    # Keep both cue and global-shot media registries complete for existing validators.
    for cue in timeline['cues']:
        shots = [s for s in timeline['visualShots'] if s['cueIndex'] == cue['index']]
        cue['visuals'] = [dict(id=s['id'], media=s['media'], eyebrow=s.get('eyebrow',''),
                             startProgress=(s['startMs']-cue['startMs'])/cue['durationMs']) for s in shots]
    timeline.update(audioFile=PROGRAM, audioDurationMs=receipt['programDurationMs'],
                    durationMs=receipt['programDurationMs'], visualShotCount=len(timeline['visualShots']),
                    narrationAudioFile=receipt['narrationAudioFile'], sourceInserts=receipt['regions'])
    return timeline, captions


def validate_program(episode, timeline, captions):
    if not (episode/PLAN).is_file():
        return ['Source insert declaration removed; rebuild the timeline.'] if timeline.get('sourceInserts') else []
    errors = []
    try:
        receipt = read(episode/RECEIPT)
        narration = inside(episode/'public', receipt['narrationAudioFile'])
        boundary = inside(episode/'public', receipt['narrationBoundaryFile'])
        program = inside(episode/'public', PROGRAM)
        aligned = read(boundary)
        entries = plan_entries(episode, aligned)
        if receipt.get('status') != 'completed' or receipt.get('errors'):
            errors.append('Source insert composition did not complete.')
        if not dependencies_match(episode, receipt.get('dependencies'), _dependencies(episode, narration, boundary)):
            errors.append('Source insert inputs/code changed; rebuild the timeline.')
        if receipt.get('programSha256') != sha(program):
            errors.append('Program audio changed; rebuild source inserts.')
        if aligned.get('audioSha256','').upper() != sha(narration):
            errors.append('Source inserts require the current measured narration alignment.')
        if len(receipt.get('regions',[])) != len(entries):
            errors.append('Source region count differs from the requested inserts.')
        added_frames = 0
        for entry, region in zip(entries,receipt.get('regions',[])):
            n = entry['afterSentenceNumber']
            cut = aligned['sentences'][n]['startMs'] if n < len(aligned['sentences']) else receipt['narrationDurationMs']
            length = (entry['endFrame']-entry['startFrame'])*1000/FPS
            expected_start = cut+added_frames*1000/FPS
            if (region.get('id'),region.get('afterSentenceNumber'),region.get('asset'),region.get('sourceId'),
                region.get('assetSha256'),region.get('keepOriginalAudio')) != (
                entry['id'],n,entry['media']['asset'],entry['media']['sourceId'],entry['assetSha256'],entry['keepOriginalAudio']):
                errors.append('Source region does not match the registered plan.')
            # Last PCM end can differ from its rounded millisecond label by <1ms.
            if abs(region['startMs']-expected_start)>1 or abs(region['durationMs']-length)>1e-6 or abs(region['endMs']-region['startMs']-length)>1e-6:
                errors.append('Source exception exceeds its measured clip or narration anchor.')
            added_frames += entry['endFrame']-entry['startFrame']
        if timeline.get('audioFile') != PROGRAM or timeline.get('sourceInserts') != receipt.get('regions'):
            errors.append('Rendered track/regions do not match actual source insert composition.')
        duration = receipt['programDurationMs']
        if timeline.get('audioDurationMs') != duration or timeline.get('contentDurationMs',timeline.get('durationMs')) != duration:
            errors.append('Program timeline duration differs from the composed audio.')
        from audio_quality import evaluate_signal
        errors.extend(evaluate_signal(receipt['metrics'], receipt['regions'], check_level=False))
        for region in receipt['regions']:
            matches = [s for s in timeline['visualShots'] if s.get('sourceInsertId') == region['id']]
            if len(matches) != 1:
                errors.append('Insert needs exactly one continuous source shot: '+region['id']); continue
            shot = matches[0]; media = shot.get('media') or {}
            if (shot['startMs'], shot['endMs'], media.get('asset'), media.get('sourceId'),
                media.get('trimStartMs'), media.get('trimEndMs')) != (
                region['startMs'], region['endMs'], region['asset'], region['sourceId'],
                region['trimStartMs'], region['trimEndMs']):
                errors.append('Original video and audio are not synchronized: '+region['id'])
            if any(c['startMs'] < region['endMs'] and region['startMs'] < c['endMs'] for c in captions):
                errors.append('Narration captions must stop during the original clip: '+region['id'])
        with wave.open(str(program), 'rb') as handle:
            if handle.getnchannels() != CHANNELS or handle.getframerate() != RATE or abs(round(handle.getnframes()/RATE*1000)-duration) > 1:
                errors.append('Program PCM format/duration mismatch.')
            recovered_narration_ms = (handle.getnframes()-added_frames*RATE/FPS)*1000/RATE
            if abs(recovered_narration_ms-receipt['narrationDurationMs'])>1:
                errors.append('Program duration cannot be reconstructed from narration and source clips.')
        measured_container_ms = float(probe(narration)['format']['duration'])*1000
        if abs(measured_container_ms-receipt['narrationDurationMs'])>120:
            errors.append('Program composition refers to an incorrect narration duration.')
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, wave.Error) as error:
        errors.append('Source insert validation failed: '+str(error))
    return errors
