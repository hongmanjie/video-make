from __future__ import annotations

import argparse
import ast
import json
import shutil
from datetime import date

from episode_paths import PROJECT_DIR, validate_date, episode_date_label, next_episode_id, episode_order
from narration_pace import DEFAULT_TARGET, MEASURED_TRACK, validate_target
from media_stage import CURRENT_PRESENTATION
from cover_layout import PUBLISH_DELIVERY_PROFILE
from voice_profiles import load_profile, constants
import media_review


EPISODE_README = """# 本期单热点视频

- `input/`：用户素材包、原始下载件和核验记录
- `script/`：终稿旁白与 cue/来源配置
- `data/`：选题、旁白、证据、音频、Skill 调用证据和发布 QA
- `public/`：Remotion 本期资源
- `output/`：成片、封面、文案和打包件
- `qa/`：代表帧与媒体检查

本期只读写当前完整期号的工作文件。格式查 [本期审查和填写示例](../references/episode-review.md)，不要打开其他期找样板。配音对齐后和出片后运行 pnpm review:prepare --date 本期完整期号。分别试读本期 MP3、MP4，不能照抄任何历史结论。

从 [项目制作入口](../START-HERE.md) 继续。首稿前复核选题，按 [手机剪辑步骤](../references/phone-editing.md) 找补图与动态素材。完整 X 按原始布局入库；渲染使用真实证据、最终音频和对齐。
"""

EDITORIAL_BRIEF_TEMPLATE = """# 本期文案主编简报｜{episode_date}

- `angleOwner`: `codex`
- `humanAngle`: 
- `workingTitle`: 
- `coreQuestion`: 
- `storyPlan`: 用户只给截图和“开始制作”时，先讲清整组素材的事件主线和关系；不默认改成真假审计。写明观众应听懂什么、如何递进、哪些旧常识不用讲、实际借鉴哪个样本的组织方式。
- `visualOpportunityPlan`: 首稿前查官网、仓库或原帖证据，同时按用途找两类视频。讲到具体结果查同一原片或演示，铺垫和转折查同题的前代演示、相关发布会、产品场景或创作者实测。将实际查阅与选用镜头记在 motionSearch.supplemental。写清补片在哪句切回准确证据，长帖需回看时先引出确切前文。
- `mustKeepFacts`: 
- `mustAvoidClaims`: 
- `preferredMetaphorOrPhrase`: 
- `durationProfile`: `standard-explainer`

说明：如果用户已经给出标题、冲突、类比或因果判断，把 `angleOwner` 改为 `user`，并在 `humanAngle` 原样记录。Codex 核验事实后优先保留该角度，不得擅自改成泛化的“用户应该做什么”。时长档位 `quick-news`、`standard-explainer`、`deep-dive` 只作建议，不凑篇幅；用户指定上限时填写 TOPIC.durationLimitSeconds。外部样本另填 externalReferenceSamples，无需历史改稿样本。
"""

CONTENT_SCAFFOLD = '''from __future__ import annotations

from typing import Any, Literal


__VOICE_DEFAULTS__
# Keep a continuous thought together, including English names and numbers.
# Bound both written input and estimated speech. Recheck the ASR against the lock.
TTS_MAX_CHARS = 360
TTS_TARGET_CHARS = 260
# Fish 朗读复合版本号时只分隔连接符，保留所有英文、数字和显示稿。
TTS_MODEL_SEPARATORS = True
TTS_HARD_BREAK_AT_SECTION = False
TTS_SEED_OVERRIDES: dict[str, int] = {}
TTS_SEED_LOCK = 42
AUDIO_POSTPROCESS_POLICY_VERSION = 2
TOPIC_SOUNDTRACK_POLICY_VERSION = 2
TOPIC_REACTION_SOURCE_POLICY = "bilibili-only-v1"
TOPIC_REACTION_REVIEW_POLICY = "library-review-v1"
VOICE_CONTINUITY_POLICY = "robust-v2"
FINAL_VISUAL_REVIEW_POLICY = "playback-or-sequence-v1"
MEDIA_REVIEW_POLICY = "episode-media-v1"
# Only the middle of measured non-speech pauses is shortened. Whole-chunk
# leading/trailing breath room and all pauses below 300ms are preserved.
PAUSE_THRESHOLD_MS = 300
PAUSE_TARGET_MS = 200
LOUDNESS_TARGET_LUFS = -16.0
LOUDNESS_TRUE_PEAK_DB = -1.5
VOICE_BOUNDARY_MAX_F0_DELTA_SEMITONES = 4.0
VOICE_BOUNDARY_MAX_RMS_DELTA_DB = 3.5
VOICE_BOUNDARY_MAX_CENTROID_DELTA_HZ = 350.0
# Policy 3: alignment is the timeline source only; 0.80 is a usability floor,
# not a quality gate. Noise folding (traditional/number spellings) keeps ASR
# writing variants from draining the score.
ALIGNMENT_MIN_SIMILARITY = 0.80
CAPTION_MIN_CONFIDENCE = 0.90
CAPTION_MAX_CHARS = 24
CAPTION_NUMERIC_STYLE = "verbatim"
NARRATION_REVIEW_FILE = "data/narration_review.json"
NARRATION_SOURCE = "user-provided"
NARRATION_AI_DRAFT_FILE = "input/narration-ai-draft.txt"
NARRATION_USER_FINAL_FILE = "input/narration-user-final.txt"
NARRATION_LOCK_FILE = "data/narration_lock.json"
DERIVED_LOCK_FILE = "data/derived_content_lock.json"
AUDIO_FILE = "voiceover/final_voice.mp3"
BOUNDARY_FILE = "voiceover/final_voice-boundaries.json"

TITLE = ""
BILIBILI_TITLE = ""
PUBLISH_TITLE_POLICY_VERSION = 2
# 顶部两行：第一行写谁发生了什么，第二行补最重要的结果、现状或范围。
# 未证实的消息保留“传出／据称／预测”等状态，不将推测写成既成事实。
# 不复制整句口播，不再创建底部1/2/3概述；细节见references/topic-visual-production.md。
TITLE_LINES = ["", ""]
ACCENT = "#FFD84D"
CHECKED_AT = ""
EVIDENCE_POLICY_VERSION = 5
SOURCE_MEDIA_DISCOVERY_POLICY = "selected-source-media-v2"
MOTION_SEARCH_POLICY = "topic-motion-search-v2"
# 先 pnpm media:scout，后按 references/phone-editing.md 用 read_focus 和真实口播词安排停点。
READING_DIRECTOR_VERSION = 1
# 首稿前实际查找补充图片和动态；时间轴核对所选媒体已接入。
CHINESE_EVIDENCE_POLICY = "chinese-evidence-v3"
FOLLOW_ENDING_ENABLED = True
ACCOUNT_MOTION_POLICY_VERSION = 2
TOPIC_EVIDENCE_MOTION_VERSION = 3
TOPIC_IMAGE_SWITCH_POLICY_VERSION = 2
FOLLOW_ENDING_POLICY = "after-narration-v2"
# The 3.6s branded tail follows the unchanged narration/programme track.
VISUAL_STORY_POLICY_VERSION = 2
VISUAL_STORY_PLAN_FILE = "data/visual_story_plan.json"
EDITORIAL_POLICY_VERSION = 2
AUDIO_QA_POLICY_VERSION = 4
DOUYIN_COPY = ""

TOPIC: dict[str, Any] = {
    "topicId": "topic-01",
    "summary": "",
    "audienceValue": "",
    "eyebrow": "",
    "visualPlan": {"backgroundId": "", "layoutVersion": 5,
        "presentationVersion": __PRESENTATION__, "watermarkText": "今天ai圈发生了什么",
                   "backgroundMotion": "__BACKGROUND__", "diagramTheme": "mac", "rhythmOffsetMs": 0, "studioVersion": 1,
                   "directionPolicyVersion": 3},
    "keyPoints": [],
    "durationProfile": "",
    "durationReason": "",
    "durationLimitSeconds": None,
}

NARRATION_SENTENCES: list[str] = []
CUE_DEFS: list[dict[str, Any]] = []
SOURCES: list[dict[str, Any]] = []

# 默认按 references/visual-evidence-workflow.md 主动寻找对应原片和真实操作。
# 每个作者作品/具体使用例子都在 cue.visualExamples 声明 id/anchorText，
# 同一句多个例子逐个列出，anchorText 必须来自本期实际旁白。
# media.exampleIds 与 visual_story_plan 的例子逐一绑定；真实对齐后裁段。
# 生成视频优先同作者同作品原片；操作用真实录屏，结果/精确数值用完整图。
# 图表概览/阅读停稳；完整比较局部优先鼠标框选后放大。成功缓存复用，失败最多 1–3 条有依据路径，同条件不重试。

MediaKind = Literal["image", "video"]
AssetKind = Literal[
    "official-screenshot", "x-screenshot", "news-screenshot", "product-ui",
    "model-card", "official-chart", "official-image", "official-video-clip",
    "official-webpage-recording",
    "source-image", "source-video-clip",
]
ImageVisualSourceType = Literal[
    "x-post", "x-post-image", "official-article", "hf-page", "hf-image",
    "official-image", "product-ui", "source-article", "source-image",
]
VideoVisualSourceType = Literal["x-post-video", "official-video", "hf-video", "source-video"]
ContentKind = Literal["text", "chart", "table", "visual", "video"]
VideoUsagePeriod = Literal["opening", "middle", "ending"]
TranslationChoice = Literal["not-needed", "x-native", "page-native", "browser", "unavailable"]
TranslationMode = Literal["native", "browser-translated", "original"]


def media(
    asset: str,
    *,
    visual_source_type: ImageVisualSourceType,
    capture_url: str,
    source_id: str,
    fact_ids: list[str],
    why_this_frame: str,
    source_language: Literal["zh", "en", "mixed", "visual"],
    content_kind: Literal["text", "chart", "table", "visual"],
    translation: TranslationChoice = "not-needed",
    translation_unavailable_reason: str = "",
    image_width: int | None = None,
    image_height: int | None = None,
    completeness_review: dict[str, Any] | None = None,
    image_effect: Literal["none", "gentle-reveal"] = "none",
    user_screenshot: dict[str, Any] | None = None,
    visible_chinese_excerpt: str = "",
    viewer_text_treatment: dict[str, Any] | None = None,
    purpose: Literal["evidence", "illustration"] = "evidence",
    relevance: Literal["direct", "context"] = "direct",
    context_label: str = "",
    quality_review: dict[str, Any] | None = None,
    evidence_view: dict[str, Any] | None = None,
    crop_lineage: dict[str, Any] | None = None,
    readability: dict[str, Any] | None = None,
    display_enlargement_reason: str = "",
    image_switch: Literal["quick", "cut", "snap"] | None = None,
) -> dict[str, Any]:
    if content_kind in {"chart", "table"}:
        if not isinstance(completeness_review, dict) or completeness_review.get("status") != "passed":
            raise ValueError(
                f"Chart/table {asset} needs completeness_review=chart_completeness()/table_completeness() "
                "or a detail review with claimContextComplete=True; see references/evidence-presentation.md."
            )
    elif visual_source_type in {"official-article", "hf-image"}:
        haystack = f"{why_this_frame} {asset}".lower()
        chart_hints = (
            "chart", "table", "leaderboard", "柱状", "折线", "曲线", "坐标", "图例",
            "表格", "榜单", "对比表", "数据表", "折线图", "柱状图",
        )
        if any(hint in haystack for hint in chart_hints):
            raise ValueError(
                f"{asset} describes a chart/table ({why_this_frame[:48]}...); "
                "declare content_kind='chart'/'table' with chart_completeness()/table_completeness()."
            )
    asset_kind: dict[str, AssetKind] = {
        "x-post": "x-screenshot",
        "x-post-image": "official-image",
        "official-article": "official-screenshot",
        "hf-page": "model-card",
        "hf-image": "official-image",
        "official-image": "official-image",
        "product-ui": "product-ui",
        "source-article": "news-screenshot",
        "source-image": "source-image",
    }
    capture_method = "source-download" if visual_source_type in {"x-post-image", "hf-image", "official-image", "source-image"} else "browser-element-screenshot"
    if user_screenshot:
        capture_method = "user-supplied-screenshot"
    if translation == "x-native":
        translation_mode, translation_strategy = "browser-translated", "x-native-translation"
    elif translation == "page-native":
        translation_mode, translation_strategy = "browser-translated", "same-page-translation"
    elif translation == "browser":
        translation_mode, translation_strategy = "browser-translated", "browser-translation"
    elif source_language == "zh":
        translation_mode, translation_strategy = "native", "native-chinese"
    else:
        translation_mode, translation_strategy = "original", "keep-original-explain-in-narration"
    return {
        "asset": f"assets/{asset}",
        "kind": "image",
        "presentationPolicyVersion": 2,
        "evidenceView": evidence_view or {"mode": "full", "claim": why_this_frame},
        "cropLineage": crop_lineage,
        "readability": readability,
        "displayEnlargementReason": display_enlargement_reason,
        "purpose": purpose,
        "relevance": relevance,
        "contextLabel": context_label,
        "qualityReview": quality_review,
        "imageEffect": image_effect,
        **({"imageSwitch": image_switch} if image_switch is not None else {}),
        "userScreenshot": user_screenshot,
        "assetKind": asset_kind[visual_source_type],
        "visualSourceType": visual_source_type,
        "contentKind": content_kind,
        "captureUrl": capture_url,
        "captureMethod": capture_method,
        "captureMetadataAsset": (
            f"assets/{asset}.capture.json" if capture_method == "browser-element-screenshot" else None
        ),
        "postCaptureScale": 1.0,
        "completenessReview": completeness_review,
        "sourceId": source_id,
        "factIds": fact_ids,
        "role": "statement",
        "whyThisFrame": why_this_frame,
        "sourceLanguage": source_language,
        "visibleChineseExcerpt": visible_chinese_excerpt,
        "viewerTextTreatment": viewer_text_treatment,
        "translation": translation,
        "translationUnavailableReason": translation_unavailable_reason,
        "translationMode": translation_mode,
        "translationStrategy": translation_strategy,
        "fit": "contain",
        "focus": "50% 50%",
        "trimStartMs": 0,
        "trimEndMs": None,
        "loop": False,
        "imageWidth": image_width,
        "imageHeight": image_height,
        "scroll": None,
        "camera": None,
        "callouts": [],
        "annotationReview": None,
    }


def video_media(
    asset: str,
    *,
    visual_source_type: VideoVisualSourceType,
    capture_url: str,
    source_id: str,
    fact_ids: list[str],
    why_this_frame: str,
    usage_period: VideoUsagePeriod,
    trim_start_ms: int = 0,
    trim_end_ms: int | None = None,
    footage_type: Literal["demo", "person", "event", "scene", "webpage"] = "scene",
    purpose: Literal["evidence", "illustration"] = "evidence",
    relevance: Literal["direct", "context"] = "direct",
    context_label: str = "",
    quality_review: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "asset": f"assets/{asset}",
        "kind": "video",
        "purpose": purpose,
        "relevance": relevance,
        "contextLabel": context_label,
        "qualityReview": quality_review,
        "assetKind": "source-video-clip" if visual_source_type in ("source-video", "x-post-video") else "official-video-clip",
        "visualSourceType": visual_source_type,
        "contentKind": "video",
        "footageType": footage_type,
        "captureUrl": capture_url,
        "captureMethod": "source-download",
        "captureMetadataAsset": None,
        "postCaptureScale": 1.0,
        "completenessReview": None,
        "sourceId": source_id,
        "factIds": fact_ids,
        "role": "context",
        "whyThisFrame": why_this_frame,
        "sourceLanguage": "visual",
        "translation": "not-needed",
        "translationUnavailableReason": "",
        "translationMode": "original",
        "translationStrategy": "keep-original-explain-in-narration",
        "usagePeriod": usage_period,
        "fit": "contain",
        "focus": "50% 50%",
        "trimStartMs": trim_start_ms,
        "trimEndMs": trim_end_ms,
        "loop": False,
        "imageWidth": None,
        "imageHeight": None,
        "scroll": None,
        "camera": None,
        "callouts": [],
        "annotationReview": None,
        "cropLineage": None,
    }


def fill_context(cues, cue_ids, clip):
    """同一条实看片段接连续解说句，保留已有的证据镜头。实际续播帧由时间轴计算。"""
    if (clip.get('kind') != 'video' or clip.get('purpose') != 'illustration'
            or clip.get('relevance') != 'context' or clip.get('loop') or clip.get('videoSync')
            or clip.get('playbackRate', 1) != 1 or clip.get('trimEndMs') is None):
        raise ValueError('选择有明确片尾的同题原速 context 视频，不能循环或覆盖同步动作。')
    positions = [i for i,c in enumerate(cues) if c.get('id') in cue_ids]
    if (not positions or positions != list(range(positions[0],positions[-1]+1))
            or [cues[i]['id'] for i in positions] != list(cue_ids)):
        raise ValueError('按顺序列出一段连续的实际 cue ID。')
    if any(cues[i].get('media') or cues[i].get('visuals') or cues[i].get('visualExamples') for i in positions):
        raise ValueError('只填尚未配画面的解说段，保留已有证据和点名演示。')
    for i in positions:
        cues[i]['media'] = dict(clip)


def text_card(source, sentence_number, *phrases, hold_ms=900):
    """在稳定画面上跟读 1–3 个短语。句序从 1 开始，短语逐字取自该句口播。"""
    if type(sentence_number) is not int or sentence_number < 1 or not 1 <= len(phrases) <= 3:
        raise ValueError("文字卡需要从 1 开始的句序和 1–3 个短语。")
    card = dict(sentenceNumber=sentence_number, phrases=list(phrases), holdMs=hold_ms)
    return {**source, "textCards":[*source.get("textCards", []), card]}


def motion_card(source, sentence_number, *phrases, style="auto", hold_ms=1100):
    """同句 2–3 个原词。流程 flow、操作 keys、同口径数值 compare。"""
    from studio_design import motion_card as make_card
    return make_card(source, sentence_number, *phrases, style=style, hold_ms=hold_ms)


def read_focus(source, anchor_text, context_px, **options):
    """保留完整原图。context_px 为左、上、宽、高，含必要的比较对象、单位和条件。"""
    point = {"anchorText": anchor_text, "contextPx": context_px, **options}
    if "panel" not in options:
        point.setdefault("contextBlur", "auto")
    camera = source.get("textSelection") or {}
    if camera.get("preset") == "x-full-to-post-v1" and not camera.get("selections"):
        source = {k:v for k,v in source.items() if k!="textSelection"}
    result = {**source, "readFocus": [*source.get("readFocus", []), point]}
    if options.get("glyphPx") and not (source.get("readability") or {}).get("sourceTextHeightPx"):
        result["readability"] = {**(source.get("readability") or {}), "sourceTextHeightPx":options["glyphPx"]}
    return result


def read_panel(source, panel_map, index, anchor_text, score_text, **options):
    """按全图从左到右、从上到下编号。榜名与分数都用旁白原词，读完才换。"""
    import re
    def compact(value):
        return ''.join(c for c in value.casefold() if c.isalnum())
    if index is None:
        candidates=[p['index'] for p in panel_map['panels'] if compact(p.get('titleHint',''))==compact(anchor_text)]
        if len(candidates)!=1:
            raise ValueError(f'无法唯一定位「{anchor_text}」。对照原图，用从 1 开始的分榜编号。')
        index=candidates[0]
    if type(index) is not int or not 1 <= index <= len(panel_map['panels']) or not score_text.strip():
        raise ValueError('分榜编号从 1 开始，需要填写真实口播分数。')
    row = panel_map['panels'][index-1]
    hint=row.get('scoreHint','')
    if re.fullmatch('[0-9]+[.][0-9]+',hint) and re.fullmatch('[0-9]+[.][0-9]+分?',score_text.strip()):
        if float(hint)!=float(score_text.strip().removesuffix('分')) and not options.pop('verifiedScore',False):
            raise ValueError(f'{anchor_text} 口播「{score_text}」与该柱识别值 {hint} 不符。核对原图、系列和口播。')
    panel = {k:panel_map[k] for k in ('sourceSha256','columns','rows','series','selected','legend')}
    panel.update({k:row[k] for k in ('title','score','index')})
    return read_focus(source, anchor_text, row['bounds'], glyphPx=row['glyphPx'], panel=panel,
                      throughText=score_text, **options)


def recorded_demo_media(asset: str, *, receipt_file: str, footage_type: str = "demo", **kwargs: Any) -> dict[str, Any]:
    """An actual UI demo, or a fixed-frame model-card scroll with its original receipt."""
    item = video_media(asset, visual_source_type="official-video", **kwargs)
    item.update(visualSourceType="official-page-recording", assetKind="official-webpage-recording",
                captureMethod="screen-recording", footageType=footage_type,
                role="context" if footage_type == "webpage-scroll" else "step",
                captureReceiptFile=receipt_file)
    return item


def visual(
    media_item: dict[str, Any],
    *,
    start_progress: float = 0.0,
    eyebrow: str = "",
    anchor_text: str = "",
) -> dict[str, Any]:
    return {
        **({"anchorText": anchor_text} if anchor_text else {}),
        "startProgress": start_progress,
        "eyebrow": eyebrow,
        "media": media_item,
    }


def chart_completeness() -> dict[str, Any]:
    return {
        "status": "passed",
        "allContentEdgesVisible": True,
        "titleOrIdentityVisible": True,
        "axesAndLegendVisibleOrNotApplicable": True,
    }


def table_completeness() -> dict[str, Any]:
    return {
        "status": "passed",
        "allContentEdgesVisible": True,
        "titleOrIdentityVisible": True,
        "headerAndLastRowVisible": True,
    }
'''

DEFAULT_VOICE = load_profile()


def next_wallpaper(root, episode_id):
    """Read the previous choice as data, without executing an episode's script."""
    current=episode_order(episode_id)
    candidates=[]
    for path in root.glob("????-??-??*/script/content.py"):
        try:
            order=episode_order(path.parents[1].name)
        except ValueError:
            continue
        if order<current:
            candidates.append((order,path))
    for _,path in sorted(candidates,reverse=True):
        try:
            tree=ast.parse(path.read_text(encoding="utf-8-sig"))
        except (SyntaxError, UnicodeError, OSError):
            continue
        choice=None
        for node in tree.body:
            if not isinstance(node,(ast.Assign,ast.AnnAssign)):
                continue
            target=node.target if isinstance(node,ast.AnnAssign) else node.targets[0]
            if isinstance(target,ast.Name) and target.id=='TOPIC' and isinstance(node.value,ast.Dict):
                for key,plan in zip(node.value.keys,node.value.values):
                    if getattr(key,'value',None)=='visualPlan' and isinstance(plan,ast.Dict):
                        choice=next((getattr(v,'value',None) for k,v in zip(plan.keys,plan.values)
                                     if getattr(k,'value',None)=='backgroundMotion'),None)
            elif ast.unparse(target)=="TOPIC['visualPlan']['backgroundMotion']":
                choice=getattr(node.value,'value',None)
        if choice in ('mac-dots','mac-grid'):
            return 'mac-grid' if choice=='mac-dots' else 'mac-dots'
    return 'mac-dots'


def content_template(pace=DEFAULT_TARGET, *, profile=None, wallpaper='mac-dots', fish=False):
    pace = validate_target(pace)
    voice = DEFAULT_VOICE if profile is None else profile
    from fish_gateway import DEFAULT_GATEWAY_SPEED
    from tts_direction import ROUTE
    from podcast_take import MAGIC_B, MAGIC_ID
    from spoken_aliases import SPOKEN_METRICS, SPOKEN_METRICS_B
    from narration_pace import NATIVE
    voice_defaults = {
        **constants(voice), "VOICE_VERSION": voice['modelVersion'] + ' reference clone',
        "AUDIO_VOLUME_GAIN": voice.get("defaultVolumeGain", 1.0),
        "TTS_SEED_BASE": voice["generation"]["seed"],
        "TTS_AUDITION_SEED": voice["generation"]["auditionSeed"],
        "TTS_SEED_STRATEGY": voice["generation"]["seedStrategy"],
    }
    if voice["voiceId"] == MAGIC_ID and not fish:
        if pace != DEFAULT_TARGET:
            raise ValueError("B 版保留原生语速，不能指定 --pace。")
        voice_defaults.update(TTS_ROUTING_POLICY=MAGIC_B, TTS_TEXT_POLICY=SPOKEN_METRICS_B, AUDIO_PACE_POLICY=NATIVE,
                              AUDIO_SPEED_REASON="本地魔性 B，按自然段讲解，成音原速。")
    else:
        voice_defaults.update(TTS_ROUTING_POLICY=ROUTE, TTS_TEXT_POLICY=SPOKEN_METRICS, TTS_GATEWAY_SPEED=DEFAULT_GATEWAY_SPEED,
                              TTS_CONTINUOUS_FISH=True, TTS_FISH_SELECTION="fish-delivery-2",
                              AUDIO_PACE_POLICY=MEASURED_TRACK, AUDIO_PACE_TARGET=pace,
                              AUDIO_SPEED_REASON="Fish 采用固定网关倍率直出，保留原生时长与停顿。本地模型兜底按整轨实测定速。")
    return (CONTENT_SCAFFOLD.replace("__PRESENTATION__", str(CURRENT_PRESENTATION))
            .replace("__BACKGROUND__",wallpaper)
            .replace("__VOICE_DEFAULTS__", "\n".join(f"{key} = {value!r}" for key, value in voice_defaults.items())))


CONTENT_TEMPLATE = content_template()

TOPIC_SELECTION = {
    "productionResearchScope": "selected-topic-and-supplements",
    "xSourcePolicy": "supplied-or-verified-exact-post",
    "angleOwner": "user-or-codex",
    "userScreenshotReview": [],
    "version": 3,
    "status": "needs_review",
    "checkedAt": "",
    "windowHours": 72,
    "intake": {
        "channels": [],
        "feedFile": "",
        "feedCheckedAt": "",
    },
    "candidates": [],
    "selectedTopicId": "",
    "selectionReason": "",
    "oneTopicOnly": False,
}

NARRATION_REVIEW = {
    "version": 2,
    "status": "needs_review",
    "topicId": "topic-01",
    "editorialBrief": {
        "file": "",
        "angleOwner": "codex",
        "humanAngle": "",
        "coreQuestion": "",
        "durationProfile": "",
    },
    "editorialReview": {
        "voiceGuide": "references/editorial-voice.md",
        "externalReferenceSamples": [],
        "adaptedGuide": "references/multi-author-writing-guide.md",
        "storyPlan": "",
        "audienceTreatedAsAdult": False,
        "noUnrequestedLifeAdvice": False,
    },
    "factProtections": [],
    "comparisonReview": {
        "applicable": False,
        "candidatesInSameEvidence": [],
        "selectedComparator": "",
        "selectionReason": "",
        "sharedTasks": [],
        "relativeSummaryOnly": True,
    },
    "dbskillInvocations": {
        "required": True,
        "file": "data/dbskill_invocations.json",
    },
    "dbskillChecks": {
        "dbs-hook": {"status": "needs_review", "note": ""},
        "dbs-ai-check": {"status": "needs_review", "note": ""},
        "dbs-script-flow": {"status": "needs_review", "note": ""},
    },
    "globalChecks": {
        "oneTopicOnly": False,
        "factsPreserved": False,
        "sourceResidueCleared": False,
        "aiToneCleared": False,
        "relativePerformanceOnly": False,
        "fullColdReadCompleted": False,
        "audioOnlyRetellPassed": False,
        "highRiskNamesPrepared": False,
        "firstSentenceIndependent": False,
        "englishProperNamesOnly": False,
        "editorialIntentPreserved": False,
        "audienceKnowledgeRespected": False,
        "uncertaintyIntegrated": False,
    },
}

AUDIO_LISTEN_REVIEW = {
    "version": 3,
    "status": "needs_review",
    "episodeId": "",
    "audioFile": "",
    "durationMs": None,
    "coverageSha256": "",
    "probe": media_review.blank_probe(),
    "listenWindows": [],
    "voiceId": DEFAULT_VOICE["voiceId"],
    "speed": 1.0,
    "modelSpeed": DEFAULT_VOICE.get("inferenceSpeed",1.0),
    "effectiveSpeed": DEFAULT_VOICE["defaultSpeed"],
    "speedDecisionReason": "Fish 直出保留原生时长和停顿。本地 VoxCPM2 兜底按实测整轨定速。实际后端和语速以本期回执为准。",
    "fullListenCompleted": False,
    "auditionReviewed": False,
    "reviewedBy": "production-ai",
    "listeningMethod": "",
    "audioSha256": "",
    "chunks": [],
    "boundaries": [],
    "checks": {
        "noOmissions": False,
        "noInsertions": False,
        "noRepetitions": False,
        "noStutters": False,
        "namesAndNumbersCorrect": False,
        "emotionNatural": False,
        "voiceContinuous": False,
    },
    "notes": "",
}

EVIDENCE_MANIFEST = {
    "version": 5,
    "status": "collecting",
    "assets": [],
}

DBSKILL_INVOCATIONS = {
    "version": 1,
    "episodeDate": "",
    "status": "needs_review",
    "lockFile": "references/dbskill-lock.json",
    "lockRef": "",
    "lockRepository": "https://github.com/dontbesilent2025/dbskill",
    "skills": {},
    "events": [],
}

VISUAL_REVIEW = {
    "version": 3,
    "status": "needs_review",
    "episodeId": "",
    "probe": media_review.blank_probe(),
    "reviewedVideo": {},
    "reviewMode": "pending",
    "playbackUnavailableReason": "",
    "sequenceReceipt": "",
    "sequenceReceiptSha256": "",
    "reviewedSheets": [],
    "sequencePerceptualViewing": "pending",
    "sequenceObservations": "",
    "fullWatchCompleted": False,
    "representativeFramesChecked": [],
    "checks": {
        "titleReadable": False,
        "evidenceMatchesNarration": False,
        "captionsReadable": False,
        "allowedMediaSourcesOnly": False,
        "translationsUsedWhenAvailable": False,
        "mediaReadableAndCentered": False,
        "chartsAndTablesComplete": False,
        "screenshotsSharpAtOutputSize": False,
        "continuousMotionReviewed": False,
        "topicHeadlineClear": False,
        "inImageChineseOnly": False,
        "motionAndVideoMatchNarration": False,
        "completeFocusText": False,
        "mobileViewportSafe": False,
        "noBadCropOrBlankSpace": False,
        "compositionAndReadingFlowReviewed": False,
        "noBlackFramesOrOverlaps": False,
    },
    "notes": "",
}

NARRATION_LOCK = {
    "version": 1,
    "status": "needs_user_approval",
    "source": "",
    "userFinalFile": "input/narration-user-final.txt",
    "aiDraftFile": "input/narration-ai-draft.txt",
    "sha256": "",
    "sentenceCount": 0,
    "lockedAt": "",
    "sampleFile": "",
    "learningFile": "data/narration-edit-learning.md",
}

TITLE_CANDIDATES = {
    "version": 2,
    "policyVersion": 2,
    "selectedBy": "ai-auto",
    "containsRumor": False,
    "platformTitles": {"douyin": "", "bilibili": ""},
    "status": "needs_review",
    "heyaSkill": {"readAt": "", "skillSha256": "", "briefSha256": ""},
    "note": (
        "Choose the best heya-adapted title internally; deliver ready-to-use platform titles with the narration draft; "
        "read the pinned heya skill and record its hashes; artwork title lines are separate. "
        "An explicitly supplied user title remains valid with its real instruction. "
        "Every emotion word must anchor to a verified fact recorded in anchorNote. "
        "The selected title must appear verbatim in DOUYIN_COPY."
    ),
    "candidates": [],
}

DERIVED_LOCK = {
    "version": 1,
    "status": "needs_regeneration",
    "narrationTextSha256": "",
    "derivedSha256": "",
    "note": (
        "Lock narration first, regenerate TITLE/TITLE_LINES, TOPIC.summary/"
        "audienceValue/eyebrow, publish copies and cover-data.json from the locked "
        "final, then run derived:lock before rendering."
    ),
}

COVER_DATA = {
    "deliveryProfile": PUBLISH_DELIVERY_PROFILE,
    "coverStyle": "account-series-v2",
    "seriesKind": "topic",
    "coverBase": "single-topic-indigo",
    "date": "{date_label}",
    "titleLine1": "替换第一行",
    "titleLine2": "替换第二行",
    "icons": [],
}


def write_json(path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def provision_shared_fonts(episode_dir) -> None:
    source_dir = PROJECT_DIR / "public" / "fonts"
    target_dir = episode_dir / "public" / "fonts"
    if not source_dir.is_dir():
        raise SystemExit(f"Missing shared font directory: {source_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    for source in source_dir.iterdir():
        if source.is_file():
            target = target_dir / source.name
            if not target.is_file() or target.stat().st_size != source.stat().st_size:
                shutil.copy2(source, target)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create one AI topic episode workspace.")
    parser.add_argument("--date", default=date.today().isoformat())
    parser.add_argument('--next', action='store_true', help='Reserve the next daily episode without overwriting earlier episodes.')
    parser.add_argument('--pace', type=float, help='Local fallback target for Fish episodes only.')
    parser.add_argument('--fish', action='store_true', help='Explicitly select the previous Fish-first route instead of offline magic A.')
    parser.add_argument('--voice', help='Voice for a new episode: magic-voice (default) or longanhuan.')
    args = parser.parse_args()
    from workflow_integrity import require
    require(PROJECT_DIR)
    try:
        voice = load_profile(args.voice, selectable=True)
        from local_voice_take import MAGIC_ID
        if args.pace is not None and voice['voiceId'] == MAGIC_ID and not args.fish:
            parser.error('本地魔性 B 使用原生语速，请去掉 --pace。')
        pace = validate_target(DEFAULT_TARGET if args.pace is None else args.pace)
    except ValueError as exc:
        parser.error(str(exc))
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date
    if args.next:
        while True:
            episode_date = next_episode_id(PROJECT_DIR,args.date)
            episode_dir = PROJECT_DIR/episode_date
            try:
                episode_dir.mkdir(exist_ok=False)
                break
            except FileExistsError:
                continue  # another maker reserved the same slot concurrently
    for relative in (
        "input", "script", "data", "data/dbskill", "output", "qa", "public", "public/assets",
        "public/voiceover", "public/fonts", "input/raw_voice_chunks", "input/processed_voice_chunks",
    ):
        (episode_dir / relative).mkdir(parents=True, exist_ok=True)
    provision_shared_fonts(episode_dir)
    from follow_ending import provision
    from account_motion import provision_policy
    new_episode = not (episode_dir/'script/content.py').is_file()
    provision_policy(episode_dir, retained_x_layout=new_episode, measure_text=new_episode,
                     safe_evidence=new_episode, optional_effects=new_episode)
    provision(PROJECT_DIR, episode_dir / "public")

    scaffold=content_template(pace,profile=voice,wallpaper=next_wallpaper(PROJECT_DIR,episode_date),fish=args.fish)
    files = {
        episode_dir / "README.md": EPISODE_README,
        episode_dir / "script" / "content.py": scaffold,
        episode_dir / "input" / f"editorial-brief-{episode_date}.md": EDITORIAL_BRIEF_TEMPLATE.format(
            episode_date=episode_date
        ),
        episode_dir / "input" / "narration-ai-draft.txt": "",
        episode_dir / "input" / "narration-user-final.txt": "",
        episode_dir / "data" / "narration-edit-learning.md": "",
    }
    for path, content in files.items():
        if not path.exists():
            path.write_text(content, encoding="utf-8")

    narration_review = json.loads(json.dumps(NARRATION_REVIEW))
    narration_review["editorialBrief"]["file"] = f"input/editorial-brief-{episode_date}.md"
    dbskill_invocations = json.loads(json.dumps(DBSKILL_INVOCATIONS))
    dbskill_invocations["episodeDate"] = episode_date
    lock_path = PROJECT_DIR / "references" / "dbskill-lock.json"
    if lock_path.is_file():
        try:
            dbskill_invocations["lockRef"] = str(json.loads(lock_path.read_text(encoding="utf-8")).get("ref", ""))
        except (OSError, json.JSONDecodeError):
            dbskill_invocations["lockRef"] = ""
    json_files = {
        **({episode_dir / media_review.SCOPE: media_review.scope(episode_dir)} if new_episode else {}),
        episode_dir / "data" / "visual_story_plan.json": {
            "version": 2, "motionSearch": {"queries": [], "receiptFiles": [], "conclusion": "", "supplemental": {
                "image": {"receiptFiles": [], "reason": "", "selected": []},
                "video": {"receiptFiles": [], "contextReceiptFiles": [], "reason": "", "selected": []},
            }}, "segments": []},
        episode_dir / "data" / "story_beats.json": {
            "version": 1, "reactionReview": {"query": "", "candidateIds": [], "decision": "", "reason": ""}, "beats": []},
        episode_dir / "data" / "topic_selection.json": TOPIC_SELECTION,
        episode_dir / "data" / "narration_review.json": narration_review,
        episode_dir / "data" / "narration_lock.json": NARRATION_LOCK,
        episode_dir / "data" / "derived_content_lock.json": DERIVED_LOCK,
        episode_dir / "data" / "title_candidates.json": TITLE_CANDIDATES,
        episode_dir / "data" / "dbskill_invocations.json": dbskill_invocations,
        episode_dir / "data" / "audio_listen_review.json": {
            **AUDIO_LISTEN_REVIEW, "episodeId": episode_date, "voiceId": voice["voiceId"],
            "modelSpeed": voice.get("inferenceSpeed", 1.0), "effectiveSpeed": voice["defaultSpeed"],
        },
        episode_dir / "data" / "evidence_manifest.json": EVIDENCE_MANIFEST,
        episode_dir / "qa" / "visual_review.json": {**VISUAL_REVIEW, "episodeId": episode_date},
        episode_dir / "public" / "cover-data.json": {
            **COVER_DATA,
            "date": episode_date_label(episode_date),
        },
        episode_dir / "public" / "cover-imagegen.json": {
            "version": 2,
            "coverStyle": "account-series-v2",
            "status": "needs_verification",
            "mode": "daily-shared-base",
            "generator": "Remotion",
            "execution": "native-cover-layout",
            "noText": True,
            "baseStyle": "single-topic-indigo",
            "baseColor": "#0d1631",
            "icons": [],
        },
    }
    for path, value in json_files.items():
        if not path.exists():
            write_json(path, value)
    if new_episode:
        print(f"仅使用本期 {episode_date}。示例见 references/episode-review.md；对齐后与出片后运行 pnpm review:prepare --date {episode_date}。")
    else:
        print(f"期号 {episode_date} 已存在。如果在做新题，请运行 pnpm episode:create --date {episode_date[:10]} --next，勿沿用原期。")
    print(episode_dir)


if __name__ == "__main__":
    main()
