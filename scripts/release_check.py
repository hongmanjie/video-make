from __future__ import annotations
from caption_layout import validate as validate_caption_layout, same_text
from caption_format import format_caption_text, default_caption_numeric_style

import argparse
import hashlib
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any
from urllib.parse import urlparse

from voice_profiles import profile_for_content, validate_assets, validate_content
from caption_format import caption_numeric_mismatch
from episode_paths import PROJECT_DIR, resolve_episode_dir
from review_narration import review_episode

# A pause at a question mark or a full stop is normal speech, not a defect.
# Measured on approved episode audio, natural sentence pauses run 200-460ms,
# while the failure this check exists to catch was a 2.5s span of garbled,
# unalignable output. Failing on any pause over 350ms blocked releases on
# healthy narration and pushed the pipeline to squeeze breath out of the voice.
NATURAL_PAUSE_CEILING_MS = 700
# silencedetect reports rounded timestamps; rounding both interval endpoints
# can add 1ms. This is measurement precision, not an enlarged source exception.
SILENCE_TIMESTAMP_RESOLUTION_MS = 1
from validate_evidence_assets import validate_episode as validate_evidence


REQUIRED_EPISODE_FONTS = (
    "SmileySans-Oblique.woff2",
    "NotoSansSC-VF.ttf",
)
REQUIRED_FINAL_VISUAL_CHECKS = (
    "titleReadable",
    "oneVisualFocus",
    "evidenceMatchesNarration",
    "captionsReadable",
    "bundledFontsLoaded",
    "cameraMovesReadable",
    "calloutsTargetCorrectFact",
    "noMetadataOrDebugText",
    "noBlackFramesOrOverlaps",
    "backgroundConsistent",
    "titleContrastOnBackground",
    "cursorTargetsCorrectFact",
)
REQUIRED_EVIDENCE_POLICY_V2_VISUAL_CHECKS = (
    "criticalTextAtLeast28Px",
    "closedCalloutsComplete",
    "sourceIdentityAndContextVisible",
    "evidenceSubjectCenteredAndDominant",
    "textEvidenceMotionStable",
    "annotationsVerifiedOrOmitted",
)
LEAN_WORKFLOW_START_DATE = "2026-09-04"
DERIVED_LOCK_START_DATE = "2026-09-05"
TITLE_CANDIDATES_START_DATE = "2026-09-06"
PUBLISH_TITLE_MAX_CHARS = 55
REQUIRED_LEAN_VISUAL_CHECKS = (
    "titleReadable",
    "evidenceMatchesNarration",
    "captionsReadable",
    "allowedImageSourcesOnly",
    "translationsUsedWhenAvailable",
    "imagesReadableAndCentered",
    "noBadCropOrBlankSpace",
    "noBlackFramesOrOverlaps",
)
REQUIRED_RICH_MEDIA_VISUAL_CHECKS = (
    "titleReadable",
    "evidenceMatchesNarration",
    "captionsReadable",
    "allowedMediaSourcesOnly",
    "translationsUsedWhenAvailable",
    "mediaReadableAndCentered",
    "chartsAndTablesComplete",
    "screenshotsSharpAtOutputSize",
    "videoUsageRestrained",
    "noBadCropOrBlankSpace",
    "noBlackFramesOrOverlaps",
)


def valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def cover_text_units(value: str) -> float:
    return sum(
        1.0 if ord(char) > 0xFF else 0.92 if char in "MW@" else 0.65
        for char in value
    )


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("release_topic_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def require_json(path: Path, errors: list[str]) -> Any:
    if not path.is_file():
        errors.append(f"Missing required JSON: {path.relative_to(path.parents[2]) if len(path.parents) > 2 else path}")
        return {}
    try:
        return read_json(path)
    except (json.JSONDecodeError, OSError) as error:
        errors.append(f"Invalid JSON {path}: {error}")
        return {}


ALLOWED_ORIGINS = {"radar", "idea-feed", "user-specified"}
RECENCY_EXCEPTION_CAP_HOURS = 168  # Historical policies only; V5 treats recency as editorial advice.
ALLOWED_MATERIAL_DIMENSIONS = {
    "impact-number", "before-after", "quotable-line", "authority", "pain-point",
}
PRIVATE_TRAFFIC_TERMS = ("加微信", "微信号", "私信我", "扫码", "加群", "关注公众号")
ABSOLUTE_TERMS = ("史上最", "全球第一", "全网第一", "最强", "唯一选择", "遥遥领先")
DURATION_PROFILES = {
    "quick-news": (25_000, 45_000),
    "standard-explainer": (40_000, 75_000),
    "deep-dive": (60_000, 120_000),
}


def parse_timestamp(value: str) -> "datetime | None":
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def collect_published_topic_ids(current_episode: str) -> dict[str, str]:
    published: dict[str, str] = {}
    for child in PROJECT_DIR.iterdir():
        if not child.is_dir() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:-\d+)?", child.name):
            continue
        if child.name == current_episode:
            continue
        for relative in ("data/topic.json", "public/topic.json"):
            manifest_path = child / relative
            if not manifest_path.is_file():
                continue
            try:
                manifest = read_json(manifest_path)
            except (json.JSONDecodeError, OSError):
                continue
            topic = manifest.get("topic", {}) if isinstance(manifest, dict) else {}
            topic_id = str(topic.get("topicId", "") or manifest.get("topicId", "")) if isinstance(manifest, dict) else ""
            if topic_id:
                published.setdefault(topic_id, child.name)
    return published


def validate_topic_selection(episode_dir: Path, content: ModuleType) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    lean_workflow = episode_dir.name >= LEAN_WORKFLOW_START_DATE
    selection = require_json(episode_dir / "data" / "topic_selection.json", errors)
    modern = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5
    expected_scope = (("selected-topic-and-supplements", "supplied-or-verified-exact-post")
                      if getattr(content, "READING_DIRECTOR_VERSION", None) == 1
                      else ("material-pack-only", "user-supplied-only"))
    if modern and (selection.get("productionResearchScope"), selection.get("xSourcePolicy")) != expected_scope:
        errors.append(f"Use this episode's intake scope {expected_scope}. Legacy user-supplied-only applies to older intake.")
    candidates = selection.get("candidates", []) if isinstance(selection, dict) else []
    if selection.get("status") != "passed":
        errors.append("Topic selection status is not passed.")
    candidate_ids = [str(item.get("topicId", "")) for item in candidates if isinstance(item, dict)]
    if len(set(candidate_ids)) != len(candidates) or any(not value for value in candidate_ids):
        errors.append("Every topic candidate needs a unique topicId.")
    intake = selection.get("intake", {})
    intake_channels = {str(value) for value in intake.get("channels", [])} if isinstance(intake, dict) else set()
    unknown_channels = sorted(intake_channels - ALLOWED_ORIGINS)
    if unknown_channels:
        errors.append(f"Unknown intake channels: {unknown_channels}")
    if modern:
        if not candidates:
            errors.append("Topic intake needs actual candidates and one selected topic.")
    elif lean_workflow:
        if "user-specified" in intake_channels and len(candidates) != 1:
            errors.append("A user-specified topic needs exactly one validated candidate, not a comparison set.")
        elif "radar" in intake_channels and not 3 <= len(candidates) <= 5:
            errors.append("An explicitly requested radar scan must review 3–5 candidates.")
        elif "user-specified" not in intake_channels and "radar" not in intake_channels and not 1 <= len(candidates) <= 3:
            errors.append("An idea-feed intake must review 1–3 relevant candidates.")
    elif not 3 <= len(candidates) <= 5:
        errors.append("Topic selection must review 3–5 candidates.")
    feed_file = str(intake.get("feedFile", "")).strip() if isinstance(intake, dict) else ""
    if "idea-feed" in intake_channels:
        if not feed_file:
            errors.append("idea-feed intake requires intake.feedFile.")
        elif not (episode_dir / feed_file).is_file():
            errors.append(f"idea-feed file is missing: {feed_file}")
    selected = str(selection.get("selectedTopicId", ""))
    topic = getattr(content, "TOPIC", {})
    if selected not in candidate_ids or selected != str(topic.get("topicId", "")):
        errors.append("Selected topic does not match candidates and content.TOPIC.")
    if selection.get("oneTopicOnly") is not True:
        errors.append("oneTopicOnly must be true.")
    decisions = [item for item in candidates if isinstance(item, dict) and item.get("decision") == "selected"]
    if len(decisions) != 1 or str(decisions[0].get("topicId", "")) != selected:
        errors.append("Exactly one candidate decision must be selected and match selectedTopicId.")
    if not str(selection.get("selectionReason", "")).strip():
        errors.append("Topic selection has no selectionReason.")
    for index, item in enumerate(candidates):
        if not isinstance(item, dict):
            continue
        origin = str(item.get("origin", "radar") or "radar")
        if origin not in ALLOWED_ORIGINS:
            errors.append(f"Candidate {index} has unknown origin: {origin}")
        if origin == "idea-feed" and "idea-feed" not in intake_channels:
            errors.append(f"Candidate {index} origin idea-feed is missing from intake.channels.")
        if origin == "user-specified" and "user-specified" not in intake_channels:
            errors.append(f"Candidate {index} origin user-specified is missing from intake.channels.")
    checked_at = parse_timestamp(str(selection.get("checkedAt", "")))
    selected_items = [item for item in candidates if isinstance(item, dict) and item.get("topicId") == selected]
    if len(selected_items) == 1:
        item = selected_items[0]
        minimum_sources = 1 if lean_workflow else 2
        minimum_visuals = 1 if lean_workflow else 3
        if int(item.get("crossReferencedSources", 0)) < minimum_sources:
            errors.append(f"Selected topic needs at least {minimum_sources} verified source(s).")
        if not modern and int(item.get("firstPartySources", 0)) < 1:
            errors.append("Selected topic needs at least 1 first-party source.")
        if int(item.get("usableVisuals", 0)) < minimum_visuals:
            errors.append(f"Selected topic needs at least {minimum_visuals} usable real visual(s).")
        origin = str(item.get("origin", "radar") or "radar")
        if origin not in intake_channels:
            errors.append("Selected topic origin must be listed in intake.channels.")
        richness = [str(value) for value in item.get("materialRichness", [])]
        unknown_dims = sorted(set(richness) - ALLOWED_MATERIAL_DIMENSIONS)
        if unknown_dims:
            errors.append(f"Selected topic materialRichness has unknown dimensions: {unknown_dims}")
        if len(set(richness)) < 3 and lean_workflow:
            warnings.append(
                "Topic has fewer than 3 hook-material dimensions; this is editorial advice, not a release blocker."
            )
        elif len(set(richness)) < 3:
            errors.append(
                "Selected topic needs at least 3 dbs-hook material dimensions "
                "(impact-number/before-after/quotable-line/authority/pain-point)."
            )
        window_hours = int(selection.get("windowHours", 72) or 0)
        happened_at = parse_timestamp(str(item.get("happenedAt", "")))
        if checked_at and happened_at:
            age_hours = (checked_at - happened_at).total_seconds() / 3600
            if age_hours > window_hours and not str(item.get("recencyException", "")).strip():
                (warnings if modern else errors).append(
                    f"Selected topic is older than the {window_hours}h window without a recencyException."
                )
            if age_hours > RECENCY_EXCEPTION_CAP_HOURS and not modern:
                errors.append(
                    f"Selected topic is older than {RECENCY_EXCEPTION_CAP_HOURS}h (7 days); "
                    "recencyException cannot extend the limit."
                )
        media_plan = getattr(content, "TOPIC", {}).get("mediaPlan", {})
        if not lean_workflow and str(media_plan.get("mode", "process-first")) == "process-first" and item.get("processMediaAvailable") is not True:
            errors.append("A process-first topic must confirm processMediaAvailable during selection review.")
        published = collect_published_topic_ids(episode_dir.name)
        if selected in published:
            (warnings if modern else errors).append(f"Selected topicId was already used by episode {published[selected]}; explain the new angle in selectionReason.")
    return errors, {
        "candidateCount": len(candidates),
        "selectedTopicId": selected,
        "intakeChannels": sorted(intake_channels),
        "warnings": warnings,
    }


def validate_voice_and_timeline(episode_dir: Path, content: ModuleType) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    facts: dict[str, Any] = {}
    try:
        profile = profile_for_content(content)
    except (ValueError, KeyError, OSError) as error:
        return [str(error)], facts
    errors.extend(validate_assets(profile))
    errors.extend(validate_content(profile, content))
    assets = profile["assets"]
    reference = PROJECT_DIR / assets["reference"]["path"]
    transcript = PROJECT_DIR / assets["transcript"]["path"]
    REFERENCE_SHA256 = assets["reference"]["sha256"].upper()
    REFERENCE_TEXT_SHA256 = assets["transcript"]["sha256"].upper()
    INSTRUCT_SHA256 = assets["instruction"]["sha256"].upper()
    EXPECTED_REFERENCE_TEXT = transcript.read_text(encoding="utf-8").strip() if transcript.is_file() else ""
    from narration_pace import declared as declared_pace, native as native_pace, errors as pace_errors
    try:
        speed = 1.0 if native_pace(vars(content)) else float(getattr(content, "AUDIO_SPEED", 0))
    except (TypeError, ValueError):
        speed = float("nan")
    facts["voiceId"] = profile["voiceId"]
    is_index = str(getattr(content,"TTS_ENGINE",getattr(content,"VOICE_SOURCE",""))).startswith("indextts")
    from voice_profiles import speed_contract
    effective_default_speed, _ = speed_contract(profile, vars(content))
    facts["defaultSpeed"] = effective_default_speed
    facts["modelSpeed"] = float(getattr(content,"TTS_INFERENCE_SPEED",1.0))
    facts["postprocessSpeed"] = speed
    facts["effectiveSpeed"] = facts["modelSpeed"]*speed

    topic_config = getattr(content, "TOPIC", {})
    if isinstance(topic_config, dict) and "durationProfile" in topic_config:
        duration_profile = str(topic_config.get("durationProfile", "")).strip()
        duration_reason = str(topic_config.get("durationReason", "")).strip()
        if duration_profile not in DURATION_PROFILES:
            errors.append("TOPIC.durationProfile must be quick-news, standard-explainer, or deep-dive.")
            duration_range = (45_000, 120_000)
            duration_label = "invalid"
        else:
            duration_range = DURATION_PROFILES[duration_profile]
            duration_label = duration_profile
            if not duration_reason:
                errors.append("TOPIC.durationReason is required for the selected duration profile.")
    else:
        # Episodes created before the profile field keep the former contract until edited.
        duration_profile = "legacy-45-120"
        duration_range = (45_000, 120_000)
        duration_label = duration_profile
        duration_reason = "legacy episode without durationProfile"

    chunks_manifest = require_json(episode_dir / "input" / "tts_chunks.json", errors)
    chunks = chunks_manifest.get("chunks", []) if isinstance(chunks_manifest, dict) else []
    from audio_quality import generation_record_path, generation_record_errors
    generation = require_json(generation_record_path(episode_dir, content), errors)
    generated = generation.get("chunks", []) if isinstance(generation, dict) else []
    is_gsv = str(getattr(content,"TTS_ENGINE",getattr(content,"VOICE_SOURCE",""))).startswith("gpt-sovits")
    from tts_direction import enabled as directed
    backend = generation.get("engine") if generation and directed(vars(content)) else None
    if generation and directed(vars(content)):
        errors.extend(generation_record_errors(episode_dir, content))
        facts.update(ttsEngine=backend, fallbackReason=generation.get("fallbackReason"),
                     gatewayCalibration=generation.get("gatewayCalibration"))
    elif generation and str(getattr(content,'TTS_ENGINE','')).startswith('voxcpm2'):
        errors.extend(generation_record_errors(episode_dir,content))
        reference=Path(str(generation.get('referenceAudio','')))
        if not reference.is_file() or sha256(reference)!=REFERENCE_SHA256:errors.append('VoxCPM2 used a missing or wrong original reference.')
        facts.update(ttsEngine='voxcpm2-local',speedMode='instruction',speedTarget=getattr(content,'TTS_SPEED_TARGET',None),controlInstruction=getattr(content,'TTS_CONTROL_INSTRUCTION',None),effectiveSpeed=None,speedRatioGuaranteed=False)
    elif generation and is_gsv:
        errors.extend(generation_record_errors(episode_dir, content))
        if generation.get("seedStrategy") != "fixed":errors.append("GPT-SoVITS requires the fixed per-chunk seed strategy.")
        reference = Path(str(generation.get("referenceAudio", "")))
        if not reference.is_file() or sha256(reference) != REFERENCE_SHA256:errors.append("GPT-SoVITS generation used a missing or wrong original reference audio.")
        facts["ttsEngine"] = "gpt-sovits-v5turbo-local"
    elif generation and is_index:
        errors.extend(generation_record_errors(episode_dir, content))
        if generation.get("seedStrategy") != "fixed":errors.append("IndexTTS requires the fixed per-chunk seed strategy.")
        reference = Path(str(generation.get("referenceAudio", "")))
        if not reference.is_file() or sha256(reference) != REFERENCE_SHA256:errors.append("IndexTTS generation used a missing or wrong reference audio.")
        contract = generation.get("generationConfig", {})
        if contract.get("decoding") != "official-defaults" or contract.get("durationFactor") != 1.0:errors.append("IndexTTS must retain official decoding defaults and apply project speed exactly once after synthesis.")
        if contract.get("emotionAlpha") != .1:
            # 2026-10-27 起的 reference-gentle 政策关闭文本自动情绪，走官方单参考音频路径；
            # 该路径不经过八类情绪分类器，emotionAlpha 记为 null。alpha=0.1 只用于仍开启自动情绪的期。
            reference_only = (
                contract.get("automaticEmotion") is False
                and str(contract.get("emotionMode", "")) == "speaker-reference"
            )
            if not reference_only:
                errors.append("IndexTTS gentle automatic emotion alpha must remain 0.1.")
        facts["ttsEngine"] = "indextts-2.5-local"
    elif generation:
        if generation.get("xvecOnly") is not False:
            errors.append("Qwen generation must use full ICL, not x-vector-only.")
        if generation.get("greedy") is not False or generation.get("doSample") is not True:
            errors.append("Qwen generation must use sampled non-greedy decoding.")
        for key, expected in (("temperature", 0.72), ("topK", 50), ("repetitionPenalty", 1.05)):
            if float(generation.get(key, -999)) != float(expected):
                errors.append(f"Qwen generation {key} must be {expected}.")
        if str(generation.get("referenceText", "")).strip() != EXPECTED_REFERENCE_TEXT:
            errors.append("Qwen generation did not use the locked exact reference transcript.")
        if str(generation.get("referenceTextSha256", "")).upper() != REFERENCE_TEXT_SHA256:
            errors.append("Qwen generation reference transcript hash mismatch.")
        if str(generation.get("instructSha256", "")).upper() != INSTRUCT_SHA256:
            errors.append("Qwen generation did not use the same instruction as the locked audition.")
        generated_reference = Path(str(generation.get("referenceAudio", "")))
        if not generated_reference.is_file() or sha256(generated_reference) != REFERENCE_SHA256:
            errors.append("Qwen generation used a missing or wrong reference audio.")
        if profile.get("generationContractVersion", 1) >= 2:
            if generation.get("nonStreamingMode") != profile.get("legacyQwenGeneration",profile["generation"])["nonStreamingMode"]:
                errors.append("Qwen generation mode differs from the selected B audition.")
            if generation.get("seedBase") != profile["generation"]["seed"] or generation.get("seedStrategy") != "fixed":
                errors.append("B voice requires its locked seed and fixed per-chunk seed strategy.")
            overrides = getattr(content, "TTS_SEED_OVERRIDES", {})
            if generation.get("seedOverrides", {}) != overrides:
                errors.append("Qwen seed overrides do not match the episode.")
            audio_policy = int(getattr(content, "AUDIO_QA_POLICY_VERSION", 1))
            max_attempts = int(generation.get("maxAttempts", 3) or 3)
            for record in generated:
                expected_seed = overrides.get(record.get("chunkId"), profile["generation"]["seed"])
                actual_seed = record.get("seed")
                if audio_policy >= 3:
                    # Policy 3: the generator auto-retries implausible chunks along a
                    # deterministic ladder (base + 1000*attempt) and records every attempt.
                    ladder = {expected_seed + 1000 * attempt for attempt in range(max_attempts)}
                    if actual_seed not in ladder:
                        errors.append(f"Unrecorded voice seed for {record.get('chunkId')}")
                    attempts = record.get("seedAttempts") or []
                    if actual_seed not in {int(item.get("seed", -1)) for item in attempts if isinstance(item, dict)}:
                        errors.append(f"Final seed for {record.get('chunkId')} is not in its recorded attempts.")
                    rate = record.get("rateCheck")
                    if not isinstance(rate, dict) or rate.get("status") != "passed":
                        errors.append(f"Generation-time speech-rate check did not pass for {record.get('chunkId')}.")
                elif actual_seed != expected_seed:
                    errors.append(f"Unrecorded voice seed for {record.get('chunkId')}")
        if len(generated) != len(chunks):
            errors.append("Qwen generation chunk count does not match tts_chunks.json.")

    audio_analysis = require_json(episode_dir / "data" / "audio_analysis.json", errors)
    final_audio = episode_dir / "public" / str(getattr(content, "AUDIO_FILE", "voiceover/final_voice.mp3"))
    if not final_audio.is_file() or final_audio.stat().st_size == 0:
        errors.append("Missing final processed voiceover.")
    target_pace = declared_pace(vars(content))
    if audio_analysis:
        analysis_speed = float(audio_analysis.get("speed", 0))
        if target_pace and final_audio.is_file():
            from process_voiceover import find_binary, probe_duration
            try:
                measured_ms = round(1000 * probe_duration(find_binary('ffprobe.exe'), final_audio))
                errors.extend(pace_errors(vars(content), audio_analysis, final_audio, measured_ms, backend=backend))
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                errors.append(f'Cannot verify measured narration pace: {exc}')
            facts.update(postprocessSpeed=analysis_speed, narrationPace=audio_analysis.get('narrationPace'))
            facts['effectiveSpeed'] = None
        elif not target_pace and abs(analysis_speed - speed) > 0.001:
            errors.append("Audio analysis speed does not match content.AUDIO_SPEED.")
        expected_gain = float(getattr(content, "AUDIO_VOLUME_GAIN", 1.0))
        if abs(float(audio_analysis.get("volumeGain", 1.0)) - expected_gain) > 0.001:
            errors.append("Final audio gain differs from content.AUDIO_VOLUME_GAIN; rerun postprocessing.")
        if getattr(content, "TTS_SEED_LOCK", None) is not None:
            from audio_quality import generation_record_errors
            errors.extend(generation_record_errors(episode_dir, content))
        from audio_defaults import validate_pause_settings
        try:
            validate_pause_settings(audio_analysis.get("pauseThresholdMs"), audio_analysis.get("pauseTargetMs"))
        except ValueError as error:
            errors.append(str(error))
        duration_ms = int(audio_analysis.get("finalDurationMs", 0))
        facts["audioDurationMs"] = duration_ms
        minimum_ms, maximum_ms = duration_range
        modern_duration = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5
        if duration_ms <= 0:
            errors.append("Final audio duration must be positive.")
        elif not minimum_ms <= duration_ms <= maximum_ms:
            message = f"Final narration is outside suggested profile {duration_label} ({minimum_ms // 1000}–{maximum_ms // 1000} seconds)."
            (facts.setdefault("warnings", []) if modern_duration else errors).append(message)
        limit = topic_config.get("durationLimitSeconds") if isinstance(topic_config, dict) else None
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, (int, float)) or not math.isfinite(limit) or limit <= 0:
                errors.append("TOPIC.durationLimitSeconds must be a positive finite user-specified limit.")
            elif duration_ms > limit * 1000:
                errors.append(f"Final narration exceeds the user-specified {limit}s limit.")
    facts["durationProfile"] = duration_label
    facts["durationRangeMs"] = list(duration_range)
    facts["durationReason"] = duration_reason

    for filename, label in (("voice_identity.json", "voice identity"), ("voice_continuity.json", "voice continuity")):
        report = require_json(episode_dir / "data" / filename, errors)
        if report and report.get("status") != "passed":
            errors.append(f"{label} report did not pass.")
        if report and profile.get("generationContractVersion", 1) >= 2:
            expected_hashes = {
                "referenceSha256": assets["reference"]["sha256"],
                "auditionSha256": assets["audition"]["sha256"],
                "negativeReferenceSha256": assets["negative"]["sha256"],
                "finalSha256": sha256(final_audio) if final_audio.is_file() else "missing",
            }
            for key, expected in expected_hashes.items():
                if str(report.get("files", {}).get(key, "")).upper() != expected.upper():
                    errors.append(f"{label} report has stale/wrong {key}.")
    objective_audio = int(getattr(content, "AUDIO_QA_POLICY_VERSION", 1)) >= 2
    if objective_audio:
        from audio_quality import validate_report
        errors.extend(validate_report(episode_dir, content))
        facts["audioReviewMode"] = "objective; subjective listening is separately recorded when available"
        if not target_pace and abs(speed - effective_default_speed) > .001 and not str(getattr(content, 'AUDIO_SPEED_REASON', '')).strip():
            errors.append('Non-default speed needs a written AUDIO_SPEED_REASON and fresh objective QA.')
    listen = {} if objective_audio else require_json(episode_dir / "data" / "audio_listen_review.json", errors)
    if listen:
        modern_audio = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5
        audition_field = "auditionReviewed" if modern_audio else "auditionApproved"
        if listen.get("status") != "passed" or listen.get("fullListenCompleted") is not True or listen.get(audition_field) is not True:
            errors.append("Full audio listening and representative pronunciation review have not passed.")
        if modern_audio:
            audio = episode_dir / "public" / str(getattr(content, "AUDIO_FILE", "voiceover/final_voice.mp3"))
            if listen.get("reviewedBy") != "production-ai" or not str(listen.get("listeningMethod", "")).strip():
                errors.append("Record the production AI's actual listening method, without inventing user approval.")
            if not audio.is_file() or str(listen.get("audioSha256", "")).upper() != hashlib.sha256(audio.read_bytes()).hexdigest().upper():
                errors.append("Audio listening report must bind the current final audio SHA256.")
        checks = listen.get("checks", {})
        if not isinstance(checks, dict) or not checks or not all(value is True for value in checks.values()):
            errors.append("Every audio listen check must be true.")
        if abs(speed - effective_default_speed) > 0.001 and not str(listen.get("speedDecisionReason", "")).strip():
            errors.append("Non-default speed needs a written listening decision.")

    boundary_path = episode_dir / "public" / str(getattr(content, "BOUNDARY_FILE", "voiceover/final_voice-boundaries.json"))
    boundaries = require_json(boundary_path, errors)
    if boundaries:
        if int(getattr(content, "AUDIO_QA_POLICY_VERSION", 1)) >= 3:
            # Policy 3: alignment is the timeline source only. Similarity and the
            # local phrase gate are recorded for diagnosis; release gating uses the
            # generation-time speech-rate record (checked above and in audio_quality).
            pass
        else:
            if float(boundaries.get("referenceAsrSimilarity", 0)) < float(getattr(content, "ALIGNMENT_MIN_SIMILARITY", 0.90)):
                errors.append("Forced alignment similarity is below the episode threshold.")
            if boundaries.get("asrQuality", {}).get("status") != "passed":
                errors.append("Alignment local omission/insertion/repetition gate failed.")
        if len(boundaries.get("sentences", [])) != len(getattr(content, "NARRATION_SENTENCES", [])):
            errors.append("Aligned sentence count does not match narration.")

    captions = require_json(episode_dir / "public" / "captions.json", errors)
    cue = require_json(episode_dir / "public" / "cue.json", errors)
    sources = require_json(episode_dir / "public" / "sources.json", errors)
    topic = require_json(episode_dir / "public" / "topic.json", errors)
    from mobile_framing import layout_errors
    errors.extend(layout_errors(episode_dir, vars(content), cue, captions, topic))
    if isinstance(captions, list):
        style = str(getattr(content, "CAPTION_NUMERIC_STYLE", default_caption_numeric_style(episode_dir.name)))
        if not same_text("".join(str(c.get("text", "")) for c in captions), "".join(format_caption_text(s, style) for s in getattr(content, "NARRATION_SENTENCES", []))):
            errors.append("Caption text/punctuation differs from approved narration.")
        for index, caption in enumerate(captions):
            text = str(caption.get("text", ""))
            style = str(getattr(content, "CAPTION_NUMERIC_STYLE", default_caption_numeric_style(episode_dir.name)))
            presentation = (cue or {}).get('presentationVersion', 1)
            errors.extend(f"Caption {index}: {e}" for e in validate_caption_layout(caption, presentation=presentation))
            expected = caption_numeric_mismatch(text, style)
            if expected is not None:
                errors.append(f"Caption {index} has non-Arabic display numerals; expected {expected!r}.")
    if cue:
        duration_ms = int(cue.get("audioDurationMs", 0))
        facts['programDurationMs'] = cue.get('durationMs',duration_ms)
        limit = topic_config.get('durationLimitSeconds') if isinstance(topic_config,dict) else None
        if isinstance(limit,(int,float)) and not isinstance(limit,bool) and cue.get('durationMs',duration_ms)>limit*1000:
            errors.append('Final programme including the declared follow tail exceeds the user-specified duration limit.')
        from source_inserts import PLAN, validate_program
        program_mode = (episode_dir/PLAN).is_file() or bool(cue.get('sourceInserts'))
        if program_mode:
            errors.extend(validate_program(episode_dir, cue, captions if isinstance(captions,list) else []))
            facts['narrationDurationMs'] = facts.get('audioDurationMs', 0)
            facts['audioDurationMs'] = duration_ms
            facts['sourceInsertCount'] = len(cue.get('sourceInserts') or [])
            limit = topic_config.get('durationLimitSeconds') if isinstance(topic_config,dict) else None
            if isinstance(limit,(int,float)) and not isinstance(limit,bool) and duration_ms>limit*1000:
                errors.append('Final program including original clips exceeds the user-specified duration limit.')
        elif cue.get('audioFile') != str(getattr(content,'AUDIO_FILE','voiceover/final_voice.mp3')):
            errors.append('Cue audioFile differs from the checked narration track; declare source inserts or rebuild.')
        if not program_mode and audio_analysis and abs(duration_ms - int(audio_analysis.get("finalDurationMs", 0))) > 120:
            errors.append("Cue duration differs from actual processed audio duration.")
        if len(cue.get("cues", [])) != len(getattr(content, "CUE_DEFS", [])):
            errors.append("Public cue count does not match CUE_DEFS.")
        if cue.get("captionNumericStyle") != str(getattr(content, "CAPTION_NUMERIC_STYLE", default_caption_numeric_style(episode_dir.name))):
            errors.append("Cue captionNumericStyle differs from content.")
    from topic_soundtrack import enabled as soundtrack_enabled, validate as validate_soundtrack
    # An explicit per-episode opt-out (user asked for no BGM) keeps the narration-only programme
    # track; the reason must be recorded on the episode, never silently dropped.
    if episode_dir.name[:10] >= "2026-10-18" and not soundtrack_enabled(vars(content)) and not str(
        getattr(content, "TOPIC_SOUNDTRACK_OPT_OUT", "")
    ).strip():
        errors.append("New episodes require the current soundtrack policy. Restore TOPIC_SOUNDTRACK_POLICY_VERSION from the episode scaffold.")
    if cue:
        if cue.get("renderAudioFile") and not soundtrack_enabled(vars(content)):
            errors.append("Unregistered render soundtrack is not allowed; use the current soundtrack builder.")
        errors.extend(validate_soundtrack(episode_dir, cue, vars(content)))
        from story_beats import validate as validate_beats
        errors.extend(validate_beats(episode_dir, cue, vars(content)))
        if cue.get("backgroundMusic"):
            facts["backgroundMusic"] = {"ratio":cue["backgroundMusic"]["ratio"],"loopDurationMs":cue["backgroundMusic"]["musicDurationMs"],"pauseCount":len(cue["backgroundMusic"]["pauseWindows"])}
    facts["captions"] = len(captions) if isinstance(captions, list) else 0
    if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5:
        from visual_v5 import validate_timeline_binding
        validate_timeline_binding(episode_dir, content, errors)
        if cue:
            from media_timing import validate_episode_clip_coverage
            errors.extend(validate_episode_clip_coverage(episode_dir, cue))
    facts["sources"] = len(sources.get("sources", [])) if isinstance(sources, dict) else 0
    facts["topic"] = topic.get("topic", {}).get("topicId") if isinstance(topic, dict) else None
    return errors, facts


def _canonical_derived_narration(sentences: list[str]) -> str:
    return "".join(str(value).strip() for value in sentences)


def _derived_snapshot(content: ModuleType, episode_dir: Path) -> dict[str, Any]:
    from lock_derived_content import derived_snapshot
    return derived_snapshot(content, episode_dir)


def _deleted_ai_phrases(ai_text: str, user_text: str, minimum_chars: int = 6) -> set[str]:
    ai_compact = "".join(ai_text.split())
    user_compact = "".join(user_text.split())
    if not ai_compact or not user_compact or ai_compact == user_compact:
        return set()
    user_grams = {
        user_compact[index:index + minimum_chars]
        for index in range(len(user_compact) - minimum_chars + 1)
    }
    deleted: set[str] = set()
    for index in range(len(ai_compact) - minimum_chars + 1):
        gram = ai_compact[index:index + minimum_chars]
        if gram in user_grams:
            continue
        if sum("\u4e00" <= char <= "\u9fff" for char in gram) < 4:
            continue
        deleted.add(gram)
    return deleted


def validate_derived_content(episode_dir: Path, content: ModuleType) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    strict = episode_dir.name >= DERIVED_LOCK_START_DATE
    sentences = [str(value).strip() for value in getattr(content, "NARRATION_SENTENCES", [])]
    narration_hash = hashlib.sha256(
        _canonical_derived_narration(sentences).encode("utf-8")
    ).hexdigest().upper()
    snapshot = _derived_snapshot(content, episode_dir)
    snapshot_hash = hashlib.sha256(
        json.dumps(snapshot, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest().upper()
    facts: dict[str, Any] = {
        "narrationTextSha256": narration_hash,
        "derivedSha256": snapshot_hash,
    }
    lock_path = episode_dir / str(
        getattr(content, "DERIVED_LOCK_FILE", "data/derived_content_lock.json")
    )
    if not lock_path.is_file():
        message = (
            "Derived display copy is not locked. Regenerate TITLE/TITLE_LINES, "
            "TOPIC.summary/audienceValue/eyebrow, publish copies and cover-data.json "
            "from the locked user final, then run derived:lock."
        )
        if strict:
            errors.append(message)
        else:
            warnings.append(message)
        facts["status"] = "missing"
        facts["warnings"] = warnings
        return errors, facts
    try:
        lock = read_json(lock_path)
    except (json.JSONDecodeError, OSError) as error:
        errors.append(f"Invalid derived content lock: {error}")
        return errors, facts
    if not isinstance(lock, dict) or lock.get("status") != "passed":
        message = "Derived display copy needs regeneration from the locked user final (derived:lock)."
        if strict:
            errors.append(message)
        else:
            warnings.append(message)
        facts["status"] = lock.get("status") if isinstance(lock, dict) else "invalid"
        facts["warnings"] = warnings
        return errors, facts
    if str(lock.get("narrationTextSha256", "")).upper() != narration_hash:
        errors.append(
            "User final changed after derivatives were locked. "
            "Regenerate title/summary/publish copy/cover overview, then re-run derived:lock."
        )
    if str(lock.get("derivedSha256", "")).upper() != snapshot_hash:
        errors.append(
            "TITLE/TITLE_LINES, TOPIC summary/audienceValue/eyebrow, publish copies or "
            "cover-data.json changed after derived:lock. Re-run derived:lock before rendering."
        )
    narration_lock_path = episode_dir / str(
        getattr(content, "NARRATION_LOCK_FILE", "data/narration_lock.json")
    )
    if narration_lock_path.is_file():
        try:
            narration_lock = read_json(narration_lock_path)
            narration_locked_at = parse_timestamp(str(narration_lock.get("lockedAt", "")))
            derived_locked_at = parse_timestamp(str(lock.get("lockedAt", "")))
            if narration_locked_at and derived_locked_at and derived_locked_at < narration_locked_at:
                errors.append(
                    "Derived display copy was locked before the current user final. "
                    "Regenerate it from the locked final, then re-run derived:lock."
                )
        except (json.JSONDecodeError, OSError):
            pass
    ai_draft_path = episode_dir / str(
        getattr(content, "NARRATION_AI_DRAFT_FILE", "input/narration-ai-draft.txt")
    )
    user_final_path = episode_dir / str(
        getattr(content, "NARRATION_USER_FINAL_FILE", "input/narration-user-final.txt")
    )
    if ai_draft_path.is_file() and user_final_path.is_file():
        ai_text = ai_draft_path.read_text(encoding="utf-8")
        user_text = user_final_path.read_text(encoding="utf-8")
        deleted = _deleted_ai_phrases(ai_text, user_text)
        if deleted:
            derived_text = "".join(
                str(value) for value in (
                    snapshot["titleLines"] if isinstance(snapshot["titleLines"], list) else []
                )
            ) + str(snapshot["summary"]) + str(snapshot["douyinCopy"]) + str(snapshot.get("wechatCopy", ""))
            derived_compact = "".join(str(derived_text).split())
            stale = sorted(gram for gram in deleted if gram in derived_compact)[:3]
            if stale:
                message = (
                    "Derived title/summary/publish copy still reuses pre-edit wording "
                    f"deleted in the user final: {stale}. Regenerate it from the locked final."
                )
                if strict:
                    errors.append(message)
                else:
                    warnings.append(message)
    facts["status"] = "failed" if errors else "passed"
    facts["warnings"] = warnings
    return errors, facts


def validate_title_candidates(episode_dir: Path, content: ModuleType, *, draft: bool = False) -> tuple[list[str], dict[str, Any]]:
    """核对标题依据、当前账号的 heya 偏好与发布一致性；新期初稿由 AI 选定。

    情绪词必须有 anchorNote 锚定已核验事实；选中的标题必须原样出现在 DOUYIN_COPY 里。
    2026-09-06 前的期次只警告，不阻断。
    """

    errors: list[str] = []
    warnings: list[str] = []
    strict = episode_dir.name >= TITLE_CANDIDATES_START_DATE
    modern = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5
    automatic = int(getattr(content, "PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2
    facts: dict[str, Any] = {}
    candidates_path = episode_dir / "data" / "title_candidates.json"
    if not candidates_path.is_file():
        message = "Missing data/title_candidates.json; record and review the publish title options first."
        (errors if strict else warnings).append(message)
        facts["status"] = "missing"
        facts["warnings"] = warnings
        return errors, facts
    try:
        record = read_json(candidates_path)
    except (json.JSONDecodeError, OSError) as error:
        errors.append(f"Invalid title candidates JSON: {error}")
        return errors, facts
    if not isinstance(record, dict) or record.get("status") != "passed":
        message = "Title record needs actual editorial review before status=passed; current policy selects internally before draft handoff."
        (errors if strict else warnings).append(message)
        facts["status"] = record.get("status") if isinstance(record, dict) else "invalid"
        facts["warnings"] = warnings
        return errors, facts
    candidates = record.get("candidates", [])
    if not isinstance(candidates, list) or len(candidates) < (1 if modern else 3):
        errors.append("Title candidates need nonempty entries with text and anchorNote (legacy policies require at least 3).")
        return errors, facts
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict) or not str(candidate.get("text", "")).strip():
            errors.append(f"Title candidate {index} has empty text.")
        if not isinstance(candidate, dict) or not str(candidate.get("anchorNote", "")).strip():
            errors.append(f"Title candidate {index} needs anchorNote binding its emotion words to verified facts.")
        if draft and isinstance(candidate, dict) and len(str(candidate.get("text", ""))) > PUBLISH_TITLE_MAX_CHARS:
            errors.append(f"Title candidate {index} exceeds the {PUBLISH_TITLE_MAX_CHARS}-character budget.")
    if int(getattr(content, "EDITORIAL_POLICY_VERSION", 1)) >= 2 or int(record.get("version", 1)) >= 2:
        from title_style import validate_heya_record
        validate_heya_record(record, errors, automatic=automatic)
    selected = [
        candidate for candidate in candidates
        if isinstance(candidate, dict) and candidate.get("selected") is True
    ]
    if automatic:
        from title_policy import validate_auto_titles
        selected_text = str(selected[0].get("text", "")).strip() if len(selected) == 1 else ""
        if len(selected) != 1:
            errors.append("Automatic title policy must select one title before draft handoff.")
        errors.extend(validate_auto_titles(record, selected_text=selected_text, douyin_copy=None if draft else getattr(content, "DOUYIN_COPY", ""), bilibili_title=getattr(content, "BILIBILI_TITLE", "")))
    if draft:
        if len(selected) > 1:
            errors.append("Title draft cannot have multiple selected titles.")
        facts.update(status="failed" if errors else "passed", candidateCount=len(candidates), warnings=warnings)
        return errors, facts
    if len(selected) != 1:
        errors.append("Title candidates must select exactly one publish title.")
        return errors, facts
    if not modern and not any(isinstance(item, dict) and str(item.get("style", "")) == "heya" for item in candidates):
        errors.append("Title candidates need at least one heya-style entry (see references/heya-title-style.md).")
    chosen = str(selected[0].get("text", "")).strip()
    if len(chosen) > PUBLISH_TITLE_MAX_CHARS:
        errors.append(
            f"Selected title is {len(chosen)} chars; keep it within {PUBLISH_TITLE_MAX_CHARS}."
        )
    douyin_copy = str(getattr(content, "DOUYIN_COPY", ""))
    if chosen and chosen not in douyin_copy:
        errors.append("Selected title does not appear in DOUYIN_COPY; publish the title actually chosen.")
    facts["status"] = "failed" if errors else "passed"
    facts["candidateCount"] = len(candidates)
    facts["warnings"] = warnings
    return errors, facts


def validate_pre_render(episode_dir: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    facts: dict[str, Any] = {}
    if episode_dir.name == "template":
        return ["The template episode can never be released."], facts
    from workflow_integrity import episode_issues
    if integrity := episode_issues(episode_dir):
        return integrity, facts
    content_path = episode_dir / "script" / "content.py"
    if not content_path.is_file():
        return ["Missing script/content.py."], facts
    content = load_content(content_path)
    from audio_parameter_lock import validate_parameters, processed_errors, continuity_limit_errors, continuity_decision_errors
    try:
        validate_parameters(vars(content), episode_date=episode_dir.name)
        audio_analysis = episode_dir/'data/audio_analysis.json'
        if audio_analysis.is_file():
            errors.extend(processed_errors(json.loads(audio_analysis.read_text(encoding='utf-8'))))
        continuity_report = episode_dir/'data/voice_continuity.json'
        if getattr(content,'TTS_ENGINE',None) == 'voxcpm2-local' and continuity_report.is_file():
            continuity_data = json.loads(continuity_report.read_text(encoding='utf-8'))
            errors.extend(continuity_limit_errors(continuity_data))
            errors.extend(continuity_decision_errors(continuity_data))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        errors.append(str(exc))
    from follow_ending import validate as validate_follow_ending
    follow_timeline = episode_dir / "public/cue.json"
    if follow_timeline.is_file():
        try:
            follow_data = json.loads(follow_timeline.read_text(encoding="utf-8"))
            errors.extend(validate_follow_ending(follow_data, episode_dir))
            from account_motion import validate as validate_account_motion
            errors.extend(validate_account_motion(follow_data, vars(content), episode_dir))
            from x_source_framing import errors as x_framing_errors, motion_errors as x_motion_errors, subject_push_required
            errors.extend(x_framing_errors(episode_dir, follow_data, vars(content)))
            errors.extend(x_motion_errors(follow_data, check_subject_push=subject_push_required(episode_dir)))
            from webpage_recording import timeline_errors as webpage_recording_errors
            errors.extend(webpage_recording_errors(episode_dir, follow_data))
            from glyph_measurement import timeline_errors as text_geometry_errors
            errors.extend(text_geometry_errors(episode_dir, follow_data))
        except (OSError, ValueError, TypeError) as exc:
            errors.append(str(exc))
    title_lines = list(getattr(content, "TITLE_LINES", []))
    if len(title_lines) != 2 or not all(str(value).strip() for value in title_lines):
        errors.append("TITLE_LINES must contain exactly two non-empty lines.")
    elif any(len(str(value).strip()) > 18 for value in title_lines):
        errors.append("Each fixed title line must stay at 18 characters or fewer for the top art layout.")
    font_facts: dict[str, dict[str, Any]] = {}
    for font_name in REQUIRED_EPISODE_FONTS:
        shared_font = PROJECT_DIR / "public" / "fonts" / font_name
        episode_font = episode_dir / "public" / "fonts" / font_name
        if not shared_font.is_file() or shared_font.stat().st_size == 0:
            errors.append(f"Missing shared bundled font: {font_name}")
            continue
        if not episode_font.is_file() or episode_font.stat().st_size == 0:
            errors.append(
                f"Missing episode bundled font: {font_name}. Re-run episode selection to provision fonts."
            )
            continue
        shared_hash = sha256(shared_font)
        episode_hash = sha256(episode_font)
        if episode_hash != shared_hash:
            errors.append(f"Episode bundled font differs from the locked shared font: {font_name}")
        font_facts[font_name] = {
            "bytes": episode_font.stat().st_size,
            "sha256": episode_hash,
        }
    cover_data = require_json(episode_dir / "public" / "cover-data.json", errors)
    from cover_layout import publish_only, validate_cover_layout
    if isinstance(cover_data, dict):
        errors.extend(validate_cover_layout(cover_data, episode_dir.name))
    cover_imagegen = require_json(episode_dir / "public" / "cover-imagegen.json", errors)
    cover_style = str(cover_data.get("coverStyle", "legacy-gpt-image")) if isinstance(cover_data, dict) else ""
    if isinstance(cover_data, dict) and cover_style in {"daily-shared-v1", "account-series-v2"}:
        from account_cover_family import STYLE, validate_account_cover, validate_logo_resolution
        errors.extend(validate_account_cover(cover_data, "topic", episode_dir.name))
        for key in (("titleLine1", "titleLine2") if cover_style == STYLE else ("brand", "titleLine1", "titleLine2")):
            if not str(cover_data.get(key, "")).strip():
                errors.append(f"Cover data is missing {key}.")
        for key in ("titleLine1", "titleLine2"):
            value = str(cover_data.get(key, "")).strip()
            if value and cover_text_units(value) > 10.2:
                errors.append(f"Cover {key} is too long for two-line large type; shorten the cover copy.")
        overview = str(cover_data.get("overview", "")).strip()
        if cover_style == "daily-shared-v1" and not overview:
            errors.append("Cover data must include a short overview.")
        elif len(overview) > 10:
            errors.append("Cover overview must be 10 characters or fewer.")
        if cover_data.get("coverBase") != "single-topic-indigo":
            errors.append("Single-topic covers must use the distinct single-topic-indigo base.")
        icons = cover_data.get("icons", [])
        if not isinstance(icons, list) or not 1 <= len(icons) <= 2:
            errors.append("Cover icons must list one or two real hotspot images/icons.")
        else:
            for index, icon in enumerate(icons):
                if not isinstance(icon, dict):
                    errors.append(f"Cover icon {index} must be an object.")
                    continue
                asset = str(icon.get("asset", "")).replace("\\", "/")
                relative = Path(asset)
                if not asset or relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "assets":
                    errors.append(f"Cover icon {index} asset must stay under public/assets.")
                elif not (episode_dir / "public" / relative).is_file():
                    errors.append(f"Cover icon {index} asset is missing: {asset}")
                elif cover_style == STYLE:
                    errors.extend(validate_logo_resolution(episode_dir / "public" / relative, len(icons)))
                if not valid_http_url(str(icon.get("sourceUrl", ""))):
                    errors.append(f"Cover icon {index} must record a valid sourceUrl provenance.")
    elif isinstance(cover_data, dict):
        # Historical GPT Image episodes remain valid and are not rewritten.
        for key in ("brand", "eyebrow", "titleLine1", "titleLine2", "subtitle"):
            if not str(cover_data.get(key, "")).strip():
                errors.append(f"Cover data is missing {key}.")
        overview = str(cover_data.get("overview", "")).strip()
        if not overview:
            errors.append("Cover data must include a short overview.")
        elif len(overview) > 10:
            errors.append("Cover overview must be 10 characters or fewer.")
        for key in ("landscapeAsset", "portraitAsset"):
            relative = Path(str(cover_data.get(key, "")))
            if not relative.parts or relative.is_absolute() or ".." in relative.parts:
                errors.append(f"Cover {key} must be a safe local public asset path.")
            elif not (episode_dir / "public" / relative).is_file():
                errors.append(f"Missing generated cover base asset: {relative.as_posix()}")
        icon_relative = Path(str(cover_data.get("iconAsset", "")))
        if not icon_relative.parts or icon_relative.is_absolute() or ".." in icon_relative.parts:
            errors.append("Cover iconAsset must be a safe local public asset path.")
        elif not (episode_dir / "public" / icon_relative).is_file():
            errors.append("Cover must include a real local hotspot icon asset.")
        if not str(cover_data.get("iconSourceId", "")).strip():
            errors.append("Cover icon must record iconSourceId.")
        if not valid_http_url(str(cover_data.get("iconSourceUrl", ""))):
            errors.append("Cover icon must record a valid iconSourceUrl.")
    if isinstance(cover_imagegen, dict) and cover_style in {"daily-shared-v1", "account-series-v2"}:
        if cover_style == "account-series-v2" and cover_imagegen.get("coverStyle") != cover_style:
            errors.append("Cover manifest must be registered for the current account-series-v2 layout.")
        if cover_imagegen.get("status") != "passed":
            errors.append("Cover icon manifest is not passed.")
        if cover_imagegen.get("mode") != "daily-shared-base":
            errors.append("Cover icon manifest must use the daily-shared-base mode.")
        if cover_imagegen.get("generator") != "Remotion":
            errors.append("Shared cover bases must be rendered by Remotion.")
        if cover_imagegen.get("execution") != "native-cover-layout":
            errors.append("Shared cover base must use the native-cover-layout execution path.")
        if cover_imagegen.get("baseStyle") != "single-topic-indigo" or cover_imagegen.get("baseColor") != "#0d1631":
            errors.append("Cover manifest base does not match the distinct single-topic-indigo base.")
        manifest_icons = cover_imagegen.get("icons", [])
        data_icons = cover_data.get("icons", []) if isinstance(cover_data, dict) else []
        if not isinstance(manifest_icons, list) or len(manifest_icons) != len(data_icons):
            errors.append("Cover icon manifest must list exactly the icons used by cover-data.json.")
        else:
            for index, (record, icon) in enumerate(zip(manifest_icons, data_icons)):
                if not isinstance(record, dict) or not isinstance(icon, dict):
                    errors.append(f"Cover icon manifest entry {index} is invalid.")
                    continue
                asset = str(record.get("asset", ""))
                path = episode_dir / "public" / asset
                if record.get("provenanceStatus") != "verified":
                    errors.append(f"Cover icon manifest entry {index} is not verified.")
                if asset != str(icon.get("asset", "")):
                    errors.append(f"Cover icon manifest asset {index} does not match cover-data.json.")
                if not path.is_file():
                    errors.append(f"Cover icon manifest asset is missing: {asset}")
                elif str(record.get("sha256", "")).upper() != sha256(path):
                    errors.append(f"Cover icon SHA256 mismatch: {asset}")
                if str(record.get("sourceUrl", "")) != str(icon.get("sourceUrl", "")):
                    errors.append(f"Cover icon sourceUrl {index} does not match cover-data.json.")
                if cover_style == "account-series-v2" and (record.get("assetKind") != "official-logo" or record.get("assetKind") != icon.get("assetKind")):
                    errors.append(f"Cover Logo kind {index} must match the official-logo registration.")
    elif isinstance(cover_imagegen, dict):
        if cover_imagegen.get("status") != "passed":
            errors.append("Cover imagegen manifest is not passed.")
        if cover_imagegen.get("generator") != "GPT Image":
            errors.append("Cover bases must be generated with GPT Image.")
        if cover_imagegen.get("execution") != "built-in-imagegen":
            errors.append("Cover imagegen must use the built-in ImageGen execution path.")
        if cover_imagegen.get("noText") is not True:
            errors.append("GPT Image cover bases must be generated without in-image text.")
        for key in ("landscape", "portrait"):
            record = cover_imagegen.get(key, {})
            if not isinstance(record, dict):
                errors.append(f"Cover imagegen manifest is missing {key} record.")
                continue
            asset = str(record.get("asset", ""))
            relative_asset = Path(asset)
            if relative_asset.is_absolute() or ".." in relative_asset.parts or not relative_asset.parts or relative_asset.parts[0] != "assets":
                errors.append(f"Cover imagegen {key} asset must stay under public/assets: {asset}")
                continue
            path = episode_dir / "public" / asset
            if asset != str(cover_data.get(f"{key}Asset", "")):
                errors.append(f"Cover imagegen {key} asset does not match cover-data.json.")
            if not path.is_file():
                errors.append(f"Cover imagegen {key} asset is missing: {asset}")
            elif str(record.get("sha256", "")).upper() != sha256(path):
                errors.append(f"Cover imagegen SHA256 mismatch: {asset}")
            if len(str(record.get("prompt", "")).strip()) < 40:
                errors.append(f"Cover imagegen {key} prompt is missing or too short.")
        icon_record = cover_imagegen.get("icon", {})
        if not isinstance(icon_record, dict) or icon_record.get("provenanceStatus") != "verified":
            errors.append("Cover hotspot icon provenance is not verified.")
        else:
            icon_asset = str(icon_record.get("asset", ""))
            icon_relative = Path(icon_asset)
            icon_path = episode_dir / "public" / icon_asset
            if icon_relative.is_absolute() or ".." in icon_relative.parts or not icon_relative.parts or icon_relative.parts[0] != "assets":
                errors.append(f"Cover icon asset must stay under public/assets: {icon_asset}")
            if icon_asset != str(cover_data.get("iconAsset", "")):
                errors.append("Cover imagegen icon asset does not match cover-data.json.")
            if not icon_path.is_file():
                errors.append(f"Cover icon asset is missing: {icon_asset}")
            elif str(icon_record.get("sha256", "")).upper() != sha256(icon_path):
                errors.append(f"Cover icon SHA256 mismatch: {icon_asset}")
            if str(icon_record.get("sourceId", "")) != str(cover_data.get("iconSourceId", "")):
                errors.append("Cover icon sourceId does not match cover-data.json.")
            if str(icon_record.get("sourceUrl", "")) != str(cover_data.get("iconSourceUrl", "")):
                errors.append("Cover icon sourceUrl does not match cover-data.json.")
    backgrounds_path = PROJECT_DIR / "src" / "backgrounds.json"
    if backgrounds_path.is_file():
        try:
            background_library = read_json(backgrounds_path)
        except (json.JSONDecodeError, OSError):
            background_library = {}
        allowed_backgrounds = {
            str(item.get("id", ""))
            for item in background_library.get("variants", [])
            if isinstance(item, dict)
        }
        topic_config = getattr(content, "TOPIC", {})
        visual_plan = topic_config.get("visualPlan", {}) if isinstance(topic_config, dict) else {}
        background_id = str(visual_plan.get("backgroundId", "")).strip()
        if not background_id:
            background_id = str(background_library.get("defaultBackgroundId", "")).strip()
        facts["backgroundId"] = background_id
        if not allowed_backgrounds:
            errors.append("src/backgrounds.json lists no background variants.")
        elif background_id not in allowed_backgrounds:
            errors.append(f"TOPIC.visualPlan.backgroundId is not in the background library: {background_id}")
    else:
        errors.append("Missing src/backgrounds.json background library.")
    compliance_warnings: list[str] = []
    publish_fields = ("DOUYIN_COPY",) if isinstance(cover_data, dict) and publish_only(cover_data) else ("DOUYIN_COPY", "WECHAT_VIDEO_COPY")
    for label in publish_fields:
        publish_text = str(getattr(content, label, ""))
        for term in PRIVATE_TRAFFIC_TERMS:
            if term in publish_text:
                errors.append(f"{label} contains private-traffic wording: {term}")
        for term in ABSOLUTE_TERMS:
            if term in publish_text:
                compliance_warnings.append(f"{label} uses an absolute claim: {term}")
    facts["complianceWarnings"] = compliance_warnings
    topic_errors, topic_facts = validate_topic_selection(episode_dir, content)
    narration_errors, narration_facts = review_episode(episode_dir)
    evidence_errors, evidence_facts = validate_evidence(episode_dir)
    voice_errors, voice_facts = validate_voice_and_timeline(episode_dir, content)
    derived_errors, derived_facts = validate_derived_content(episode_dir, content)
    title_errors, title_facts = validate_title_candidates(episode_dir, content)
    errors.extend(topic_errors + narration_errors + evidence_errors + voice_errors + derived_errors + title_errors)
    facts.update({
        "topicSelection": topic_facts,
        "narration": narration_facts,
        "evidence": evidence_facts,
        "voiceAndTimeline": voice_facts,
        "derivedContent": derived_facts,
        "titleCandidates": title_facts,
        "bundledFonts": font_facts,
    })
    return errors, facts


def find_ffprobe() -> Path | None:
    configured = __import__("os").environ.get("AI_FFPROBE")
    if configured and Path(configured).is_file():
        return Path(configured)
    candidates = list((PROJECT_DIR / "node_modules" / ".pnpm").glob("@remotion+compositor-win32-x64-msvc@*/node_modules/@remotion/compositor-win32-x64-msvc/ffprobe.exe"))
    if candidates:
        return candidates[0]
    value = shutil.which("ffprobe") or shutil.which("ffprobe.exe")
    return Path(value) if value else None


def find_ffmpeg() -> Path | None:
    configured = __import__("os").environ.get("AI_FFMPEG")
    if configured and Path(configured).is_file():
        return Path(configured)
    candidates = list((PROJECT_DIR / "node_modules" / ".pnpm").glob("@remotion+compositor-win32-x64-msvc@*/node_modules/@remotion/compositor-win32-x64-msvc/ffmpeg.exe"))
    if candidates:
        return candidates[0]
    value = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
    return Path(value) if value else None


def original_audio_exempt_windows(
    regions: list[dict[str, Any]], sentences: list[dict[str, Any]]
) -> list[tuple[float, float]]:
    """Only source-owned time is exempt. Adjacent narration/seams stay checked."""
    from audio_regions import merged_windows
    return merged_windows([(r['startMs'],r['endMs']) for r in regions])


def narration_pause_exceeds_ceiling(duration_ms):
    return duration_ms > NATURAL_PAUSE_CEILING_MS + SILENCE_TIMESTAMP_RESOLUTION_MS


def scan_final_media(path: Path, exempt_windows: list[tuple[float, float]] | None = None) -> dict[str, Any]:
    exempt_windows = exempt_windows or []
    binary = find_ffmpeg()
    if binary is None:
        raise RuntimeError("ffmpeg is unavailable")
    # Decode every frame once and stream tiny PNGs through memory. Remotion's bundled
    # ffmpeg has image2pipe but no rawvideo muxer, so this avoids thousands of temp files.
    black_flags: list[bool] = []
    process = subprocess.Popen(
        [
            str(binary), "-v", "error", "-i", str(path),
            "-vf", "scale=54:96", "-an", "-f", "image2pipe",
            "-vcodec", "png", "-compression_level", "1", "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    png_signature = b"\x89PNG\r\n\x1a\n"

    def read_exact(size: int) -> bytes:
        chunks: list[bytes] = []
        remaining = size
        while remaining:
            chunk = process.stdout.read(remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    from PIL import Image

    while True:
        signature = read_exact(8)
        if not signature:
            break
        if signature != png_signature:
            process.kill()
            raise RuntimeError("final frame scan received an invalid PNG stream")
        encoded = bytearray(signature)
        while True:
            header = read_exact(8)
            if len(header) != 8:
                process.kill()
                raise RuntimeError("final frame scan received a partial PNG header")
            length = int.from_bytes(header[:4], "big")
            body = read_exact(length + 4)
            if len(body) != length + 4:
                process.kill()
                raise RuntimeError("final frame scan received a partial PNG chunk")
            encoded.extend(header)
            encoded.extend(body)
            if header[4:8] == b"IEND":
                break
        with Image.open(io.BytesIO(encoded)) as image:
            grayscale = image.convert("L")
            pixels = list(grayscale.getdata())
        dark_ratio = sum(value <= 5 for value in pixels) / len(pixels)
        black_flags.append(dark_ratio >= 0.98)
    stderr = process.stderr.read() if process.stderr is not None else b""
    if process.wait() != 0:
        raise subprocess.CalledProcessError(process.returncode, process.args, stderr=stderr)
    if not black_flags:
        raise RuntimeError("final frame scan decoded no video frames")

    black_events = 0
    run_length = 0
    def inside_declared_tail(index: int) -> bool:
        # A declared closing card is an intentional black field, not a decode defect.
        milliseconds = index * 1000 / 30
        return any(start <= milliseconds < end for start, end in exempt_windows)
    for index, is_black in enumerate(black_flags + [False]):
        if is_black and not inside_declared_tail(index):
            run_length += 1
        else:
            if run_length >= 3:  # 0.10 seconds at the locked 30fps output.
                black_events += 1
            run_length = 0

    silence_result = subprocess.run(
        [
            str(binary),
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "silencedetect=noise=-45dB:d=0.35",
            "-vn",
            "-c:a",
            "pcm_s16le",
            "-f",
            "null",
            __import__("os").devnull,
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    silence_pairs = re.findall(
        r"silence_start:\s*([0-9.]+).*?silence_end:\s*([0-9.]+)",
        silence_result.stderr,
        flags=re.DOTALL,
    )
    # Keep the spans, not just the lengths: silence is only excused when it really
    # falls inside a declared insert window, and a span that merely touches the
    # window edge is still measured.
    silence_spans = [
        {"startMs": round(float(start) * 1000), "endMs": round(float(end) * 1000)}
        for start, end in silence_pairs
    ]
    def span_ms(span: dict[str, Any]) -> int:
        return int(span["endMs"]) - int(span["startMs"])
    from audio_regions import split_silences
    narration_spans, declared_spans = split_silences(silence_spans, exempt_windows)
    return {
        "framesScanned": len(black_flags),
        "blackFrameEvents": black_events,
        "abnormalSilenceEvents": len(silence_spans),
        "longestSilenceMs": max((span_ms(span) for span in silence_spans), default=0),
        "narrationSilenceEvents": len(narration_spans),
        "narrationSilenceSpans": narration_spans,
        "declaredOriginalAudioSilenceSpans": declared_spans,
        "longestNarrationSilenceMs": max(
            (math.ceil(span["unexcusedMs"]) for span in narration_spans), default=0
        ),
        "declaredOriginalAudioSilenceEvents": len(declared_spans),
        "declaredOriginalAudioWindows": [
            {"startMs": start, "endMs": end} for start, end in exempt_windows
        ],
        "blackDetect": "all frames streamed as 54x96 in-memory PNG; d=3 frames,pic_th=0.98,pix_th=0.02",
        "silenceDetect": "noise=-45dB,d=0.35",
        "silenceFailAboveMs": NATURAL_PAUSE_CEILING_MS,
        "silenceTimestampResolutionMs": SILENCE_TIMESTAMP_RESOLUTION_MS,
    }


def probe(path: Path) -> dict[str, Any]:
    binary = find_ffprobe()
    if binary is None:
        raise RuntimeError("ffprobe is unavailable")
    result = subprocess.run(
        [str(binary), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return json.loads(result.stdout)


def validate_final(episode_dir: Path) -> tuple[list[str], dict[str, Any]]:
    from workflow_integrity import episode_issues
    if integrity := episode_issues(episode_dir):
        return integrity, {}
    errors, facts = validate_pre_render(episode_dir)
    content = load_content(episode_dir / "script" / "content.py")
    compact = episode_dir.name.replace("-", "")
    video = episode_dir / "output" / f"final-ai-topic-{compact}.mp4"
    if not video.is_file() or video.stat().st_size == 0:
        errors.append(f"Missing final deliverable: {video.name}")
    from topic_soundtrack import enabled as soundtrack_enabled
    if soundtrack_enabled(vars(content)) and video.is_file():
        from finalize_topic_audio import validate_receipt
        from release_binding import audio_sync_path
        errors.extend(validate_receipt(video, episode_dir, receipt=audio_sync_path(episode_dir, video)))
    if video.is_file():
        from mobile_framing import rendered_errors
        errors.extend(rendered_errors(PROJECT_DIR, episode_dir, vars(content), video))
        try:
            metadata = probe(video)
            streams = metadata.get("streams", [])
            video_streams = [stream for stream in streams if stream.get("codec_type") == "video"]
            audio_streams = [stream for stream in streams if stream.get("codec_type") == "audio"]
            if not video_streams:
                errors.append("Final MP4 has no video stream.")
            else:
                stream = video_streams[0]
                if int(stream.get("width", 0)) != 1080 or int(stream.get("height", 0)) != 1920:
                    errors.append("Final MP4 must be 1080x1920.")
                rate = str(stream.get("avg_frame_rate", "0/1"))
                numerator, denominator = (float(value) for value in rate.split("/", 1))
                fps = numerator / denominator if denominator else 0
                if abs(fps - 30) > 0.05:
                    errors.append("Final MP4 must be 30fps.")
            if not audio_streams:
                errors.append("Final MP4 has no audio stream.")
            duration_ms = round(float(metadata.get("format", {}).get("duration", 0)) * 1000)
            expected = int(facts.get("voiceAndTimeline", {}).get("programDurationMs", facts.get("voiceAndTimeline", {}).get("audioDurationMs", 0)))
            if expected and abs(duration_ms - expected) > 500:
                errors.append("Final MP4 duration does not match the final voiceover.")
            facts["finalMedia"] = {"durationMs": duration_ms, "streams": len(streams)}
        except (RuntimeError, subprocess.CalledProcessError, ValueError, json.JSONDecodeError) as error:
            errors.append(f"Could not inspect final MP4: {error}")
        try:
            # Reuse the hash-bound declaration loader so the final MP4 can never
            # excuse silence that the audio QA did not already accept.
            from audio_quality import load_declared_original_audio
            audio_asset = episode_dir / "public" / str(
                getattr(content, "AUDIO_FILE", "voiceover/final_voice.mp3")
            )
            regions, region_errors = load_declared_original_audio(episode_dir, audio_asset)
            errors.extend(region_errors)
            boundary_file = episode_dir / "public" / str(
                getattr(content, "BOUNDARY_FILE", "voiceover/final_voice-boundaries.json")
            )
            sentence_spans: list[dict[str, Any]] = []
            if boundary_file.is_file():
                boundary_payload = json.loads(boundary_file.read_text(encoding="utf-8"))
                sentence_spans = list(boundary_payload.get("sentences") or [])
            timeline = json.loads((episode_dir/'public/cue.json').read_text(encoding='utf-8'))
            from source_inserts import validate_program
            if timeline.get('sourceInserts'):
                program_errors = validate_program(episode_dir, timeline,
                    json.loads((episode_dir/'public/captions.json').read_text(encoding='utf-8')))
                errors.extend(program_errors)
                regions = timeline['sourceInserts'] if not program_errors else []
            windows = original_audio_exempt_windows(regions, sentence_spans)
            from follow_ending import tail_windows
            windows.extend(tail_windows(timeline, episode_dir))
            windows.sort()
            media_scan = scan_final_media(video, windows)
            facts["finalMediaScan"] = media_scan
            if int(media_scan.get("blackFrameEvents", 0)) > 0:
                errors.append("Final MP4 contains a detected black-frame interval.")
            longest_silence = int(media_scan.get("longestNarrationSilenceMs", 0) or 0)
            if narration_pause_exceeds_ceiling(longest_silence):
                errors.append(
                    f"Final MP4 contains a {longest_silence}ms silent span outside declared "
                    f"original-audio regions, above the {NATURAL_PAUSE_CEILING_MS}ms ceiling "
                    "for natural sentence pauses."
                )
        except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
            errors.append(f"Could not scan final MP4: {error}")
    import media_review
    if media_review.enabled(episode_dir, vars(content)):
        media = media_review.review_status(episode_dir, vars(content))
        facts['mediaReview'] = media
        if media['errors']:
            errors.extend(media['errors'])
            errors.append(f'按 {media_review.GUIDE} 核实当前文件，运行 pnpm review:prepare --date {episode_dir.name}。')
    visual_review = require_json(episode_dir / "qa" / "visual_review.json", errors)
    if visual_review:
        visual_content = load_content(episode_dir / "script" / "content.py")
        sequence_mode = (getattr(visual_content, 'FINAL_VISUAL_REVIEW_POLICY', '') == 'playback-or-sequence-v1'
                         and visual_review.get('reviewMode') == 'frame-sequence')
        if visual_review.get('status') != 'passed':
            errors.append('Final visual review has not passed.')
        if sequence_mode and video.is_file():
            from final_visual_sequence import validate_sequence
            timeline = json.loads((episode_dir/'public/cue.json').read_text(encoding='utf-8'))
            captions = json.loads((episode_dir/'public/captions.json').read_text(encoding='utf-8'))
            if isinstance(captions, dict): captions = captions['captions']
            errors.extend(validate_sequence(episode_dir, video, visual_review, timeline, captions))
        elif visual_review.get('fullWatchCompleted') is not True:
            errors.append('Final visual/full-watch review has not passed.')
    if visual_review:
        reviewed = visual_review.get('reviewedVideo') or {}
        if video.is_file() and str(reviewed.get('sha256','')).upper() != sha256(video):
            errors.append('Visual review is not bound to the current MP4 hash; inspect the current render and record its actual hash.')
        policy_version = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0))
        if policy_version >= 4:
            required_visual_checks = REQUIRED_RICH_MEDIA_VISUAL_CHECKS
            if getattr(content, 'READING_DIRECTOR_VERSION', None) == 1:
                required_visual_checks = tuple('continuousMotionReviewed' if k=='videoUsageRestrained' else k
                                               for k in required_visual_checks)
        elif policy_version >= 3:
            required_visual_checks = REQUIRED_LEAN_VISUAL_CHECKS
        else:
            required_visual_checks = REQUIRED_FINAL_VISUAL_CHECKS
            if policy_version >= 2:
                required_visual_checks += REQUIRED_EVIDENCE_POLICY_V2_VISUAL_CHECKS
        if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5:
            if getattr(content,'TOPIC',{}).get('visualPlan',{}).get('presentationVersion',1)>=2:
                required_visual_checks += ('topicHeadlineClear','inImageChineseOnly','motionAndVideoMatchNarration')
            else:required_visual_checks += ("keyPointsReadableAndWithinBounds",)
        checks = visual_review.get("checks", {})
        from visual_direction_policy import editorial_views
        if editorial_views(getattr(content, 'TOPIC', {})):
            required_visual_checks += ('compositionAndReadingFlowReviewed',)
            if (not isinstance(checks, dict) or checks.get('compositionAndReadingFlowReviewed') is not True
                    or not isinstance(visual_review.get('notes'), str) or not visual_review['notes'].strip()):
                errors.append('Review the final framing and reading flow. In visual_review.notes, cite concrete shots or times and what the phone-sized viewer can see, including any corrected crops.')
        from x_source_framing import required as current_visual_policy
        if current_visual_policy(episode_dir, vars(content)):
            required_visual_checks += ('mobileViewportSafe',)
            if not isinstance(checks, dict) or checks.get('mobileViewportSafe') is not True:
                errors.append('Review the current video in the tall-phone viewport and check the title, subtitles and complete evidence under the feed controls.')
        from account_motion import editorial_motion
        cue_file = episode_dir / 'public/cue.json'
        if editorial_motion(episode_dir) and cue_file.is_file():
            current = json.loads(cue_file.read_text(encoding='utf-8-sig'))
            visual_media = [shot.get('media') or {} for shot in current.get('visualShots', [])]
            if (any(m.get('textSelection') or m.get('callouts') or m.get('readFocus') for m in visual_media) or
                    (current.get('accountMotionPolicy') or {}).get('focusTransitions')):
                required_visual_checks += ('completeFocusText',)
                if not isinstance(checks,dict) or checks.get('completeFocusText') is not True:
                    errors.append('Inspect the complete highlighted/circled text and source-focus crop at the settled frames, then record completeFocusText.')
        if not isinstance(checks, dict) or any(checks.get(key) is not True for key in required_visual_checks):
            errors.append("Final visual review is missing a required visual check.")
        frames = visual_review.get("representativeFramesChecked", [])
        minimum_frames = 3 if policy_version >= 3 else 15
        if not isinstance(frames, list) or len(frames) < minimum_frames:
            errors.append(
                "Final visual review must include at least start/middle/end frames."
                if policy_version >= 3
                else "Final visual review must include start/end plus every cue midpoint."
            )
    from cover_layout import validate_cover_outputs
    cover_output_errors, cover_output_facts = validate_cover_outputs(episode_dir)
    errors.extend(cover_output_errors)
    facts['coverOutputs'] = cover_output_facts
    from release_binding import final_bindings
    facts['artifactBindings'] = final_bindings(episode_dir)
    return errors, facts


def write_report(episode_dir: Path, stage: str, status: str, errors: list[str], facts: dict[str, Any]) -> Path:
    output = episode_dir / "qa" / f"release-{stage}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps({"version": 1, "stage": stage, "status": status, "checkedAt": datetime.now().astimezone().isoformat(), "errors": errors, "facts": facts}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--stage", choices=("pre-render", "final"), required=True)
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    errors, facts = validate_pre_render(episode_dir) if args.stage == "pre-render" else validate_final(episode_dir)
    status = "failed" if errors else "passed"
    report = write_report(episode_dir, args.stage, status, errors, facts)
    print(json.dumps({"status": status, "stage": args.stage, "report": str(report), "errors": errors}, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
