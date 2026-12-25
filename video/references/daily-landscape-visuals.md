日报欢迎词开场与选题左右布局按[daily-opening-and-evidence.md](D:/CodexProject/video/references/daily-opening-and-evidence.md)：欢迎词画面自动列出实际01/02/03…选题概要，默认新闻开场不增加口播片头；选题默认左标题/短概要、右真实证据，分句换图不挪动概要。新期DAILY_PRESENTATION_POLICY_VERSION=2自动修正普通文字误设wide；完整宽表/图表或真实演示写明visualLayoutReason才用宽模式。证据重点按真实旁白锚点连接概览/完整局部框选放大，不用空白品牌卡、摘要大字替代原件。

# 横屏日报画面与原版素材字段

选材与中文阅读先执行 demo-first-chinese-visuals.md。官方网页真实交互录屏使用原 videoMedia（captureMethod=screen-recording、footageType=demo、真实 receipt、sourceRole=original-demonstration），继续静音/连续 shotId 与首中尾/手机 QA；不把网页滚动注册成功能演示。图形/变化为主体的 UI 不因少量英文标签而强制翻译重画；长段文字必须走实际中文路线。

新期 `VIDEO_LAYOUT_PROFILE="landscape-daily-v1"`。共享 `src/daily-layouts.json`：1920×1080、30fps，左侧 556px；右侧证据 1152×624、宽模式 1752×624、内边距 12px。字幕 48px、文字预算 1664px、最多两行、底部 40px。

浅蓝点阵、得意黑标题、易读正文、细色框和轻阴影。点阵以 12px/s 持续上移；右上与左下使用低透明度蓝色渐变光晕，右上光晕 24 秒一轮轻微漂移。证据卡保持白底，光晕不覆盖证据，不随换图或换字幕重启。证据卡顶部原装饰短线已取消，导航条的章节进度仍保留。单排导航，不重复目录。标题测宽不缩字，1–2 个信息块，每块正文最多两行。普通解释卡是编辑提炼，不能伪装成来源。

新闻首 cue 写 `topicShort/topicBlurb/accent`；场景首 cue 写 `sceneKey/sceneTitle/sceneHeadlineLines/sceneBlocks`，headlineLines 保留 1–2 行。相同场景后续可继承首条信息，只换 sceneBlockIndex 高亮。保持连续几句，证据切换不重播背景、导航与标题。

默认左右布局。完整宽图／演示：cue 写 `visualLayout="evidence-wide"`，截图 helper 同时写 `visual_layout="evidence-wide"`，时间轴绑定实际布局。文字图裁完整语义模块，保留身份、正文和必要上下文，不切窄条／两条推文残片；图表先展示完整概览；真实同源局部须保留完整比较行列、型号、表头、单位、图例及条件。字小先宽模式、完整模块、清晰源或规范长图滚动。字号只作诊断，按 content-aware-v2 记录观看目标与实际可读性，图表概览/阅读停稳、完整局部可框选放大；手机按 960×540 等效画布实看。

focusMarks 相对真实源图 0–1，绑定 sourceId／targetText／reason；浅红下划线描画后停留，闭合圈框完整淡入，不遮关键字、不改来源。滚动时闭合形状完全进入槽位才显示。无需给每张图强加标注。

新期 DAILY_MOTION_POLICY_VERSION=1，build_timeline 自动烘焙章节色线／导航进度、证据卡细框、图间轻移淡化、真实目标下划线描画和点阵缓移。参数只读 src/daily-motion.json，不让制作 AI 每期手工设计转场。motionPolicy 同时绑定真实配置 SHA256 与预设清单，旧时间轴遇配置变化须重新 build_timeline，不能只改哈希。

默认 source-slide：同一槽位从一张真实图片切换到另一张，旧整张卡向左淡出，新整张卡由右侧 36px 轻移并淡入，最长 360ms。退出/进入错开，旧文字先清走再显示新文字，避免双份文字重影；白卡底色保持，不闪黑。仅使用 translate 与 opacity；不缩放、不裁掉原图，不添加转场停顿或延长音频。卡片在画布安全边距内移动，无转场遮罩切掉图边。极短镜头自动限制转场不超过该连续图片时长的 18%，不占去大半阅读时间。第一张证据立即显示；同图跨句/字幕变化不重播转场和标注。旧图的来源、资产、前 cue 与边界时间由构建器绑定，门禁核对，不能把无关旧图拖入画面。

分栏与宽模式互换不横移旧槽位；新图只短淡入。图片与视频交界不将视频冻结为退出层；原片靠自身运动，连续 shotId 不重播、不加静态标注。重点图有可信坐标才做 focus-trace，无可靠坐标保留细框和图间转场，不强填标注。制作 AI 在当前 MP4 检查转场中间、停稳后的图边和文字，以及同素材跨句和视频边界连续性；配置存在不能替代实渲染。

## 原版视频

优先官方回放、原作者演示、原始新闻现场，按相关性、清晰度和长度选，不强凑数量。相关素材不冒充本次现场，用途记内部，无需“资料／伪证据”标签。

```python
# 仅字段示意，实际值取本期真实素材，不能当批准稿或 QA。
cue["videoMedia"] = {
    "asset": "assets/original-demo.mp4", "assetSha256": actual_sha256,
    "sourceId": actual_source_id, "sourceUrl": actual_original_url,
    "width": actual_width, "height": actual_height,
    "shotId": "demo-01", "trimStartMs": real_start_ms, "trimEndMs": real_end_ms,
    "purpose": "evidence",  # 相关过渡为 context，不满足 evidenceRequired
    "factType": "product-workflow", "sourceRole": "original-demonstration",
    "relevanceReason": "这段具体展示了旁白中的哪项变化",
    "qualityReview": actual_inspection_record,
}
```

同 cue 一个主要图像或视频，不同时写 evidence 或静态 focusMarks 覆盖移动片段。文件在 public 内，保留 SHA256，probe 实际尺寸；sourceId／URL 同时登记 SOURCES 和 cue.sourceIds。默认静音、contain、原速，不混进 TTS；独立原声段须另外明确设计。

连续句共享 shotId、资产、trim、布局与来源，片段连续播放；换片段用新 shotId。源片段够长，对齐后定 trim，不循环／冻结补时。价格、原话、跑分仍用可读静态图，context 不能代替 required 证明。

完成真实音频对齐／cue 后运行 `evidence_quality.py --date YYYY-MM-DD` 和有视频时的 `daily_video_media.py --date YYYY-MM-DD`。生成器只输出 needs_review。实看原图／槽位／手机图；视频检查原片和首中尾／手机证明，记录实际 viewedAt、观察、资产与 presentation 哈希。视频需 sourceMatchesClaim、noImportantContentClipped、phoneReadable；改布局／trim／资产旧报告失效，门禁重算证明像素。最终当前 MP4 全片检查继续。

工程预览用 `DailyLandscapeLayoutPreview` 与 output 内独立 props，不选择本期、不改历史，不构成发布 QA。

封面继续两行大字＋1–2 个主要厂家的官方 Logo／图标。每个 icons 项填 assetKind=official-logo、实际 sourceUrl 和获取依据；优先官方 SVG／高清原图。不拿图表或文章截图充当厂家标志，不使用模板占位标题。

## 2026-10-08 用户更新：真实交互与完整图表

先读项目 references/interactive-chart-presentation.md。真实点击、拖拽、二维画布拖动用 record_interactive_demo.mjs 录原网页，保存实际输入轨迹、动作前后模块变化、真实帧时间；蓝色光标只来自已执行输入，不能用假光标把静图装成功能演示。滚动驱动组件先激活可操作阶段，独立 iframe/CDN 演示优先于易受验证阻挡的整篇文章。原视频/动图优先取文件，GIF/APNG保留原帧延迟、仅一轮，不循环/冻结凑旁白。有限失败后优先对应官方原版演示片段，再用真实结果图；保存原因和实际入片段落，不把下载/录屏成功当视觉已通过。

图表/表格在概览与阅读阶段固定contain并停稳，完整源图与关键上下文优先，不为统一字号裁掉表头、行名、型号、坐标/图例、条件或比较对象。有明确比较重点且能保留完整上下文时，优先按source-focus-workflow.md安排同源概览→鼠标按住框选→释放→顺滑放大→停稳；不只用高亮代替，也不持续上下左右扫图或漂移。字号只是诊断，不是强制放大理由。概览不声称每个小字可读；必须实看完整原图、实际槽位与手机图，用实际中文信息块解释主结论。需要读精确数值/价格/条件时换清晰来源或保留必要表头、对应整行及限定条件的真实局部，并保存无损 lineage；不重绘/拼造表格。日报 readability.policy=content-aware-v2 与 readingStrategy 记录真实观看目标，仍核对尺寸、来源、像素/哈希与 qualityReview.phoneReadable；热点 presentationPolicyVersion=2 的 full/overview/detail 保留真实 keyTextLegible/readabilityReason 审查。小字不会自动失败，读不清的关键内容也不会自动通过。
