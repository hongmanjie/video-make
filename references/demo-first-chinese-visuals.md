# 早期演示优先与中文画面研究

以下章节保留当时的用语及参数，供对应历史期查阅。新期的取材、画幅、中文处理和读图方式以 [当前制作流程](production-flow.md)、[视觉制作](topic-visual-production.md) 和 [逐图构图](editorial-image-workflow.md) 为准。配音见 [当前导演稿](tts-direction.md)。

## 历史原文

新期证据动效、两行标题和中央水印按 [topic-visual-production.md](D:/CodexProject/video-v2/references/topic-visual-production.md) 执行，截图类型、原片接续与动作落点见 [证据动效库](D:/CodexProject/video-v2/references/effects-library/README.md)。

# 让中文观众看到事情发生｜2026-10-08

后续默认多用与文案对应的原视频和真实操作动效，逐个展示具体作品/使用例子；取材命令、逐例绑定与有限恢复统一见 [visual-evidence-workflow.md](visual-evidence-workflow.md)，作者作品见 [creator-demo-workflow.md](creator-demo-workflow.md)。有信息的动态内容优先，完整结果和精确条件可稳定用图。

日报与热点共同采用演示优先和中文阅读原则，声音、布局与各自既有门禁独立。新期脚手架设置 `VISUAL_STORY_POLICY_VERSION=2`、`VISUAL_STORY_PLAN_FILE="data/visual_story_plan.json"`；旧期不声明则保持兼容。修改现有期视觉时主动采用本规则，不批量重写历史。

## 选画面

讲交互、操作、生成过程、模型作品或工具结果，先找同一功能的真实演示。讲报价、额度、发布日期、原话和比较，再切必要的可读证据。截图/官网链接是入口，不是素材上限。不要把截图轻推、网页滚动、宣传 logo 当成功能演示，也不要只搜“独立视频/回放”后宣称没有演示。

对已选新闻定向查看原始发布页的内嵌 MP4/WebM/Vimeo、可操作组件和 iframe：优先下载原文件；没有独立视频则打开该真实交互，录下点击/拖动及结果变化，保存 MP4。网页组件的真实录屏允许作为直接演示证据，登记 `screen-recording`，不能伪装成作者上传的原视频。不生成、重建或替换来源里的文字、图形和动画。

例如 Intelligent UI：自行车段落连续使用对应原片到该案例讲完；朋友聚餐展示分账工具及完整参与者/结果，储蓄计算展示真实滑块和结果变化，游戏展示该游戏完整界面或真实运行。三者分别配对应素材，不能只用一个计算器。介绍原生组件与渐进呈现时可沿用相关真实演示作上下文；后台实现、价格和开放范围由对应原始文字支持。按具体语义切换，不每念一句就换图。

## 英文怎么处理

只翻译镜头需要读的大段英文文章正文。原位覆盖完整段落，保持背景、字重和字号与原版式协调；照顾中文语序、语气和阅读节奏。图表、UI、短引语与产品型号保留原样，通过配音和真实动效解释；原生中文来源直接使用。没有「中文译制」字样或另放旁注。做法见 [原位覆盖说明](source-translation-overlay.md)。

## 内部镜头计划和检查

现行 v2 选择、逐例绑定、按真实对齐检查及截图/滚动的使用条件统一见 [visual-evidence-workflow.md](visual-evidence-workflow.md)。旧 v1 保持兼容，获取成功不等于视觉通过。

## 固定录屏工具

`scripts/record_interactive_demo.mjs` 使用现有 Chrome、Node 和 FFmpeg，不另装浏览器。先从实际页面观察 moduleSelector、控件选择器；跨源 iframe 可打开页面已经暴露的真实 src。计划含 url、moduleSelector、viewport(width/height/dpr)、durationMs、actions(click/drag/press/scroll)。`--inspect true` 只保存真实 DOM 发现和原页面概览，不声称录好了视频。正文相邻标题可用 revealText 触发官方页面懒加载。

```powershell
node scripts/record_interactive_demo.mjs --plan 期号/input/video-sources/实际录屏计划.json --output 期号/input/video-sources/demo.mp4 --inspect true
node scripts/record_interactive_demo.mjs --plan 期号/input/video-sources/实际录屏计划.json --output 期号/input/video-sources/demo.mp4
```

保留画面主体及必要控件，选择完整语义组件、适当浏览器视口与 DPR；不裁碎条，不靠截图拉伸。Chrome 的录屏栅格不保证随 DPR 放大，必须查看实际导出尺寸；不足时用计划 browserScale（1–3）让原 DOM 按浏览器缩放重新渲染，并增大 viewport 保留所有控件，不能对成片像素事后放大冒充高清。真实录屏使用浏览器的帧时间戳，H.264 CRF18 / 30fps / 静音；不把耗时不同的截图序列按猜测时长拼成“真实录屏”。目标元素未加载时先滚到真实相邻标题；验证/网络阻挡如实失败，不解决 CAPTCHA 或关闭证书验证。普通页面可使用项目专用正常 Chrome profile 的后台捕获路线；不要接管个人浏览器配置。

热点用 `recorded_demo_media`（现有期可从脚手架复制这个辅助函数）登记 `official-page-recording` / `official-webpage-recording`、`captureMethod=screen-recording`、`footageType=demo`、purpose=evidence；日报沿用 videoMedia 并添加真实 captureMethod/footageType/receipt，sourceRole=original-demonstration，sourceUrl 对应录屏原网页。在 SOURCES 为实际 iframe/CDN 网址登记一条真实原始演示来源，并用 parentPublicationUrl 保留官方发布页的关系，不把素材网址误填为文章 URL；这能直接沿用日报 sourceUrl 对齐检查。两边复用已有视频验证/首中尾/手机证明和连续 shotId。先检查动作全段，再检查最终渲染大小。改画面复用原确认稿、原音频/对齐，只重做失效视觉证明。

## 2026-10-08 用户更新：真实交互与完整图表

先读项目 references/interactive-chart-presentation.md。真实点击、拖拽、二维画布拖动用 record_interactive_demo.mjs 录原网页，保存实际输入轨迹、动作前后模块变化、真实帧时间；蓝色光标只来自已执行输入，不能用假光标把静图装成功能演示。滚动驱动组件先激活可操作阶段，独立 iframe/CDN 演示优先于易受验证阻挡的整篇文章。原视频/动图优先取文件，GIF/APNG保留原帧延迟、仅一轮，不循环/冻结凑旁白。有限失败后优先对应官方原版演示片段，再用真实结果图；保存原因和实际入片段落，不把下载/录屏成功当视觉已通过。

图表/表格在概览与阅读阶段固定contain并停稳，完整源图与关键上下文优先，不为统一字号裁掉表头、行名、型号、坐标/图例、条件或比较对象。有明确比较重点且能保留完整上下文时，优先按source-focus-workflow.md安排同源概览→鼠标按住框选→释放→顺滑放大→停稳；不只用高亮代替，也不持续上下左右扫图或漂移。字号只是诊断，不是强制放大理由。概览不声称每个小字可读；必须实看完整原图、实际槽位与手机图，用实际中文信息块解释主结论。需要读精确数值/价格/条件时换清晰来源或保留必要表头、对应整行及限定条件的真实局部，并保存无损 lineage；不重绘/拼造表格。日报 readability.policy=content-aware-v2 与 readingStrategy 记录真实观看目标，仍核对尺寸、来源、像素/哈希与 qualityReview.phoneReadable；热点 presentationPolicyVersion=2 的 full/overview/detail 保留真实 keyTextLegible/readabilityReason 审查。小字不会自动失败，读不清的关键内容也不会自动通过。
