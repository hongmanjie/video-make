"""Separate measured audio QA from honest, optional audio perception records."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from episode_paths import PROJECT_DIR

OBJECTIVE_REVIEW_START_DATE = "2026-10-08"
OBJECTIVE_REVIEW_POLICY = "objective-with-optional-listening-v1"
LEGACY_REVIEW_POLICY = "listening-required"
SIGNAL_LIMITS = {"minimumRmsDbfs": -45.0, "maximumClippedFraction": 0.0001}
LISTEN_CHECKS = (
    "sameVoiceThroughout", "pitchStableAcrossEntireVideo", "emotionMatchesReference",
    "naturalPhrasing", "pronunciationPassed", "noAbruptBoundaryShift",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def absolute_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_DIR / path


def review_policy(content: dict, date: str) -> str:
    # Never change the meaning of an unversioned historical listening report.
    if date[:10] < OBJECTIVE_REVIEW_START_DATE:
        return LEGACY_REVIEW_POLICY
    return str(content.get("VOICE_REVIEW_POLICY", OBJECTIVE_REVIEW_POLICY))


def review_configuration_sha256(content: dict) -> str:
    values = {key: value for key, value in content.items() if
              key.startswith(("VOICE_", "TTS_", "PAUSE_", "LOUDNESS_")) or
              key in {"AUDIO_SPEED", "ALIGNMENT_MIN_SIMILARITY"}}
    return hashlib.sha256(json.dumps(values, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def confirmed_review_failures(review: dict) -> list[str]:
    """A capability fallback cannot turn an already observed defect into a pass."""
    errors = []
    if review.get("status") in {"failed", "needs-repair"}:
        errors.append("The recorded listening review still reports an audio defect.")
    defects = review.get("confirmedDefects", [])
    if not isinstance(defects, list) or defects:
        errors.append("Confirmed audio defects must be repaired, not waived for missing perception.")
    checks = review.get("checks", {})
    if isinstance(checks, dict) and any(checks.get(key) is False for key in LISTEN_CHECKS):
        errors.append("A full-listen subjective check has a recorded failure.")
    for key in ("chunkReviews", "boundaryReviews"):
        records = review.get(key, [])
        if isinstance(records, list) and any(isinstance(item, dict) and
                item.get("status") in {"failed", "needs-repair"} for item in records):
            errors.append(f"The recorded {key} contains a confirmed defect.")
    natural = review.get("naturalnessReview", {})
    if isinstance(natural, dict):
        sentence_reviews = natural.get("sentenceReviews", [])
        flag_reviews = natural.get("flagReviews", [])
        if not isinstance(sentence_reviews, list) or not isinstance(flag_reviews, list):
            return errors + ["Recorded sentence/flag listening reviews must be lists."]
        for item in sentence_reviews:
            if isinstance(item, dict) and any(item.get(key) is False for key in
                    ("pitchContourNatural", "wordDurationsNatural", "pronunciationNatural")):
                errors.append("A sentence has a recorded listening failure.")
        for item in flag_reviews:
            if isinstance(item, dict) and item.get("disposition") in {"failed", "needs-repair", "confirmed-defect"}:
                errors.append("A prosody candidate was confirmed as an audio defect.")
    return errors


def check_not_performed_review(review: dict) -> list[str]:
    errors = confirmed_review_failures(review)
    if review.get("version") != 2 or review.get("status") != "not-performed":
        errors.append("Unavailable listening must be recorded as version 2 / not-performed.")
    if review.get("fullListenCompleted") is not False or review.get("comparedWithReference") is not False:
        errors.append("Unavailable listening cannot claim a complete listen or reference comparison.")
    capability = review.get("capability", {})
    if not isinstance(capability, dict) or capability.get("audioPerceptionAvailable") is not False or not str(capability.get("reason", "")).strip():
        errors.append("Not-performed listening needs an explicit, truthful capability reason.")
    if review.get("checks") != {} or review.get("chunkReviews") != [] or review.get("boundaryReviews") != []:
        errors.append("Not-performed listening cannot contain passed subjective or chunk listening checks.")
    natural = review.get("naturalnessReview", {})
    if not isinstance(natural, dict) or natural.get("playbackMethod") != "not-performed" or natural.get("sentenceReviews") != [] or natural.get("flagReviews") != []:
        errors.append("Not-performed listening cannot contain sentence listening or fake flag dispositions.")
    return errors


def check_full_listen_review(review: dict, content: dict, date: str,
                            variant: str, final_audio: Path, chunk_count: int) -> list[str]:
    if not isinstance(review, dict):
        return ["Voice review must be an object."]
    errors = []
    policy = review_policy(content, date)
    if policy not in {OBJECTIVE_REVIEW_POLICY, LEGACY_REVIEW_POLICY}:
        errors.append("Unknown VOICE_REVIEW_POLICY; audio review cannot be bypassed.")
    if review.get("episodeDate") != date or review.get("variant") != variant:
        errors.append("Voice review belongs to another episode or voice.")
    try:
        if not review.get("finalAudio") or absolute_path(review["finalAudio"]).resolve() != final_audio.resolve() or review.get("finalSha256") != sha256_file(final_audio):
            errors.append("Voice review is stale or points to another final audio.")
    except (OSError, ValueError, TypeError):
        errors.append("Voice review has no valid current final audio binding.")
    if policy == OBJECTIVE_REVIEW_POLICY and review.get("status") == "not-performed":
        return errors + check_not_performed_review(review)
    errors.extend(confirmed_review_failures(review))
    if review.get("status") != "passed" or review.get("fullListenCompleted") is not True or review.get("comparedWithReference") is not True:
        errors.append("Actual full-listen review must pass and cover the complete audio against the reference.")
    checks = review.get("checks", {})
    if not isinstance(checks, dict) or any(checks.get(key) is not True for key in LISTEN_CHECKS):
        errors.append("Actual full-listen review is missing a required subjective check.")
    for key, count in (("chunkReviews", chunk_count), ("boundaryReviews", max(0, chunk_count - 1))):
        records = review.get(key)
        if not isinstance(records, list) or len(records) != count or any(
                not isinstance(item, dict) or item.get("status") != "passed" or
                not isinstance(item.get("notes"), str) or not item["notes"].strip() for item in records):
            errors.append(f"Actual full-listen {key} must cover every item with specific observations.")
    return errors


def objective_input_paths(episode: Path, content: dict) -> dict[str, Path]:
    marker = read_json(episode / "data/active-voice-variant.json")
    variant = marker["activeVoiceVariant"]
    if variant != "upset-girl-icl" or marker.get("episodeDate") != episode.name:
        raise ValueError("Objective review requires the current daily upset-girl-icl activation.")
    identity = read_json(episode / "data/voice_identity.json")
    return {
        "final": episode / "public/voiceover/final_voice.mp3",
        "boundaries": episode / "public/voiceover/final_voice-boundaries.json",
        "identity": episode / "data/voice_identity.json",
        "continuity": episode / "data/voice_continuity.json",
        "analysis": episode / "data/audio_analysis.json",
        "prosody": episode / "data/voice_prosody.json",
        "generation": episode / "input" / f"raw_voice_chunks-{variant}-icl/qwen-generation.json",
        "chunks": episode / str(content.get("TTS_CHUNKS_FILE", "input/tts_chunks.json")),
        "reference": absolute_path(content["VOICE_REFERENCE"]),
        "audition": absolute_path(identity["files"]["auditionAudio"]),
    }


def check_alignment_for_objective(boundaries: dict, content: dict, audio_sha256: str) -> list[str]:
    from align_voiceover import normalized, assess_asr_quality
    errors = []
    minimum = float(content.get("ALIGNMENT_MIN_SIMILARITY", 0.90))
    score = float(boundaries.get("referenceAsrSimilarity", 0))
    if not math.isfinite(minimum) or minimum < 0.90 or not math.isfinite(score) or score < minimum:
        errors.append("Objective alignment must retain the daily similarity floor of at least 0.90.")
    if boundaries.get("audioSha256") != audio_sha256:
        errors.append("Forced alignment is not bound to the current audio; rerun alignment.")
    sentences = content.get("NARRATION_SENTENCES", [])
    reference = normalized("".join(sentences))
    asr = boundaries.get("asr", {})
    if not reference or boundaries.get("referenceText") != reference or not isinstance(asr, dict) or not str(asr.get("text", "")).strip() or not isinstance(asr.get("words"), list) or not asr["words"]:
        errors.append("Objective review requires real ASR and the current approved narration.")
    else:
        measured = assess_asr_quality(reference, asr["text"])
        if measured.get("status") != "passed":
            errors.append("ASR still contains a likely omitted, inserted, or repeated phrase.")
    quality = boundaries.get("asrQuality", {})
    if not isinstance(quality, dict) or quality.get("status") != "passed" or any(
            quality.get(key) != [] for key in ("suspiciousInsertions", "suspiciousDeletions", "suspiciousConsecutiveRepetitions")):
        errors.append("Objective review requires complete, passed ASR quality records.")
    if len(boundaries.get("sentences", [])) != len(sentences):
        errors.append("Aligned sentence coverage differs from approved narration.")
    return errors


def check_signal_metrics(signal: dict) -> list[str]:
    errors = []
    try:
        duration, rms, peak, clipped = (float(signal[key]) for key in
                                       ("durationSec", "rmsDbfs", "peakAmplitude", "clippedFraction"))
        if signal.get("decodeCompleted") is not True or signal.get("nonFiniteSamples") != 0 or int(signal.get("sampleCount", 0)) <= 0:
            errors.append("Final audio did not decode completely to finite PCM samples.")
        if not all(math.isfinite(value) for value in (duration, rms, peak, clipped)) or duration <= 0 or rms < SIGNAL_LIMITS["minimumRmsDbfs"] or not 0 < peak <= 1 or not 0 <= clipped <= SIGNAL_LIMITS["maximumClippedFraction"]:
            errors.append("Final audio is empty, abnormally quiet, invalid, or clipped.")
    except (KeyError, ValueError, TypeError):
        errors.append("Final audio decoding/signal measurements are incomplete.")
    return errors


def check_objective_episode(episode: Path, content: dict, listen: dict) -> list[str]:
    """A skipped listen is valid only beside a complete, current measured QA bundle."""
    from narration_approval import narration_digest
    errors = check_not_performed_review(listen)
    try:
        path = episode / "data/voice_objective_review.json"
        report = read_json(path)
        if report.get("version") != 1 or report.get("policy") != OBJECTIVE_REVIEW_POLICY or report.get("episodeDate") != episode.name or report.get("status") != "passed" or report.get("errors") != []:
            errors.append("Objective audio QA has not passed for this episode.")
        if listen.get("objectiveReviewSha256") != sha256_file(path):
            errors.append("Not-performed listening is not bound to the current objective QA.")
        if report.get("narrationSha256") != narration_digest(content) or report.get("voiceConfigurationSha256") != review_configuration_sha256(content):
            errors.append("Objective QA belongs to different narration or voice settings.")
        paths = objective_input_paths(episode, content)
        chunks = read_json(paths["chunks"])
        errors.extend(check_full_listen_review(
            listen, content, episode.name, "upset-girl-icl",
            episode / "public/voiceover/upset-girl-icl/final_voice.mp3",
            len(chunks.get("chunks", [])),
        ))
        variant_review = episode / "variants/upset-girl-icl/voice_listen_review.json"
        if sha256_file(variant_review) != sha256_file(episode / "data/voice_listen_review.json"):
            errors.append("Current and variant audio-perception records differ.")
        for label, source in paths.items():
            item = report.get("inputs", {}).get(label, {})
            if not item.get("path") or absolute_path(item["path"]).resolve() != source.resolve() or item.get("sha256") != sha256_file(source):
                errors.append(f"Objective QA has a stale or missing {label} binding.")
        if report.get("signalLimits") != SIGNAL_LIMITS:
            errors.append("Objective signal thresholds were changed.")
        errors.extend(check_signal_metrics(report.get("signal", {})))
        boundaries = read_json(paths["boundaries"])
        errors.extend(check_alignment_for_objective(boundaries, content, sha256_file(paths["final"])))
        for label in ("identity", "continuity"):
            if read_json(paths[label]).get("status") != "passed":
                errors.append(f"Objective review cannot waive a failed {label} check.")
        prosody = read_json(paths["prosody"])
        duration = float(report.get("signal", {}).get("durationSec", 0))
        if abs(duration - float(prosody["summary"]["final"]["durationSec"])) > 0.25:
            errors.append("Prosody measurement duration differs from decoded final audio.")
        if any(not 0 <= float(s["startMs"]) < float(s["endMs"]) <= duration * 1000 + 100 for s in boundaries["sentences"]):
            errors.append("Aligned sentence timing lies outside the decoded audio.")
        flags = prosody.get("flags")
        if not isinstance(flags, list) or any(not isinstance(f, dict) or not f.get("id") for f in flags) or report.get("candidateFlagIds") != [f["id"] for f in flags]:
            errors.append("Objective review must retain every unconfirmed prosody candidate as a warning.")
        if prosody.get("confirmedDefects", []) != []:
            errors.append("Prosody diagnostics contain confirmed defects.")
        if listen.get("naturalnessReview", {}).get("diagnosticSha256") != sha256_file(paths["prosody"]):
            errors.append("Not-performed naturalness record is stale for current diagnostics.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors.append(f"Objective audio QA is missing or invalid: {exc}")
    return errors
