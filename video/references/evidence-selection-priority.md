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

## 能翻译的尽量翻译，包括 X

新期 `CHINESE_EVIDENCE_POLICY="chinese-evidence-v2"`。原生中文/官方中文版 → 原帖内置翻译或浏览器真实翻译 → 可编辑原位中文覆盖层 → 复杂底色／图形无法安全覆盖时旁侧忠实中译。英文 X 不再有“不翻译、旁白解释就够”的例外。保留原文原件、出处、作者、哈希；模型/产品名称保留原名，数字、单位、费用、条件和比较对象不可译丢。图表标题、轴含义、图例、普通标签和有意义的说明也尽量译出；不改表内数值或生成假图表。原版视频中的关键英文说明配中文解释/字幕，原演示内容和速度保持真实。

具体捕获按 [chinese-capture-execution.md](chinese-capture-execution.md)，原位译制统一按 [source-translation-overlay.md](source-translation-overlay.md)。先获得真实中文视图；真实不可用或附件英文无法原生翻译时，保留原件并用可编辑覆盖层完整替换对应英文模块。旧parallel-translation只兼容既有素材，复杂图形／底色无法安全覆盖才新用旁侧忠实译文；禁止AI重画证据。覆盖层和原件共用相机，实际测量字体并保留完整语义、保护数值与条件，不靠旁白代替中文画面。

attempts 只填实际发生的方法、failed/unavailable/not-applicable 和具体 observation；没有连接浏览器翻译能力就如实 unavailable，不能伪造三个 UI 检查。保留同一轮实际译文与手机检查，不新增用户批准。`prepare_tts_chunks` 和现有 visual:story 在配音前提示缺项及修复方法；后续按实际源/代码/时刻签名复用，改素材只重建失效视觉，声音没变不重生成/对齐。

## 动效要实际使用

热点首图自动使用 mask-reveal-v4：固定大小，底层完整图保留45%亮度，亮面420ms快速扫开；不逐渐放大。首张文字图本身必须实际划线/高亮。

同源整图→重点局部由 source_focus 自动检查真实像素 lineage；放大前鼠标按住、框出对应区域，再顺滑放大并停稳。它是编辑性的看图引导，不能冒充真实网页功能录屏；详见 source-focus-workflow.md。不同新闻图不猜同源，不强行框选放大。实际首帧、按下、框成、放大中途、终点及手机阅读帧进入 render:inspect 和最终序列检查，不允许只写预设名却没进成片。
