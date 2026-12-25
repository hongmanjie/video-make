from __future__ import annotations

import argparse
import json
from datetime import date

from episode_paths import PROJECT_DIR, validate_date
from user_x_materials import POLICY, POLICY_START_DATE
from research_x_materials import PACK_POLICY, PACK_POLICY_START_DATE, RESEARCH_POLICY


EPISODE_README = """# 本期视频工作目录

目录名称使用本期制作日期：YYYY-MM-DD。

- input：素材包、原始下载文件和待核验链接记录；
- script：最终旁白、章节定义和本期内容配置；
- data：字幕、cue、来源表和音频分析；
- public：Remotion 本期渲染资源；
- output：预览、封面和最终 MP4；
- qa：帧截图、媒体信息和 QA 报告。

不要把本期素材、音频或最终视频放回项目根目录。

先读 references/user-x-screenshot-workflow.md：制作端复用素材包里的用户 X 原图
或上游真实原帖截图，不扫描账号、不重新截图；两类原件分别登记真实来源和哈希。
上游选题研究另按 references/automatic-editorial-workflow.md 执行。

开工顺序：先读取项目文案模型 `references/editorial-voice.md`，按新闻类型选 1—3 个
`references/editorial-samples/` 样本；模型发布/升级/开放权重类选题先找真实性能
对比图，并在旁白审查中写 `storyType` 与 `performanceFocus`；再完成 `data/topic_selection.json`、
`data/narration_review.json` 和 `data/editorial_review.json`。四项 dbskill 必须通过
`scripts/verify_dbskill_lock.py` 并留下 `data/dbskill/` 报告和
`data/dbskill_invocations.json`，全部通过后再锁旁白、按 references/minimax-daily-workflow.md 生成或导入 MiniMax 音频、强制对齐和 cue。
这些文件未通过前不要生成正式音频。

2026-10-03 起新期默认横屏 1920×1080、首句直接讲最强新闻，封面大字＋官方
Logo。画面和原版静音视频字段见 references/daily-landscape-visuals.md；不改旧期。
"""

PUBLISH_COPY_REVIEW_TEMPLATE = """{
  "status": "needs_review",
  "policyVersion": 2,
  "selectedBy": "ai-auto",
  "containsRumor": false,
  "platformTitles": {"douyin": "", "bilibili": ""},
  "heyaSkill": {"readAt": "", "skillSha256": "", "briefSha256": ""},
  "titleCandidates": [],
  "benchmark": {"hisTitleAnatomy": ""}
}
"""

CONTENT_TEMPLATE = """from __future__ import annotations

from typing import Any, Literal


VOICE_SOURCE = "faster-qwen3-tts-local-icl"
VOICE_LABEL = "沮丧女孩（本地完整ICL克隆）"
VOICE_ID = "upset-girl-icl"
VOICE_VERSION = "Qwen3-TTS-0.6B-Base full-ICL"
VOICE_ORIGIN = "user-supplied-upset-girl-chinese-20260913"
VOICE_REFERENCE_PROFILE = "references/voice/upset-girl-zh-20260913/profile.json"
VOICE_REFERENCE = "references/voice/upset-girl-zh-20260913/reference.mp3"
VOICE_REFERENCE_TEXT = "references/voice/upset-girl-zh-20260913/transcript.txt"
VOICE_INSTRUCT = "references/upset-girl-instruct.txt"
VOICE_REVIEW_POLICY = "objective-with-optional-listening-v1"
AUDIO_SPEED = 1.06
TTS_MAX_CHARS = 280
TTS_TARGET_CHARS = 220
TTS_HARD_BREAK_AT_STORY = True
TTS_SEED_BASE = 380627
TTS_SEED_POLICY = "fixed"
TTS_SEED_OVERRIDES = {}
TTS_AUDITION_SEED = 380627
VOICE_PAUSE_POLICY = "breath-preserving-v1"
PAUSE_THRESHOLD_MS = 900
PAUSE_TARGET_MS = 650
LOUDNESS_TARGET_LUFS = -16.0
LOUDNESS_TRUE_PEAK_DB = -1.5
VOICE_BOUNDARY_MAX_F0_DELTA_SEMITONES = 1.5
VOICE_BOUNDARY_MAX_RMS_DELTA_DB = 2.5
VOICE_STORY_BOUNDARY_MAX_RMS_DELTA_DB = 3.0
VOICE_BOUNDARY_MAX_CENTROID_DELTA_HZ = 200.0
VOICE_CHUNK_MAX_F0_DELTA_SEMITONES = 1.5
VOICE_CHUNK_MAX_RMS_DELTA_DB = 2.0
VOICE_CHUNK_MAX_CENTROID_DELTA_HZ = 200.0
VOICE_OVERALL_MAX_F0_SPREAD_SEMITONES = 2.0
VOICE_OVERALL_MAX_CENTROID_SPREAD_HZ = 250.0
ALIGNMENT_MIN_SIMILARITY = 0.90
CAPTION_MIN_CONFIDENCE = 0.90
CAPTION_MAX_CHARS = 32
# 字幕直接保留用户确认稿；读法转换只进入 TTS 输入。
CAPTION_NUMERIC_STYLE = "verbatim"
VIDEO_LAYOUT_PROFILE = "landscape-daily-v1"
DAILY_PRESENTATION_POLICY_VERSION = 2
TTS_CHUNKS_FILE = "input/tts_chunks.json"
NARRATION_REVIEW_FILE = "data/narration_review.json"
NARRATION_REVIEW_VERSION = 4
EDITORIAL_REVIEW_FILE = "data/editorial_review.json"
EDITORIAL_REVIEW_VERSION = 1
TOPIC_SELECTION_FILE = "data/topic_selection.json"
TOPIC_SELECTION_VERSION = 3
EDITORIAL_SELECTION_POLICY_VERSION = 1
PUBLISH_TITLE_POLICY_VERSION = 2
DAILY_MOTION_POLICY_VERSION = 1
SOURCE_MEDIA_DISCOVERY_POLICY = "selected-source-media-v2"
CHINESE_EVIDENCE_POLICY = "chinese-evidence-v2"
FOLLOW_ENDING_ENABLED = True
ACCOUNT_MOTION_POLICY_VERSION = 2
FOLLOW_ENDING_POLICY = "after-narration-v2"
# The 3.6s branded tail follows the unchanged narration/programme track.
VISUAL_STORY_POLICY_VERSION = 2
VISUAL_STORY_PLAN_FILE = "data/visual_story_plan.json"

# 横屏新期第一句直接讲最强新闻；栏目和日期只显示在画面上。
FIXED_INTRO = ""

# 每一期固定使用这一句收束；它是最后一条新闻之后的独立收尾句。
FIXED_OUTRO = "以上就是今天的重点，明天见。"

# Replace these with the final verified audio and real sentence-boundary JSON.
AUDIO_FILE = "voiceover/final_voice.mp3"
BOUNDARY_FILE = "voiceover/final_voice-boundaries.json"
TITLE = ""
BILIBILI_TITLE = ""
CHECKED_AT = ""
DOUYIN_COPY = ""
WECHAT_VIDEO_COPY = ""

NARRATION_SENTENCES: list[str] = []
CUE_DEFS: list[dict[str, Any]] = []
SOURCES: list[dict[str, Any]] = []
# 默认按 references/visual-evidence-workflow.md 主动寻找对应原片和真实操作。
# 每个作者作品/具体使用例子都在 cue.visualExamples 声明 id/anchorText，
# 同一句多个例子逐个列出，anchorText 必须来自本期实际旁白。
# media.exampleIds 与 visual_story_plan 的例子逐一绑定；真实对齐后裁段。
# 生成视频优先同作者同作品原片；操作用真实录屏，结果/精确数值用完整图。
# 图表概览/阅读停稳；完整比较局部优先鼠标按住框选、释放后顺滑放大。
# 成功缓存复用，失败最多 1–3 条有依据路径，同条件不重试。
# Each story's first cue: topicShort is the specific subject name (e.g. ChatGPT,
# Gemini Argon, Anthropic); topicBlurb is one brief approved change, not a paragraph.
# Preserve necessary facts/conditions; no hard truncation. Each sceneKey: 1-2 sceneBlocks
# with title/body; do not pad a quick update. Default to left summary/right evidence.
# Only a complete chart/table or original demonstration may use visualLayout="evidence-wide"
# with a specific visualLayoutReason. Sub-visuals change right evidence; intentional
# new left copy belongs on its cue/new sceneKey, never a transient image label.
# Set unconfirmed=True for rumor cues; keep the uncertainty
# in both speech and the selected publish/cover headline.

# Evidence uses real captures, including retained user and upstream X originals;
# never generate a source-summary card. See references/user-x-screenshot-workflow.md.
# Use PNG/JPG/WEBP files in public/assets/.
# English page text: capture the actual official/X/browser Chinese view first;
# follow references/chinese-capture-execution.md. Do not manufacture unavailable
# attempts or browserTranslationChecked=True for every English asset. Reuse
# a real source observation; parallel_translation is the bounded fallback only.
EvidenceKind = Literal["x-screenshot", "news-screenshot", "real-image"]
CaptureMethod = Literal["browser-screenshot", "source-download", "video-frame", "user-provided-reference", "research-provided-reference", "selected-source-browser-capture"]
TranslationMode = Literal["native", "browser-translated", "original"]
EvidenceAssetRole = Literal["full", "crop"]

# Version 2 makes evidence selection and finished-frame readability explicit.
# Older episodes have no value here and remain on the legacy validator rules.
EVIDENCE_POLICY_VERSION = 2


def evidence(
    asset: str,
    *,
    asset_kind: EvidenceKind,
    capture_url: str,
    capture_method: CaptureMethod,
    source_id: str,
    evidence_use: dict[str, Any],
    readability: dict[str, Any],
    framing_review: dict[str, Any],
    image_width: int,
    image_height: int,
    asset_role: EvidenceAssetRole = "full",
    translation_mode: TranslationMode = "original",
    translation_strategy: dict[str, Any] | None = None,
    capture_provenance: str | None = None,
    crop_lineage: dict[str, Any] | str | None = None,
    scroll: dict[str, float] | None = None,
    content_kind: str = "",
    completeness_review: dict[str, Any] | None = None,
    capture_metadata_asset: str | None = None,
    quality_review: dict[str, Any] | None = None,
    visual_layout: str = "split",
    visible_chinese_excerpt: str = "",
    viewer_text_treatment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    # evidence_use must contain factType/sourceRole/selectionReason and
    # preferredSourceChecked=True. For text or mixed readability, provide
    # targetText/sourceTextHeightPx/contextVisible/identityVisible; the
    # Source glyph size is diagnostic; inspect actual phone-size key content.
    # New evidence uses content-aware-v2 with an explicit readingStrategy.
    # 图表/表格：content_kind 填 "chart"/"table"，并用 completeness_review 记录
    # 四边完整、标题/身份、坐标轴图例（chart）或表头末行（table）；performance/
    # benchmark 类事实必须走这条，不许标成普通文本绕过完整性审查。
    item = {
        "asset": f"assets/{asset}",
        "evidencePolicyVersion": EVIDENCE_POLICY_VERSION,
        "assetRole": asset_role,
        "assetKind": asset_kind,
        "captureUrl": capture_url,
        "captureMethod": capture_method,
        "sourceId": source_id,
        "evidenceUse": evidence_use,
        "readability": {"policy": "content-aware-v2", **readability},
        "framingReview": framing_review,
        "imageWidth": image_width,
        "imageHeight": image_height,
        "translationMode": translation_mode,
        "layoutProfile": VIDEO_LAYOUT_PROFILE,
        "visualLayout": visual_layout,
    }
    if capture_metadata_asset is not None:
        item["captureMetadataAsset"] = capture_metadata_asset
    if quality_review is not None:
        item["qualityReview"] = quality_review
    if translation_strategy is not None:
        item["translationStrategy"] = translation_strategy
    if visible_chinese_excerpt:
        item["visibleChineseExcerpt"] = visible_chinese_excerpt
    if viewer_text_treatment is not None:
        item["viewerTextTreatment"] = viewer_text_treatment
    if content_kind:
        if content_kind not in {"chart", "table", "text", "image", "mixed"}:
            raise ValueError('invalid evidence content_kind')
        item["contentKind"] = content_kind
    if content_kind in {"chart", "table"}:
        if not isinstance(completeness_review, dict) or completeness_review.get("status") != "passed":
            raise ValueError(
                f"Chart/table {asset} needs completeness_review with status=passed "
                "(allContentEdgesVisible, titleOrIdentityVisible, axes/legend or header/last-row)"
            )
        item["contentKind"] = content_kind
        item["completenessReview"] = completeness_review
    if capture_provenance:
        item["captureProvenance"] = capture_provenance
    if crop_lineage is not None:
        item["cropLineage"] = crop_lineage
    # scroll={"from": 0.0, "to": 0.45} pans the visible window of one real tall
    # screenshot downward during this cue; from/to are 0-1 fractions of the
    # pannable range and consecutive cues sharing the asset must chain.
    if scroll is not None:
        item["scroll"] = scroll
    return item


def video_media(
    asset: str, *, source_id: str, source_url: str, asset_sha256: str,
    width: int, height: int, trim_start_ms: int, trim_end_ms: int, shot_id: str,
    purpose: str, relevance_reason: str, quality_review: dict[str, Any] | None = None,
    fact_type: str = "", source_role: str = "",
) -> dict[str, Any]:
    # Real original clips, muted by the renderer. See daily-landscape-visuals.md.
    # Context media never replaces required fact evidence; a missing review fails QA.
    if purpose not in {"evidence", "context"}:
        raise ValueError("video purpose must be evidence or context")
    return {"asset": f"assets/{asset}", "sourceId": source_id, "sourceUrl": source_url,
            "assetSha256": asset_sha256, "width": width, "height": height,
            "trimStartMs": trim_start_ms, "trimEndMs": trim_end_ms, "shotId": shot_id,
            "purpose": purpose, "relevanceReason": relevance_reason,
            "factType": fact_type, "sourceRole": source_role, "qualityReview": quality_review}
"""

# Preserve the previous scaffold for legacy-engine regression fixtures. Existing
# episode content.py files are never rewritten by create_episode.
LEGACY_CONTENT_TEMPLATE = CONTENT_TEMPLATE


def minimax_content_template(template: str) -> str:
    from daily_minimax_tts import PROFILE_PATH
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    values = {
        "VOICE_SOURCE": profile["voiceSource"], "VOICE_LABEL": profile["voiceLabel"],
        "VOICE_ID": profile["voiceId"], "VOICE_VERSION": profile["model"],
        "VOICE_ORIGIN": "minimax-system-voice", "VOICE_REFERENCE_PROFILE": "",
        "VOICE_REFERENCE": "", "VOICE_REFERENCE_TEXT": "", "VOICE_INSTRUCT": "",
        "AUDIO_SPEED": profile["postSpeed"], "TTS_SEED_BASE": None,
        "TTS_SEED_POLICY": "not-applicable", "TTS_AUDITION_SEED": None,
        "VOICE_PAUSE_POLICY": profile["pausePolicy"],
        "LOUDNESS_TARGET_LUFS": profile["loudnessTargetLufs"],
        "LOUDNESS_TRUE_PEAK_DB": profile["truePeakCeilingDb"],
    }
    lines = []
    for line in template.splitlines():
        key = line.partition(" = ")[0]
        lines.append(f"{key} = {values[key]!r}" if key in values else line)
        if key == "AUDIO_SPEED":
            lines.extend((f"TTS_SPEED = {profile['voiceSetting']['speed']!r}",
                          f"TTS_VOLUME = {profile['voiceSetting']['vol']!r}",
                          f"TTS_PITCH = {profile['voiceSetting']['pitch']!r}",
                          f"TTS_SYNTHESIS_MAX_REQUESTS = {profile.get('maxSynthesisRequestsPerEpisode', 1)!r}"))
    return "\n".join(lines) + "\n"


CONTENT_TEMPLATE = minimax_content_template(LEGACY_CONTENT_TEMPLATE)


NARRATION_REVIEW_TEMPLATE = """{
  "version": 4,
  "status": "needs_review",
  "editorialBrief": {
    "styleModel": "",
    "voiceGuide": "references/editorial-voice.md",
    "referenceSamples": [],
    "preferenceExampleIds": [],
    "selectionReason": ""
  },
  "stories": [],
  "dbskillInvocations": {
    "required": true,
    "manifest": "data/dbskill_invocations.json",
    "status": "needs_review",
    "skills": ["dbs-hook", "dbs-ai-check", "dbs-script-flow", "dbs-resonate"]
  },
  "globalChecks": {
    "factsPreserved": false,
    "mechanicalPatternsCleared": false,
    "audienceValueChecked": false,
    "factValueChecked": false,
    "boundaryNecessityChecked": false,
    "audienceAssumptionsChecked": false,
    "connectorLogicChecked": false,
    "sourceResidueCleared": false,
    "fullColdReadCompleted": false,
    "followUpChecked": false,
    "followUpCheckedAt": "",
    "priceAndApiCheck": "not-applicable",
    "performanceCheck": "not-applicable"
  }
}
"""

EDITORIAL_REVIEW_TEMPLATE = """{
  "version": 1,
  "status": "needs_review",
  "editorialBrief": {
    "styleModel": "",
    "voiceGuide": "references/editorial-voice.md",
    "referenceSamples": [],
    "preferenceExampleIds": [],
    "selectionReason": ""
  },
  "frontFiveSecondReview": {
    "independentUnderstandable": false,
    "concreteHook": false,
    "credibility": false,
    "promiseMatch": false,
    "oralFriendly": false,
    "bombSentenceConcrete": false,
    "bombSelectionReason": "",
    "afterIntroSentence": ""
  },
  "aiCheck": {
    "framework": "dbs-ai-check",
    "status": "needs_review",
    "checkedSentenceCount": 0,
    "hits": [],
    "rewriteSummary": ""
  },
  "scriptFlow": {
    "framework": "dbs-script-flow",
    "status": "needs_review",
    "sections": [],
    "unresolvedJumps": [],
    "densityDecision": ""
  },
  "resonance": {
    "framework": "dbs-resonate",
    "status": "needs_review",
    "coreMechanism": "",
    "audienceTakeaway": "",
    "dimensions": {
      "silenceRelief": {"status": "needs_review", "evidence": ""},
      "gratification": {"status": "needs_review", "evidence": ""},
      "stanceFrame": {"status": "needs_review", "evidence": ""},
      "propagationEntry": {"status": "needs_review", "evidence": ""},
      "beliefAction": {"status": "needs_review", "evidence": ""}
    }
  },
  "dbskillInvocations": {
    "required": true,
    "manifest": "data/dbskill_invocations.json",
    "status": "needs_review",
    "skills": ["dbs-hook", "dbs-ai-check", "dbs-script-flow", "dbs-resonate"]
  },
  "rewriteLedger": [],
  "noRewriteReason": "",
  "editorialDecision": {
    "coreTakeaway": "",
    "readyForTts": false
  }
}
"""

VISUAL_REVIEW_TEMPLATE = """{
  "version": 1,
  "status": "needs_review",
  "fullWatchCompleted": false,
  "reviewedVideoSha256": "",
  "representativeFramesChecked": [],
  "checks": {
    "titleReadable": false,
    "evidenceMatchesNarration": false,
    "captionsReadable": false,
    "translationsUsedWhenAvailable": false,
    "mediaReadableAndCentered": false,
    "noBadCropOrBlankSpace": false,
    "focusMarksAccurate": false,
    "noBlackFramesOrOverlaps": false
  },
  "notes": "当前制作 AI 完整播放一次成片后填写：首/中/尾三帧结论，报告绑定当前 MP4 哈希。"
}
"""

TOPIC_SELECTION_TEMPLATE = """{
  "version": 3,
  "status": "needs_review",
  "episodeDate": "{episode_date}",
  "checkedAt": "",
  "materialPack": "input/AI_热点视频素材包_{episode_date}.md",
  "radarFollowUp": {
    "checked": false,
    "scope": [],
    "result": ""
  },
  "rankingPolicy": {
    "directUserFirst": "先比较普通用户和普通 AI 工程师今天会直接遇到的价格、额度、权限、可用性和工作流变化",
    "applied": ""
  },
  "candidates": [],
  "selectedStories": [],
  "watchlistReview": {
    "status": "needs_review",
    "watchlistFile": "references/x-account-watchlist.json",
    "checkedAt": "",
    "minimumAccountsChecked": 3,
    "accounts": [],
    "selectedWatchlistSourceIds": []
  }
}
"""


def topic_selection_template(episode_date: str) -> str:
    payload = json.loads(TOPIC_SELECTION_TEMPLATE.replace("{episode_date}", episode_date))
    if episode_date >= POLICY_START_DATE:
        pack_policy = PACK_POLICY if episode_date >= PACK_POLICY_START_DATE else POLICY
        payload["xSourcePolicy"] = pack_policy
        payload["watchlistReview"] = {"status": "not-required", "reason": pack_policy,
                                     "minimumAccountsChecked": 0, "accounts": []}
        payload["userScreenshotReview"] = {"status": "needs_review", "checkedAt": "", "items": []}
        if pack_policy == PACK_POLICY:
            payload["researchXPolicy"] = RESEARCH_POLICY
            payload["researchScreenshotReview"] = {"status": "not-required", "reason": "no-research-captures", "items": []}
            if episode_date >= "2026-10-07":
                payload["upstreamWorkflowId"] = "independent-daily-v2"
                payload["materialPackWorkflowId"] = ""
                payload["materialPackJson"] = ""
                payload["radarFollowUp"]["scope"] = ["selected-pack-status-and-continuity"]
                payload["productionAccountRescan"] = False
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


COVER_DATA_TEMPLATE = """{{
  "coverStyle": "account-series-v2",
  "seriesKind": "daily",
  "landscapeProfile": "bilibili-16x9-v1",
  "deliveryProfile": "bilibili-dual-v1",
  "date": "{date_label}",
  "titleLine1": "",
  "titleLine2": "",
  "icons": []
}}
"""

# 封面图标：最多 2 个本期热点官方 logo 本地文件，示例：
# "icons": [
#   {{"asset": "assets/icon-claude.png", "label": "Claude", "assetKind": "official-logo",
#     "sourceUrl": "https://www.anthropic.com/brand",
#     "provenance": "Anthropic 官网品牌页下载的官方 logo，未重绘"}}]


def write_click_sound(public_dir) -> None:
    import shutil
    sounds_dir = public_dir / "sounds"
    sounds_dir.mkdir(parents=True, exist_ok=True)
    target = sounds_dir / "click.wav"
    if target.exists():
        return
    source = PROJECT_DIR / "references/sounds/mouse-click.wav"
    if not source.is_file():
        raise FileNotFoundError(f"Missing shared mouse-click asset: {source}")
    shutil.copy2(source, target)


def copy_shared_fonts(public_dir) -> None:
    import shutil
    source = PROJECT_DIR / "references/fonts"
    target = public_dir / "fonts"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("SmileySans-Oblique.woff2", "SmileySans-LICENSE.txt", "source.json",
                 "fusion-pixel-12px-monospaced-zh_hans.otf.woff2", "pixel-header-source.json",
                 "OFL-FusionPixel.txt", "OFL-ArkPixel.txt", "OFL-Cubic11.txt", "OFL-Galmuri.txt"):
        shutil.copy2(source / name, target / name)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        help="本期视频日期，格式 YYYY-MM-DD",
    )
    args = parser.parse_args()
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date

    for relative in (
        "input",
        "script",
        "data",
        "output",
        "qa",
        "public",
        "public/assets",
        "public/voiceover",
    ):
        (episode_dir / relative).mkdir(parents=True, exist_ok=True)
    write_click_sound(episode_dir / "public")
    copy_shared_fonts(episode_dir / "public")
    from follow_ending import provision
    from account_motion import provision_policy
    provision_policy(episode_dir)
    provision(PROJECT_DIR, episode_dir / "public")

    readme_path = episode_dir / "README.md"
    if not readme_path.exists():
        readme_path.write_text(EPISODE_README, encoding="utf-8")

    content_path = episode_dir / "script" / "content.py"
    if not content_path.exists():
        content_path.write_text(CONTENT_TEMPLATE, encoding="utf-8")

    cover_data_path = episode_dir / "public" / "cover-data.json"
    if not cover_data_path.exists():
        cover_data_path.write_text(
            COVER_DATA_TEMPLATE.format(date_label=episode_date.replace("-", ".")),
            encoding="utf-8",
        )

    narration_review_path = episode_dir / "data" / "narration_review.json"
    if not narration_review_path.exists():
        narration_review_path.write_text(NARRATION_REVIEW_TEMPLATE, encoding="utf-8")

    editorial_review_path = episode_dir / "data" / "editorial_review.json"
    if not editorial_review_path.exists():
        editorial_review_path.write_text(EDITORIAL_REVIEW_TEMPLATE, encoding="utf-8")

    topic_selection_path = episode_dir / "data" / "topic_selection.json"
    if not topic_selection_path.exists():
        topic_selection_path.write_text(
            topic_selection_template(episode_date),
            encoding="utf-8",
        )

    visual_review_path = episode_dir / "qa" / "visual_review.json"
    story_plan_path = episode_dir / "data" / "visual_story_plan.json"
    if not story_plan_path.exists():
        story_plan_path.write_text('{"version":2,"segments":[]}\n', encoding="utf-8")
    if not visual_review_path.exists():
        visual_review_path.write_text(VISUAL_REVIEW_TEMPLATE, encoding="utf-8")
    publish_review_path = episode_dir / "data" / "publish_copy_review.json"
    if not publish_review_path.exists():
        publish_review_path.write_text(PUBLISH_COPY_REVIEW_TEMPLATE, encoding="utf-8")

    approval_path = episode_dir / "data" / "narration_approval.json"
    if not approval_path.exists():
        approval_path.write_text('{"status":"awaiting_user","approvedBy":null,"approvedAt":null,"userInstruction":null,"narrationSha256":null}\n', encoding="utf-8")

    print(episode_dir)


if __name__ == "__main__":
    main()
