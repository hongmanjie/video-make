"""Reproducible objective audio QA. This does not claim subjective listening."""
import argparse
import array
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import wave
from datetime import datetime
from pathlib import Path

from episode_paths import resolve_episode_dir
from lock_derived_content import load_content
from process_voiceover import find_binary


def historical_resource_path(value):
    import importlib.util
    source=Path(__file__).resolve().parents[2]/'tools/resource_paths.py'
    spec=importlib.util.spec_from_file_location('_historical_resources',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.resolve_legacy_path(value)
from align_voiceover import normalized, assess_asr_quality
from spoken_aliases import effective_spoken_alias_pairs, spoken_sentences, text_policy


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def reported_defect_errors(episode, audio):
    """Keep real negative feedback until the affected raw chunks change.

    A different final MP3 hash alone must not erase a known stutter in an
    untouched chunk. User-reported hearing is attributed to the user.
    """
    path=episode/'data/audio_listen_review.json'
    if not path.is_file(): return []
    report=json.loads(path.read_text(encoding='utf-8'))
    if report.get('status') != 'failed': return []
    errors=[]
    if str(report.get('audioSha256','')).upper() == sha(audio):
        errors.append('Actual listening reported defects in current audio; repair before release.')
    for item in report.get('affectedChunks',[]):
        chunk_id=str(item.get('chunkId',''))
        if not chunk_id.startswith('tts-') or not chunk_id[4:].isdigit():
            errors.append('Invalid reported audio defect chunk ID.');continue
        raw=episode/'input/raw_voice_chunks'/f'{chunk_id}.wav'
        if raw.is_file() and str(item.get('rawSha256','')).upper() == sha(raw):
            errors.append(f'{chunk_id}: raw audio still matches the user-reported defective chunk; regenerating another chunk is insufficient.')
    return errors


def signal_metrics(samples, rate=16000):
    if not samples or any(not math.isfinite(x) for x in samples):
        raise ValueError('Audio is empty or contains nonfinite samples.')
    rms = math.sqrt(sum(x*x for x in samples)/len(samples))
    longest = run = run_start = 0
    silences = []
    for start in range(0, len(samples), 160):
        block = samples[start:start+160]
        quiet = math.sqrt(sum(x*x for x in block)/len(block)) < 10**(-45/20)
        if quiet:
            if run == 0:
                run_start = start
            run = run + len(block)
            if run > longest:
                longest = run
        else:
            if run:
                silences.append((run_start, run))
            run = 0
    if run:
        silences.append((run_start, run))
    return {'durationMs': round(len(samples)/rate*1000),
            'peakDbfs': 20*math.log10(max(max(abs(x) for x in samples), 1e-12)),
            'rmsDbfs': 20*math.log10(max(rms, 1e-12)),
            'clippedFraction': sum(abs(x)>=.999 for x in samples)/len(samples),
            'longestSilenceMs': round(longest/rate*1000),
            'silences': [{'startMs': round(s/rate*1000), 'endMs': round((s+n)/rate*1000)}
                          for s, n in silences if n/rate*1000 > 1200]}


def load_declared_original_audio(episode,audio):
    """Load declared original-audio regions bound to the audio being checked.

    Returns (regions, errors). A declaration is honoured only when its recorded
    audio hash matches the current file, so a stale or hand-edited declaration
    can never mask a real narration defect. Absent declaration means the caller
    keeps the original behaviour.
    """
    path=episode/'data/original_audio_regions.json'
    if not path.is_file():
        return [],[]
    try:
        payload=json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as error:
        return [],[f'Original-audio region file is unreadable: {error}']
    if not isinstance(payload,dict) or payload.get('episodeDate') != episode.name:
        return [],['Original-audio declaration must belong to this episode.']
    declared=str(payload.get('audioSha256','')).upper()
    actual=sha(audio).upper() if audio.is_file() else ''
    if declared != actual:
        return [],['Declared original-audio regions do not match the current audio; '
                   'regenerate the declaration or fix the audio.']
    regions=payload.get('regions')
    if not isinstance(regions,list) or not regions:
        return [],['Declared original-audio region file has no regions.']
    from source_inserts import legacy_clip, probe
    try:
        duration_ms=round(float(probe(audio)['format']['duration'])*1000)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
        return [],['Cannot measure declared audio: '+str(error)]
    clean=[]
    labels=set()
    for region in regions:
        if not isinstance(region,dict):
            return [],['Declared original-audio region must be an object.']
        try:
            start,end=region['startMs'],region['endMs']
        except (KeyError,TypeError,ValueError):
            return [],['Declared original-audio region needs integer startMs and endMs.']
        if type(start) is not int or type(end) is not int or not 0<=start<end<=duration_ms:
            return [],['Original-audio regions need nonnegative integer bounds inside the measured audio.']
        label=str(region.get('label') or '')
        if not label or label in labels:
            return [],['Original-audio region labels must be unique and nonempty.']
        try:
            clip=legacy_clip(episode,region.get('clip',''))
            if sha(clip) != str(region.get('clipSha256','')).upper():
                return [],['Original source clip changed; do not reuse its silence exception.']
            metadata=probe(clip)
            if not any(s.get('codec_type')=='audio' for s in metadata.get('streams',[])):
                return [],['Declared original clip has no source audio.']
            if end-start>round(float(metadata['format']['duration'])*1000)+34:
                return [],['Declared original-audio interval exceeds its actual source clip.']
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
            return [],['Cannot verify original source clip: '+str(error)]
        if not str(region.get('provenance') or '').strip():
            return [],['Declared original audio needs actual source provenance.']
        clean.append({'startMs':start,'endMs':end,'label':str(region.get('label') or ''),
                      'source':str(region.get('source') or '')})
        labels.add(label)
    clean.sort(key=lambda r:r['startMs'])
    if any(a['endMs']>b['startMs'] for a,b in zip(clean,clean[1:])):
        return [],['Declared original-audio regions must not overlap.']
    boundary=episode/'public/voiceover/final_voice-boundaries.json'
    if not boundary.is_file():
        return [],['Original-audio regions require current measured narration boundaries.']
    try:
        boundaries=json.loads(boundary.read_text(encoding='utf-8'))
        if str(boundaries.get('audioSha256','')).upper()!=actual:
            return [],['Original-audio narration boundaries are stale.']
        if any(s['startMs']<r['endMs'] and r['startMs']<s['endMs']
               for s in boundaries['sentences'] for r in clean):
            return [],['Original-audio exception overlaps a spoken narration sentence.']
    except (OSError,ValueError,KeyError,TypeError) as error:
        return [],['Cannot verify narration/insert separation: '+str(error)]
    return clean,[]


def evaluate_signal(metrics,regions=(),*,check_level=True):
    errors=[]
    fields=['durationMs','peakDbfs','rmsDbfs','clippedFraction','longestSilenceMs']
    if any(isinstance(metrics.get(k),bool) or not isinstance(metrics.get(k),(int,float)) or not math.isfinite(metrics[k]) for k in fields):
        return ['Invalid/nonfinite audio measurements.']
    silences = metrics.get('silences', [])
    if not isinstance(silences, list) or any(
        not isinstance(item, dict)
        or isinstance(item.get('startMs'), bool) or isinstance(item.get('endMs'), bool)
        or not isinstance(item.get('startMs'), (int, float))
        or not isinstance(item.get('endMs'), (int, float))
        or not math.isfinite(item['startMs']) or not math.isfinite(item['endMs'])
        or not 0 <= item['startMs'] < item['endMs'] <= metrics['durationMs']
        for item in silences
    ):
        return ['Invalid/nonfinite audio measurements.']
    if metrics['durationMs'] <= 0: errors.append('Empty audio.')
    if metrics['clippedFraction'] > .0001 or metrics['peakDbfs'] > -.1:
        errors.append('Clipping/insufficient peak headroom; redo audio post-processing.')
    if check_level and not -35 <= metrics['rmsDbfs'] <= -8:
        errors.append('Audio level outside speech QA range (-35..-8 dBFS RMS).')
    outside=[s for s in classify_silences(metrics,regions)[0] if s['endMs']-s['startMs']>1200]
    if outside:
        worst=max(outside,key=lambda s:s['endMs']-s['startMs'])
        errors.append('Unexpected silence longer than 1.2 seconds in narration at '
                      f"{worst['startMs']}-{worst['endMs']}ms; inspect/rebuild the affected chunk.")
    if metrics['longestSilenceMs']>1200 and not silences:
        errors.append('Long silence measurement has no measured intervals; rerun objective audio QA.')
    return errors


def classify_silences(metrics,regions=()):
    """Split recorded long silences into declared-original-audio and narration.

    Pure: the metrics mapping is never modified, so callers can keep iterating it.
    """
    from audio_regions import split_silences
    return split_silences(metrics.get('silences') or [],
                          [(r['startMs'],r['endMs']) for r in regions])


def policy_version(content):
    return int(getattr(content, 'AUDIO_QA_POLICY_VERSION', 1))


def generation_record_path(episode, content=None):
    namespace = content if isinstance(content, dict) else (vars(content) if content is not None else {})
    from tts_direction import enabled
    if enabled(namespace):
        from routed_audio import generation_path
        return generation_path(episode)
    engine = namespace.get('TTS_ENGINE') or namespace.get('VOICE_SOURCE')
    raw = episode/'input/raw_voice_chunks'
    if engine and str(engine).startswith('voxcpm2'):return raw/'voxcpm2-generation.json'
    if engine and str(engine).startswith('gpt-sovits'):return raw/'gpt-sovits-generation.json'
    if engine and str(engine).startswith('indextts'):return raw/'indextts-generation.json'
    if engine:return raw/'qwen-generation.json'
    if (raw/'voxcpm2-generation.json').is_file():return raw/'voxcpm2-generation.json'
    if (raw/'gpt-sovits-generation.json').is_file():return raw/'gpt-sovits-generation.json'
    index = raw/'indextts-generation.json'
    return index if index.is_file() and not (raw/'qwen-generation.json').is_file() else raw/'qwen-generation.json'


def dependencies(episode, content):
    paths = [episode/'public'/getattr(content,'AUDIO_FILE','voiceover/final_voice.mp3'),
            episode/'public'/getattr(content,'BOUNDARY_FILE','voiceover/final_voice-boundaries.json'),
            episode/'data/voice_identity.json',episode/'data/voice_continuity.json',
            episode/'data/audio_analysis.json',episode/'data/narration_lock.json',
            episode/'data/narration_review.json',episode/'input/tts_chunks.json']
    if policy_version(content) >= 3:
        paths.append(generation_record_path(episode, content))
    from tts_direction import PLAN, enabled
    if enabled(vars(content)):
        paths.append(episode / PLAN)
    if policy_version(content) >= 4:
        paths.append(episode/'qa/voice-prosody.json')
    declared=episode/'data/original_audio_regions.json'
    if declared.is_file():
        paths.append(declared)
        from source_inserts import insert_dependencies
        try: paths.extend(p for p in insert_dependencies(episode) if p.is_file())
        except (OSError,ValueError,TypeError): pass  # validation reports the concrete error
    return paths


def index_emotion_errors(generation, namespace):
    """Require the declared emotion route and actual worker options, without relaxing speaker/audio gates."""
    errors = []
    automatic = namespace.get('TTS_AUTOMATIC_EMOTION', True)
    if generation.get('automaticEmotion') is not automatic or generation.get('speechPrecision') != 'bf16':
        errors.append('IndexTTS emotion mode/BF16 differs from the declared narration settings.')
    if not automatic and generation.get('emotionMode') != 'speaker-reference':
        errors.append('Reference prosody requires the official speaker-reference route.')
    for row in generation.get('chunks', []):
        if row.get('automaticEmotion') is not automatic:
            errors.append(str(row.get('chunkId'))+' used a different emotion route.')
        if automatic:
            if (row.get('emotion') or {}).get('method') != 'official-QwenEmotion':
                errors.append(str(row.get('chunkId'))+' has no actual official automatic-emotion result.')
        else:
            options = row.get('options', {})
            if row.get('emotion') is not None or options.get('use_emo_text') is not False or options.get('emo_vector') is not None or options.get('emo_audio_prompt') is not None:
                errors.append(str(row.get('chunkId'))+' does not use the declared original-reference emotion conditioning.')
    return errors


def reading_trace_errors(generation, namespace):
    contract=generation.get('generationConfig', {})
    expected=namespace.get('TTS_READING_POLICY') or contract.get('readingPolicy')
    if expected is None:return []
    if expected=='native':
        errors=[]
        if contract.get('readingPolicy','native')!='native':errors.append('Native episode uses a custom text-reading frontend.')
        for row in generation.get('chunks',[]):
            if row.get('readingPolicyTrace',{}).get('version')!='native':errors.append(str(row.get('chunkId'))+' is not bound to the native text frontend.')
        method=namespace.get('TTS_TEXT_SPLIT_METHOD')
        if method and (contract.get('textSplitMethod')!=method or any(r.get('parameters',{}).get('text_split_method')!=method for r in generation.get('chunks',[]))):
            errors.append('Actual official text-split method differs from the episode declaration.')
        return errors
    errors=[]
    if contract.get('readingPolicy') != expected:errors.append('Generation reading policy differs from the declared episode policy.')
    for row in generation.get('chunks', []):
        trace=row.get('readingPolicyTrace', {})
        if trace.get('version') != expected or not trace.get('calls'):
            errors.append(str(row.get('chunkId'))+' has no matching actual reading-policy trace.')
        elif any(call.get('language')!='zh' or not call.get('normalizedText') or not call.get('segmentCalls') for call in trace['calls']):
            errors.append(str(row.get('chunkId'))+' has incomplete target-text normalization evidence.')
    return errors


def generation_record_errors(episode, content):
    """Policy 3 content-integrity gate: generation-time speech-rate checks passed
    and the raw chunks on disk are exactly what the generator validated."""
    errors = []
    generation_path = generation_record_path(episode, content)
    manifest_path = episode/'input/tts_chunks.json'
    if not generation_path.is_file():
        return ['Missing generation record: '+str(generation_path)]
    generation = json.loads(generation_path.read_text(encoding='utf-8'))
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    from tts_direction import RECEIPT
    if generation_path.name == RECEIPT:
        from routed_audio import receipt_errors
        return receipt_errors(episode, content if isinstance(content, dict) else vars(content), manifest, generation)
    if generation_path.name == 'voxcpm2-generation.json':
        declared=content if isinstance(content,dict) else vars(content) if content is not None else {}
        contract=generation.get('generationConfig',{})
        if generation.get('engine')!='voxcpm2-local' or generation.get('status')!='completed':errors.append('VoxCPM2 generation is incomplete or uses another engine.')
        if generation.get('speechPrecision')!='bf16' or contract.get('cfgValue')!=2.0 or contract.get('inferenceTimesteps')!=10 or contract.get('readingPolicy')!='native':errors.append('VoxCPM2 differs from the accepted BF16/official-default/native configuration.')
        instruction=declared.get('TTS_CONTROL_INSTRUCTION',contract.get('controlInstruction'))
        if contract.get('speedMode')!='instruction' or contract.get('controlInstruction')!=instruction or contract.get('postprocessSpeed')!=1.0 or contract.get('speedRatioGuaranteed') is not False:errors.append('VoxCPM2 must use the declared qualitative instruction without numeric/post speed claims.')
        for row in generation.get('chunks',[]):
            params=row.get('parameters',{});binding=row.get('referenceBinding',{});trace=row.get('readingPolicyTrace',{})
            expected=('('+instruction+')' if instruction else '')+trace.get('sourceText','')
            if params.get('cfg_value')!=2.0 or params.get('inference_timesteps')!=10 or params.get('normalize') is not False or params.get('denoise') is not False or params.get('text')!=expected or trace.get('version')!='native' or trace.get('customPronunciation') is not False:errors.append(str(row.get('chunkId'))+' differs from the actual official VoxCPM2 invocation.')
            if instruction and (contract.get('cloningMode')!='official-controllable-reference' or params.get('prompt_wav_path') is not None or params.get('prompt_text') is not None):errors.append(str(row.get('chunkId'))+' must use the official controllable reference-only route; continuation can vocalize control instructions.')
            if params.get('reference_wav_path')!=binding.get('promptAudio'):errors.append(str(row.get('chunkId'))+' used a different cloning reference.')
            prompt=historical_resource_path(binding.get('promptAudio',''))
            if not prompt.is_file() or sha(prompt).lower()!=str(binding.get('promptSha256','')).lower():errors.append(str(row.get('chunkId'))+' reference prompt changed.')
    if generation_path.name == 'gpt-sovits-generation.json':
        declared=content if isinstance(content,dict) else vars(content) if content is not None else {}
        errors.extend(reading_trace_errors(generation,declared))
        if generation.get('engine') != 'gpt-sovits-v5turbo-local' or generation.get('status') != 'completed':errors.append('GPT-SoVITS generation is incomplete or uses a different engine.')
        contract = generation.get('generationConfig', {})
        if (generation.get('speechPrecision') != 'fp16' or generation.get('automaticEmotion') is not False
            or contract.get('sampleSteps') != 4 or contract.get('cfgRate') != 0.0
            or contract.get('durationFactor') != 1.0 or contract.get('emotionMode') != 'speaker-reference'):
            errors.append('GPT-SoVITS differs from the selected FP16/4-step/reference-prosody configuration.')
        expected_speed=float(declared.get('TTS_INFERENCE_SPEED',1.0))
        if float(contract.get('inferenceSpeed',1.0))!=expected_speed:errors.append('Model speed differs from the episode declaration.')
        for row in generation.get('chunks', []):
            params=row.get('parameters', {});binding=row.get('referenceBinding', {})
            if params.get('speed_factor') != expected_speed or params.get('sample_steps') != 4 or params.get('cfg_rate') != 0.0 or row.get('speechPrecision') != 'fp16':
                errors.append(str(row.get('chunkId'))+' differs from the actual v5turbo production parameters.')
            prompt=historical_resource_path(binding.get('promptAudio',''))
            if not prompt.is_file() or sha(prompt).lower() != str(binding.get('promptSha256','')).lower():
                errors.append(str(row.get('chunkId'))+' reference prompt is missing or changed.')
    is_index = generation_path.name == 'indextts-generation.json'
    if is_index:
        if generation.get('engine') != 'indextts-2.5-local' or generation.get('status') != 'completed':errors.append('IndexTTS generation is incomplete or uses a different engine.')
        declared = content if isinstance(content, dict) else (vars(content) if content is not None else {})
        errors.extend(index_emotion_errors(generation, declared))
    chunks = {str(chunk['chunkId']): chunk for chunk in manifest.get('chunks', [])}
    records = {str(record.get('chunkId')): record for record in generation.get('chunks', []) if isinstance(record, dict)}
    namespace = content if isinstance(content, dict) else (vars(content) if content is not None else {})
    seed_lock = namespace.get('TTS_SEED_LOCK', manifest.get('seedLock'))
    if seed_lock is not None:
        if generation.get('seedLock') != seed_lock or generation.get('seedBase') != seed_lock:
            errors.append('Generation did not use the current fixed seed lock.')
        for chunk_id, record in records.items():
            if record.get('seed') != seed_lock or any(a.get('seed') != seed_lock for a in record.get('seedAttempts', [])):
                errors.append(chunk_id+' differs from the locked seed; do not scan alternate seeds.')
    if set(records) != set(chunks):
        errors.append('Generation record chunk set differs from tts_chunks.json.')
    for chunk_id, record in records.items():
        chunk = chunks.get(chunk_id)
        if chunk is None:
            continue
        rate = record.get('rateCheck')
        if not isinstance(rate, dict) or rate.get('status') != 'passed':
            errors.append(chunk_id+' did not pass the generation-time speech-rate check.')
        if not record.get('seedAttempts'):
            errors.append(chunk_id+' has no recorded generation attempts.')
        wav = episode/'input/raw_voice_chunks'/f'{chunk_id}.wav'
        if not wav.is_file() or str(record.get('outputSha256','')).upper() != sha(wav):
            errors.append(chunk_id+' raw audio is missing or differs from the generation record.')
        expected_text_sha = hashlib.sha256(str(chunk['text']).encode('utf-8')).hexdigest()
        if str(record.get('textSha256','')).lower() != expected_text_sha:
            errors.append(chunk_id+' text differs from the generation record.')
    return errors


def opening_review(episode, content, analysis, boundary, audio):
    from narration_pace import opening_measurement
    aligned = json.loads(boundary.read_text(encoding='utf-8-sig'))
    measurements = opening_measurement(content.NARRATION_SENTENCES, aligned['sentences'], analysis['narrationPace'])
    prosody = json.loads((episode/'qa/voice-prosody.json').read_text(encoding='utf-8-sig'))
    pitch = prosody.get('openingPitch') or {}
    if (pitch.get('audioSha256') != sha(audio) or pitch.get('boundarySha256') != sha(boundary)
            or any(pitch.get(k) != measurements[k] for k in ('startMs', 'endMs'))):
        raise ValueError('Opening pitch must use the current audio and aligned opening. Run the voiceover pipeline.')
    return {**measurements, 'pitch': pitch, 'chunkOnsetCoverage': prosody.get('status')}


def validate_inputs(episode, content, opening=None):
    errors=[]
    from audio_parameter_lock import validate_parameters, processed_errors, continuity_limit_errors, continuity_decision_errors
    namespace = content if isinstance(content, dict) else vars(content)
    try:
        validate_parameters(namespace, episode_date=episode.name)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        errors.append(str(exc))
    paths=dependencies(episode,content)
    if any(not p.is_file() for p in paths):
        return errors+['Missing audio QA input: '+str(p) for p in paths if not p.is_file()]
    audio,boundary,identity,continuity,analysis,lock,review,chunks=paths[:8]
    analysis_data = json.loads(analysis.read_text(encoding='utf-8'))
    errors.extend(processed_errors(analysis_data))
    if policy_version(content) >= 4:
        try:
            actual = opening_review(episode, content, analysis_data, boundary, audio)
            if opening is not None:
                opening.update(actual)
            if actual['status'] == 'review':
                errors.append(f"Opening pace {actual['unitsPerSecond']:.2f} exceeds {actual['openingCeiling']:.2f} units/s. "
                              'Regroup the complete opening sentences in the locked TTS input, regenerate and realign.')
            if actual['pitch'].get('status') == 'review':
                errors.append(f"Opening pitch is {actual['pitch']['deltaSemitones']:+.2f} semitones above the narration body. "
                              'Regroup the opening with the same voice settings and compare the new take.')
            if actual['pitch'].get('status') not in {'measured', 'review', 'insufficient-voiced-coverage', 'no-comparable-body'}:
                errors.append('Opening pitch measurement has an invalid status.')
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            errors.append('Opening narration review: ' + str(exc))
    if namespace.get('TTS_ENGINE') == 'voxcpm2-local':
        continuity_data = json.loads(continuity.read_text(encoding='utf-8'))
        errors.extend(continuity_limit_errors(continuity_data))
        errors.extend(continuity_decision_errors(continuity_data))
    if getattr(content,'TTS_PAUSE_EDITING',None)=='preserve-native':
        a=analysis_data
        if a.get('nativePausesPreserved') is not True:errors.append('Native narration pause preservation is missing.')
        if any(row.get('pauseCompressionPolicy')!='preserve-native-pauses' or row.get('removedNonSpeech') or row.get('acronymFlow') for row in a.get('chunks',[])):
            errors.append('Native narration contains custom pause or acronym edits.')
    errors.extend(reported_defect_errors(episode,audio))
    b=json.loads(boundary.read_text(encoding='utf-8'))
    from alignment_integrity import boundary_errors
    errors.extend(boundary_errors(b))
    r=json.loads(review.read_text(encoding='utf-8'))
    spoken = spoken_sentences(content.NARRATION_SENTENCES, effective_spoken_alias_pairs(content, r),
                              policy=text_policy(content), sentence_pauses=getattr(content, "TTS_SENTENCE_PAUSES", None))
    expected=normalized(''.join(spoken))
    if b.get('referenceText') != expected: errors.append('Alignment reference differs from current narration.')
    if str(b.get('audioSha256','')).upper() != sha(audio): errors.append('Alignment is not bound to current audio; rerun alignment.')
    if len(b.get('sentences',[])) != len(content.NARRATION_SENTENCES): errors.append('Aligned sentence count differs.')
    if policy_version(content) >= 3:
        # Policy 3: whole-file ASR scores stay diagnostic. Rate checks detect
        # gross duration errors; unsupported timing is checked above.
        errors.extend(generation_record_errors(episode, content))
    else:
        similarity=b.get('referenceAsrSimilarity',0)
        if not isinstance(similarity,(int,float)) or not math.isfinite(similarity) or similarity < getattr(content,'ALIGNMENT_MIN_SIMILARITY',.90):
            errors.append('ASR similarity below threshold.')
        asr=b.get('asr',{}).get('text','')
        if not asr or assess_asr_quality(expected,asr)['status'] != 'passed': errors.append('ASR has missing/inserted/repeated phrases.')
    for p in [identity,continuity]:
        report=json.loads(p.read_text(encoding='utf-8'))
        if report.get('status')!='passed' or report.get('errors'): errors.append(p.name+' failed.')
        if report.get('files',{}).get('finalSha256','').upper()!=sha(audio): errors.append(p.name+' is stale.')
    return errors


def build_report(episode,content):
    opening = {}
    errors=validate_inputs(episode,content,opening)
    audio=dependencies(episode,content)[0]
    metrics={}
    if audio.is_file():
        try:
            with tempfile.TemporaryDirectory() as tmp:
                decoded=Path(tmp)/'decoded.wav'
                subprocess.run([str(find_binary('ffmpeg.exe')),'-v','error','-i',str(audio),
                    '-c:a','pcm_s16le','-ac','1','-ar','16000',str(decoded)],capture_output=True,check=True)
                with wave.open(str(decoded),'rb') as wav:
                    pcm=array.array('h');pcm.frombytes(wav.readframes(wav.getnframes()))
                metrics=signal_metrics(array.array('f',(x/32768 for x in pcm)))
                regions,region_errors=load_declared_original_audio(episode,audio)
                errors.extend(region_errors)
                errors.extend(evaluate_signal(metrics,regions))
                narration_silences,declared_silences=classify_silences(metrics,regions)
                metrics=dict(metrics)
                metrics['narrationSilences']=narration_silences
                metrics['declaredOriginalAudioSilences']=declared_silences
                metrics['declaredOriginalAudioRegions']=regions
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            errors.append('Actual audio decoding/measurement failed: '+str(error))
    policy = policy_version(content)
    return {'version':max(policy,2),'status':'passed' if not errors else 'failed','reviewMode':'objective',
            'checkedAt':datetime.now().astimezone().isoformat(),
            'dependencies':{p.relative_to(episode).as_posix():sha(p) for p in dependencies(episode,content) if p.is_file()},
            'validatorSha256':sha(Path(__file__)), 'metrics':metrics,'errors':errors,
            **({'opening': opening} if policy >= 4 else {}),
            'subjectiveListening':{'status':'separate-record', 'record':'data/audio_listen_review.json',
                'scope':'Objective measurements only. Test current audio input separately. No capability or listening verdict.'},
            'limitations':['Does not certify natural emotion, subtle pronunciation or prosody.',
                'Rate checks cannot prove completeness or subtle pronunciation. Existing alignment must have observed support for long phrases; general ASR scores remain diagnostic.']}


# The last pre-routing validator uses the same rules for existing unrouted audio.
# Its original hash remains valid only for that contract.
PRE_ROUTING_VALIDATOR = "5DDB52017BBA4B43810D65839AB340430E7254EBCAA284F89A1894C8D054C1C9"


# Objective tests unchanged. Only old episodes may reuse reports with the former wording.
PRE_MEDIA_VALIDATOR = "0E2EEE332E66956D3D5C86C067B97E8CA70A23668FA88EFB424F2039A4488AFB"


def validator_matches(digest, *, directed, current_media=False):
    value = str(digest or "").upper()
    return value == sha(Path(__file__)) or (not current_media and (
        value == PRE_MEDIA_VALIDATOR or (not directed and value == PRE_ROUTING_VALIDATOR)))


def validate_report(episode,content):
    path=episode/'data/audio_quality.json'
    if not path.is_file(): return ['Run audio:check; objective audio QA is missing.']
    try: report=json.loads(path.read_text(encoding='utf-8'))
    except (ValueError,OSError): return ['Invalid objective audio QA report.']
    opening = {}
    errors=validate_inputs(episode,content,opening)
    if policy_version(content) >= 4 and report.get('opening') != opening:
        errors.append('Opening narration measurements are missing or stale.')
    if report.get('status')!='passed' or report.get('reviewMode')!='objective' or report.get('errors'):
        errors.append('Objective audio QA did not pass.')
    from tts_direction import enabled
    import media_review
    if not validator_matches(report.get('validatorSha256'), directed=enabled(vars(content)),
                             current_media=media_review.enabled(episode, vars(content))):
        errors.append('Audio QA implementation changed; rerun audio:check.')
    for p in dependencies(episode,content):
        if not p.is_file() or report.get('dependencies',{}).get(p.relative_to(episode).as_posix())!=sha(p):
            errors.append('Stale audio QA input: '+p.name)
    try:
        # Re-check under the same declared-region rule the report was built with.
        audio=dependencies(episode,content)[0]
        regions,region_errors=load_declared_original_audio(episode,audio)
        errors.extend(region_errors)
        errors.extend(evaluate_signal(report['metrics'],regions))
    except (KeyError,TypeError): errors.append('Audio QA measurements missing.')
    for error in reported_defect_errors(episode,dependencies(episode,content)[0]):
        if error not in errors: errors.append(error)
    return errors


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--date',required=True);args=parser.parse_args()
    episode=resolve_episode_dir(None,args.date);content=load_content(episode/'script/content.py')
    report=build_report(episode,content)
    (episode/'data/audio_quality.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if report['status']=='passed' and hasattr(content, 'MEDIA_REVIEW_POLICY'):
        print(f'客观检测已通过。用本期音频输入实际核听，运行 pnpm review:prepare --date {episode.name}。', file=sys.stderr)
    raise SystemExit(0 if report['status']=='passed' else 1)

if __name__=='__main__': main()
