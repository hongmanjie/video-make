"""Project adapter to the shared approved TTS parameter checks."""
import importlib.util
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def policy():
    runtime = json.loads((ROOT/'runtime.paths.json').read_text(encoding='utf-8-sig'))
    path = Path(runtime['ttsConfig']).with_name('parameter_policy.py')
    spec = importlib.util.spec_from_file_location('_approved_tts_parameters', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return runtime, module


def validate_parameters(content, *, speed_override=None, episode_date=None):
    runtime, module = policy()
    module.reject_chunk_edits(content)
    from narration_pace import require_policy
    require_policy(content, speed_override)
    from tts_direction import validate_route
    validate_route(content)
    if (episode_date and re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:-\d+)?', episode_date)
            and episode_date >= '2026-11-17' and content.get('TTS_ENGINE') != 'voxcpm2-local'):
        raise ValueError('Current production must retain the approved VoxCPM2 engine; production AI must not switch engines to pass QA.')
    if content.get('TTS_ENGINE') != 'voxcpm2-local':
        return  # Historical generation stays readable; per-chunk edits still fail.
    from voice_profiles import profile_for_content
    profile = profile_for_content(content) if content.get('VOICE_ID') else {}
    preset = profile.get('ttsPreset', 'video-v2')
    reference = content.get('VOICE_REFERENCE')
    if reference:
        reference = ROOT/reference
    approved = module.validate(runtime['ttsConfig'], preset, content=content,
                               reference=reference, profile=profile if 'ttsPreset' in profile else None,
                               speed_override=speed_override)
    if 'promptText' in approved:
        transcript = ROOT / profile['assets']['transcript']['path']
        module.equal(transcript.read_text(encoding='utf-8').strip(), approved['promptText'],
                     preset+' reference transcript')


def processed_errors(analysis):
    return policy()[1].analysis_errors(analysis)


def continuity_limit_errors(report):
    approved = {'minReferenceSimilarity':0.95,'minAuditionSimilarity':0.97,
        'minIdentityMargin':0.005,'minAdjacentSimilarity':0.965,
        'maxF0DeltaSemitones':4.0,'maxRmsDeltaDb':3.5,
        'maxStoryBoundaryRmsDeltaDb':4.5,'maxCentroidDeltaHz':350.0}
    return ['Continuity threshold '+key+' differs from the approved value; do not loosen thresholds to pass QA.'
            for key,value in approved.items() if report.get('thresholds',{}).get(key) != value]


def continuity_decision_errors(report):
    path = ROOT/'tools/voice_continuity_decision.py'
    spec = importlib.util.spec_from_file_location('_speaker_context_decision', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    errors = []
    for field, source in [('validatorSha256',ROOT/'tools/check_qwen_voice_continuity.py'),
                          ('decisionPolicySha256',path)]:
        if report.get(field) != hashlib.sha256(source.read_bytes()).hexdigest():
            errors.append('Continuity '+field+' is missing/stale; rerun actual checks instead of editing an old report.')
    try:
        errors.extend(module.report_errors(report))
    except (KeyError,TypeError,ValueError,AttributeError) as exc:
        errors.append('Invalid continuity context measurements: '+str(exc))
    return errors
