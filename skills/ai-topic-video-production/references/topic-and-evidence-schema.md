# 选题、媒体与 QA 字段（policy 5）

真实新期模板以 scripts/create_episode.py 为准；模板状态为 needs_review，不可把示例状态当成完成检查。历史期次继续按自身 policy 校验。

## 选题

data/topic_selection.json 保留 status、checkedAt、intake、candidates、selectedTopicId、selectionReason、oneTopicOnly。新期脚手架和选题检查用 `productionResearchScope=material-pack-only`、`xSourcePolicy=user-supplied-only`，并填写实际 `userScreenshotReview`。这两个字段记录选题和用户附件的入口；本题补充的确切原帖和附件分别用真实采集回执登记。 [原帖采集](D:/CodexProject/video-v2/references/selected-original-post-workflow.md)

intake.channels 允许 user-specified、idea-feed、radar；radar 只在用户明确要求时使用，idea-feed 记录本地 feedFile。candidates 只登记真实材料，无固定数量；恰好一项 decision=selected 并匹配 content.TOPIC.topicId。选中项至少有支持事实的真实来源和可用画面，记录 crossReferencedSources、firstPartySources、usableVisuals 的实际情况。没有第一方来源的可追溯报道/发言不冒充官宣。

windowHours 是时效提示；过窗口说明题材仍值得讲的理由，未知 happenedAt 留空，不造日期。旧题和同 topicId 可做后续解释，但 selectionReason 应说明新角度。materialRichness 仅作选题诊断，非配额。

TOPIC.durationProfile 选 quick-news / standard-explainer / deep-dive，durationReason 说明信息量；区间只作建议。用户明确给出时长上限时另写正数 durationLimitSeconds。TOPIC.visualPlan.layoutVersion=5，backgroundMotion 新期默认 purple-code-rhythm，rhythmic-dots 为保留的旧版，aurora/static 兼容历史数据；`TOPIC.keyPoints=[]`。新期中区与手机安全范围见 [当前视觉制作](D:/CodexProject/video-v2/references/topic-visual-production.md#标题和版面)。

## 媒体

每个 cue 使用 media 或 visuals。visuals 第一镜头从 cue 开始；后续镜头给本句唯一出现的 anchorText，build_timeline 从最终音频 referenceCharTimings 得到切换时刻，不用 startProgress 猜口播时间。

visualSourceType 包括 x-post、x-post-image、official-article、hf-page、hf-image、x-post-video、official-video、hf-video，以及 official-image、product-ui、source-article、source-image、source-video、official-page-recording。来源类型按实际发布者填写。可以围绕本题查阅确切 X 帖，选中片段与用户原件都按真实出处登记。

每次使用填写 asset、kind、sourceId、factIds、whyThisFrame、purpose=evidence/illustration、relevance=direct/context。context 说明画面不作为事实证据，必要时 contextLabel=资料画面。SOURCES 中事实来源用 supportsFactIds，说明素材用 relatedFactIds。

视频明确 trimStartMs、trimEndMs，取自真实文件；按内容需要可复用、可与图片交替，无固定区段数。现有 usagePeriod 字段只作段落说明。文字图等比展示，读重点前停稳。标注和取景按 [当前动效库](D:/CodexProject/video-v2/references/effects-library/README.md) 调用，并按该镜实帧审核。

用户截图 captureMethod=user-supplied-screenshot，userScreenshot 保存 originalFile、originalSha256、cropBox、contextPreserved。没有 URL 用 user-attachment://截图ID。核对真实来源与稿件；用户供图不声称执行未发生的 X 翻译。

英文/中英混合的文字截图填写 `sourceTextScope=article-body` 或 `short-text`。只有前者可能原位覆盖，图表、榜单、短引语维持原样。网页原生元素截图保留 PNG 与 capture sidecar（元素边界、DPR、尺寸、未后放大）；用户截图不伪造浏览器抓取记录。图表 completenessReview 由实际观察填写，保留身份、单位、轴线/图例及必要比較对象。

evidence:register 推导 evidence_manifest.json 中的来源、尺寸和哈希；qualityReview 仍须真实检查，不能自动通过。具体 source SHA256、展示签名、渲染检查帧、手机预览和视频片段字段按项目 references/media-sourcing-and-quality.md。

## 最终 QA

对齐、成片后分别运行 `pnpm review:prepare --date 完整期号`。用新期生成的待填表和[本期审查指南](D:/CodexProject/video-v2/references/episode-review.md)。先单独实测音频与视频输入。全轨及每个窗口记录声音原貌，成片前中后用毫秒和所见填写 representativeFramesChecked。完整播放和抽帧分别填写 playback 与 frame-sequence。检查项目以本期脚手架为准，核对 continuousMotionReviewed、mobileViewportSafe、completeFocusText 等实际内容。复跑哈希不可替代实际观察。

2026-09-21：用户明确授权的纠错可记录 source=user-authorized-repair，并保存原稿/原锁，不冒充用户亲自改稿。音频 policy 2 见 references/audio-quality-policy.md；视觉 focusPush 和 afterPreviousMs 见 references/visual-v5.md。

视觉执行见项目 references/visual-direction.md。新期自动TOPIC_IMAGE_SWITCH_POLICY_VERSION=1，由时间轴生成imageSwitchPolicyVersion与accountMotionPolicy.imageTransitions/openingImage；创建标记可兜底，制作AI无需逐图手填，详见项目topic-image-motion.md。相同asset不重播、同源focus优先。历史V5字段transition=cut/dissolve保留（旧默认cut）；footageType=demo/person/event/scene/webpage-scroll（真实素材分类，网页滚动不算演示）；文字证据 readability.targetText 与实测 sourceTextHeightPx（字形高度只作诊断，新图像 presentationPolicyVersion=2；实看手机画面并记录 keyTextLegible/readabilityReason）。official-page-recording 对应 kind=video、assetKind=official-webpage-recording、captureMethod=screen-recording，来源须为第一方。不得把网页录像写成下载的官方成片。
