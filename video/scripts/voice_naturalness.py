"""Bind timed prosody diagnostics; never confuse measured QA with actual listening."""
from __future__ import annotations
import hashlib
import json
import math
import wave
from pathlib import Path

from episode_paths import PROJECT_DIR
from voice_review import (OBJECTIVE_REVIEW_POLICY, LEGACY_REVIEW_POLICY,
                          review_policy, check_objective_episode)

POLICY_START_DATE = "2026-09-15"
FIXED_SEED_START_DATE = "2026-10-08"
DAILY_FIXED_SEED = 380627


def seed_policy(content: dict, episode_date: str) -> str:
    return str(content.get("TTS_SEED_POLICY", "fixed" if episode_date[:10] >= FIXED_SEED_START_DATE else "sequential"))


def chunk_seed(base: int, chunk_id: str, index: int, policy: str, overrides: dict) -> int:
    return overrides.get(chunk_id, base if policy == "fixed" else base + index)


def check_seed_binding(content: dict, episode_date: str, manifest: dict | None = None) -> list[str]:
    """Keep historical seeds, but pin new daily auditions and every chunk/retry."""
    from daily_minimax_tts import is_minimax, profile_errors
    if is_minimax(content):
        return profile_errors(content)
    policy = seed_policy(content, episode_date)
    errors = []
    if policy not in {"fixed", "sequential"}:
        errors.append("TTS_SEED_POLICY must be fixed or sequential.")
    if episode_date[:10] >= FIXED_SEED_START_DATE and policy != "fixed":
        errors.append("New daily episodes must use the fixed seed policy.")
    if policy != "fixed":
        return errors
    base = content.get("TTS_SEED_BASE", DAILY_FIXED_SEED)
    audition = content.get("TTS_AUDITION_SEED", base)
    overrides = content.get("TTS_SEED_OVERRIDES", {})
    if type(base) is not int or base != DAILY_FIXED_SEED:
        errors.append(f"Daily fixed seed must remain {DAILY_FIXED_SEED}.")
    if type(audition) is not int or audition != base:
        errors.append("The daily audition must use the same seed as all final chunks.")
    if not isinstance(overrides, dict) or any(type(value) is not int or value != base for value in overrides.values()):
        errors.append("The fixed seed policy refuses different per-chunk retry seeds.")
    if manifest is not None:
        if manifest.get("seedPolicy") != "fixed" or type(manifest.get("seedBase")) is not int or manifest.get("seedBase") != base:
            errors.append("TTS seed manifest is stale; rebuild it with the daily fixed seed policy.")
        if manifest.get("seedOverrides", {}) != overrides:
            errors.append("TTS seed overrides differ from the fixed episode configuration.")
        for record in manifest.get("chunks", []):
            if isinstance(record, dict) and "seed" in record and (type(record["seed"]) is not int or record["seed"] != base):
                errors.append(f"{record.get('chunkId', 'chunk')} was generated with a different seed.")
    return errors


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def has_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_DIR / path


def check_raw_duration(path: Path, record: dict) -> list[str]:
    try:
        with wave.open(str(path), "rb") as wav:
            actual = wav.getnframes() / wav.getframerate()
        recorded = float(record.get("durationSec", -1))
        if not math.isfinite(recorded) or abs(recorded - actual) > 0.03:
            return [f"{path.stem} generation duration does not match the actual WAV"]
    except (OSError, wave.Error, ValueError, TypeError) as exc:
        return [f"Cannot validate {path.stem} raw duration: {exc}"]
    return []


def check_reference_binding(content: dict, episode_date: str, generation: dict | None = None) -> list[str]:
    from daily_minimax_tts import is_minimax, profile_errors
    if is_minimax(content):
        return profile_errors(content)
    if episode_date < POLICY_START_DATE:
        return []
    errors = check_seed_binding(content, episode_date)
    try:
        profile = json.loads(project_path(content["VOICE_REFERENCE_PROFILE"]).read_text(encoding="utf-8"))
        if profile.get("voiceId") != "upset-girl-icl":
            errors.append("Reference profile must retain the project's upset-girl voice identity.")
        for field, profile_key, hash_key in (
            ("VOICE_REFERENCE", "referenceAudio", "referenceAudioSha256"),
            ("VOICE_REFERENCE_TEXT", "referenceTextFile", "referenceTextFileSha256"),
            ("VOICE_INSTRUCT", "instructFile", "instructFileSha256"),
        ):
            path = project_path(content[field])
            if path.resolve() != project_path(profile[profile_key]).resolve() or file_hash(path) != profile[hash_key]:
                errors.append(f"{field} differs from the registered reference profile.")
        selection = profile["selection"]
        if selection.get("variant") != "B" or selection.get("userInstruction") != "B版":
            errors.append("Reference profile must preserve the actual B selection.")
        if file_hash(project_path(selection["audio"])) != selection["audioSha256"]:
            errors.append("Selected calibration sample has changed.")
        if generation is not None:
            for field, key in (("VOICE_REFERENCE", "referenceAudio"), ("VOICE_REFERENCE_TEXT", "referenceTextFile")):
                if project_path(str(generation.get(key, ""))).resolve() != project_path(content[field]).resolve():
                    errors.append(f"Actual generation {key} differs from episode configuration.")
            if generation.get("referenceAudioSha256") != file_hash(project_path(content["VOICE_REFERENCE"])):
                errors.append("Generation reference-audio hash is missing or stale.")
            for key, expected in profile["generationSettings"].items():
                if generation.get(key) != expected:
                    errors.append(f"Generation {key} differs from the selected B configuration.")
            expected_text = project_path(content["VOICE_REFERENCE_TEXT"]).read_text(encoding="utf-8").strip()
            expected_instruct = project_path(content["VOICE_INSTRUCT"]).read_text(encoding="utf-8").strip()
            if generation.get("referenceTextSha256") != hashlib.sha256(expected_text.encode("utf-8")).hexdigest():
                errors.append("Generation reference transcript differs from the selected B configuration.")
            if generation.get("instructSha256") != hashlib.sha256(expected_instruct.encode("utf-8")).hexdigest():
                errors.append("Generation instruction differs from the selected B configuration.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors.append(f"Reference profile is missing or invalid: {exc}")
    return errors


def check_naturalness_review(report: dict, review: dict) -> list[str]:
    errors = []
    if not isinstance(report, dict) or not isinstance(review, dict):
        return ["Naturalness diagnostics and listening review must be objects."]
    if report.get("version") != 1 or not isinstance(report.get("windows"), list) or not report.get("windows"):
        return ["Prosody diagnostics need timed sentence windows."]
    if any(not isinstance(w, dict) or not {"sentenceIndex", "startMs", "endMs"} <= w.keys() for w in report["windows"]):
        return ["Invalid timed sentence window."]
    if review.get("playbackMethod") not in {"direct-audio-listening", "user-listening"}:
        errors.append("Naturalness review must use actual listening, not ASR or acoustic metrics.")
    if not has_text(review.get("reviewer")) or not has_text(review.get("referenceComparison")):
        errors.append("Naturalness review needs the actual reviewer and reference listening observations.")
    records = review.get("sentenceReviews", [])
    if not isinstance(records, list):
        return errors + ["Sentence listening records must be a list."]
    by_id = {r.get("sentenceIndex"): r for r in records if isinstance(r, dict)} if isinstance(records, list) else {}
    expected_ids = {w["sentenceIndex"] for w in report["windows"]}
    if set(by_id) != expected_ids or len(records) != len(expected_ids):
        errors.append("Naturalness review must cover every sentence exactly once.")
    for window in report["windows"]:
        item = by_id.get(window["sentenceIndex"], {})
        if (item.get("startMs"), item.get("endMs")) != (window["startMs"], window["endMs"]):
            errors.append(f"Sentence {window['sentenceIndex']} listening timestamps differ from diagnostics.")
        if not has_text(item.get("notes")) or any(item.get(key) is not True for key in
                ("pitchContourNatural", "wordDurationsNatural", "pronunciationNatural")):
            errors.append(f"Sentence {window['sentenceIndex']} has unresolved pitch, duration or pronunciation quality.")
    flag_reviews = review.get("flagReviews", [])
    flags = report.get("flags")
    if not isinstance(flag_reviews, list) or not isinstance(flags, list) or any(not isinstance(f, dict) or "id" not in f for f in flags):
        return errors + ["Prosody flags and their listening records must be lists."]
    by_flag = {r.get("flagId"): r for r in flag_reviews if isinstance(r, dict)} if isinstance(flag_reviews, list) else {}
    if set(by_flag) != {f["id"] for f in flags} or len(flag_reviews) != len(flags):
        errors.append("Every local pitch/duration flag requires a listening disposition.")
    for flag in flags:
        item = by_flag.get(flag["id"], {})
        if item.get("disposition") != "acceptable-after-listening" or not has_text(item.get("reason")):
            errors.append(f"Prosody flag {flag['id']} remains unresolved; regenerate faulty speech and recheck.")
    return errors


def check_episode_naturalness(episode: Path, content: dict) -> list[str]:
    from daily_minimax_tts import is_minimax, check_episode
    if is_minimax(content):
        return check_episode(episode, content)
    if episode.name < POLICY_START_DATE:
        return []
    errors = check_reference_binding(content, episode.name)
    policy = review_policy(content, episode.name)
    if policy not in {OBJECTIVE_REVIEW_POLICY, LEGACY_REVIEW_POLICY}:
        errors.append("Unknown VOICE_REVIEW_POLICY; audio QA cannot be bypassed.")
    try:
        report_path = episode / "data/voice_prosody.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        listen = json.loads((episode / "data/voice_listen_review.json").read_text(encoding="utf-8"))
        identity = json.loads((episode / "data/voice_identity.json").read_text(encoding="utf-8"))
        files = report["files"]
        expected = {
            "reference": project_path(content["VOICE_REFERENCE"]),
            "audition": project_path(identity["files"]["auditionAudio"]),
            "final": episode / "public/voiceover/final_voice.mp3",
            "boundaries": episode / "public/voiceover/final_voice-boundaries.json",
        }
        for label, path in expected.items():
            item = files[label]
            if project_path(item["path"]).resolve() != path.resolve() or item["sha256"] != file_hash(path):
                errors.append(f"Prosody diagnostics have a stale {label} file.")
        boundaries = json.loads(expected["boundaries"].read_text(encoding="utf-8"))
        sentences = boundaries["sentences"]
        wanted = [(i, s["startMs"], s["endMs"]) for i, s in enumerate(sentences)]
        actual = [(w["sentenceIndex"], w["startMs"], w["endMs"]) for w in report["windows"]]
        if report.get("version") != 1 or not wanted or actual != wanted:
            errors.append("Prosody diagnostics do not cover the real aligned sentence timeline.")
        review = listen.get("naturalnessReview", {})
        if review.get("diagnosticSha256") != file_hash(report_path):
            errors.append("Naturalness listening review is not bound to current prosody diagnostics.")
        if policy == OBJECTIVE_REVIEW_POLICY and listen.get("status") == "not-performed":
            errors.extend(check_objective_episode(episode, content, listen))
        else:
            errors.extend(check_naturalness_review(report, review))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors.append(f"Sentence-level audio review is missing or invalid: {exc}")
    return errors
