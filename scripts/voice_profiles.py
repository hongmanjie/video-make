"""Resolve locked voice assets by episode ID, preserving archived voices."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import runpy
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, resolve_episode_dir

REGISTRY = "references/voice/profiles.json"


def load_profile(voice_id: str | None = None, *, selectable: bool = False) -> dict[str, Any]:
    registry = json.loads((PROJECT_DIR / REGISTRY).read_text(encoding="utf-8"))
    selected = registry["defaultVoiceId"] if voice_id is None else voice_id
    if selectable:
        options = registry["selectableVoices"]
        selected = options.get(selected, selected)
        if selected not in options.values():
            raise ValueError(f"Unknown selectable voice {voice_id!r}. Use {', '.join(options)}.")
    if selected not in registry["profiles"]:
        raise ValueError(f"Unknown voice profile: {selected!r}")
    profile = json.loads((PROJECT_DIR / registry["profiles"][selected]).read_text(encoding="utf-8"))
    if profile["voiceId"] != selected:
        raise ValueError("Voice profile ID does not match registry")
    return profile


def profile_for_content(content: Any) -> dict[str, Any]:
    voice_id = content.get("VOICE_ID") if isinstance(content, dict) else getattr(content, "VOICE_ID", None)
    if not voice_id:
        raise ValueError("Episode must explicitly pin VOICE_ID; cannot silently use the current default")
    profile=load_profile(voice_id)
    namespace=content if isinstance(content,dict) else vars(content)
    if namespace.get('TTS_ENGINE')!='voxcpm2-local' and profile.get('legacyGsvProfile'):
        profile={**profile,**profile['legacyGsvProfile']}
    return profile


def validate_assets(profile: dict[str, Any]) -> list[str]:
    errors = []
    for name, record in profile["assets"].items():
        path = (PROJECT_DIR / record["path"]).resolve()
        if not path.is_relative_to(PROJECT_DIR.resolve()) or not path.is_file():
            errors.append(f"Missing/outside-project voice asset {name}: {record['path']}")
            continue
        raw = path.read_bytes()
        if record.get("hashMode") == "utf8-stripped":
            raw = raw.decode("utf-8").strip().encode("utf-8")
        if hashlib.sha256(raw).hexdigest().lower() != record["sha256"].lower():
            errors.append(f"Locked voice asset hash mismatch: {name}")
    return errors


def constants(profile: dict[str, Any]) -> dict[str, Any]:
    assets = profile["assets"]
    result = {
        "VOICE_ID": profile["voiceId"], "VOICE_LABEL": profile["label"],
        "VOICE_SOURCE": profile.get("engine", "gpt-sovits-v5turbo-local"), "VOICE_ORIGIN": profile["origin"],
        "TTS_ENGINE": profile.get("engine", "gpt-sovits-v5turbo-local"),
        "TTS_AUTOMATIC_EMOTION": profile.get("automaticEmotion", {}).get("enabled", False),
        "TTS_EMOTION_ALPHA": profile.get("automaticEmotion", {}).get("alpha"),
        "TTS_PROSODY_POLICY": profile.get("prosodyPolicy", "reference-v5turbo-20261028"),
        "VOICE_REFERENCE": assets["reference"]["path"],
        "VOICE_REFERENCE_TEXT": assets["transcript"]["path"],
        "VOICE_INSTRUCT": assets["instruction"]["path"], "VOICE_AUDITION": assets["audition"]["path"],
    }
    if profile.get("readingPolicy"):
        result["TTS_READING_POLICY"] = profile["readingPolicy"]
    if profile.get('readingPolicy')=='native':
        # 分段长度（target/max chars）属于每期稿件的排版选择，不属于引擎/语速常量：
        # 历史默认 110/130 是为避开 160 字退化，但个别期次会按用户明确要求放宽。
        # 这里只在 profile 显式给出时才写，否则保留 content.py 自己的取值。
        result.update(TTS_TEXT_SPLIT_METHOD=profile.get('textSplitMethod','cut0'),TTS_PAUSE_EDITING='preserve-native')
        if profile.get('targetChars') is not None:
            result['TTS_TARGET_CHARS'] = profile['targetChars']
        if profile.get('maxChars') is not None:
            result['TTS_MAX_CHARS'] = profile['maxChars']
    preset = profile.get('ttsPreset', 'video-v2')
    if profile.get('speedMode')=='model':
        result.update(TTS_SPEED_MODE='model',TTS_INFERENCE_SPEED=profile['inferenceSpeed'],TTS_PRESET=preset)
    if profile.get('speedMode')=='instruction':
        result.update(TTS_SPEED_MODE='instruction',TTS_INFERENCE_SPEED=1.0,TTS_PRESET=preset,TTS_CONTROL_INSTRUCTION=profile['controlInstruction'],TTS_SPEED_TARGET=profile['speedTarget'],TTS_SPEED_RATIO_GUARANTEED=False)
    return result


def speed_contract(profile, namespace):
    from narration_pace import native
    if native(namespace):
        return 1.0, [1.0, 1.0]
    if namespace.get('TTS_ENGINE')=='voxcpm2-local':
        # 2026-11-01 用户指定后期 1.1x：模型侧仍只有文字指令，后期统一 atempo；
        # 历史期（1.0x）与本期（1.1x）都落在 profile.speedRange 内，各自按实际记录。
        target=float(profile.get('postprocessSpeed',1.0))
        limits=list(profile.get('speedRange') or [target,target])
        return target,limits
    legacy = namespace.get("VOICE_SOURCE") == "faster-qwen3-tts-local-full-icl" and not namespace.get("TTS_ENGINE")
    if legacy:
        return profile.get("legacyDefaultSpeed", profile["defaultSpeed"]), profile.get("legacySpeedRange", profile.get("speedRange"))
    if str(namespace.get("TTS_ENGINE", "")).startswith("indextts") and not namespace.get("TTS_PROSODY_POLICY"):
        return profile.get("legacyIndexDefaultSpeed", 1.2), profile.get("legacyIndexSpeedRange", [1.2, 1.2])
    if str(namespace.get("TTS_ENGINE", "")).startswith("indextts"):
        return 1.12, [1.12, 1.12]
    if namespace.get('TTS_SPEED_MODE')=='model':return profile['postprocessSpeed'],[profile['postprocessSpeed']]*2
    if str(namespace.get('TTS_ENGINE','')).startswith('gpt-sovits'):
        return profile.get('legacyGsvDefaultSpeed',1.12),profile.get('legacyGsvSpeedRange',[1.12,1.12])
    return profile["defaultSpeed"], profile.get("speedRange")


def validate_content(profile: dict[str, Any], content: Any) -> list[str]:
    namespace = content if isinstance(content, dict) else vars(content)
    if namespace.get('TTS_ENGINE')!='voxcpm2-local' and profile.get('legacyGsvProfile'):
        profile={**profile,**profile['legacyGsvProfile']}
    expected_values = constants(profile)
    legacy = namespace.get("VOICE_SOURCE") == "faster-qwen3-tts-local-full-icl" and not namespace.get("TTS_ENGINE")
    if legacy:
        expected_values["VOICE_SOURCE"] = "faster-qwen3-tts-local-full-icl"
        for key in ("TTS_ENGINE", "TTS_AUTOMATIC_EMOTION", "TTS_EMOTION_ALPHA", "TTS_PROSODY_POLICY", "TTS_READING_POLICY"):expected_values.pop(key, None)
    elif str(namespace.get("TTS_ENGINE", "")).startswith("indextts"):
        expected_values.pop("TTS_READING_POLICY", None)
        # Preserve both delivered Index contracts; only explicit regeneration activates v5.
        expected_values.update(VOICE_SOURCE="indextts-2.5-local", TTS_ENGINE="indextts-2.5-local", TTS_EMOTION_ALPHA=.1)
        if namespace.get("TTS_PROSODY_POLICY"):
            expected_values.update(TTS_PROSODY_POLICY="reference-gentle-20261027", TTS_AUTOMATIC_EMOTION=False)
        else:
            expected_values.pop("TTS_PROSODY_POLICY", None)
            expected_values.update(TTS_AUTOMATIC_EMOTION=True)
    elif not namespace.get("TTS_READING_POLICY"):
        # Delivered native-v5 audio retains the actual frontend policy it used.
        expected_values.pop("TTS_READING_POLICY", None)
    if namespace.get('TTS_READING_POLICY')!='native':
        # Historical receipts retain their actual frontend and grouping declaration.
        for key in ('TTS_TEXT_SPLIT_METHOD','TTS_PAUSE_EDITING','TTS_TARGET_CHARS','TTS_MAX_CHARS'):expected_values.pop(key,None)
        if namespace.get('TTS_READING_POLICY')=='zh-narration-reading-20261029':expected_values['TTS_READING_POLICY']=namespace['TTS_READING_POLICY']
    if not namespace.get('TTS_SPEED_MODE'):
        for key in ('TTS_SPEED_MODE','TTS_INFERENCE_SPEED','TTS_PRESET'):expected_values.pop(key,None)
    errors = [f"{name} must remain {expected!r}." for name, expected in expected_values.items()
              if name not in {"VOICE_LABEL", "VOICE_ORIGIN"} and namespace.get(name) != expected]
    try:
        speed = float(namespace.get("AUDIO_SPEED", 0))
    except (TypeError, ValueError):
        speed = float("nan")
    expected_speed, limits = speed_contract(profile, namespace)
    in_range = bool(limits) and limits[0] <= speed <= limits[1]
    from narration_pace import declared as declared_pace
    if declared_pace(namespace):
        from narration_pace import require_policy
        try:
            require_policy(namespace)
        except ValueError as exc:
            errors.append(str(exc))
    elif not legacy and speed != expected_speed and not in_range:
        errors.append(f"Local video-v2 AUDIO_SPEED must remain exactly {expected_speed} for its declared prosody policy.")
    if not declared_pace(namespace) and (not math.isfinite(speed) or speed <= 0):
        errors.append("AUDIO_SPEED must be finite and positive.")
    elif not declared_pace(namespace) and limits and not limits[0] <= speed <= limits[1]:
        errors.append(f"AUDIO_SPEED must stay in profile range {limits}.")
    if profile.get("generationContractVersion", 1) >= 2:
        for name, expected in {"TTS_SEED_BASE": profile["generation"]["seed"],
                               "TTS_AUDITION_SEED": profile["generation"]["seed"],
                               "TTS_SEED_STRATEGY": "fixed"}.items():
            if namespace.get(name) != expected:
                errors.append(f"{name} must remain {expected!r}; use local TTS punctuation/grouping repairs while retaining the declared seed.")
    if namespace.get("TTS_SEED_LOCK") is not None:
        if namespace["TTS_SEED_LOCK"] != profile["generation"]["seed"]:
            errors.append("TTS_SEED_LOCK must match the selected engine profile seed.")
        if any(seed != namespace["TTS_SEED_LOCK"] for seed in namespace.get("TTS_SEED_OVERRIDES", {}).values()):
            errors.append("Locked seed forbids alternate per-chunk seeds; repair TTS punctuation or semantic grouping instead.")
        for key in ("AUDIO_PACE_POLICY" if declared_pace(namespace) else "AUDIO_SPEED", "AUDIO_VOLUME_GAIN"):
            if key not in namespace:
                errors.append(f"Explicit {key} is required for seed-locked production.")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date")
    args = parser.parse_args()
    namespace = runpy.run_path(str(resolve_episode_dir(None, args.date) / "script/content.py")) if args.date else None
    profile = profile_for_content(namespace) if namespace is not None else load_profile()
    errors = validate_assets(profile) + (validate_content(profile, namespace) if namespace is not None else [])
    if errors:
        raise SystemExit("\n".join(errors))
    print(json.dumps(profile, ensure_ascii=False))


if __name__ == "__main__":
    main()
