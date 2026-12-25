from __future__ import annotations
from caption_layout import validate as validate_caption_layout, same_text
from caption_format import format_caption_text, default_caption_numeric_style
from daily_layout import profile_name, geometry, LANDSCAPE, validate_timeline_layout

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from user_x_materials import is_user_x_source, attachment_url_matches

from episode_paths import PROJECT_DIR, validate_date
from process_voiceover import find_binary
from caption_format import (
    CAPTION_NUMERIC_POLICY_START_DATE,
    CAPTION_NUMERIC_STYLES,
    caption_numeric_mismatch,
    default_caption_numeric_style,
)
from validate_evidence_assets import image_dimensions, validate_episode as validate_evidence
from validate_daily_design import POLICY_START_DATE as DAILY_DESIGN_START_DATE, text_units, validate_daily_board, validate_heya_record
from validate_visual_draft_review import validate_review as validate_visual_draft_review
from narration_review import check_narration
from narration_approval import check_narration_approval, user_intro_override_valid
from voice_naturalness import check_reference_binding, check_episode_naturalness, check_raw_duration, POLICY_START_DATE as VOICE_NATURALNESS_START_DATE
from voice_naturalness import check_seed_binding, seed_policy, chunk_seed
from voice_review import check_full_listen_review, review_policy, OBJECTIVE_REVIEW_START_DATE
from review_editorial_quality import (
    EDITORIAL_REVIEW_POLICY_START_DATE,
    check_editorial_quality,
)
from sync_ai_news_skills import pairs as ai_news_skill_pairs
from validate_topic_selection import (
    TOPIC_SELECTION_POLICY_START_DATE,
    check_topic_selection,
)


VISUAL_TYPES = {"intro", "cards", "process", "metric", "comparison", "quote", "outro"}
# 自 2026-09-06 起日报定位“最刺激”：发布标题允许情绪词与黑鸦式结构，
# 情绪必须锚定已核验数字/事件（由文案审查与发布人阅读把关，门禁不再设禁词表）。
COPY_TITLE_MAX_CHARS = 55
# 自 2026-09-06 起新期次取消冷上下文复核：当前制作 AI 同上下文完整播放一次
# 并检查首/中/尾三帧，结果写入 qa/visual_review.json；此前已用冷复核的期次
# 保持原报告有效，不追溯重审。
SAME_CONTEXT_VISUAL_REVIEW_START_DATE = "2026-09-06"
REQUIRED_SAME_CONTEXT_VISUAL_CHECKS = (
    "titleReadable",
    "evidenceMatchesNarration",
    "captionsReadable",
    "translationsUsedWhenAvailable",
    "mediaReadableAndCentered",
    "noBadCropOrBlankSpace",
    "focusMarksAccurate",
    "noBlackFramesOrOverlaps",
)
DISPLAY_TEXT_FIELDS = {
    "label",
    "keyword",
    "headlineLines",
    "points",
    "quote",
    "notice",
    "sceneTitle",
    "sceneHeadlineLines",
    "sceneKeyword",
    "sceneNotice",
    "topicShort",
    "topicBlurb",
    "title",
    "body",
}
BANNED_DISPLAY_TERMS = (
    "证据 A",
    "证据A",
    "证据 B",
    "证据B",
    "证据 C",
    "证据C",
    "可信度 A",
    "可信度A",
    "可信度 B",
    "可信度B",
    "可信度 C",
    "可信度C",
    "source_id",
    "关键来源",
    "随旁白出现",
    "中文翻译：",
    "字幕 · 实际配音时间轴",
    "实际配音时间轴",
    "translationMode",
    "captureMethod",
    "captureUrl",
    "sceneKey",
    "sceneBlockIndex",
    "evidenceRequired",
    "待 Codex 代理复核",
    "内部编号",
    "核验记录",
    "千问",
    "千 问",
)
BANNED_RENDER_LITERALS = (
    "字幕 · 实际配音时间轴",
    "实际配音时间轴",
    "关键来源·随旁白出现",
    "关键来源 · 随旁白出现",
)
BANNED_NARRATION_TERMS = (
    "值得注意的是",
    "可以确认的是",
    "官方页面显示",
    "开发工具这边",
    "另一项变化",
    "最后来看",
    "进一步布局",
    "释放出一个信号",
    "释放了一个信号",
    "在开放权重模型这条路上安静了一阵",
    "重新拥抱开源派",
    "千问",
    "千 问",
    "模型页直接",
    "页面上已经",
    "给了直接入口",
    "要说边界",
    "分水岭在这儿",
)
BANNED_STORY_OPENERS = (
    "另一项",
    "另外",
    "与此同时",
    "接下来",
    "最后来看",
    "再来看",
)
# The 2026-09-02 episode used a one-off hot-story exception. Starting with
# the next episode, duration is a hard 150-second ceiling; keep the policy
# date explicit so archived episodes are not retroactively invalidated.
EPISODE_DURATION_POLICY_START_DATE = "2026-09-03"
MAX_EPISODE_DURATION_MS = 150_000


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot parse {path}: {error}") from error


def load_content(path: Path) -> dict[str, Any]:
    namespace: dict[str, Any] = {"__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


CHINESE_NUMERIC_READING = re.compile(
    r"[零〇一二两三四五六七八九十百千万亿点]{2,}"
)


def contains_numeric_reading(value: str) -> bool:
    """Accept Arabic digits or the natural Chinese number reading used by TTS."""

    return any(char.isdigit() for char in value) or bool(
        CHINESE_NUMERIC_READING.search(value)
    )


def validate_local_qwen_icl(
    episode_dir: Path,
    content: dict[str, Any],
    analysis: dict[str, Any],
    tts_manifest: dict[str, Any],
    *,
    require_listening_review: bool = True,
) -> tuple[list[str], dict[str, Any]]:
    """Reject stale, x-vector-only, greedy, or cross-voice local-Qwen artifacts."""

    errors: list[str] = []
    facts: dict[str, Any] = {}
    if str(content.get("VOICE_SOURCE", "")) != "faster-qwen3-tts-local-icl":
        return errors, facts

    marker_path = episode_dir / "data" / "active-voice-variant.json"
    if not marker_path.is_file():
        return [f"Local Qwen ICL requires an active voice marker: {marker_path}"], facts
    try:
        marker = load_json(marker_path)
    except ValueError as error:
        return [str(error)], facts

    variant = str(marker.get("activeVoiceVariant", "")).strip()
    if not variant or any(part in variant for part in ("/", "\\", "..")):
        return [f"Invalid active local-Qwen voice variant: {variant!r}"], facts
    if episode_dir.name >= SAME_CONTEXT_VISUAL_REVIEW_START_DATE and variant != "upset-girl-icl":
        errors.append(
            f"New episodes must use the single locked voice 'upset-girl-icl', not {variant!r}."
        )
    if marker.get("episodeDate") != episode_dir.name:
        errors.append("Active voice marker belongs to a different episode")

    expected_variant_audio = f"voiceover/{variant}/final_voice.mp3"
    if marker.get("variantAudioFile") != expected_variant_audio:
        errors.append(
            f"Active voice marker points to {marker.get('variantAudioFile')!r}, "
            f"expected {expected_variant_audio!r}"
        )

    public_dir = episode_dir / "public"
    data_dir = episode_dir / "data"
    variant_dir = episode_dir / "variants" / variant
    pairs = [
        (public_dir / "voiceover" / "final_voice.mp3", public_dir / expected_variant_audio),
        (public_dir / "captions.json", public_dir / f"captions-{variant}.json"),
        (public_dir / "cue.json", public_dir / f"cue-{variant}.json"),
        (public_dir / "sources.json", public_dir / f"sources-{variant}.json"),
        (data_dir / "audio_analysis.json", variant_dir / "audio_analysis.json"),
    ]
    for canonical, selected in pairs:
        if not canonical.is_file() or not selected.is_file():
            errors.append(f"Active voice artifact pair is incomplete: {canonical} / {selected}")
            continue
        if sha256_file(canonical) != sha256_file(selected):
            errors.append(
                f"Canonical artifact {canonical.name} does not match active voice {variant}"
            )

    voice_source = str(analysis.get("voiceSource", ""))
    voice_version = str(analysis.get("voiceVersion", ""))
    audio_file = str(analysis.get("audioFile", "")).replace("\\", "/")
    if voice_source != "faster-qwen3-tts-local-icl":
        errors.append(f"audio_analysis voiceSource is not local full ICL: {voice_source!r}")
    if "full-icl" not in voice_version.lower():
        errors.append(f"audio_analysis voiceVersion does not identify full ICL: {voice_version!r}")
    if audio_file != expected_variant_audio:
        errors.append(
            f"audio_analysis audioFile {audio_file!r} does not match active voice {variant!r}"
        )
    if str(tts_manifest.get("voiceSource", "")) != "faster-qwen3-tts-local-icl":
        errors.append("TTS chunk manifest is not marked as local Qwen full ICL")

    raw_dir = episode_dir / "input" / f"raw_voice_chunks-{variant}-icl"
    generation_path = raw_dir / "qwen-generation.json"
    if not generation_path.is_file():
        errors.append(f"Missing local-Qwen generation manifest: {generation_path}")
        return errors, facts
    try:
        generation = load_json(generation_path)
    except ValueError as error:
        errors.append(str(error))
        return errors, facts

    reference_text = str(generation.get("referenceText", "")).strip()
    errors.extend(check_reference_binding(content, episode_dir.name, generation))
    errors.extend(check_seed_binding(content, episode_dir.name, generation))
    reference_text_file_raw = generation.get("referenceTextFile")
    reference_audio_raw = generation.get("referenceAudio")
    model_raw = generation.get("model")
    if generation.get("xvecOnly") is not False:
        errors.append("Local Qwen delivery must use full ICL; xvecOnly must be false")
    if generation.get("greedy") is not False or generation.get("doSample") is not True:
        errors.append("Local Qwen delivery must use controlled sampling, not greedy decoding")
    if not reference_text:
        errors.append("Local Qwen generation manifest has no exact reference transcript")

    reference_text_file = Path(str(reference_text_file_raw)) if reference_text_file_raw else None
    if reference_text_file is None or not reference_text_file.is_file():
        errors.append(f"Reference transcript file is missing: {reference_text_file_raw!r}")
    else:
        actual_reference_text = reference_text_file.read_text(encoding="utf-8").strip()
        if actual_reference_text != reference_text:
            errors.append("Reference transcript file does not exactly match qwen-generation.json")

    reference_audio = Path(str(reference_audio_raw)) if reference_audio_raw else None
    if reference_audio is None or not reference_audio.is_file() or reference_audio.stat().st_size == 0:
        errors.append(f"Reference audio is missing or empty: {reference_audio_raw!r}")
    model_path = Path(str(model_raw)) if model_raw else None
    if model_path is None or not model_path.is_dir():
        errors.append(f"Local Qwen model directory is missing: {model_raw!r}")

    strict_v2 = int(content.get("NARRATION_REVIEW_VERSION", 1)) >= 2

    try:
        temperature = float(generation.get("temperature", 0))
        top_k = int(generation.get("topK", 0))
        repetition_penalty = float(generation.get("repetitionPenalty", 0))
        if temperature <= 0 or top_k <= 0 or repetition_penalty <= 0:
            errors.append("Local Qwen sampling parameters are invalid")
    except (TypeError, ValueError):
        errors.append("Local Qwen sampling parameters are missing or invalid")

    if strict_v2 and int(generation.get("version", 0)) < 2:
        errors.append("Local Qwen generation manifest predates deterministic per-chunk QA")
    expected_seed_base = int(content.get("TTS_SEED_BASE", 380627))
    expected_seed_overrides = {
        str(chunk_id): int(seed)
        for chunk_id, seed in content.get("TTS_SEED_OVERRIDES", {}).items()
    }
    if strict_v2 and generation.get("seedBase") != expected_seed_base:
        errors.append(
            f"Local Qwen seedBase {generation.get('seedBase')!r} does not match "
            f"content.py TTS_SEED_BASE {expected_seed_base}"
        )
    if strict_v2 and generation.get("seedOverrides", {}) != expected_seed_overrides:
        errors.append("Local Qwen per-chunk seed overrides are missing or stale")
    if strict_v2:
        instruct_value = str(content.get("VOICE_INSTRUCT", "")).strip()
        instruct_path = Path(instruct_value)
        if not instruct_path.is_absolute():
            instruct_path = PROJECT_DIR / instruct_path
        expected_instruct = (
            instruct_path.read_text(encoding="utf-8").strip()
            if instruct_path.is_file()
            else instruct_value
        )
        if not instruct_path.is_file():
            errors.append(f"Configured voice instruction file is missing: {instruct_path}")
        if str(generation.get("instruct", "")).strip() != expected_instruct:
            errors.append("Local Qwen generation instruction does not match content.py")
        if generation.get("instructSha256") != sha256_text(expected_instruct):
            errors.append("Local Qwen generation instruction hash is missing or stale")
        if generation.get("referenceTextSha256") != sha256_text(reference_text):
            errors.append("Local Qwen reference-text hash is missing or stale")

    chunks = tts_manifest.get("chunks", []) if isinstance(tts_manifest, dict) else []
    expected_chunk_ids = [str(chunk.get("chunkId", "")) for chunk in chunks if isinstance(chunk, dict)]
    generated_chunk_ids = [str(value) for value in generation.get("generatedChunkIds", [])]
    if sorted(generated_chunk_ids) != sorted(expected_chunk_ids):
        errors.append(
            "Local Qwen generation manifest does not cover every current TTS chunk: "
            f"expected {expected_chunk_ids}, found {generated_chunk_ids}"
        )
    for chunk_id in expected_chunk_ids:
        wav = raw_dir / f"{chunk_id}.wav"
        if not wav.is_file() or wav.stat().st_size == 0:
            errors.append(f"Local Qwen raw chunk is missing or empty: {wav}")

    if strict_v2:
        generation_records = generation.get("chunks", [])
        record_by_id = {
            str(record.get("chunkId")): record
            for record in generation_records
            if isinstance(record, dict) and record.get("chunkId")
        } if isinstance(generation_records, list) else {}
        if sorted(record_by_id) != sorted(expected_chunk_ids):
            errors.append("Local Qwen per-chunk generation records do not cover the current manifest")
        for index, chunk in enumerate(chunks):
            if not isinstance(chunk, dict):
                continue
            chunk_id = str(chunk.get("chunkId", ""))
            record = record_by_id.get(chunk_id, {})
            raw = raw_dir / f"{chunk_id}.wav"
            expected_seed = chunk_seed(expected_seed_base, chunk_id, index, seed_policy(content, episode_dir.name), expected_seed_overrides)
            if record.get("seed") != expected_seed:
                errors.append(f"{chunk_id} has a missing or nondeterministic generation seed")
            if record.get("sentenceIndexes") != chunk.get("sentenceIndexes"):
                errors.append(f"{chunk_id} generation sentence indexes are stale")
            if record.get("chapters") != chunk.get("chapters"):
                errors.append(f"{chunk_id} generation chapter metadata is stale")
            if record.get("textSha256") != sha256_text(str(chunk.get("text", ""))):
                errors.append(f"{chunk_id} generation text hash is stale")
            if raw.is_file() and record.get("outputSha256") != sha256_file(raw):
                errors.append(f"{chunk_id} raw-audio generation hash is stale")
            if raw.is_file() and episode_dir.name >= VOICE_NATURALNESS_START_DATE:
                errors.extend(check_raw_duration(raw, record))

    identity_path = variant_dir / "voice_identity.json"
    identity: dict[str, Any] = {}
    metrics: dict[str, Any] = {}
    if not identity_path.is_file():
        errors.append(
            "Missing local-Qwen voice-identity QA report; generate the representative test "
            f"and run internal identity QA before rendering: {identity_path}"
        )
    else:
        try:
            loaded_identity = load_json(identity_path)
            identity = loaded_identity if isinstance(loaded_identity, dict) else {}
        except ValueError as error:
            errors.append(str(error))
        if identity.get("status") != "passed":
            errors.append("Local-Qwen voice-identity QA report is not passed")
        if identity.get("episodeDate") != episode_dir.name:
            errors.append("Voice-identity QA report belongs to a different episode")
        if identity.get("variant") != variant:
            errors.append("Voice-identity QA report belongs to a different voice variant")
        if identity.get("generationMode") != "full-icl":
            errors.append("Voice-identity QA report is not based on full-ICL generation")

        identity_files = identity.get("files", {}) if isinstance(identity.get("files"), dict) else {}
        file_checks = [
            ("finalAudio", "finalSha256", public_dir / expected_variant_audio),
            ("referenceAudio", "referenceSha256", reference_audio),
        ]
        for path_key, hash_key, expected in file_checks:
            reported_raw = identity_files.get(path_key)
            reported = Path(str(reported_raw)) if reported_raw else None
            if expected is None or reported is None or not reported.is_file():
                errors.append(f"Voice-identity QA is missing {path_key}")
                continue
            if reported.resolve() != expected.resolve():
                errors.append(
                    f"Voice-identity QA {path_key} does not match active voice artifacts"
                )
            reported_hash = str(identity_files.get(hash_key, ""))
            if not reported_hash or sha256_file(expected) != reported_hash:
                errors.append(f"Voice-identity QA {hash_key} is stale or mismatched")

        negative_raw = identity_files.get("negativeReferenceAudio")
        negative_reference = Path(str(negative_raw)) if negative_raw else None
        if (
            negative_reference is None
            or not negative_reference.is_file()
            or negative_reference.stat().st_size == 0
        ):
            errors.append("Voice-identity QA comparison-voice reference is missing or empty")
        else:
            negative_hash = str(identity_files.get("negativeReferenceSha256", ""))
            if not negative_hash or sha256_file(negative_reference) != negative_hash:
                errors.append("Voice-identity QA comparison-voice hash is stale or mismatched")
            if reference_audio is not None and negative_reference.resolve() == reference_audio.resolve():
                errors.append("Voice-identity QA comparison voice cannot equal the active reference")

        audition_raw = identity_files.get("auditionAudio")
        audition = Path(str(audition_raw)) if audition_raw else None
        if audition is None or not audition.is_file() or audition.stat().st_size == 0:
            errors.append("Voice-identity QA audition audio is missing or empty")
        else:
            audition_hash = str(identity_files.get("auditionSha256", ""))
            if not audition_hash or sha256_file(audition) != audition_hash:
                errors.append("Voice-identity QA audition hash is stale or mismatched")
            audition_metadata_path = Path(str(audition) + ".json")
            if not audition_metadata_path.is_file():
                errors.append(f"Voice audition metadata is missing: {audition_metadata_path}")
            else:
                try:
                    audition_metadata = load_json(audition_metadata_path)
                except ValueError as error:
                    errors.append(str(error))
                    audition_metadata = {}
                errors.extend(check_reference_binding(content, episode_dir.name, audition_metadata))
                if audition_metadata.get("mode") != "full-icl" or audition_metadata.get("xvecOnly") is not False:
                    errors.append("Voice audition was not generated with full ICL")
                audition_reference_raw = audition_metadata.get("referenceAudio")
                audition_reference = Path(str(audition_reference_raw)) if audition_reference_raw else None
                if (
                    reference_audio is None
                    or audition_reference is None
                    or not audition_reference.is_file()
                    or audition_reference.resolve() != reference_audio.resolve()
                ):
                    errors.append("Voice audition does not use the active reference audio")
                for metadata_key, generation_key in (
                    ("temperature", "temperature"),
                    ("topK", "topK"),
                    ("repetitionPenalty", "repetitionPenalty"),
                    ("language", "language"),
                    ("nonStreamingMode", "nonStreamingMode"),
                ):
                    if audition_metadata.get(metadata_key) != generation.get(generation_key):
                        errors.append(
                            f"Voice audition {metadata_key} does not match final generation parameters"
                        )
                if strict_v2:
                    expected_audition_seed = int(
                        content.get("TTS_AUDITION_SEED", expected_seed_base if seed_policy(content, episode_dir.name) == "fixed" else expected_seed_base - 1)
                    )
                    if audition_metadata.get("seed") != expected_audition_seed:
                        errors.append("Voice audition does not use the configured deterministic seed")
                    if audition_metadata.get("instruct") != generation.get("instruct"):
                        errors.append("Voice audition instruction differs from final generation")
                    if audition_metadata.get("instructSha256") != generation.get("instructSha256"):
                        errors.append("Voice audition instruction hash differs from final generation")
                    if audition_metadata.get("referenceTextSha256") != generation.get("referenceTextSha256"):
                        errors.append("Voice audition reference transcript differs from final generation")
                    audition_text = str(audition_metadata.get("targetText", ""))
                    audition_duration = float(audition_metadata.get("durationSec", 0) or 0)
                    if audition_duration < 12:
                        errors.append("Voice audition is too short to expose tone and prosody drift")
                    if not contains_numeric_reading(audition_text):
                        errors.append(
                            "Voice audition must include a number from this episode "
                            "as an Arabic digit or natural Chinese number reading"
                        )
                    if not any("A" <= char <= "z" for char in audition_text):
                        errors.append("Voice audition must include an English model or product name")
                    if not any(term in audition_text for term in ("但", "还", "仍", "超过", "更强", "更弱")):
                        errors.append("Voice audition must include a comparison turn for prosody QA")

        metrics = identity.get("metrics", {}) if isinstance(identity.get("metrics"), dict) else {}
        thresholds = identity.get("thresholds", {}) if isinstance(identity.get("thresholds"), dict) else {}
        try:
            reference_similarity = float(metrics.get("referenceToFinal"))
            audition_similarity = float(metrics.get("auditionToFinal"))
            min_reference_similarity = float(thresholds.get("minReferenceSimilarity"))
            min_audition_similarity = float(thresholds.get("minAuditionSimilarity"))
            min_identity_margin = float(thresholds.get("minIdentityMargin"))
            if min_reference_similarity < 0.95:
                errors.append("Voice-identity reference threshold was lowered below 0.95")
            if min_audition_similarity < 0.97:
                errors.append("Voice-identity audition threshold was lowered below 0.97")
            if min_identity_margin < 0.005:
                errors.append("Voice-identity comparison margin was lowered below 0.005")
            if reference_similarity < min_reference_similarity:
                errors.append("Voice identity is below its reference threshold")
            if audition_similarity < min_audition_similarity:
                errors.append("Final voice drifted below its representative-test identity threshold")
            if "negativeReferenceToFinal" not in metrics or "identityMargin" not in metrics:
                errors.append("Voice-identity QA must include the comparison-voice metrics")
            elif float(metrics.get("identityMargin")) < min_identity_margin:
                errors.append("Final voice is closer to the comparison voice than allowed")
        except (TypeError, ValueError):
            errors.append("Voice-identity QA metrics or thresholds are missing or invalid")

    continuity_path = variant_dir / "voice_continuity.json"
    continuity: dict[str, Any] = {}
    if strict_v2:
        if not continuity_path.is_file():
            errors.append(f"Missing per-chunk voice-continuity report: {continuity_path}")
        else:
            try:
                loaded_continuity = load_json(continuity_path)
                continuity = loaded_continuity if isinstance(loaded_continuity, dict) else {}
            except ValueError as error:
                errors.append(str(error))
            if continuity.get("status") != "passed":
                errors.append("Per-chunk voice-continuity QA is not passed")
            if continuity.get("episodeDate") != episode_dir.name or continuity.get("variant") != variant:
                errors.append("Per-chunk voice-continuity QA belongs to another episode or voice")
            continuity_files = continuity.get("files", {}) if isinstance(continuity.get("files"), dict) else {}
            for path_key, hash_key, expected in (
                ("finalAudio", "finalSha256", public_dir / expected_variant_audio),
                ("audioAnalysis", "audioAnalysisSha256", variant_dir / "audio_analysis.json"),
                ("referenceAudio", "referenceSha256", reference_audio),
            ):
                reported_raw = continuity_files.get(path_key)
                reported = Path(str(reported_raw)) if reported_raw else None
                if expected is None or reported is None or not reported.is_file():
                    errors.append(f"Voice-continuity QA is missing {path_key}")
                elif reported.resolve() != expected.resolve() or continuity_files.get(hash_key) != sha256_file(expected):
                    errors.append(f"Voice-continuity QA {path_key} is stale or mismatched")
            continuity_chunks = continuity.get("chunks", [])
            continuity_boundaries = continuity.get("boundaries", [])
            if not isinstance(continuity_chunks, list) or len(continuity_chunks) != len(expected_chunk_ids):
                errors.append("Voice-continuity QA does not cover every current chunk")
            if not isinstance(continuity_boundaries, list) or len(continuity_boundaries) != max(0, len(expected_chunk_ids) - 1):
                errors.append("Voice-continuity QA does not cover every audio join")
            chunk_acoustics = continuity.get("chunkAcoustics", [])
            chunk_prosody = continuity.get("chunkProsodyComparisons", [])
            whole_video_prosody = continuity.get("wholeVideoProsody", {})
            if not isinstance(chunk_acoustics, list) or len(chunk_acoustics) != len(expected_chunk_ids):
                errors.append("Voice-continuity QA does not measure whole-chunk prosody")
            if not isinstance(chunk_prosody, list) or len(chunk_prosody) != max(0, len(expected_chunk_ids) - 1):
                errors.append("Voice-continuity QA does not compare adjacent whole chunks")
            if not isinstance(whole_video_prosody, dict) or any(
                whole_video_prosody.get(key) is None
                for key in ("f0SpreadSemitones", "spectralCentroidSpreadHz")
            ):
                errors.append("Voice-continuity QA lacks whole-video pitch/timbre spread")
            continuity_thresholds = continuity.get("thresholds", {}) if isinstance(continuity.get("thresholds"), dict) else {}
            threshold_floors = (
                ("minReferenceSimilarity", 0.95, "below"),
                ("minAuditionSimilarity", 0.97, "below"),
                ("minIdentityMargin", 0.005, "below"),
                ("minAdjacentSimilarity", 0.99, "below"),
                ("maxF0DeltaSemitones", 1.5, "above"),
                ("maxRmsDeltaDb", 2.5, "above"),
                ("maxStoryBoundaryRmsDeltaDb", 3.0, "above"),
                ("maxCentroidDeltaHz", 200.0, "above"),
                ("maxChunkF0DeltaSemitones", 1.5, "above"),
                ("maxChunkRmsDeltaDb", 2.0, "above"),
                ("maxChunkCentroidDeltaHz", 200.0, "above"),
                ("maxOverallF0SpreadSemitones", 2.0, "above"),
                ("maxOverallCentroidSpreadHz", 250.0, "above"),
            )
            for key, required_value, direction in threshold_floors:
                try:
                    actual = float(continuity_thresholds.get(key))
                    weakened = actual < required_value if direction == "below" else actual > required_value
                    if weakened:
                        errors.append(f"Voice-continuity threshold {key} was weakened")
                except (TypeError, ValueError):
                    errors.append(f"Voice-continuity threshold {key} is missing")

        # The objective-review writer reuses this artifact validator without a
        # perception record. Release always checks the record and additionally
        # validates the measured bundle in check_episode_naturalness below.
        if require_listening_review:
            listen_path = variant_dir / "voice_listen_review.json"
            try:
                listen = load_json(listen_path)
                errors.extend(check_full_listen_review(
                    listen, content, episode_dir.name, variant,
                    public_dir / expected_variant_audio, len(expected_chunk_ids),
                ))
                canonical_listen = data_dir / "voice_listen_review.json"
                if episode_dir.name >= OBJECTIVE_REVIEW_START_DATE and (not canonical_listen.is_file() or sha256_file(canonical_listen) != sha256_file(listen_path)):
                    errors.append("Active and variant audio-perception records differ; synchronize the current review.")
                facts["audioPerceptionStatus"] = listen.get("status") if isinstance(listen, dict) else None
            except (OSError, ValueError) as error:
                errors.append(f"Missing or invalid audio-perception record: {error}")

    facts.update(
        {
            "activeVoiceVariant": variant,
            "qwenGenerationManifest": str(generation_path),
            "qwenModel": str(model_raw or ""),
            "qwenReferenceAudio": str(reference_audio_raw or ""),
            "qwenFullIcl": generation.get("xvecOnly") is False,
            "qwenControlledSampling": generation.get("greedy") is False
            and generation.get("doSample") is True,
            "qwenChunkCount": len(expected_chunk_ids),
            "qwenVoiceIdentityReport": str(identity_path),
            "qwenReferenceIdentitySimilarity": metrics.get("referenceToFinal"),
            "qwenAuditionIdentitySimilarity": metrics.get("auditionToFinal"),
            "qwenIdentityMargin": metrics.get("identityMargin"),
            "qwenVoiceContinuityReport": str(continuity_path),
            "qwenVoiceContinuityStatus": continuity.get("status"),
            "voiceReviewPolicy": review_policy(content, episode_dir.name),
        }
    )
    return errors, facts


def canonical_project() -> Path:
    identity_path = PROJECT_DIR / "project.identity.json"
    try:
        identity = load_json(identity_path)
        value = identity.get("canonicalRoot") if isinstance(identity, dict) else None
        if not isinstance(value, str) or not value:
            raise ValueError("canonicalRoot is missing")
        return Path(value)
    except ValueError as error:
        raise ValueError(f"Invalid project identity file {identity_path}: {error}") from error


def find_node() -> Path | None:
    candidates: list[Path] = []
    if os.environ.get("AI_NODE"):
        candidates.append(Path(str(os.environ["AI_NODE"])))
    system = shutil.which("node.exe") or shutil.which("node")
    if system:
        candidates.append(Path(system))
    candidates.append(
        Path.home()
        / ".cache"
        / "codex-runtimes"
        / "codex-primary-runtime"
        / "dependencies"
        / "node"
        / "bin"
        / "node.exe"
    )
    candidates.extend(
        Path.home().glob(
            ".cache/codex-runtimes/*/dependencies/node/bin/node.exe"
        )
    )
    return next((path.resolve() for path in candidates if path.is_file()), None)


def mediabunny_duration_ms(path: Path) -> int:
    node = find_node()
    if node is None:
        raise ValueError("Node.js was not found; Mediabunny duration check cannot run")
    result = subprocess.run(
        [str(node), str(PROJECT_DIR / "scripts" / "measure_media.mjs"), str(path)],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise ValueError(f"Mediabunny failed for {path}: {result.stderr.strip()}")
    try:
        return int(json.loads(result.stdout.strip().splitlines()[-1])["durationMs"])
    except (IndexError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not parse Mediabunny result for {path}") from error


def ffprobe_media(path: Path) -> dict[str, Any]:
    ffprobe = find_binary("ffprobe.exe")
    result = subprocess.run(
        [
            str(ffprobe),
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=index,codec_type,codec_name,width,height,avg_frame_rate",
            "-of",
            "json",
            str(path),
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise ValueError(f"ffprobe failed for {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def display_text_values(value: Any, key: str | None = None) -> list[str]:
    result: list[str] = []
    if key in DISPLAY_TEXT_FIELDS:
        if isinstance(value, str):
            result.append(value)
        elif isinstance(value, list):
            result.extend(str(item) for item in value if isinstance(item, str))
        return result
    if isinstance(value, dict):
        for child_key, child_value in value.items():
            result.extend(display_text_values(child_value, child_key))
    elif isinstance(value, list):
        for child_value in value:
            result.extend(display_text_values(child_value))
    return result


def validate_renderer_copy() -> list[str]:
    errors: list[str] = []
    for path in (PROJECT_DIR / "src" / "Composition.tsx", PROJECT_DIR / "src" / "CaptionLayer.tsx"):
        if not path.is_file():
            errors.append(f"Missing renderer source: {path}")
            continue
        source = path.read_text(encoding="utf-8")
        for term in BANNED_RENDER_LITERALS:
            if term in source:
                errors.append(f"Renderer {path.name} contains internal on-screen copy {term!r}")
    return errors


def validate_cover_data(episode_dir: Path, *, require_logos: bool = False) -> list[str]:
    """纯淡蓝封面：巨型标题 + 1-2 个已核验热点图标（官方 logo 本地文件，禁止重绘）。"""

    errors: list[str] = []
    cover_path = episode_dir / "public" / "cover-data.json"
    if not cover_path.is_file():
        return [f"Missing cover data: {cover_path}"]
    try:
        cover = load_json(cover_path)
    except ValueError as error:
        return [str(error)]
    if not isinstance(cover, dict):
        return ["cover-data.json is not a JSON object"]
    from account_cover_family import STYLE, validate_account_cover
    errors.extend(validate_account_cover(cover, "daily", episode_dir.name))
    require_logos = require_logos or cover.get("coverStyle") == STYLE
    for field in ("titleLine1", "titleLine2"):
        if not str(cover.get(field, "")).strip():
            errors.append(f"cover-data.json is missing {field}")
        elif text_units(str(cover[field])) > 7.9:
            errors.append(f"cover-data.json {field} is too long for large type in both cover sizes")
    icons = cover.get("icons", [])
    for field, budget in (("subtitle", 40), ("bottomLine", 25)):
        if text_units(str(cover.get(field, ""))) > budget:
            errors.append(f"cover-data.json {field} is too long; keep the title dominant")
    if not isinstance(icons, list) or not 1 <= len(icons) <= 2:
        errors.append("cover-data.json icons must list 1-2 verified hotspot icons")
        return errors
    for index, icon in enumerate(icons):
        if not isinstance(icon, dict):
            errors.append(f"cover icon {index} must be an object")
            continue
        if require_logos and icon.get("assetKind") != "official-logo":
            errors.append(f"cover icon {index}: new daily covers require a manufacturer's official Logo/icon (assetKind=official-logo)")
        asset = str(icon.get("asset", "")).replace("\\", "/")
        relative = Path(asset)
        if not asset or relative.is_absolute() or ".." in relative.parts or relative.parts[0] != "assets":
            errors.append(f"cover icon {index} asset must stay under public/assets")
            continue
        if not (episode_dir / "public" / relative).is_file():
            errors.append(f"cover icon {index} asset is missing: {asset}")
        if not str(icon.get("sourceUrl", "")).strip():
            errors.append(f"cover icon {index} must record sourceUrl provenance")
        icon_path = episode_dir / "public" / relative
        if icon_path.is_file() and icon_path.suffix.lower() != ".svg":
            try:
                _, w, h = image_dimensions(icon_path)
                if min(w, h) < (480 if len(icons) == 1 else 384):
                    errors.append(f"cover icon {index} is too small; use an original at least 480px (one icon) or 384px (two icons), or an official SVG")
            except (OSError, ValueError) as error:
                errors.append(f"cover icon {index}: {error}")
    return errors


def validate_pre_render(episode_dir: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    facts: dict[str, Any] = {"episodeDate": episode_dir.name}
    try:
        expected_project = canonical_project()
        if PROJECT_DIR.resolve() != expected_project.resolve():
            errors.append(
                f"This is not the canonical project. Work in {expected_project}, not {PROJECT_DIR}."
            )
    except ValueError as error:
        errors.append(str(error))

    # The renderer imports whatever src/episode-data.ts points at. When gating
    # the active episode, that import must match — otherwise Remotion silently
    # renders a previous episode's cues and assets.
    config_path = PROJECT_DIR / "episode.config.json"
    if config_path.is_file():
        try:
            active_config = load_json(config_path)
        except ValueError as error:
            errors.append(str(error))
            active_config = {}
        active_date = str(active_config.get("activeDate", "")).strip()
        if active_date == episode_dir.name:
            episode_data_src = PROJECT_DIR / "src" / "episode-data.ts"
            if not episode_data_src.is_file():
                errors.append("Missing src/episode-data.ts")
            else:
                src_text = episode_data_src.read_text(encoding="utf-8")
                expected_import = f"../{episode_dir.name}/public/cue.json"
                if expected_import not in src_text:
                    errors.append(
                        "src/episode-data.ts does not import the active episode data; "
                        f"run python scripts/select_episode.py --date {episode_dir.name}"
                    )

    for project_skill, global_skill in ai_news_skill_pairs():
        if not project_skill.is_file() or not global_skill.is_file():
            errors.append(
                f"AI-news skill sync is incomplete: {project_skill} / {global_skill}"
            )
        elif project_skill.read_bytes() != global_skill.read_bytes():
            errors.append(
                "AI-news project/global skills differ; run "
                "python scripts/sync_ai_news_skills.py --apply"
            )

    required = {
        "content": episode_dir / "script" / "content.py",
        "audio": episode_dir / "public" / "voiceover" / "final_voice.mp3",
        "boundaries": episode_dir / "public" / "voiceover" / "final_voice-boundaries.json",
        "audioAnalysis": episode_dir / "data" / "audio_analysis.json",
        "captions": episode_dir / "public" / "captions.json",
        "cue": episode_dir / "public" / "cue.json",
        "sources": episode_dir / "public" / "sources.json",
        "ttsManifest": episode_dir / "input" / "tts_chunks.json",
        "narrationReview": episode_dir / "data" / "narration_review.json",
    }
    strict_editorial = episode_dir.name >= EDITORIAL_REVIEW_POLICY_START_DATE
    strict_selection = episode_dir.name >= TOPIC_SELECTION_POLICY_START_DATE
    if strict_editorial:
        required["editorialReview"] = episode_dir / "data" / "editorial_review.json"
    if strict_selection:
        required["topicSelection"] = episode_dir / "data" / "topic_selection.json"
    for label, path in required.items():
        if not path.is_file():
            errors.append(f"Missing {label}: {path}")
    if errors:
        return errors, facts

    try:
        content = load_content(required["content"])
        boundaries = load_json(required["boundaries"])
        analysis = load_json(required["audioAnalysis"])
        captions = load_json(required["captions"])
        timeline = load_json(required["cue"])
        from follow_ending import validate as validate_follow_ending
        errors.extend(validate_follow_ending(timeline, episode_dir))
        from account_motion import validate as validate_account_motion
        errors.extend(validate_account_motion(timeline, content, episode_dir))
        facts['programDurationMs'] = timeline.get('durationMs',timeline.get('audioDurationMs',0))
        source_payload = load_json(required["sources"])
        tts_manifest = load_json(required["ttsManifest"])
        narration_review = load_json(required["narrationReview"])
        editorial_review = (
            load_json(required["editorialReview"]) if strict_editorial else None
        )
        topic_selection = (
            load_json(required["topicSelection"]) if strict_selection else None
        )
    except (ValueError, OSError, SyntaxError) as error:
        errors.append(str(error))
        return errors, facts

    narration = list(content.get("NARRATION_SENTENCES", []))
    try:
        layout_profile = profile_name(content)
    except ValueError as error:
        return errors + [str(error)], facts
    landscape = layout_profile == LANDSCAPE
    errors.extend(validate_timeline_layout(content, timeline))
    facts["layoutProfile"] = layout_profile
    errors.extend(check_narration(content, narration_review, episode_dir=episode_dir))
    errors.extend(check_narration_approval(content, episode_dir))
    errors.extend(check_episode_naturalness(episode_dir, content))
    if strict_editorial:
        editorial_errors = check_editorial_quality(
            content, editorial_review, episode_date=episode_dir.name
        )
        facts["editorialQuality"] = {
            "status": "failed" if editorial_errors else "passed",
            "policy": "dbs-hook + dbs-ai-check + dbs-script-flow + dbs-resonate",
        }
        errors.extend(f"Editorial quality: {error}" for error in editorial_errors)
    if strict_selection:
        selection_errors = check_topic_selection(
            content, topic_selection, episode_date=episode_dir.name
        )
        facts["topicSelection"] = {
            "status": "failed" if selection_errors else "passed",
            "policy": "daily X watchlist coverage and direct-user-first ranking",
        }
        errors.extend(f"Topic selection: {error}" for error in selection_errors)
    cue_defs = list(content.get("CUE_DEFS", []))
    fixed_intro = str(content.get("FIXED_INTRO", ""))
    if landscape:
        user_intro = user_intro_override_valid(content)
        if fixed_intro and not user_intro:
            errors.append("Landscape daily opens with the strongest actual news; FIXED_INTRO must be empty")
        first_news = 1 if user_intro else 0
        if len(narration) <= first_news or len(cue_defs) <= first_news or not isinstance(cue_defs[first_news], dict) or cue_defs[first_news].get("visualType") in {"intro", "outro"} or cue_defs[first_news].get("kind") == "fixedIntro" or not cue_defs[first_news].get("sourceIds"):
            errors.append("Landscape daily must begin with a sourced news cue, without a spoken overview")
    elif fixed_intro != "每日一分钟，看看今天AI圈发生了什么？":
        errors.append("FIXED_INTRO is not the required exact sentence")
    if not landscape and (not narration or narration[0].strip() != fixed_intro):
        errors.append("The final narration does not begin with FIXED_INTRO exactly")
    fixed_outro = str(content.get("FIXED_OUTRO", ""))
    if episode_dir.name >= DAILY_DESIGN_START_DATE:
        if not landscape and fixed_outro != "今天的资讯播送完了，明天见。":
            errors.append("FIXED_OUTRO is not the required exact sentence")
        elif fixed_outro and narration and narration[-1].strip() != fixed_outro:
            errors.append("The final narration does not end with FIXED_OUTRO exactly")
        errors.extend(f"Cover data: {error}" for error in validate_cover_data(episode_dir, require_logos=landscape))
        if not landscape and not (episode_dir / "public" / "sounds" / "click.wav").is_file():
            errors.append("Missing public/sounds/click.wav for the intro select transition")
    if len(narration) != len(cue_defs):
        errors.append("NARRATION_SENTENCES and CUE_DEFS counts differ")
    first_story_chapters: set[str] = set()
    for index, sentence in enumerate(narration):
        spoken = str(sentence).strip()
        for term in BANNED_NARRATION_TERMS:
            if term in spoken:
                errors.append(f"Narration sentence {index + 1} contains mechanical wording {term!r}")
        if index >= len(cue_defs) or not isinstance(cue_defs[index], dict):
            continue
        cue_def = cue_defs[index]
        visual_type = cue_def.get("visualType")
        kind = str(cue_def.get("kind", ""))
        intro_or_outro = kind == "fixedIntro" or kind.lower().startswith("outro") or visual_type == "intro"
        chapter = str(cue_def.get("chapter", ""))
        if intro_or_outro or not chapter or chapter in first_story_chapters:
            continue
        first_story_chapters.add(chapter)
        opener = spoken.lstrip("“”\"'《【 ")
        for prefix in BANNED_STORY_OPENERS:
            if opener.startswith(prefix):
                errors.append(
                    f"Chapter {chapter} opens with mechanical transition {prefix!r}; "
                    "start with a concrete person/company, action, result, or audience consequence"
                )

    cues = timeline.get("cues", []) if isinstance(timeline, dict) else []
    if not isinstance(cues, list) or not cues:
        errors.append("cue.json has no cues")
        cues = []
    if episode_dir.name >= DAILY_DESIGN_START_DATE:
        errors.extend(validate_daily_board(cues, layout_profile))
    if len(cues) != len(narration):
        errors.append("cue.json count does not match final narration sentences")

    sources_raw = source_payload.get("sources", []) if isinstance(source_payload, dict) else []
    source_ids = {
        str(source.get("source_id") or source.get("sourceId"))
        for source in sources_raw
        if isinstance(source, dict) and (source.get("source_id") or source.get("sourceId"))
    }
    if not source_ids:
        errors.append("sources.json has no valid source_id entries")
    for source in sources_raw if isinstance(sources_raw, list) else []:
        if not isinstance(source, dict):
            continue
        source_id = source.get("source_id") or source.get("sourceId")
        url = source.get("url") or source.get("source_url") or source.get("sourceUrl")
        if not (is_user_x_source(source) and attachment_url_matches(url, source)) and (not isinstance(url, str) or urlparse(url).scheme not in {"http", "https"}):
            errors.append(f"Source {source_id!r} has no valid original URL")

    story_chapters: set[str] = set()
    scene_keys_by_chapter: dict[str, list[str]] = {}
    scene_block_counts: dict[str, int] = {}
    previous_end = 0
    for index, cue in enumerate(cues):
        if not isinstance(cue, dict):
            errors.append(f"Cue {index} is not an object")
            continue
        cue_id = cue.get("id", index)
        start_ms = int(cue.get("startMs", -1))
        end_ms = int(cue.get("endMs", -1))
        if start_ms != previous_end or end_ms <= start_ms:
            errors.append(f"Cue {cue_id} is not contiguous/monotonic: {start_ms}..{end_ms}")
        previous_end = end_ms
        visual_type = cue.get("visualType")
        kind = str(cue.get("kind", ""))
        intro_or_outro = kind == "fixedIntro" or kind.lower().startswith("outro") or visual_type == "intro"
        if not intro_or_outro:
            story_chapters.add(str(cue.get("chapter", "")))
            chapter = str(cue.get("chapter", ""))
            scene_key = cue.get("sceneKey")
            if not isinstance(scene_key, str) or not scene_key.strip():
                errors.append(f"Cue {cue_id} is missing sceneKey; left-side scenes must be grouped")
            else:
                block_key = f"{chapter}/{scene_key}" if landscape else scene_key
                chapter_scenes = scene_keys_by_chapter.setdefault(chapter, [])
                if scene_key not in chapter_scenes:
                    chapter_scenes.append(scene_key)
                    blocks = cue.get("sceneBlocks")
                    scene_title = cue.get("sceneTitle")
                    if not isinstance(scene_title, str) or not scene_title.strip():
                        errors.append(f"Scene {scene_key} must start with one readable sceneTitle")
                    if not isinstance(blocks, list) or (not 1 <= len(blocks) <= 2 if landscape else len(blocks) != 2):
                        errors.append(
                            f"Scene {scene_key} must start with {'1-2' if landscape else 'exactly 2'} sceneBlocks; "
                            f"found {len(blocks) if isinstance(blocks, list) else 0}"
                        )
                    else:
                        scene_block_counts[block_key] = len(blocks)
                        for block_index, block in enumerate(blocks):
                            if not isinstance(block, dict) or not str(block.get("title", "")).strip() or not str(block.get("body", "")).strip():
                                errors.append(f"Scene {scene_key} block {block_index + 1} needs title and readable body")
                block_index = cue.get("sceneBlockIndex")
                if not isinstance(block_index, int) or block_index < 0:
                    errors.append(f"Cue {cue_id} is missing sceneBlockIndex")
                elif block_key in scene_block_counts and block_index >= scene_block_counts[block_key]:
                    errors.append(f"Cue {cue_id} sceneBlockIndex {block_index} exceeds scene {scene_key}")
            lines = cue.get("headlineLines")
            if not isinstance(lines, list) or (not 1 <= len(lines) <= 2 if landscape else len(lines) != 2) or not all(isinstance(line, str) and line.strip() for line in lines):
                errors.append(f"Cue {cue_id} must contain {'1-2' if landscape else 'two'} headlineLines")
            if visual_type not in VISUAL_TYPES - {"intro", "outro"}:
                errors.append(f"Cue {cue_id} has invalid or missing visualType")
        cue_source_ids = cue.get("sourceIds", [])
        if not isinstance(cue_source_ids, list):
            errors.append(f"Cue {cue_id}.sourceIds must be an array")
        else:
            for source_id in cue_source_ids:
                if source_id not in source_ids:
                    errors.append(f"Cue {cue_id} references missing sourceId {source_id}")

    for chapter, scene_keys in scene_keys_by_chapter.items():
        if not landscape and len(scene_keys) > 3:
            errors.append(
                f"Chapter {chapter} has {len(scene_keys)} left scenes; use at most 3 scenes "
                "(1–2 jumps) unless the story genuinely requires more"
            )

    topic_count = len({chapter for chapter in story_chapters if chapter})
    if topic_count < (1 if landscape else 2) or topic_count > 5:
        errors.append(f"Story topic count must be {'1' if landscape else '2'}–5; found {topic_count}")

    audio_duration_ms = int(timeline.get("audioDurationMs", 0)) if isinstance(timeline, dict) else 0
    analysis_duration_ms = int(analysis.get("finalDurationMs", 0)) if isinstance(analysis, dict) else 0
    if episode_dir.name >= EPISODE_DURATION_POLICY_START_DATE:
        facts["maxEpisodeDurationMs"] = MAX_EPISODE_DURATION_MS
        if facts.get('programDurationMs',audio_duration_ms) > MAX_EPISODE_DURATION_MS:
            errors.append('Final daily programme including the declared follow tail exceeds the 150-second limit.')
        if audio_duration_ms > MAX_EPISODE_DURATION_MS:
            errors.append(
                f"Episode audio duration {audio_duration_ms}ms exceeds the hard "
                f"{MAX_EPISODE_DURATION_MS}ms limit"
            )
    if not audio_duration_ms or abs(audio_duration_ms - analysis_duration_ms) > 120:
        errors.append(
            f"cue/audio_analysis durations differ: {audio_duration_ms} vs {analysis_duration_ms}ms"
        )
    if cues and abs(int(cues[-1].get("endMs", 0)) - audio_duration_ms) > 20:
        errors.append("Final cue does not cover the final audio duration")
    try:
        measured_duration_ms = mediabunny_duration_ms(required["audio"])
        facts["mediabunnyAudioDurationMs"] = measured_duration_ms
        if (
            episode_dir.name >= EPISODE_DURATION_POLICY_START_DATE
            and measured_duration_ms > MAX_EPISODE_DURATION_MS
        ):
            errors.append(
                f"Mediabunny audio duration {measured_duration_ms}ms exceeds the hard "
                f"{MAX_EPISODE_DURATION_MS}ms limit"
            )
        if abs(measured_duration_ms - audio_duration_ms) > 150:
            errors.append(
                f"Mediabunny audio duration {measured_duration_ms}ms differs from cue duration {audio_duration_ms}ms"
            )
    except ValueError as error:
        errors.append(str(error))

    minimum_similarity = float(content.get("ALIGNMENT_MIN_SIMILARITY", 0.90))
    similarity = float(boundaries.get("referenceAsrSimilarity", 0)) if isinstance(boundaries, dict) else 0
    facts["alignmentSimilarity"] = similarity
    if similarity < minimum_similarity:
        errors.append(
            f"Alignment similarity {similarity:.3f} is below {minimum_similarity:.3f}"
        )
    asr_quality = boundaries.get("asrQuality", {}) if isinstance(boundaries, dict) else {}
    if not isinstance(asr_quality, dict) or asr_quality.get("status") != "passed":
        errors.append("Forced-alignment ASR quality did not rule out phrase omissions or repetitions")
    else:
        for key in (
            "suspiciousInsertions",
            "suspiciousDeletions",
            "suspiciousConsecutiveRepetitions",
        ):
            if asr_quality.get(key):
                errors.append(f"Forced-alignment ASR quality still contains {key}")
    boundary_sentences = boundaries.get("sentences", []) if isinstance(boundaries, dict) else []
    if len(boundary_sentences) != len(narration):
        errors.append("Forced-alignment sentence count does not match narration")

    caption_minimum = float(content.get("CAPTION_MIN_CONFIDENCE", 0.90))
    caption_maximum_chars = int(content.get("CAPTION_MAX_CHARS", 32))
    configured_caption_style = content.get("CAPTION_NUMERIC_STYLE")
    if configured_caption_style is None and episode_dir.name >= CAPTION_NUMERIC_POLICY_START_DATE:
        errors.append(
            "New episodes must set CAPTION_NUMERIC_STYLE explicitly (default is arabic)"
        )
    caption_numeric_style = str(
        configured_caption_style
        if configured_caption_style is not None
        else default_caption_numeric_style(episode_dir.name)
    ).strip().lower()
    if caption_numeric_style not in CAPTION_NUMERIC_STYLES:
        errors.append(
            "CAPTION_NUMERIC_STYLE must be one of: "
            + ", ".join(sorted(CAPTION_NUMERIC_STYLES))
        )
    elif timeline.get("captionNumericStyle") != caption_numeric_style:
        errors.append(
            "cue.json captionNumericStyle does not match content.py "
            f"({timeline.get('captionNumericStyle')!r} vs {caption_numeric_style!r})"
        )
    facts["captionNumericStyle"] = caption_numeric_style
    if not isinstance(captions, list) or not captions:
        errors.append("captions.json is empty")
        captions = []
    if caption_numeric_style in CAPTION_NUMERIC_STYLES and not same_text("".join(str(c.get("text", "")) for c in captions if isinstance(c, dict)), "".join(format_caption_text(s, caption_numeric_style) for s in narration)):
        errors.append("Caption text/punctuation differs from approved narration.")
    previous_caption_end = -1
    for index, caption in enumerate(captions):
        if not isinstance(caption, dict):
            errors.append(f"Caption {index} is not an object")
            continue
        text = str(caption.get("text", "")).strip()
        start_ms = int(caption.get("startMs", -1))
        end_ms = int(caption.get("endMs", -1))
        confidence = float(caption.get("confidence", 0))
        errors.extend(f"Caption {index}: {e}" for e in validate_caption_layout(caption, layout_profile))
        if not text or (caption.get("layoutVersion") != 2 and len(text) > caption_maximum_chars):
            errors.append(f"Caption {index} is empty or longer than {caption_maximum_chars} characters")
        if caption_numeric_style in CAPTION_NUMERIC_STYLES:
            expected_text = caption_numeric_mismatch(text, caption_numeric_style)
            if expected_text is not None:
                errors.append(
                    f"Caption {index} uses Chinese numerals; use Arabic display text {expected_text!r}"
                )
        if start_ms < previous_caption_end or end_ms <= start_ms or end_ms > audio_duration_ms:
            errors.append(f"Caption {index} overlaps, is reversed, or exceeds audio duration")
        if confidence < caption_minimum:
            errors.append(f"Caption {index} confidence {confidence:.3f} is below {caption_minimum:.3f}")
        previous_caption_end = end_ms
    if captions and audio_duration_ms - int(captions[-1].get("endMs", 0)) > 2000:
        errors.append("Final caption ends more than 2 seconds before final audio")

    max_chars = int(content.get("TTS_MAX_CHARS", 280))
    target_chars = int(content.get("TTS_TARGET_CHARS", 220))
    from daily_minimax_tts import is_minimax
    minimax_audio = is_minimax(content)
    chunks = tts_manifest.get("chunks", []) if isinstance(tts_manifest, dict) else []
    short_chunk_exceptions = content.get("TTS_SHORT_CHUNK_EXCEPTIONS", {})
    strict_narration_v2 = int(content.get("NARRATION_REVIEW_VERSION", 1)) >= 2
    if not isinstance(short_chunk_exceptions, dict):
        errors.append("TTS_SHORT_CHUNK_EXCEPTIONS must be a chunkId-to-reason mapping")
        short_chunk_exceptions = {}
    from tts_repair import load_plan, repaired_manifest_errors
    repair_plan = load_plan(episode_dir)
    if repair_plan.get("repairs"):
        repair_errors = repaired_manifest_errors(tts_manifest, narration, repair_plan)
        errors.extend(repair_errors)
        if not repair_errors:
            for repaired in chunks:
                if repaired.get("repairParentId") and repaired.get("repairReason"):
                    short_chunk_exceptions[repaired["chunkId"]] = repaired["repairReason"]
    if strict_narration_v2 and not minimax_audio:
        errors.extend(check_seed_binding(content, episode_dir.name, tts_manifest))
        if int(tts_manifest.get("version", 0)) < 2:
            errors.append("TTS manifest predates story-safe deterministic chunking")
        if tts_manifest.get("hardBreakAtStory") is not True:
            errors.append("TTS must hard-break at every news-story boundary")
        if tts_manifest.get("storyBoundarySafe") is not True:
            errors.append("TTS manifest is not marked story-boundary safe")
        expected_seed_base = int(content.get("TTS_SEED_BASE", 380627))
        if tts_manifest.get("seedBase") != expected_seed_base:
            errors.append("TTS manifest seedBase does not match content.py")
        expected_seed_overrides = {
            str(chunk_id): int(seed)
            for chunk_id, seed in content.get("TTS_SEED_OVERRIDES", {}).items()
        }
        if tts_manifest.get("seedOverrides", {}) != expected_seed_overrides:
            errors.append("TTS manifest seedOverrides do not match content.py")
        expected_tts_text_hash = sha256_text("".join(str(sentence).strip() for sentence in narration))
        expected_tts_file_hash = sha256_text(
            "\n\n".join(str(sentence).strip() for sentence in narration) + "\n"
        )
        if tts_manifest.get("narrationTextSha256") != expected_tts_text_hash:
            errors.append("TTS manifest narrationTextSha256 does not match the final narration")
        if tts_manifest.get("narrationSentenceFileSha256") != expected_tts_file_hash:
            errors.append("TTS manifest narrationSentenceFileSha256 does not match the final narration")
    if minimax_audio:
        # The imported whole narration has no local seed, clone reference or
        # near-220-char grouping. Engine-specific QA above validates its actual
        # producer settings, raw/final hashes, ASR and timed prosody instead.
        facts["voiceSource"] = content["VOICE_SOURCE"]
        facts["synthesisSpeed"] = content["TTS_SPEED"]
        facts["synthesisVolume"] = content["TTS_VOLUME"]
    elif not isinstance(chunks, list) or not chunks:
        errors.append("TTS chunk manifest is empty")
    else:
        for index, chunk in enumerate(chunks):
            count = int(chunk.get("charCount", 0))
            if count <= 0 or count > max_chars:
                errors.append(f"TTS chunk {index + 1} has invalid charCount {count}")
            chunk_id = str(chunk.get("chunkId", ""))
            chapters = chunk.get("chapters")
            sentence_indexes = chunk.get("sentenceIndexes")
            has_explicit_short_exception = (
                strict_narration_v2
                and isinstance(short_chunk_exceptions.get(chunk_id), str)
                and bool(short_chunk_exceptions.get(chunk_id, "").strip())
                and isinstance(chapters, list)
                and len(chapters) == 1
                and isinstance(sentence_indexes, list)
                and bool(sentence_indexes)
            )
            if (
                index < len(chunks) - 1
                and count < round(target_chars * 0.65)
                and not has_explicit_short_exception
            ):
                errors.append(
                    f"TTS chunk {index + 1} has only {count} chars; keep local semantic chunks near the {target_chars}-char target"
                )
            if strict_narration_v2:
                if not isinstance(chapters, list) or len(chapters) > 1:
                    errors.append(
                        f"TTS chunk {index + 1} crosses a story boundary or lacks chapter metadata"
                    )

    qwen_errors, qwen_facts = validate_local_qwen_icl(
        episode_dir,
        content,
        analysis if isinstance(analysis, dict) else {},
        tts_manifest if isinstance(tts_manifest, dict) else {},
    )
    errors.extend(qwen_errors)
    facts.update(qwen_facts)

    speed = float(analysis.get("speed", 0)) if isinstance(analysis, dict) else 0
    if minimax_audio:
        if speed != 1.0:
            errors.append("MiniMax audio must retain postSpeed=1.0; synthesis already uses 1.2.")
    elif strict_narration_v2:
        if not 1.05 <= speed <= 1.08:
            errors.append(f"Processed voice speed {speed} must stay within the approved 1.05–1.08 range")
        pause_threshold = int(analysis.get("pauseThresholdMs", 0) or 0)
        pause_target = int(analysis.get("pauseTargetMs", 0) or 0)
        if not 300 <= pause_threshold <= 400:
            errors.append("Long-pause compression threshold must stay within 300–400ms")
        if not 220 <= pause_target <= 280:
            errors.append("Compressed pause target must stay within 220–280ms")
        if pause_target >= pause_threshold:
            errors.append("Compressed pause target must be shorter than its detection threshold")
    elif not 0.98 <= speed <= 1.15:
        errors.append(f"Processed voice speed {speed} is outside the normal-news range 0.98–1.15")
    if analysis.get("loudnessTargetLufs") is None:
        errors.append("audio_analysis lacks final loudness normalization metadata")

    for text in display_text_values(timeline):
        for term in BANNED_DISPLAY_TERMS:
            if term in text:
                errors.append(f"Display text contains banned term {term!r}: {text!r}")

    errors.extend(validate_renderer_copy())

    errors.extend(validate_publish_copy(episode_dir, facts))

    evidence_result = validate_evidence(episode_dir)
    facts["evidence"] = evidence_result
    errors.extend(f"Evidence: {error}" for error in evidence_result.get("errors", []))
    facts["topicCount"] = topic_count
    facts["cueCount"] = len(cues)
    facts["captionCount"] = len(captions)
    return errors, facts


def validate_publish_copy(episode_dir: Path, facts: dict[str, Any]) -> list[str]:
    """Validate output/douyin-copy.txt as the publish-layer copy before rendering.

    New episodes use a three-section format 【标题】/【简介】/【话题】; legacy
    episodes keep the single-line title format.
    """

    errors: list[str] = []
    path = episode_dir / "output" / "douyin-copy.txt"
    if not path.is_file() or path.stat().st_size == 0:
        return [f"Missing publish copy {path}; write the douyin title after the narration is locked"]
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return [f"Publish copy {path} has no usable title line"]
    sections: dict[str, str] = {}
    if lines[0].startswith("【标题】"):
        for line in lines:
            for marker in ("【标题】", "【简介】", "【话题】"):
                if line.startswith(marker):
                    sections[marker.strip("【】")] = line[len(marker) :].strip()
        for marker in ("标题", "简介", "话题"):
            if not sections.get(marker):
                errors.append(f"Publish copy is missing the 【{marker}】 section")
        title_line = sections.get("标题", "")
        summary = sections.get("简介", "")
        hashtags = re.findall(r"#\S+", sections.get("话题", ""))
        summary_chars = len(summary)
        if summary and not 40 <= summary_chars <= 200:
            errors.append(
                f"Publish copy summary is {summary_chars} chars; keep it within 40-200 with a hook, facts and a comment prompt"
            )
        if hashtags and len(hashtags) < 3:
            errors.append(
                f"Publish copy carries {len(hashtags)} topic tags; use at least 3 (traffic + model/field + series)"
            )
        review_errors = validate_publish_copy_review(episode_dir)
        errors.extend(review_errors)
    else:
        title_line = lines[0]
        hashtags = re.findall(r"#\S+", title_line)
        summary = ""
        summary_chars = 0
        if not hashtags:
            errors.append("Publish copy title must carry at least one # topic hashtag for search traffic")
    title_part = re.sub(r"#\S+", "", title_line).strip()
    if not title_part:
        errors.append("Publish copy title is empty before the hashtags")
    if len(title_part) > COPY_TITLE_MAX_CHARS:
        errors.append(
            f"Publish copy title is {len(title_part)} chars; keep the pre-hashtag title within {COPY_TITLE_MAX_CHARS}"
        )
    facts["publishCopy"] = {
        "format": "sections" if sections else "legacy-line",
        "titleChars": len(title_part),
        "summaryChars": summary_chars,
        "hashtagCount": len(hashtags),
    }
    return errors


PUBLISH_COPY_REVIEW_POLICY_START_DATE = "2026-08-29"


def validate_publish_copy_review(episode_dir: Path) -> list[str]:
    """The three-section copy must come from a recorded candidate diagnosis,
    not from a single ad-hoc line: dbskill-style title tension, spread
    analysis and benchmark notes are required on disk."""

    if episode_dir.name < PUBLISH_COPY_REVIEW_POLICY_START_DATE:
        return []
    review_path = episode_dir / "data" / "publish_copy_review.json"
    if not review_path.is_file():
        return [
            f"Missing publish copy diagnosis {review_path}; record title candidates, "
            "tension hits, benchmark notes and spread analysis before rendering"
        ]
    try:
        review = load_json(review_path)
    except ValueError as error:
        return [str(error)]
    errors: list[str] = []
    if not isinstance(review, dict):
        return [f"{review_path} is not a JSON object"]
    current = load_content(episode_dir / "script" / "content.py")
    automatic = int(current.get("PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2
    if episode_dir.name >= DAILY_DESIGN_START_DATE:
        errors.extend(validate_heya_record(review, episode_dir, automatic=automatic))
    if review.get("status") != "passed":
        errors.append("publish_copy_review.json status is not passed")
    candidates = review.get("titleCandidates")
    if not isinstance(candidates, list) or len(candidates) < (1 if automatic else 3):
        errors.append("publish_copy_review.json needs internal title candidates")
    else:
        selected = [
            candidate
            for candidate in candidates
            if isinstance(candidate, dict) and candidate.get("selected") is True
        ]
        if len(selected) != 1:
            errors.append("publish_copy_review.json must select exactly one title candidate")
        else:
            title_text = re.sub(r"#\S+", "", selected[0].get("text", "")).strip()
            copy_path = episode_dir / "output" / "douyin-copy.txt"
            copy_lines = [
                line.strip()
                for line in copy_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ] if copy_path.is_file() else []
            if copy_lines and copy_lines[0].startswith("【标题】"):
                chosen = copy_lines[0].replace("【标题】", "").strip() or (copy_lines[1] if len(copy_lines) > 1 and not copy_lines[1].startswith("【") else "")
                if title_text != chosen:
                    errors.append(
                        "publish_copy_review.json selected title does not match the 【标题】 section"
                    )
    if automatic:
        from title_policy import validate_auto_titles
        selected_text = next((str(c.get("text", "")).strip() for c in candidates if isinstance(c, dict) and c.get("selected") is True), "") if isinstance(candidates, list) else ""
        errors.extend(validate_auto_titles(review, selected_text=selected_text, douyin_copy=current.get("DOUYIN_COPY", ""), bilibili_title=current.get("BILIBILI_TITLE", "")))
    elif episode_dir.name >= DAILY_DESIGN_START_DATE and review.get("selectedBy") != "user":
        errors.append(
            "publish_copy_review.json must record selectedBy=user: present the 3-5 title "
            "candidates to the user and render only the title they pick"
        )
    if not isinstance(review.get("benchmark"), dict) or not str(review["benchmark"].get("hisTitleAnatomy", "")).strip():
        errors.append("publish_copy_review.json needs the benchmark title anatomy notes")
    return errors


def validate_artifact_consistency(episode_dir: Path, content: dict[str, Any]) -> list[str]:
    """Reject a package whose text or public JSON belongs to another script revision."""

    errors: list[str] = []
    output_dir = episode_dir / "output"
    narration = [str(sentence).strip() for sentence in content.get("NARRATION_SENTENCES", [])]
    canonical_spoken = "".join(narration)
    expected_narration_file = "\n\n".join(narration) + "\n"
    narration_path = output_dir / "final-narration.txt"
    if narration_path.is_file():
        actual = narration_path.read_text(encoding="utf-8")
        if actual != expected_narration_file:
            errors.append(
                "output/final-narration.txt does not match script/content.py; repackage after locking the final narration"
            )

    if int(content.get("PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2:
        title_path = output_dir / "bilibili-title.txt"
        if title_path.is_file() and title_path.read_text(encoding="utf-8").strip() != str(content.get("BILIBILI_TITLE", "")).strip():
            errors.append("output/bilibili-title.txt is stale; repackage the reviewed Bilibili title")

    tts_path = episode_dir / "input" / "tts_chunks.json"
    if tts_path.is_file():
        try:
            tts_manifest = load_json(tts_path)
        except ValueError as error:
            errors.append(str(error))
        else:
            chunks = tts_manifest.get("chunks", []) if isinstance(tts_manifest, dict) else []
            packed_text = "".join(
                str(chunk.get("text", ""))
                for chunk in chunks
                if isinstance(chunk, dict)
            )
            # Synthesis can add sentence line breaks without changing any word,
            # number or punctuation in the approved narration.
            if "".join(packed_text.split()) != "".join(canonical_spoken.split()):
                errors.append(
                    "input/tts_chunks.json text does not match the locked narration; regenerate chunks before TTS"
                )

    for name in ("captions.json", "cue.json", "sources.json"):
        public_path = episode_dir / "public" / name
        output_path = output_dir / name
        if public_path.is_file() and output_path.is_file():
            if public_path.read_bytes() != output_path.read_bytes():
                errors.append(f"output/{name} is stale relative to public/{name}; repackage the current episode")

    package_manifest_path = output_dir / "package-manifest.json"
    if package_manifest_path.is_file():
        try:
            package_manifest = load_json(package_manifest_path)
        except ValueError as error:
            errors.append(str(error))
        else:
            if package_manifest.get("narrationSha256") != sha256_text(expected_narration_file):
                errors.append("package-manifest.json narrationSha256 does not match the current script")
            if package_manifest.get("ttsTextSha256") != sha256_text(canonical_spoken):
                errors.append("package-manifest.json ttsTextSha256 does not match the current TTS chunks")
    return errors


def validate_final(episode_dir: Path, facts: dict[str, Any], content: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    stamp = episode_dir.name.replace("-", "")
    output = episode_dir / "output"
    expected = {
        "video": output / f"final-ai-news-{stamp}.mp4",
        "landscapeCover": output / f"cover-landscape-{stamp}.png",
        "portraitCover": output / f"cover-portrait-{stamp}.png",
        "captions": output / "captions.json",
        "cue": output / "cue.json",
        "sources": output / "sources.json",
        "narration": output / "final-narration.txt",
        "douyinCopy": output / "douyin-copy.txt",
        "wechatCopy": output / "wechat-video-copy.txt",
    }
    if int(content.get("PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2:
        expected["bilibiliTitle"] = output / "bilibili-title.txt"
    for label, path in expected.items():
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"Missing final deliverable {label}: {path}")
    if errors:
        return errors

    errors.extend(validate_artifact_consistency(episode_dir, content))

    try:
        media = ffprobe_media(expected["video"])
        streams = media.get("streams", [])
        videos = [stream for stream in streams if stream.get("codec_type") == "video"]
        audios = [stream for stream in streams if stream.get("codec_type") == "audio"]
        if len(videos) != 1 or len(audios) != 1:
            errors.append("Final MP4 must contain exactly one video and one audio stream")
        else:
            layout = geometry(profile_name(content))
            if int(videos[0].get("width", 0)) != layout["width"] or int(videos[0].get("height", 0)) != layout["height"]:
                errors.append(f"Final MP4 is not {layout['width']}x{layout['height']}")
            if profile_name(content) == LANDSCAPE and videos[0].get("avg_frame_rate") != "30/1":
                errors.append("Final landscape MP4 must be 30fps")
        duration_ms = round(float(media.get("format", {}).get("duration", 0)) * 1000)
        expected_duration = int(facts.get("programDurationMs",facts.get("mediabunnyAudioDurationMs", 0)))
        if (
            episode_dir.name >= EPISODE_DURATION_POLICY_START_DATE
            and duration_ms > MAX_EPISODE_DURATION_MS
        ):
            errors.append(
                f"Final MP4 duration {duration_ms}ms exceeds the hard "
                f"{MAX_EPISODE_DURATION_MS}ms limit"
            )
        if expected_duration and abs(duration_ms - expected_duration) > 700:
            errors.append(
                f"Final MP4 duration {duration_ms}ms differs from audio {expected_duration}ms"
            )
        facts["finalMedia"] = media
    except (ValueError, json.JSONDecodeError) as error:
        errors.append(str(error))

    try:
        cover_meta = json.loads((episode_dir / "public/cover-data.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        cover_meta = {}
    landscape_size = (1280, 720) if cover_meta.get("landscapeProfile") == "bilibili-16x9-v1" else (1146, 716)
    for label, expected_size in (
        ("landscapeCover", landscape_size),
        ("portraitCover", (1080, 1440)),
    ):
        try:
            _, width, height = image_dimensions(expected[label])
            if (width, height) != expected_size:
                errors.append(
                    f"{label} is {width}x{height}, expected {expected_size[0]}x{expected_size[1]}"
                )
        except (OSError, ValueError) as error:
            errors.append(f"Invalid {label}: {error}")
    from cover_layout import validate_cover_outputs
    cover_output_errors, cover_output_facts = validate_cover_outputs(episode_dir)
    errors.extend(cover_output_errors)
    facts['coverOutputs'] = cover_output_facts
    if episode_dir.name >= "2026-09-01" and episode_dir.name < SAME_CONTEXT_VISUAL_REVIEW_START_DATE:
        draft_errors, draft_facts = validate_visual_draft_review(episode_dir)
        facts["freshContextVisualDraftReview"] = draft_facts
        errors.extend(f"Fresh-context visual review: {error}" for error in draft_errors)
    if episode_dir.name >= SAME_CONTEXT_VISUAL_REVIEW_START_DATE:
        same_errors, same_facts = validate_same_context_review(episode_dir)
        facts["sameContextVisualReview"] = same_facts
        errors.extend(same_errors)
    return errors


def validate_same_context_review(episode_dir: Path) -> tuple[list[str], dict[str, Any]]:
    """同上下文终检：当前制作 AI 完整播放一次成片并检查首/中/尾三帧。

    替代已取消的冷上下文复核。报告绑定当前 MP4 的 SHA256，重渲染后旧报告失效。
    """

    import hashlib

    errors: list[str] = []
    stamp = episode_dir.name.replace("-", "")
    video_path = episode_dir / "output" / f"final-ai-news-{stamp}.mp4"
    review_path = episode_dir / "qa" / "visual_review.json"
    facts: dict[str, Any] = {"report": str(review_path)}
    if not review_path.is_file():
        return [f"Missing same-context visual review: {review_path}"], facts
    try:
        review = load_json(review_path)
    except ValueError as error:
        return [str(error)], facts
    if not isinstance(review, dict):
        return ["qa/visual_review.json is not a JSON object"], facts
    if review.get("status") != "passed":
        errors.append("Same-context visual review status is not passed.")
    if review.get("reviewMode") == "frame-sequence":
        from final_visual_sequence import validate_sequence
        timeline = load_json(episode_dir / "public/cue.json")
        captions = load_json(episode_dir / "public/captions.json")
        if isinstance(captions, dict): captions = captions["captions"]
        errors.extend(validate_sequence(episode_dir, video_path, review, timeline, captions))
    elif review.get("fullWatchCompleted") is not True:
        errors.append("Same-context visual review must confirm playback or an honestly identified, complete frame-sequence review.")
    if video_path.is_file():
        digest = hashlib.sha256()
        with video_path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        actual = digest.hexdigest().upper()
        facts["reviewedVideoSha256"] = actual
        if str(review.get("reviewedVideoSha256", "")).upper() != actual:
            errors.append("Same-context visual review belongs to a different render; re-watch after re-rendering.")
    else:
        errors.append(f"Missing final video for same-context review: {video_path}")
    frames = review.get("representativeFramesChecked", [])
    if not isinstance(frames, list) or {str(item.get("label", "")) for item in frames if isinstance(item, dict)} != {"start", "middle", "end"}:
        errors.append("Same-context visual review must check start/middle/end representative frames.")
    checks = review.get("checks", {})
    if not isinstance(checks, dict) or any(checks.get(key) is not True for key in REQUIRED_SAME_CONTEXT_VISUAL_CHECKS):
        errors.append("Same-context visual review is missing a required visual check.")
    return errors, facts


def write_report(episode_dir: Path, stage: str, status: str, errors: list[str], facts: dict[str, Any]) -> None:
    qa_dir = episode_dir / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "episodeDate": episode_dir.name,
        "stage": stage,
        "status": status,
        "errors": errors,
        "facts": facts,
    }
    (qa_dir / f"release-check-{stage}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if stage == "final":
        output = episode_dir / "output"
        output.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# QA 检查结果｜{episode_dir.name}",
            "",
            f"- 状态：{'通过' if status == 'passed' else '未通过'}",
            f"- 音频时长：{facts.get('mediabunnyAudioDurationMs', '未读取')} ms",
            f"- 对齐相似度：{facts.get('alignmentSimilarity', '未读取')}",
            f"- 章节数：{facts.get('topicCount', '未读取')}",
            f"- cue / 字幕：{facts.get('cueCount', '未读取')} / {facts.get('captionCount', '未读取')}",
            f"- 真实证据图：{facts.get('evidence', {}).get('checkedEvidenceCues', '未读取')}",
            "",
            "## 错误",
            "",
        ]
        lines.extend([f"- {error}" for error in errors] or ["- 无"])
        (output / "qa-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run non-bypassable episode release gates.")
    parser.add_argument("--date", required=True)
    parser.add_argument("--stage", choices=("pre-render", "final"), default="pre-render")
    args = parser.parse_args()
    episode_dir = PROJECT_DIR / validate_date(args.date)
    errors, facts = validate_pre_render(episode_dir)
    if args.stage == "final" and not errors:
        # validate_pre_render keeps the loaded content local; reload it here so
        # final-package checks compare output files with the exact script used
        # by the pre-render gate.
        content_path = episode_dir / "script" / "content.py"
        content = load_content(content_path)
        errors.extend(validate_final(episode_dir, facts, content))
    status = "failed" if errors else "passed"
    write_report(episode_dir, args.stage, status, errors, facts)
    print(
        json.dumps(
            {
                "episodeDate": episode_dir.name,
                "stage": args.stage,
                "status": status,
                "errorCount": len(errors),
                "errors": errors,
                "facts": facts,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

