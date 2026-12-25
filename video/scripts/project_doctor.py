from __future__ import annotations

import json
from pathlib import Path

from episode_paths import PROJECT_DIR, read_configured_date
from narration_review import guardrail_self_check
from verify_dbskill_lock import verify_lock
from create_episode import CONTENT_TEMPLATE, COVER_DATA_TEMPLATE
from voice_naturalness import POLICY_START_DATE as VOICE_POLICY_START_DATE, check_reference_binding, check_seed_binding, FIXED_SEED_START_DATE
from voice_review import review_policy, OBJECTIVE_REVIEW_POLICY, OBJECTIVE_REVIEW_START_DATE
from build_account_sfx import validate_shared_assets


def main() -> None:
    errors: list[str] = []
    warnings: list[str] = []
    from daily_minimax_tts import PROFILE_PATH, profile_errors
    template_settings = {}
    exec(CONTENT_TEMPLATE, template_settings)
    errors.extend(profile_errors(template_settings))
    from minimax_synthesis import MAX_REQUESTS
    profile = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))
    if (MAX_REQUESTS != 1 or profile.get('maxSynthesisRequestsPerEpisode') != 1
            or profile.get('automaticSynthesisRetries') is not False
            or template_settings.get('TTS_SYNTHESIS_MAX_REQUESTS') != 1):
        errors.append('Daily MiniMax must enforce one shared synthesis request per episode, with no automatic retry.')
    if not (PROJECT_DIR / 'scripts/minimax_synthesis.py').is_file():
        errors.append('Daily MiniMax final-text and one-request submission guard is missing.')
    for relative in ("references/daily-tts-profile.json", "references/minimax-daily-workflow.md", "scripts/daily_minimax_tts.py"):
        if not (PROJECT_DIR / relative).is_file():
            errors.append(f"日报 MiniMax 制作入口缺失：{relative}")
    identity_path = PROJECT_DIR / "project.identity.json"
    try:
        identity = json.loads(identity_path.read_text(encoding="utf-8"))
        canonical = Path(identity["canonicalRoot"])
        if canonical.resolve() != PROJECT_DIR.resolve():
            errors.append(
                f"当前目录不是主项目：应使用 {canonical}，当前为 {PROJECT_DIR}"
            )
    except (OSError, KeyError, json.JSONDecodeError) as error:
        errors.append(f"项目身份配置无效：{error}")

    required = (
        'src/SeriesBackground.tsx',
        'references/capture-cleanliness.md',
        'scripts/clean_production_cache.ps1',
        'src/DailyWaveBackground.tsx',

        'scripts/source_focus.py', 'src/SourceFocus.tsx', 'src/source-focus-geometry.cjs',
        'scripts/selected_x_materials.py', 'scripts/register_selected_x_capture.py',
        'references/source-focus-workflow.md', 'references/selected-original-post-workflow.md',
        'references/voice-short-phrases.md',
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
        "references/account-cover-family.md", "src/AccountSeriesCover.tsx", "scripts/account_cover_family.py",
        "references/fonts/fusion-pixel-12px-monospaced-zh_hans.otf.woff2", "references/fonts/OFL-FusionPixel.txt", "references/fonts/pixel-header-source.json",
        "AGENTS.md",
        "package.json",
        "pnpm-lock.yaml",
        "episode.config.json",
        "AI新闻短视频制作工作流-v2.md",
        "references/daily-research-workflow.md",
        "references/x-account-watchlist.json",
        "references/user-x-screenshot-workflow.md",
        "references/chatgpt-daily-brief-prompt.md",
        "references/automatic-editorial-workflow.md",
        "references/daily-discovery-feeds.json",
        "references/daily-source-radar.json",
        "references/daily-research-access.md",
        "scripts/collect_daily_candidates.py",
        "scripts/build_daily_radar.py",
        "scripts/research_x_materials.py",
        "scripts/editorial_selection.py",
        "scripts/title_policy.py",
        "scripts/daily_motion.py",
        "src/daily-motion.json",
        "src/daily-source-motion.ts",
        "scripts/user_x_materials.py",
        "references/editorial-voice.md",
        "references/editorial-examples.jsonl",
        "references/editorial-samples/qwen3.8-flash-next.md",
        "references/editorial-samples/glm-5.3-flash.md",
        "references/editorial-samples/qwen3.8-flash-price.md",
        "references/editorial-samples/wan3-workflow.md",
        "references/editorial-samples/agent-security-incident.md",
        "references/dbskill-lock.json",
        "skills/ai-news-video-production/SKILL.md",
        "skills/ai-news-video-production/references/production-contract.md",
        "skills/ai-news-video-production/references/editorial-quality-contract.md",
        "skills/ai-news-video-production/references/visual-shadow-review-contract.md",
        "skills/ai-news-video-production/references/visual-draft-review-contract.md",
        "skills/ai-news-video-production/references/visual-shadow-report.schema.json",
        "skills/ai-news-video-production/references/visual-shadow-human-review.schema.json",
        "skills/ai-news-narration-editor/SKILL.md",
        "skills/ai-news-narration-editor/references/narration-review-schema.md",
        "src/Composition.tsx",
        "src/CaptionLayer.tsx",
        "src/LandscapeDaily.tsx",
        "src/daily-layouts.json",
        "scripts/daily_layout.py",
        "scripts/daily_video_media.py",
        "references/daily-landscape-visuals.md",
        "references/daily-reference-analysis-20261003.md",
        "scripts/release_check.py",
        "scripts/prepare_visual_shadow_review.py",
        "scripts/validate_visual_shadow_review.py",
        "scripts/validate_visual_draft_review.py",
        "scripts/test_visual_draft_review.py",
        "scripts/test_visual_shadow_review.py",
        "scripts/review_editorial_quality.py",
        "scripts/validate_topic_selection.py",
        "scripts/render_episode.ps1",
        "scripts/run_python.ps1",
        "scripts/sync_ai_news_skills.py",
        "scripts/verify_dbskill_lock.py",
        "scripts/record_dbskill_invocation.py",
        "scripts/voice_naturalness.py",
        "scripts/voice_review.py",
        "scripts/review_voice_objective.py",
        "references/voice-naturalness.md",
    )
    for relative in required:
        if not (PROJECT_DIR / relative).is_file():
            errors.append(f"缺少项目文件：{relative}")

    for shared in ('shared-resources.json', 'tools/maintenance/clean_production_cache.ps1',
                   'tools/audio-analysis/analyze_voice_prosody.py',
                   'tools/alignment-runtime/faster_whisper/__init__.py',
                   'models/whisper/models--Systran--faster-whisper-small'):
        if not (PROJECT_DIR.parent/shared).exists():
            errors.append(f'缺少根目录共享资源：{shared}')

    errors.extend(validate_shared_assets(PROJECT_DIR))
    composition_path = PROJECT_DIR / "src" / "Composition.tsx"
    if composition_path.is_file():
        composition = composition_path.read_text(encoding="utf-8")
        if "const HEADLINES" in composition:
            errors.append("Composition.tsx 仍包含按期写死的 HEADLINES")
        if "cueDataJson" not in composition or "headlineLines" not in composition:
            errors.append("Composition.tsx 未使用本期 cue 数据驱动标题")
        if "focusMarks" not in composition or "EvidenceFocusMarks" not in composition:
            errors.append("Composition.tsx 未实现 cue 驱动的真实证据重点标注层")
        for stale_term in (
            "Google Earth AI",
            "MiniMax H3 ·",
            "DeepSeek V4 Flash",
            "GEMINI ROBOTICS 2",
        ):
            if stale_term in composition:
                errors.append(f"Composition.tsx 仍包含旧期新闻：{stale_term}")

    if not (PROJECT_DIR / "node_modules" / ".bin" / "remotion.CMD").is_file():
        warnings.append("node_modules 尚未准备；先运行 pnpm install --offline 或 pnpm install")

    for relative in (
        "references/voicechanger-upset-girl-preview.mp3",
        "references/upset-girl-transcript.txt",
        "references/upset-girl-instruct.txt",
        "references/mambo-fish-public-sample.mp3",
        "references/mambo-transcript.txt",
        "references/mambo-instruct.txt",
    ):
        path = PROJECT_DIR / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"本地音色参考缺失或为空：{relative}")

    global_skill_pairs = (
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "SKILL.md",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "SKILL.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "production-contract.md",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "production-contract.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "editorial-quality-contract.md",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "editorial-quality-contract.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "visual-shadow-review-contract.md",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "visual-shadow-review-contract.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "visual-draft-review-contract.md",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "visual-draft-review-contract.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "visual-shadow-report.schema.json",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "visual-shadow-report.schema.json",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-video-production" / "references" / "visual-shadow-human-review.schema.json",
            Path.home() / ".codex" / "skills" / "ai-news-video-production" / "references" / "visual-shadow-human-review.schema.json",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-narration-editor" / "SKILL.md",
            Path.home() / ".codex" / "skills" / "ai-news-narration-editor" / "SKILL.md",
        ),
        (
            PROJECT_DIR / "skills" / "ai-news-narration-editor" / "references" / "narration-review-schema.md",
            Path.home() / ".codex" / "skills" / "ai-news-narration-editor" / "references" / "narration-review-schema.md",
        ),
    )
    template_values = {}
    exec(compile(CONTENT_TEMPLATE, "<new episode template>", "exec"), template_values)
    for flag, expected in (("ACCOUNT_MOTION_POLICY_VERSION", 2), ("FOLLOW_ENDING_ENABLED", True), ("FOLLOW_ENDING_POLICY", "after-narration-v2"), ("SOURCE_MEDIA_DISCOVERY_POLICY", "selected-source-media-v2")):
        if template_values.get(flag) != expected:
            errors.append(f"New episode scaffold must use {flag}={expected!r}.")
    errors.extend(check_seed_binding(template_values, FIXED_SEED_START_DATE))
    for flag, expected in (("EDITORIAL_SELECTION_POLICY_VERSION", 1), ("PUBLISH_TITLE_POLICY_VERSION", 2), ("DAILY_MOTION_POLICY_VERSION", 1), ("VISUAL_STORY_POLICY_VERSION", 2)):
        if template_values.get(flag) != expected:
            errors.append(f"新期脚手架默认 {flag} 应为 {expected}")
    errors.extend(check_reference_binding(template_values, VOICE_POLICY_START_DATE))
    for relative in ("scripts/visual_story_policy.py", "scripts/record_interactive_demo.mjs", "references/demo-first-chinese-visuals.md"):
        if not (PROJECT_DIR / relative).is_file():
            errors.append(f"缺少演示优先/中文视觉入口：{relative}")
    for project_skill, global_skill in global_skill_pairs:
        if not global_skill.is_file():
            errors.append(
                f"全局 AI 新闻 Skill 文件缺失：{global_skill}；运行 scripts/sync_ai_news_skills.py --apply"
            )
        elif project_skill.read_bytes() != global_skill.read_bytes():
            errors.append(
                f"全局 AI 新闻 Skill 与项目版不同步：{global_skill}；运行 scripts/sync_ai_news_skills.py --apply"
            )

    errors.extend(f"旁白硬门禁自检失败：{error}" for error in guardrail_self_check())

    dbskill_errors, dbskill_facts = verify_lock()
    errors.extend(f"dbskill 锁定检查失败：{error}" for error in dbskill_errors)

    try:
        json.loads((PROJECT_DIR / "references" / "x-account-watchlist.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"关注账号清单无效：{error}")

    active_date = read_configured_date()
    if active_date and not (PROJECT_DIR / active_date).is_dir():
        errors.append(f"episode.config.json 指向不存在的日期目录：{active_date}")

    template_voice = {}
    exec(CONTENT_TEMPLATE, template_voice)
    if review_policy(template_voice, OBJECTIVE_REVIEW_START_DATE) != OBJECTIVE_REVIEW_POLICY:
        errors.append("New daily scaffold must support measured QA with honest optional listening.")

    if '"coverStyle": "account-series-v2"' not in COVER_DATA_TEMPLATE or '"seriesKind": "daily"' not in COVER_DATA_TEMPLATE:
        errors.append("New daily scaffold must use the account-series-v2 date/large-title/official-Logo cover.")
    result = {
        "project": str(PROJECT_DIR),
        "activeDate": active_date,
        "status": "failed" if errors else "passed",
        "errors": errors,
        "warnings": warnings,
        "ttsProfile": {"engine": profile["voiceSource"], "model": profile["model"], "route": profile["preferredRoute"]},
        "sharedResources": str(PROJECT_DIR.parent / "shared-resources.json"),
        "dbskill": dbskill_facts,
        "nextCommand": "python scripts/create_episode.py --date YYYY-MM-DD",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
