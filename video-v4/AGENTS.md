# video-v4｜从模型到 Agent

**先把题讲明白，再把原理讲透；以“让观众轻松了解它是什么”为主，不要求学会上手写代码。** 用户只说“讲讲 X”，原题照录，封面可用 Nginx 等短名。按[口播标准](references/narration-style.md)区分两类题材：**系统/概念全景科普**（如 Nginx、Docker、FastAPI、编程语言、HTTPS、端口、消息队列、哈希、RAG、Agent）采用**四幕深入浅出结构**：① 像 11 期标杆一样以通常全景介绍、主流生态定位、一句话定性或实际例子开篇（30 秒内立住它在哪、干什么）→ ② 讲清来源与诞生背景 → ③ 用简单直观的方式讲透最核心的底层原理（不堆教程细节，也不砍掉核心原理去凑微实验）→ ④ 延展到稍微深一点的真实应用与工程边界并自然收束；**单点机制/排障实验**则可采用单变量对照实验。写完整逐字稿前，先向用户确认 10 行以内的“四幕骨架卡”，方向对齐再落盘全文。新稿填 lesson.teaching，prepare 后通读 data/teaching-review.md，先改听不懂的句子再交全文。

新期使用 `closeUp=true`。开工先读 [真实界面、实物与操作音](references/interface-and-sound.md)。按当前平台实机或官方图重建软件操作，在制作记录和发布说明里区分模拟与实测。通读全稿，主动查找涉及人物、硬件、具体物体的原始照片，核对身份、年代、来源和用途再选用。人物资料照静态呈现。用 source-plate 做真实素材与操作位置联动。实行**分级可读字号**：1080p 下底部字幕通常 56 px，视觉焦点文字/核心结论至少 48 px；代码编辑器、终端、界面辅助标签等次级文字（标注 `data-secondary-text` / `data-code-text`）允许 26–36 px，靠摄影机推近镜头阅读细节，不再用全屏一刀切 48 px 挤坏架构构图。动作音按需要选用已有、新合成或有使用依据的外部音效，复听落点和旁白。看 qa/interface-lab/index.html 的当前样片。

每期先读 [镜头手册](references/shot-direction.md)，按本期问题自由组合窗口操作、真图局部、物体比喻、终端和程序化建模。先看 qa/direction-lab/index.html 中与本题相近的动作和样片。第一屏就做一次可见的演示，暂时不需要的面板等讲到再入场。把同一对象从现象带入原理，再回到结果核验。现有库不合适时为当期写新动作，不要求套齐几种形式。

用户指定的题优先。库外原题由制作 AI 拟短名，用 `./scripts/run.ps1 start --topic 英文短名 --title 主题短名 --idea "用户原题"` 开工。没有指定按 next 续做或推荐。建期后先看 data/shot-brief.json 的 teaching，初稿写入场景和旁白后运行 `./scripts/run.ps1 direct --episode 完整期号` 读逐句备选。以实际讲解为准。正式检查片的 hold-analysis.json 增加 direction.flags，在 motion-review.json 的 directionNotes 记录 opening、result 和提示段的实际观察。

先读 [独立选题与组件手册](references/independent-studio.md)。用 `./scripts/run.ps1 next` 看推荐，指定选题优先，已有活动期续做。用 `./scripts/run.ps1 start --topic 选题ID` 建期或续做。原 46 题在 curriculum/knowledge.json 供查知识，curriculum/pitches.json 保存独立选题，curriculum/course.json 只登记已建期和交付。 全文润色确认后自主完成本地制作，不重复索要分阶段许可。

## 按集组织

start 建立 `episodes/NNN-slug/`。正文、时间线、素材、导出与检查写入本期目录，具体位置见 README.md。系列参数、背景、字体、横屏基础组件和封面模板从项目共享目录读取；各期自己编排机制、填入实际时间锚点。

本期 `public/` 是成音、对齐和封面取图的原件，`public/episodes/NNN-slug/` 是 Remotion 渲染镜像。四种比例的封面直接交付为 `output/covers/` 中的独立 PNG。实际导出检查通过后执行 `./scripts/run.ps1 deliver --episode 本期ID` 写入本期清单和课程索引。旧成片和旧文案查本期 `history/`，系列样片查 `archive/`。

## 系列默认

新建期默认 1920×1080、60fps，`stage=desktop`、`direction=cinema`。按题材与段落情绪自由搭配三套光影皮肤：`mist`（清透现代架构与真实界面）、`ink`（深黑蓝底层内核、高并发与终端对比）、`paper`（暖米纸质感生活比喻与历史资料拼贴）；并优先使用 `CameraRig` 连续推拉运镜、`Flow` 实时数据流粒子与 `Metaphors` 实体道具，按最适合本期的动画种类组合呈现。mac-chat、mac-exchange、source-plate、photo-focus、terminal-run、layer-model、time-lens、mail-route 及自定义场景组件均可混排。旧期保留原有样式。见 examples/studio.json 和 src/landscape/director。
- 正片从第一帧到片尾都不叠加主题、系列名、期数或界面模拟角标。保留封面标题、软件原生文字与底部字幕。讲解舞台可有必要标签和问题，不能把整页文案塞进画面。
- 封面仅保留大号“从模型到 Agent 01”和更大的本期主题，字体与颜色区分；中间2–3个倾斜叠放方卡，放本期实际动画完成状态。删除模块/问题副标题/关键词胶囊/页脚。四比例独立排版，详见 references/cover-system.md。

## 文案与讲解

读 DESIGN.md、references/narration-style.md 和独立选题手册。每期讲清一个独立主题，补足看懂原理的前提，收在观众能解释的新结果或小实验。无需回顾上期或预告下期。

用 references/episode-editorial.md 同时定发布标题、第一屏能看见的现象、当期可以复述的答案和一道只改一个条件的小题。按 references/reference-study-2026-11-30.md 的做法，首屏给真实现象，首句直接指向它，下一段解决刚看到的困难。初稿先通读连续口播，再拆字幕。前几秒看得到要解释的东西，开场听得懂它是谁、有什么用。首次概念同时点名部件及职责。技术结论核对一手资料，在制作记录和发布说明中明确区分示意与实测。

lesson.json 的 narration 是唯一正文。先发完整连续稿和可编辑文件，待用户润色；当前全文明确确认后记录真实原话与全文哈希，再 lock。明确终稿或按当前稿直接完整制作已有授权时不重复确认。不能用“继续”替尚未发生的全文确认，不能合成旧副本。

## 声音与时间线

用户提供成音优先：保留原文件字节、原速和原音量，核对当前全文后使用 import-user-audio.py 建立真实对齐；已有本期合格音频纯视觉修改直接复用，不重跑导入/合成。

新建期默认使用**龙橙 v3.1 修复原版**。`lesson.json` 固定写入 `voiceRoute=voxcpm2-local` 和 `voiceProfile=references/voice-profile-longcheng-v31-fixed-107.json`。只用已处理好的 1.07× 参考音，成音保持 1.0×，不另加语速指令，不访问网关。已有期保留原配置，用户提供的成音优先。

先执行 `voice --episode 完整期号 --dry-run`，确认新期显示 `longcheng-v31-fixed-107-local`。合成后核对 `input/tts_chunks.json` 和 `data/voice-source.json`，复听接缝、专名和数字。 读 [配音策略](references/tts-reading-policy.md)。按完整语义分组，字幕换行不换气。只在朗读层将 Nginx 读作 engine X。禁止为通过检查改音调、增益、模型、参考音或随机种子。真实缺陷仅修受影响语义段并重新对齐。

对齐必须绑定实际正文、音频哈希与实际时间戳。字幕和动作锚点一起更新；不能把估时标成已对齐。不要为了视觉修改触动声音或参数。

## 动画与检查

每期必读 references/continuous-teaching-motion.md。按动作的意义调整节奏，顺滑抵达后留足读图时间。从第一句旁白起演示，不留静态问候页。切分、查表、选择、回接、更新都要在对象上真实发生。不要用整图缩放、背景移动和字幕更换充当教学动作。

motion-plan.json 描述本期语义变化和旁白锚点。按 references/animation-grammar.md 复用 src/landscape 中的舞台、缓动与位移。新机制用当前输入、可追踪对象和真实动作设计镜头，接入 src/landscape 的场景表。新课走 src/scene-time.ts 的实际旁白起点，动画时长按实际秒数。SVG适合可读的文字和线条，密集格点或真正空间运动可按需试 Canvas/WebGL。第02期的 SVG 浏览器和视频版共用同一场景，运行 npm run preview:tokenizer。各期采用实际机制、横屏构图和自身锚点。

先 tsc 与必要工作流检查，再检查实际声音下的连续5fps检查片、前景停滞诊断和原尺寸关键状态。停滞诊断排除主题、字幕、脚注与浅色ASCII；每个长停顿检查意义，不能伪造通过或放宽检测掩盖PPT。qa/motion-review.json 绑定当前源码/字体/身份/正文/声音/时间线与检查片，变更后重查受影响内容。最后核对真实60fps导出轨迹、全文件解码、首尾、色彩和原声音一致性。实际没审听全片就如实记录，完成本地可播放交付，不新增用户试听关卡。

输出 BT.709有限范围、YUV420P。保留正式外发QA与本地完整交付的范围区别，不能将自动检查冒充主观审听或用户发布批准。完成视频/字幕/四比例封面/QA后才更新 productionComplete 与交付路径。

## 清理边界

scripts/clean_production_cache.ps1 先列出并验证项目内精确路径，再删除可重建缓存。保留源码、依赖、模型、字体、原素材、声音、对齐、授权、QA和历史成片；不删除浏览器登录状态，不动其他视频项目。旧样式记录只供历史研究，不作为新制作默认。
