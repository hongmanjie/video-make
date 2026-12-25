"""One authoritative post-processing profile, checked before costly generation."""
import math
PAUSE_THRESHOLD_MS = 300
PAUSE_TARGET_MS = 200
PAUSE_PROFILES = {
    (PAUSE_THRESHOLD_MS, PAUSE_TARGET_MS): 'balanced-safe-islands-v3',
    (350, 250): 'legacy-leading-v1',
}


def validate_current_contract(content, date):
    from audio_parameter_lock import validate_parameters
    validate_parameters(content, episode_date=date)
    if date < '2026-09-30':
        return
    from narration_pace import declared as declared_pace
    required = ['TTS_SEED_LOCK', 'AUDIO_PACE_POLICY' if declared_pace(content) else 'AUDIO_SPEED', 'AUDIO_VOLUME_GAIN',
                'AUDIO_POSTPROCESS_POLICY_VERSION', 'VOICE_CONTINUITY_POLICY']
    missing = [key for key in required if key not in content]
    if missing:
        raise ValueError('New episode audio contract missing: '+', '.join(missing)+'. Restore the current scaffold fields before generation.')
    # Use the voice pinned by this episode, including when recovering an older take.
    from voice_profiles import load_profile
    locked_seed = int(load_profile(content['VOICE_ID'])['generation']['seed'])
    if (content['TTS_SEED_LOCK'] != locked_seed or content.get('TTS_SEED_BASE') != locked_seed
            or content.get('TTS_SEED_STRATEGY') != 'fixed'):
        raise ValueError(f'All new production chunks must use the profile-locked fixed seed {locked_seed}.')
    if any(value != locked_seed for value in content.get('TTS_SEED_OVERRIDES', {}).values()):
        raise ValueError('Alternate seed overrides are forbidden for seed-locked production.')
    if content['AUDIO_POSTPROCESS_POLICY_VERSION'] != 2 or content['VOICE_CONTINUITY_POLICY'] != 'robust-v2':
        raise ValueError('Use the current level-matching and continuity policy; do not restore legacy seed scanning.')


def validate_pause_settings(threshold, target):
    if (threshold, target) not in PAUSE_PROFILES:
        raise ValueError('Use 300ms/200ms bounded middle-pause compression for current production, or preserve an existing historical 350ms/250ms profile.')


def pause_profile(threshold, target):
    validate_pause_settings(threshold, target)
    return PAUSE_PROFILES[(threshold, target)]


if __name__ == '__main__':
    import argparse
    from episode_content import load_namespace
    from episode_paths import resolve_episode_dir
    parser = argparse.ArgumentParser()
    parser.add_argument('--date', required=True)
    args = parser.parse_args()
    content = load_namespace(resolve_episode_dir(None, args.date) / 'script/content.py')
    validate_current_contract(content, args.date)
    validate_pause_settings(content.get('PAUSE_THRESHOLD_MS', PAUSE_THRESHOLD_MS),
                            content.get('PAUSE_TARGET_MS', PAUSE_TARGET_MS))
    for key, default in [('AUDIO_SPEED', 1.0), ('AUDIO_VOLUME_GAIN', 1.0)]:
        value = float(content.get(key, default))
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f'{key} must be finite and positive.')
    print('Audio post-processing configuration passed.')
