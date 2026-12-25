from __future__ import annotations

import argparse
import filecmp
import hashlib
import json
from pathlib import Path

from episode_paths import PROJECT_DIR
from voice_profiles import load_profile, validate_assets
from title_style import heya_assets
from verify_dbskill_lock import codex_skills_root, verify_lock
from build_account_sfx import validate_shared_assets


EXPECTED_ROOT = Path(r"D:\CodexProject\video-v2")
SKILLS = ("ai-topic-video-production", "ai-topic-narration-editor")


def sha256(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes())
    return digest.hexdigest().upper()


def compare_tree(source: Path, destination: Path) -> list[str]:
    errors: list[str] = []
    for path in source.rglob("*"):
        if path.is_file():
            relative = path.relative_to(source)
            other = destination / relative
            if not other.is_file() or not filecmp.cmp(path, other, shallow=False):
                errors.append(relative.as_posix())
    return sorted(errors)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    errors: list[str] = []
    facts: dict[str, object] = {"projectRoot": str(PROJECT_DIR)}
    from workflow_integrity import issues
    integrity = issues()
    errors.extend(integrity)
    facts['workflowIntegrity'] = 'failed' if integrity else 'approved'
    heya_errors, heya_hashes = heya_assets()
    errors.extend(heya_errors)
    facts['heyaTitleGuide'] = heya_hashes
    if PROJECT_DIR.resolve() != EXPECTED_ROOT.resolve():
        errors.append(f"Project root is not canonical: {PROJECT_DIR}")
    identity = json.loads((PROJECT_DIR / "project.identity.json").read_text(encoding="utf-8"))
    if identity.get("projectId") != "ai-topic-video-production":
        errors.append("project.identity.json has the wrong projectId.")
    required = (
        "references/README.md", "references/effects-library/README.md",
        "references/editing-templates/README.md", "references/editing-templates/catalog.json",
        "references/editing-templates/beat-photo-intro/README.md", "scripts/editing_templates.py",
        'references/topic-visual-production.md','scripts/text_selection.py','scripts/prepare_text_selection.py',
        'scripts/glyph_measurement.py', 'scripts/measure_evidence_text.py', 'scripts/recognize_evidence_text.ps1',
        'scripts/prepare_scroll_reading.py', 'scripts/scroll_reading.py', 'src/visual-reading.cjs',
        'scripts/story_beats.py', 'scripts/evidence_text_lift.py', 'scripts/aa_score_focus.py',
        'scripts/topic_motion_search.py', 'scripts/x_source_framing.py', 'scripts/workflow_integrity.py',
        'src/StoryBeats.tsx', 'src/TextGlass.tsx', 'src/ChartScoreGlass.tsx',
        'scripts/video_sync.py','src/TextSelection.tsx','src/text-selection.cjs','scripts/record_webpage_scroll_cdp.mjs',
        'src/SeriesBackground.tsx',
        'references/capture-cleanliness.md',
        'scripts/clean_production_cache.ps1',
        'references/supplied-video-intake.md',
        'scripts/extract_reference_media.py',

        "scripts/finalize_topic_audio.py", "scripts/topic_image_motion.py", "references/topic-image-motion.json", "references/topic-image-motion.md", "src/ImageTransition.tsx", "src/image-transition.cjs",
        "scripts/topic_soundtrack.py", "references/topic-soundtrack.json", "references/music/topic-bgm-60s.wav",
        "src/topic-bgm-rhythm.json", "src/PurpleCodeRhythm.tsx", "src/soundtrack-clock.cjs",
        'scripts/source_focus.py', 'src/SourceFocus.tsx', 'src/source-focus-geometry.cjs',
        'scripts/selected_x_materials.py', 'scripts/register_selected_x_capture.py',
        'references/source-focus-workflow.md', 'references/selected-original-post-workflow.md',
        "scripts/discover_source_media.py", "scripts/source_media_review.py",
        "scripts/media_selection_priority.py", "scripts/chinese_evidence.py", "src/EvidenceTranslation.tsx",
        "references/evidence-selection-priority.md",
        "scripts/repair_tts_chunks.py", "scripts/tts_repair.py", "scripts/follow_ending.py",
        "src/FollowEnding.tsx", "references/tts-local-recovery.md", "references/follow-ending.md",
        "src/UiSounds.tsx", "scripts/account_motion.py", "scripts/build_account_sfx.py",
        "references/account-motion.md", "references/motion-design-references.md",
        "public/sounds/follow-dingdong.wav", "public/sounds/follow-dingdong.provenance.json",
        "public/branding/account-avatar.png", "public/branding/account-avatar.provenance.json",
        "references/sounds/follow-click-first.wav", "references/sounds/follow-click-first.source.json",
        "references/sounds/follow-confirmation-first.wav", "references/sounds/follow-confirmation-first.source.json",
        "references/sounds/follow-source-mouse.mp4", "references/sounds/follow-source-confirmation.mp4",
        "scripts/record_interactive_demo.mjs", "scripts/visual_story_policy.py", "references/demo-first-chinese-visuals.md",
        "references/account-cover-family.md", "src/AccountSeriesCover.tsx", "scripts/account_cover_family.py",
        "public/fonts/fusion-pixel-12px-monospaced-zh_hans.otf.woff2", "public/fonts/OFL-FusionPixel.txt", "public/fonts/pixel-header-source.json",
        "references/execution-and-recovery.md", "scripts/voiceover_pipeline.py",
        "scripts/audio_pipeline_preflight.py", "scripts/production_status.py",
        "scripts/alignment_model.py", "scripts/voiceover_downstream.ps1",
        "tools/generation_checkpoint.py", "tools/voice_drift_summary.py", "scripts/release_binding.py",
        "references/current-voice.md", "references/voice/profiles.json", "scripts/voice_profiles.py",
        "references/production-flow.md", "references/multi-author-writing-guide.md",
        "references/heya-title-style.md", "scripts/title_policy.py",
        "references/visual-v5.md", "references/chatgpt-single-topic-material-prompt.md",
        "references/media-sourcing-and-quality.md", "scripts/probe_media_quality.py",
        "scripts/visual_v5.py", "scripts/import_user_screenshot.py", "src/VisualV5.tsx",
        "AGENTS.md", "START-HERE.md", "AI单热点深讲视频制作工作流.md",
        "references/cover-imagegen-contract.md",
        "references/dbskill-lock.json", "references/dbskill-invocation-schema.md",
        "references/editorial-voice.md",
        "references/evidence-examples/official-article-good-content-crop.png",
        "references/evidence-examples/official-article-bad-full-page.png",
        "references/codex-narration-automation-prompt.md",
        "references/ChatGPT定时任务-单热点素材包提示词.md",
        "src/Composition.tsx", "src/Root.tsx",
        "scripts/release_check.py", "scripts/review_narration.py",
        "scripts/lock_user_narration.py", "scripts/lock_derived_content.py", "scripts/spoken_aliases.py",
        "scripts/verify_dbskill_lock.py", "scripts/record_dbskill_invocation.py",
        "scripts/register_cover_imagegen.py", "scripts/validate_evidence_assets.py",
    )
    for relative in required:
        if not (PROJECT_DIR / relative).is_file():
            errors.append(f"Missing required project file: {relative}")
    errors.extend(validate_shared_assets(PROJECT_DIR))
    from create_episode import COVER_DATA, CONTENT_TEMPLATE
    template_values: dict[str, object] = {}
    exec(compile(CONTENT_TEMPLATE, "<new episode template>", "exec"), template_values)
    from spoken_aliases import SPOKEN_METRICS_B
    for flag, expected in (("ACCOUNT_MOTION_POLICY_VERSION", 2), ("FOLLOW_ENDING_ENABLED", True), ("FOLLOW_ENDING_POLICY", "after-narration-v2"), ("SOURCE_MEDIA_DISCOVERY_POLICY", "selected-source-media-v2"), ("TTS_TEXT_POLICY", SPOKEN_METRICS_B)):
        if template_values.get(flag) != expected:
            errors.append(f"New episode scaffold must use {flag}={expected!r}.")
    from chinese_evidence import POLICY as ARTICLE_POLICY
    from narration_pace import NATIVE
    from tts_direction import MAGIC_B,validate_route
    try:
        validate_route(template_values)
    except (OSError, ValueError) as exc:
        errors.append(str(exc))
    from story_beats import REACTION_REVIEW_POLICY
    for flag, policy in (("CHINESE_EVIDENCE_POLICY", ARTICLE_POLICY),
                         ("TOPIC_REACTION_REVIEW_POLICY", REACTION_REVIEW_POLICY),
                         ("AUDIO_PACE_POLICY", NATIVE),
                         ("TTS_ROUTING_POLICY", MAGIC_B)):
        if template_values.get(flag) != policy:
            errors.append(f"New episode scaffold must retain {flag}={policy!r}.")
    if template_values.get("VISUAL_STORY_POLICY_VERSION") != 2 or template_values.get("VISUAL_STORY_PLAN_FILE") != "data/visual_story_plan.json":
        errors.append("New hotspot scaffold must retain the per-example visual story v2 policy.")
    from topic_motion_search import ACTIVE_POLICY as VISUAL_SEARCH_POLICY
    if template_values.get("MOTION_SEARCH_POLICY") != VISUAL_SEARCH_POLICY:
        errors.append("New hotspot scaffold must check supplementary images and motion before the first draft.")
    from topic_image_motion import CURRENT_VERSION as IMAGE_SWITCH_VERSION
    if template_values.get("TOPIC_IMAGE_SWITCH_POLICY_VERSION") != IMAGE_SWITCH_VERSION:
        errors.append("New hotspot scaffold must activate independent evidence image switches.")
    visual = (template_values.get("TOPIC") or {}).get("visualPlan", {})
    from media_stage import CURRENT_PRESENTATION
    if visual.get("presentationVersion") != CURRENT_PRESENTATION or visual.get("layoutVersion") != 5 or visual.get("watermarkText") != "今天ai圈发生了什么":
        errors.append("New hotspot scaffold must use the fixed evidence stage and series watermark.")
    if COVER_DATA.get("coverStyle") != "account-series-v2" or COVER_DATA.get("seriesKind") != "topic":
        errors.append("New hotspot scaffold must use the account-series-v2 single-header/official-Logo cover.")
    from cover_layout import publish_only, cover_deliverables
    sizes = {key: value[1] for key, value in cover_deliverables(PROJECT_DIR/'template', COVER_DATA).items()}
    if not publish_only(COVER_DATA) or sizes != {'portrait': (1080, 1440), 'bilibili43': (1280, 960)}:
        errors.append('New hotspot scaffold must render a native 1280x960 and a 1080x1440 cover only.')
    corpus = PROJECT_DIR / "references/editorial-reference-corpus"
    manifest_path = corpus / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        corpus_files = manifest.get("files", [])
        facts["externalWritingSamples"] = len([r for r in corpus_files if str(r.get("file", "")).startswith("raw-corpus/")])
        if facts["externalWritingSamples"] != 15:
            errors.append("The external writing reference corpus must retain the 15 supplied transcripts.")
        for record in corpus_files:
            path = (corpus / str(record.get("file", ""))).resolve()
            if not path.is_relative_to(corpus.resolve()) or not path.is_file() or sha256(path) != str(record.get("sha256", "")).upper():
                errors.append(f"External reference corpus missing/changed: {record.get('file')}")
    else:
        errors.append("Missing external writing corpus manifest.")
    warnings = []
    voice_registry = json.loads((PROJECT_DIR / "references/voice/profiles.json").read_text(encoding="utf-8"))
    facts["defaultVoiceId"] = voice_registry["defaultVoiceId"]
    for voice_id in voice_registry["profiles"]:
        errors.extend(validate_assets(load_profile(voice_id)))
    runtime_path = PROJECT_DIR / "runtime.paths.json"
    runtime = json.loads(runtime_path.read_text(encoding="utf-8")) if runtime_path.is_file() else {}
    for key in ("ttsPython", "ttsModel", "ttsGenerator", "ttsConfig", "ttsDoctor", "ttsWebuiLauncher", "speakerEvaluationPython", "speakerEvaluationModel", "workflowPython", "nodeExecutable", "pnpmModule", "alignmentRuntime", "whisperModelRoot", "chromeExecutable"):
        value = Path(str(runtime.get(key, "")))
        if not value.exists():
            errors.append(f"Configured runtime path is missing: {key}={value}")
    global_root = codex_skills_root()
    skill_differences: dict[str, list[str]] = {}
    for name in SKILLS:
        differences = compare_tree(PROJECT_DIR / "skills" / name, global_root / name)
        skill_differences[name] = differences
        if differences:
            errors.append(f"Project/global skill mismatch for {name}: {', '.join(differences)}")
    facts["skillDifferences"] = skill_differences
    dbskill_errors, dbskill_facts = verify_lock()
    facts["dbskillLock"] = dbskill_facts
    errors.extend(dbskill_errors)
    status = "failed" if errors else "passed"
    print(json.dumps({"status": status, "errors": errors, "warnings": warnings, "facts": facts}, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
