# 真实证据图获取与检查（2026-09-06 起）

2026-10-03 新期为横屏：渲染与 QA 共用 `src/daily-layouts.json`，右侧 1152×624／宽模式 1752×624。新期使用 readability.policy=content-aware-v2 并记录 readingStrategy，字形高度只作诊断，手机证明按 960×540 等效画布缩放；旧期保持三分之一预览。宽模式、布局、目标字或图变化使旧质量证明失效。原版视频证明见 `daily-landscape-visuals.md`。下文竖屏表述仅适用于旧期，用户 X 供图特例继续优先。

用户提供的 X 截图保留原件，不要求回 X 二次核验；新期英文画面仍尽量翻译。按 `evidence-selection-priority.md` 取得已选确切原帖的真实中文视图，实际不可用时在原图外显示忠实中译并绑定哈希，不伪造 UI 尝试或截图前 DPR。原件、裁切、匹配、完整性和手机可读性继续检查。旧期按原标记兼容，不批量迁移。

原图清楚、信息完整、翻译实际使用、放进竖屏后能读，是四道独立要求。高分辨率与大文件不能代替任何一项。脚本只能检查可计算的部分；制作 AI 必须实际打开原图和缩放预览，不得仅填 true。

## 获取顺序

1. 先确定这张图需要证明哪一句、观众要看哪段原话/数字，绑定 sourceId 和 readability.targetText。
2. 选与事实匹配的原始来源。模型性能优先完整性能图；人物发言用原帖；价格用官方价格页。保留相关身份、时间、条件，去掉无关边栏与大白边。
3. 英文 X 实际检查“显示翻译”。可用时展开 X 自带翻译后截图；不能只说检查过然后使用英文图。确实不可用，才检查同一真实页面的浏览器翻译。网页先原生/同页中文，后浏览器翻译。截图完成后再查看最终 PNG 中中文确实展开且没有被裁掉。
4. 原生 DPR 至少 2，尽量获取原始高清图或局部完整模块，不把小位图放大。图表/表格指定完整模块 selector；等图片、字体加载完成，检查源页面 overflow、截图四边和来源本身是否已经缺内容。
5. 先看原始 PNG，再看与最终证据槽一致的预览和手机缩放版本。关键字形实测留档，不设统一最低字号；表格的辅助字不是都要念，但所讲数值、对象和单位必须在实际手机画面中清楚。新期使用 readability.policy=content-aware-v2、具体 readingStrategy 和真实 qualityReview.phoneReadable；不能把尺寸估算或改字段当视觉通过。
6. 失败时依次尝试同页中文、同源高清原图、完整相关小节/图表模块、合适的真实长图滚动、其他可核验来源。既要完整又读不清时换证据，不裁掉坐标/模型/图例，不用后期重绘或盖字补信息，也不直接接受小字整页。

## 可执行记录

captureMetadataAsset、cropLineage、completenessReview 继续遵循现有门禁。2026-09-06 起新增以下检查：

- translationStrategy.attempts 逐项记录 method（x-display-translation/native-page/browser-translation）、status（available/unavailable）、实际 checkedAt、observation（看到的按钮、翻译结果或具体不可用原因）。原生翻译可用时不能跳到浏览器或英文 fallback。中文可用时记录截图中实际可见的一小段 visibleChineseExcerpt，不自己翻译填入。
- 生成预览：运行 `powershell -File scripts/run_python.ps1 scripts/evidence_quality.py --date YYYY-MM-DD`。输入必须是已有真实对齐 cue 与真实证据，不能为运行此脚本伪造时间轴。
- 输出到本期 qa/evidence-proofs/，包含最终槽位大小 PNG、宽度缩至三分之一的 phone PNG、待检查的 review-template.json。长图生成开始、中间、结束三张；所有记录默认 needs_review，不会自动填写 passed。
- 实际查看原图、各张槽位与手机预览后，将对应记录放入 evidence.qualityReview，填写 sourceSharp、sourceComplete、phoneReadable、identityAndContextVisible、实际 viewedAt 和具体 inspectionNotes，再把 status 改为 passed。
- 门禁核对源图哈希、显示方式哈希、目标文字和所有预览，重算预览像素必须匹配真实来源。换图、改滚动区间或改要看的目标文字，旧检查失效。
- X、文字、图表不得假报 readability.mode=image 绕过文字大小检查；sourceTextHeightPx 必须测量原图里要观众读的关键文字，不可填写浏览器 CSS 字号或猜一个能过关的数字。

这种机制可以拦截漏翻译记录、已知裁切、源图/预览错配和小字，但无法仅凭 JSON 保证制作 AI 诚实观察，无法自动理解图例是否语义完整。正式 MP4 仍须按项目规则完整播放并检查证据对应、实际中文、压缩清晰度和遮挡。

## 2026-10-08 用户更新：真实交互与完整图表

先读项目 references/interactive-chart-presentation.md。真实点击、拖拽、二维画布拖动用 record_interactive_demo.mjs 录原网页，保存实际输入轨迹、动作前后模块变化、真实帧时间；蓝色光标只来自已执行输入，不能用假光标把静图装成功能演示。滚动驱动组件先激活可操作阶段，独立 iframe/CDN 演示优先于易受验证阻挡的整篇文章。原视频/动图优先取文件，GIF/APNG保留原帧延迟、仅一轮，不循环/冻结凑旁白。有限失败后优先对应官方原版演示片段，再用真实结果图；保存原因和实际入片段落，不把下载/录屏成功当视觉已通过。

图表/表格在概览与阅读阶段固定contain并停稳，完整源图与关键上下文优先，不为统一字号裁掉表头、行名、型号、坐标/图例、条件或比较对象。有明确比较重点且能保留完整上下文时，优先按source-focus-workflow.md安排同源概览→鼠标按住框选→释放→顺滑放大→停稳；不只用高亮代替，也不持续上下左右扫图或漂移。字号只是诊断，不是强制放大理由。概览不声称每个小字可读；必须实看完整原图、实际槽位与手机图，用实际中文信息块解释主结论。需要读精确数值/价格/条件时换清晰来源或保留必要表头、对应整行及限定条件的真实局部，并保存无损 lineage；不重绘/拼造表格。日报 readability.policy=content-aware-v2 与 readingStrategy 记录真实观看目标，仍核对尺寸、来源、像素/哈希与 qualityReview.phoneReadable；热点 presentationPolicyVersion=2 的 full/overview/detail 保留真实 keyTextLegible/readabilityReason 审查。小字不会自动失败，读不清的关键内容也不会自动通过。
