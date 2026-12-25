# video-v4｜从模型到 Agent

**先把题讲明白。** 用户只说“讲讲 X”，原题照录，封面可用 Nginx 等短名。按[口播标准](references/narration-style.md)，让第一次听说它的人知道它是什么、有什么用。先看一个正常例子，拆开决定结果的那一步，再用同一原理讲透一个更难的例子。报错、参数或面试题不能顶替主题。若用户明确问故障或细节，就正面回答该问题并补齐必要背景。新稿填 lesson.teaching，prepare 后通读 data/teaching-review.md，先改听不懂的句子再交全文。

每期先读 [镜头手册](references/shot-direction.md)，按本期问题自由组合窗口操作、真图局部、物体比喻、终端和程序化建模。先看 qa/direction-lab/index.html 中与本题相近的动作和样片。第一屏就做一次可见的演示，暂时不需要的面板等讲到再入场。把同一对象从现象带入原理，再回到结果核验。现有库不合适时为当期写新动作，不要求套齐几种形式。

用户指定的题优先。库外原题由制作 AI 拟短名，用 `./scripts/run.ps1 start --topic 英文短名 --title 主题短名 --idea "用户原题"` 开工。没有指定按 next 续做或推荐。建期后先看 data/shot-brief.json 的 teaching，初稿写入场景和旁白后运行 `./scripts/run.ps1 direct --episode 完整期号` 读逐句备选。以实际讲解为准。正式检查片的 hold-analysis.json 增加 direction.flags，在 motion-review.json 的 directionNotes 记录 opening、result 和提示段的实际观察。

每期从一个独立问题切入模型原理或 Agent 工程。先演示，再解释，换一个条件验证结果。

## 课程目录与实测案例

先读 [独立选题与组件手册](references/independent-studio.md)。用 `./scripts/run.ps1 next` 看推荐，指定选题优先，已有活动期续做。用 `./scripts/run.ps1 start --topic 选题ID` 建期或续做。原 46 题在 curriculum/knowledge.json 供查知识，curriculum/pitches.json 保存独立选题，curriculum/course.json 只登记已建期和交付。

## 开始下一期

在本项目说“开始下一期制作”即可。制作 AI 按 [START-HERE.md](START-HERE.md) 执行。只有完整旁白需润色确认，之后自主完成配音、真实对齐、动画、字幕、封面、检查和本地交付。

## 固定样式

新建期默认 1920×1080、60fps，`stage=desktop`、`direction=cinema`。按对象选浅色或深色场景。mac-chat、mac-exchange 和以往组件继续可用，新增 photo-focus、terminal-run、layer-model、time-lens、mail-route。旧期保留原有样式。 运行 `npm run preview:studio` 看两段 [交互样片](qa/studio-restart/mac-studio.mp4)。

[设计规范](DESIGN.md) · [连续教学动效](references/continuous-teaching-motion.md) · [系列封面](references/cover-system.md) · [系列参数](src/series-profile.json)

写稿同时定发布标题、首屏反差和一个能带走的判断。开头直接说观众眼前发生的事，沿同一对象解释下一步。实测证据和说法见 [单集策划](references/episode-editorial.md) 与 [端口片复盘](references/reference-study-2026-11-30.md)。[动画代码地图](references/animation-grammar.md) 列出现成组件、各期需要写的机制和真实旁白对时方式。

封面采用大号“从模型到 Agent 01”与更大的本期主题，字体颜色区分。中间用两到三张倾斜叠放的圆角瓷片，卡面取本期实际动画完成时的图形。四种比例分别布局。

## 项目目录

```text
video-v4/
  curriculum/                         课程顺序和各期交付索引
  episodes/001-llm-generation/        每期用三位期号加英文短名
    lesson.json / production.json     唯一正文与真实对齐后的制作时间线
    motion-plan.json / cover.json     本期动效计划与封面取图位置
    input/ · data/ · script/           本期原素材、数据和专用脚本
    public/                            本期成音、对齐和封面取图原件
    output/                           当前成片、开头预览、字幕与交付清单
      covers/                         四张独立 PNG 和 covers.json
    qa/ · history/                     本期检查回执、旧成片和历史文案
  src/ · public/fonts/                 共用版式、背景、动画组件和字体
  scripts/                            创建、对齐、渲染、检查和交付命令
  archive/                            系列试播、设计样片和历史脚本
```

新一期沿用 [系列参数](src/series-profile.json)、[桌面背景](src/landscape/studio/Desktop.tsx)、[横屏动画组件](src/landscape/Stage.tsx) 和 [封面版式](src/SeriesCover.tsx)，按本期旁白和机制编排场景。素材从本期 `public/` 同步到 Remotion 读取的 `public/episodes/<期号>/`，Studio 的 `src/current-*.json` 指向当前预览。旧版样片的位置见 [归档索引](archive/README.md)。

## 第01期《语言生成》

本期使用你提供的温暖闺蜜 WAV，保留原速与原音量。当前文件由 [交付清单](episodes/001-llm-generation/output/latest-production.json) 索引。

- [横屏完整成片](episodes/001-llm-generation/output/语言生成-第01期-横屏完整版.mp4)
- [横屏开头30秒](episodes/001-llm-generation/output/语言生成-横屏开头30秒.mp4)
- 封面 PNG [16:9](episodes/001-llm-generation/output/covers/语言生成-封面-16x9-1920x1080.png)、[4:3](episodes/001-llm-generation/output/covers/语言生成-封面-4x3-1440x1080.png)、[3:4](episodes/001-llm-generation/output/covers/语言生成-封面-3x4-1080x1440.png)、[9:16](episodes/001-llm-generation/output/covers/语言生成-封面-9x16-1080x1920.png)
- [字幕](episodes/001-llm-generation/output/语言生成-字幕.srt)
- [成音对应全文](episodes/001-llm-generation/完整旁白-本期成音稿.md)、[制作交接](episodes/001-llm-generation/制作交接.md)
- [实际导出检查](episodes/001-llm-generation/qa/export-landscape/verification.json)、[当前动效检查](episodes/001-llm-generation/qa/motion-review.json)

图中切分、编号、概率、权重与虚构营业时间均有教学示意边界。字幕按实际成音对齐，正文与声音哈希绑定。自动检查、低帧率抽样和原声相关性不冒充全片实时观看或主观审听，不自动发布。

## 第 02 期《词元切分》待润色

可看 [25 秒动效样片](episodes/002-tokenization/output/visual-preview/tokenizer-motion-preview.mp4)、[浏览器互动实验](episodes/002-tokenization/output/visual-preview/tokenizer-lab.html) 和 [完整口播初稿](episodes/002-tokenization/旁白初稿.md)。浏览器实验可以拖动和跳转，使用预先实测的固定输入。运行 `npm run preview:tokenizer` 可重建 MP4 和互动页。Studio 的 `TokenizationLessonDraft` 是带文案的设计估时版，`TokenizerMechanismPreview` 是压缩展示机制的静音段。

## 配音、制作与清理

新建期默认本地 VoxCPM2 龙橙修复原版。1.07× 只用于参考，成音不再加速，不走网关。旧期保留原设置。 见 [配音策略](references/tts-reading-policy.md) 和 [本地配音](LOCAL-TTS.md)。用户成音优先，纯视觉修改复用同稿声音。

制作入口、当前稿确认、对齐和QA见 [production-workflow.md](references/production-workflow.md)。全长5fps诊断排除字幕与ASCII，正式输出另外检查60fps轨迹和全片解码。缓存清理用 scripts/clean_production_cache.ps1；先核验项目内路径，保留源码、依赖、模型、原素材、音频、对齐、授权、QA与历史成片。

