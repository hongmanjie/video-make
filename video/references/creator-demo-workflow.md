# 日报中的作者作品与原版演示

日后日报讲到具体作者、作品、工具案例或生成的视频，就展示对应原件。通用取材顺序、计划字段和实际命令见 [visual-evidence-workflow.md](visual-evidence-workflow.md) 的“制作 AI 如何定向找素材”；录网页操作见 [demo-first-chinese-visuals.md](demo-first-chinese-visuals.md)。这两条入口与 video-v2 共用原则，日报保留自己的横屏布局、声音与发布检查。

例如文案说“某作者用 Opus 5.5 做了某条视频”，就定向找该作者该作品原视频，连续展示其中正在讲的场景。原帖可短切说明作者原话，作品原片承担具体内容展示；模型 Logo、另一作品或二次解说成片不能替代它。所用模型及制作条件由原始文字支持，不从成片外观反推。

优先同条发布附件 → 作者的同作品页面/镜像 → 同作品真实在线演示 → 同作品清晰真实结果图。已有原文件/播放器先下载；网页功能才录点击/输入/拖拽前后的实际变化，长回答用真实容器滚动。朋友分账、储蓄计算、小游戏分别绑定各自入口和画面，逐个列 visualExamples；批量准备、一次核对对应关系，精确切换来自真实对齐。

日报素材包仍是新闻事实与归因的输入，制作端不重扫账号、时间线和回复。以包内用户原图或研究端真实原帖截图为种子，定向取得该条已选作品的视频附件属于媒体获取例外；不重新核验或翻译原帖正文，不把研究图冒充用户上传。acquire_visual_media.py 的 targetedX 保存真实 seedFile、seedOrigin=user/research、originalPostUrl 和 matchReason，保持既有公开访问边界。

每个案例最多 1–3 条有依据的路径，单次取材使用现有有界超时。同条件失败立即换对应来源或真实结果，修正具体原因才重试；保留失败回执，不让用户补填 QA 或批准录屏。成功下载缓存、原件/哈希和已有审核按相同输入复用；只有受影响的镜头和依赖重做。

日报原片用 videoMedia，记录真实 sourceUrl、captureMethod、尺寸/时长、哈希与 trim；purpose=evidence、exampleIds 绑定具体案例。作者上传片是 source-download，真实网页实录是 screen-recording；captureUrl/sourceUrl 与实际成功回执一致，parentPublicationUrl 保留原帖或官网关系。来源署名/水印保留；不用额外角标替代正确选材。

原片按旁白语义持续到对应案例讲完，原时序、完整场景、源播放位置连续；静态图表完整稳定。发布前检查实际画面与每个口播例子、首中尾/动作前后及手机显示，然后走原有 Finalize；取得文件不自动等于证据审核通过。

当前执行 [evidence-selection-priority.md](D:/CodexProject/video/references/evidence-selection-priority.md) 的素材优先级及中文证据v2；此规则覆盖旧英文X只由旁白/要点解释的例外。首图420ms固定大小揭幕；同源局部鼠标按住框选后顺滑放大，实际自动入片并检查。
