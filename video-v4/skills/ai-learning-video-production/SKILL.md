---
name: ai-learning-video-production
description: 在 D:/CodexProject/video-v4 制作和检查独立 AI 原理与 Agent 教学视频，使用选题卡、macOS 交互、Remotion 和 SVG 实验。
---

# AI 学习视频制作

**先把题讲明白。** 用户只说“讲讲 X”，原题照录，封面可用 Nginx 等短名。按[口播标准](D:/CodexProject/video-v4/references/narration-style.md)，让第一次听说它的人知道它是什么、有什么用。先看一个正常例子，拆开决定结果的那一步，再用同一原理讲透一个更难的例子。报错、参数或面试题不能顶替主题。若用户明确问故障或细节，就正面回答该问题并补齐必要背景。新稿填 lesson.teaching，prepare 后通读 data/teaching-review.md，先改听不懂的句子再交全文。

新期使用 `closeUp=true`。开工先读 [真实界面、实物与操作音](D:/CodexProject/video-v4/references/interface-and-sound.md)。按当前平台实机或官方图重建软件操作，在制作记录和发布说明里区分模拟与实测。通读全稿，主动查找涉及人物、硬件、具体物体的原始照片，核对身份、年代、来源和用途再选用。人物资料照静态呈现。用 source-plate 做真实素材与操作位置联动。全片不留小字，1080p 的程序文字实际至少 48 px，字幕通常 56 px。逐镜检查截图、图内文字与所有可见标签，字小就重排、拆镜、局部放大。动作音按需要选用已有、新合成或有使用依据的外部音效，复听落点和旁白。看 qa/interface-lab/index.html 的当前样片。

每期先读 [镜头手册](D:/CodexProject/video-v4/references/shot-direction.md)，按本期问题自由组合窗口操作、真图局部、物体比喻、终端和程序化建模。先看 qa/direction-lab/index.html 中与本题相近的动作和样片。第一屏就做一次可见的演示，暂时不需要的面板等讲到再入场。把同一对象从现象带入原理，再回到结果核验。现有库不合适时为当期写新动作，不要求套齐几种形式。

用户指定的题优先。库外原题由制作 AI 拟短名，用 `./scripts/run.ps1 start --topic 英文短名 --title 主题短名 --idea "用户原题"` 开工。没有指定按 next 续做或推荐。建期后先看 data/shot-brief.json 的 teaching，初稿写入场景和旁白后运行 `./scripts/run.ps1 direct --episode 完整期号` 读逐句备选。以实际讲解为准。正式检查片的 hold-analysis.json 增加 direction.flags，在 motion-review.json 的 directionNotes 记录 opening、result 和提示段的实际观察。

从 D:/CodexProject/video-v4 开工，读 AGENTS.md、START-HERE.md、DESIGN.md、references/independent-studio.md 和 references/episode-editorial.md。用 `./scripts/run.ps1 next` 看推荐，指定选题优先，已有活动期续做。用 `./scripts/run.ps1 start --topic 选题ID` 建期或续做。原 46 题在 curriculum/knowledge.json 供查知识，curriculum/pitches.json 保存独立选题，curriculum/course.json 只登记已建期和交付。 原 002 草稿可用 start --topic tokenization 续做。用本期能复现的结果或判断方法结束，避免强制串课和下期预告。先核验一手资料。完整旁白为唯一润色确认点，确认后自主完成本地交付，不自动发布。

新建期默认 1920×1080、60fps，`stage=desktop`、`direction=cinema`。按对象选浅色或深色场景。mac-chat、mac-exchange 和以往组件继续可用，另有 source-plate、photo-focus、terminal-run、layer-model、time-lens、mail-route。旧期保留原有样式。 示例见 examples/studio.json 与 examples/exchange.json，运行 npm run preview:studio 或 npm run preview:exchange 检查样片。
- 正片全程不叠加主题、系列名、期数或界面模拟角标。封面保留系列识别，正文保留原生界面文字和底部字幕。正文用横屏输入/作用/结果重排，不能把竖屏缩进去，不搬新闻侧栏。
- 读 references/animation-grammar.md 与 continuous-teaching-motion.md。已有舞台、矢量组件、cueProgress、travel 和实际口播触发代码。第 02 期有运行中的 SVG 分流、查表和拼合。新主题按自身机制接入 src/landscape 场景表，用真实句首落动作，时长按实际秒数。动作表达切分、选择和反馈等真实变化。
- 封面读 references/cover-system.md：仅大号“从模型到 Agent 01”和略大的本期主题，字体与颜色区分；2–3张倾斜叠放方卡放本期**真实动画完成状态**。不加模块角标、问题副标题、关键词条和页脚；四比例分别排版。

## 文案与锁稿

读 references/narration-style.md 和 reference-study-2026-11-30.md。借端口片的自然讲法，开场给一个观众认识的现象或失败，首句指向实际画面。上一段的结果引出下一段的问题，先演再点名术语和职责。同一对象贯穿，结果用短句，因果句留必要条件。先连读，再拆成字幕短句。按选中的制作 ID 读取当前文稿和梳理演示。

lesson.json 的 narration 是唯一正文。先交完整连续稿与可编辑文件；确认后scriptReview/lock绑定真实用户原话与当前全文SHA256，命令本身不产生授权。不能合成旧旁白副本，不能给旧声音配新字幕。纯视觉修改复用声音。

## 配音参数锁

新建期默认使用**龙橙 v3.1 修复原版**。`lesson.json` 固定写入 `voiceRoute=voxcpm2-local` 和 `voiceProfile=references/voice-profile-longcheng-v31-fixed-107.json`。只用已处理好的 1.07× 参考音，成音保持 1.0×，不另加语速指令，不访问网关。已有期保留原配置，用户提供的成音优先。

先执行 `voice --episode 完整期号 --dry-run`，确认新期显示 `longcheng-v31-fixed-107-local`。合成后核对 `input/tts_chunks.json` 和 `data/voice-source.json`，复听接缝、专名和数字。 以 [教学配音策略](D:/CodexProject/video-v4/references/tts-reading-policy.md) 为准。

禁止为过检测自行变调、改共振峰/EQ、增益、seed、模型、参考、采样/精度/情绪/语速或放宽阈值，不伪造接受偏差。不用speed_factor、字母逗号、中文谐音，不剪词内静音。完整语义句组合成，字幕短句不作为气口。接缝音高单项失败不等于换声；先看完整原段与真实记录，真实缺陷只按固定参数修受影响部分，不重跑合格整篇。

**用户提供既成音频优先**：核对当前全文，首次用 import-user-audio.py 保留原字节、原速、原音量并真实对齐；已有本期声音纯视觉修改直接复用，不重跑合成/对齐。不得把旧估时冒充新声音的真实时间戳。

## 完成与交付

按 START-HERE.md 和 references/production-workflow.md 执行。先完成本期机制与真实锚点，再捕获封面；进行TypeScript、必要工作流检查、全长5fps连续检查片、前景停滞诊断、原尺寸关键状态检查。背景ASCII和字幕不计入教学动作；逐个检查长停顿，禁止伪造通过或调松阈值掩盖PPT。

qa/motion-review.json 绑定当前输入签名、motion-plan哈希、实际连续片与逐场观察。改变源码/身份/字体/背景/正文/声音/时间线后重查受影响内容。低帧率检查不能代替最终60fps轨迹。实际导出BT.709有限范围/yuv420p，核对首尾、全片解码、字幕边界、关键动作和声音一致性。未完整主观审听就如实记录范围，交可播放完整review成片，不以此新增用户审批。

完整视频和字幕放本期 output，四比例封面以独立 PNG 放 output/covers。记录实际导出检查后执行 `./scripts/run.ps1 deliver --episode 本期ID` 更新本期清单和课程索引。旧交付放本期 history，系列试播放 archive。只清理已核验项目内可重建缓存，保留源码、依赖、模型、素材、成音、对齐、授权、QA与历史成片。
