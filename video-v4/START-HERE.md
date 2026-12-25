# 在 v4 里说“开始下一期制作”

**先把题讲明白。** 用户只说“讲讲 X”，原题照录，封面可用 Nginx 等短名。按[口播标准](references/narration-style.md)，让第一次听说它的人知道它是什么、有什么用。先看一个正常例子，拆开决定结果的那一步，再用同一原理讲透一个更难的例子。报错、参数或面试题不能顶替主题。若用户明确问故障或细节，就正面回答该问题并补齐必要背景。新稿填 lesson.teaching，prepare 后通读 data/teaching-review.md，先改听不懂的句子再交全文。

新期使用 `closeUp=true`。开工先读 [真实界面、实物与操作音](references/interface-and-sound.md)。按当前平台实机或官方图重建软件操作，在制作记录和发布说明里区分模拟与实测。通读全稿，主动查找涉及人物、硬件、具体物体的原始照片，核对身份、年代、来源和用途再选用。人物资料照静态呈现。用 source-plate 做真实素材与操作位置联动。全片不留小字，1080p 的程序文字实际至少 48 px，字幕通常 56 px。逐镜检查截图、图内文字与所有可见标签，字小就重排、拆镜、局部放大。动作音按需要选用已有、新合成或有使用依据的外部音效，复听落点和旁白。看 qa/interface-lab/index.html 的当前样片。

每期先读 [镜头手册](references/shot-direction.md)，按本期问题自由组合窗口操作、真图局部、物体比喻、终端和程序化建模。先看 qa/direction-lab/index.html 中与本题相近的动作和样片。第一屏就做一次可见的演示，暂时不需要的面板等讲到再入场。把同一对象从现象带入原理，再回到结果核验。现有库不合适时为当期写新动作，不要求套齐几种形式。

用户指定的题优先。库外原题由制作 AI 拟短名，用 `./scripts/run.ps1 start --topic 英文短名 --title 主题短名 --idea "用户原题"` 开工。没有指定按 next 续做或推荐。建期后先看 data/shot-brief.json 的 teaching，初稿写入场景和旁白后运行 `./scripts/run.ps1 direct --episode 完整期号` 读逐句备选。以实际讲解为准。正式检查片的 hold-analysis.json 增加 direction.flags，在 motion-review.json 的 directionNotes 记录 opening、result 和提示段的实际观察。

## 先定独立问题

先读 [独立选题与组件手册](references/independent-studio.md)。用 `./scripts/run.ps1 next` 看推荐，指定选题优先，已有活动期续做。用 `./scripts/run.ps1 start --topic 选题ID` 建期或续做。原 46 题在 curriculum/knowledge.json 供查知识，curriculum/pitches.json 保存独立选题，curriculum/course.json 只登记已建期和交付。

新建期默认 1920×1080、60fps，`stage=desktop`、`direction=cinema`。按对象选浅色或深色场景。mac-chat、mac-exchange 和以往组件继续可用，另有 source-plate、photo-focus、terminal-run、layer-model、time-lens、mail-route。旧期保留原有样式。

新期围绕一个主题，按需要串起几次由浅入深的演示。每次对照讲清改变的条件和结果。结尾自然收住。阅读 references/episode-editorial.md、narration-style.md、series-and-review.md 和 DESIGN.md。原 002 词元切分可用 start --topic tokenization 续做，保留已写原稿。

把完整连续口播写入本期 lesson.json，运行 prepare 同步可编辑稿。先连读一遍，把书面定义改成围绕同一个对象的解释，再发全文及可编辑文件给用户润色。这是唯一计划等待点；不拆成提纲、分段、试听多次确认。用户给出终稿或已明确按当前稿完整制作时，记录实际授权，直接继续。

## 确认后完成整片

- 锁定最新正文哈希和用户真实确认原话；lesson.json 为唯一正文，不能从旧旁白副本合成。
- 新建期默认本地 VoxCPM2 龙橙修复原版。1.07× 只用于参考，成音不再加速，不走网关。旧期保留原设置。 用户提供成音优先，保留原速、原音量与文件字节，核对全文并真实对齐。纯视觉修改复用现有声音。见 references/tts-reading-policy.md。
- 画幅固定 1920×1080、60fps。新课默认浅色舞台，按镜头选择深浅，读取 src/series-profile.json、DESIGN.md。横屏按本期机制排版。
- 按 [动画代码地图](references/animation-grammar.md) 复用舞台、平滑位移和落位。把输入、动作、结果和口播 beat 写进 motion-plan.json，接入横屏场景。成音后用对应实际句首触发，局部动画按实际秒数持续。完成连续检查、前景停滞诊断和当前签名回执。
- 封面系列名“从模型到 Agent 01”随期递增，大号且略小于主题；2–3个倾斜方卡直接截本期动画完成状态。四比例分别排版，独立 PNG 放在本期 output/covers，见 references/cover-system.md。
- 实际导出整片，再核对全文件解码、色彩、原尺寸字幕、60fps动作起止和声音一致性；自动检查不能冒充全片主观审听。缺少审听能力时如实记录范围并交完整可播放成片，不新增审批点。
- 记录实际检查结果后运行 deliver，统一登记成片、字幕、四张 PNG 和 QA，并更新 curriculum/course.json。可重建缓存按项目清理，来源、声音、对齐和历史成片留在各期。

## 执行入口

```powershell
./scripts/run.ps1 next
./scripts/run.ps1 start --topic 选题ID
./scripts/run.ps1 prepare --episode 本期ID
./scripts/run.ps1 lock --episode 本期ID --reviewed-sha256 实际全文哈希 --note 实际用户确认原话
./scripts/run.ps1 voice --episode 本期ID --dry-run
./scripts/run.ps1 voice --episode 本期ID
node scripts/render-covers.cjs 本期ID
node scripts/inspect-episode.cjs 本期ID
node scripts/render-motion-proof.cjs 本期ID
python -B scripts/check-motion-holds.py --episode 本期ID --video 本期连续检查片路径
node scripts/render-review.cjs 本期ID --output-name 本期完整成片.mp4
python -B scripts/check-final-motion-export.py --episode 本期ID
# 检查实际导出画面并记录结果后执行
./scripts/run.ps1 deliver --episode 本期ID
```

脚本均使用 runtime.paths.json 已安装运行时。lock仅记录已有授权，不能复制示例原话充当确认。用户提供成音跳过voice，首次导入用 scripts/import-user-audio.py；本期已导入、正文没变时直接复用，避免重做时间线。成片的源码、身份和背景定稿后做最终连续检查。封面 PNG 单独做原尺寸和缩略图检查。

render-review.cjs 用于完整本地交付，也验证当前正文/音频/对齐/动效；render.cjs 另要求完整发布QA，不把缺少发布批准当成不能给用户成片。

`./scripts/run.ps1 sync --episode 本期ID` 将本期编辑稿同步到 Studio。音频对齐或导入完成后会同步带实际时间戳的版本。运行 `./scripts/start-preview.ps1` 后，打开 `FirstLessonPreview` 看当前选中的课程，`LessonDraft` 用于静音检查。

`AsciiMotionPreview` 和 `AsciiLessonPreview` 分别用于看当前字符流动模板和课件叠加样片。[背景预览与用法](references/ascii-seekbuddy.md)

