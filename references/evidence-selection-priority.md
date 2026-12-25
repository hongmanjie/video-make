新期证据动效、两行标题和中央水印按 [topic-visual-production.md](D:/CodexProject/video-v2/references/topic-visual-production.md) 执行，截图类型、原片接续与动作落点见 [证据动效库](D:/CodexProject/video-v2/references/effects-library/README.md)。

中文覆盖按 [原文原位翻译](D:/CodexProject/video-v2/references/source-translation-overlay.md)：只译镜头需要观众阅读的大段英文文章正文，按完整意思写自然中文，匹配原图背景、字号和版式，在原文字区完整覆盖。图表、榜单、价格表、短帖、按钮、单个标签和型号保留原样。画面不出现「中文译制」、旁注或图外译文板。保留原件、网址、哈希和原文；实在盖不自然就用可读的同源中文或保留英文用旁白讲清。

# 配图、动态素材与中文证据｜2026-10-12

开工先按每个已选新闻/具体例子找到对应的原始发布页，集中查看该页的全部相关附件、播放器、案例 tab 和交互组件。用户给的截图是入口，不是素材上限。人物发言优先确切原帖；不能用自制大字摘要卡代替可取得的原帖。以下顺序是同等相关性下的默认优先级：

1. 该作者该作品或该功能的原版视频，包括官网、X 附件和原始发布会片段。
2. 官网中的原版动图/动画文件；保留实际帧延迟和一轮，不冻帧、循环或加速凑时长。
3. X 的原始配图/图表，优先保存附件原文件而不是压缩预览。
4. 确切 X 原帖截图，包含作者、完整相关原话和必要日期。
5. 官网的真实交互录屏，录下实际点击、按住拖拽、参数变化或回答滚动。
6. 官网/文档等纯文字截图，裁完整相关段落，保留必要标题和限制条件。

顺序服从口播：讲操作/拖拽/滚动时，真实录屏提升到首选；不能用 X 文字截图证明操作。讲精确数字、定价和条件时，完整清晰图表可以优先于没有这些内容的视频。讲某人用某模型做的视频，必须是该作者该作品；不能配相似题材或其他人讲解。原片仍在展示对应案例时连续放到实际口播结束，源时长不足才换同案例下一素材，不能按固定几秒提前切走。

## 制作 AI 直接执行

- 新期 `SOURCE_MEDIA_DISCOVERY_POLICY="selected-source-media-v2"`；沿用现有 `visual_story_plan.json` 的 `sourceMediaReview`，只增加 `selectionType`，取 original-video / official-animation / x-image / x-post / interaction-recording / official-text。独立研究附件分别用 source-animation / source-image / source-text，与对应动图/配图/文字同级，不能把第三方研究伪称官网来源。已有 choice、reason、receiptFiles 和具体例子绑定复用，不再造逐句表或第二个人工卡点。
- `discover_source_media.py` 的同页发现回执输出 selectionPriority/nextAction；下载用 acquire_visual_media.py，真实操作用 record_interactive_demo.mjs。只调用实际观察到的 URL/控件，不猜素材地址。来源一次发现，多段复用；HTML 没有附件不能证明动态网页没有演示，集中看一次实际模块。
- 实看后按需在同一个 review 的 candidateRelevance 记录具体候选 URL 的 direct/context/unrelated/unavailable；有更高优先级的对应素材却不用，在 whyNotHigherPriority 或 whyNotMotion 写具体内容、可读性或访问原因。不能用“更方便”“截图够用”泛泛跳过。
- 失败只走 1–3 条有依据的路径，每条有界；同条件不重试。普通失败内部换同作品/同功能的清楚结果图，记录实际失败和替代原因继续制作，不让用户找图或填写 QA。
- 每个口播中的具体例子独立绑定实际画面和真实对齐时刻；聚餐分账、储蓄计算、游戏分别展示对应东西。获取成功不是看过，实看原尺寸、入片效果和手机图后填写已有审核。

## 只翻译需要阅读的大段英文正文

新期 `CHINESE_EVIDENCE_POLICY="chinese-evidence-v3"`。正文型英文原图需要观众阅读才译；对完整段落先理解上下文，再写通顺中文，保留结论、数字、单位、比较对象和限定语。画面只呈现原文字区的自然替换，不带「中文译制」、角标、图内短注或图外面板。保留原图、出处、哈希和完整原文。表格、榜单、图例、按钮、短帖保留原样，配合落点、真实局部及旁白讲要点。

处理步骤、`sourceTextScope` 和实测规格见 [原位覆盖说明](source-translation-overlay.md)。复杂底色或字号无法自然覆盖时，采用可读的同源中文或保持原图，在本期记录具体理由。

## 动效要实际使用

热点新期的完整 X 从全景推进到实际帖文。独立图片用上推或同帖附件展开。同源局部放大保留完整上下文，文字图的完整重点按阅读需要标注或直接展示。 [逐图构图与审看](editorial-image-workflow.md) [切换和入场](topic-image-motion.md) · [标注](effects-library/README.md)

同源整图、重点局部和退回全图由 `source_focus` 检查真实像素 lineage。图表放大完整区域时可用鼠标框选，其他同源图直接推近，讲完局部可连续退回原图。各相位及手机阅读帧进入 `render:inspect`。 [放大与回全图](source-focus-workflow.md)
## 2026-10-21：先分清用户视频角色，动态优先落地

收到视频先读 [supplied-video-intake.md](D:/CodexProject/video-v2/references/supplied-video-intake.md)。直接证据保留原片；“采用视频中的素材开始制作”表示主动提取他人成片内层的干净视频/图片，默认优先运动片段，去掉外层标题、人像、字幕与手机状态栏，保留真实出处和裁段 lineage，不能改称官方原片。缺口才定向补材。

讲操作/演示结果先实际检查用户给定视频与已选原帖/官网的动态附件，匹配的原片/动图要用到镜头里；静图推拉不算视频。采用图片的具体原因写入原 sourceMediaReview，方便、下载麻烦、风格统一不能替代判断。文字声明、数字与完整比较图表可用静态，保留上下文；实看实际裁段首中尾与连续运动。跟随旁白的片段保留旁白、静音源声；独立插片才停旁白和 BGM。

一般叙述可以连续使用本题相关、清晰好看且可用的视频，包括官方宣传、旧版演示、网友实测或二创、相关人物、产品、界面与活动。保留实际来源和使用条件，登记 purpose=illustration、relevance=context、role=context，视觉计划 intent=context，可在一个 segments 绑定多条 cueIds。精确数字、原话、指定作者作品和真实操作用直接对应证据。
