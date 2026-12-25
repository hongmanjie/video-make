# video-v2 制作流程

新题只使用本期完整期号内的工作文件与共享材料。禁止默认翻阅、复制其他期的脚本、审核、选材或交付记录当模板。查结构用脚手架与[本期审查指南](episode-review.md)。用户明确指定跨期复盘时按指定范围查看。配音对齐后、成片渲染后运行 `pnpm review:prepare --date 完整期号`。用本次会话的媒体输入工具（如反重力 read_file）分别试读当前 MP3 和 MP4。能听就听全轨并逐项复听，能连续看就看完整成片。两种能力独立核实，交付时按实际范围说明。

本页是全项目的制作顺序和正式命令入口。先读 [项目规则](../AGENTS.md)，术语和操作细节查该步骤链接的专题文档。按本期真实状态执行：只改画面沿用合格旁白和对齐，只改封面复用已通过的 MP4。 [续跑与恢复](execution-and-recovery.md)

## 新建、核验与初稿

1. 从项目根目录用 `pnpm episode:create --date YYYY-MM-DD --next` 建期，自动取得完整期号。续做先用 `pnpm production:status --date 完整期号 --summary`，后续命令一直使用同一个完整期号。已有期按本期配置和有效回执恢复。
2. 保存原件、来源与当期取材意图。新期先按 [手机剪辑步骤](phone-editing.md) 执行 `pnpm media:scout --date 完整期号 --query "公开主题词 演示" --url "已核对的发布页"`，看候选片段并登记选择。首稿前在 `data/visual_story_plan.json` 完成图片和动态两条线路的实际查找。优先多用主题相关视频（官方宣传片、前代或实测演示、相关 MV／二创、X／YouTube／B站视频片段或真实网页录屏）：可用 `pnpm media:search-video --source x|youtube|bilibili --query "<关键词>"` 经本地代理找候选，再用 `pnpm media:acquire --role context --download` 下载。开源工具优先补官方项目主页或 README。用户给的 X 图按原件登记；本题的已选原帖可用确切 URL 定向补原帖或附件，按实际采集方式留回执。 [原帖采集](selected-original-post-workflow.md) · [视觉取材](topic-visual-production.md) · [用户视频入口](supplied-video-intake.md) · [净素材入库](capture-cleanliness.md)
3. 用户直接给出完整文案和图片时，以提供的文案为终稿。原样保存为本期 input/narration-user-final.txt，按自然句同步到 NARRATION_SENTENCES，保持 NARRATION_SOURCE 为 user-provided。只使用本期素材和共享制作资源，跳过起稿、写作技能评审与二次确认，不生成历史范文。 用 `pnpm narration:lock --date 完整期号 --source user-provided --user-instruction "本次实际交付指令"` 记录本次请求，参数填写真实指令，原文不得擅改。保留本期事实保护、单题核对、通读、复述和高风险发音检查。完成 `pnpm narration:review --date 完整期号`，从锁稿生成标题、摘要、发布文案、封面标题，运行 `pnpm derived:lock --date 完整期号`。参见[标题规则](heya-title-style.md)。

仅代写时按[口播技能](../skills/ai-topic-narration-editor/SKILL.md)执行三项写作检查和 draft:review，用户批准或改稿后选相应的来源再锁定。

## 配音、对齐与视觉计划

锁稿前顺读专名、范围、单位和中英衔接。新期默认使用**本地魔性 B 版**。锁稿后运行 `pnpm narration:directions --date 完整期号`，听返回的 `prompt`，保留自动生成的空指令计划。使用 Loyal AI 试听选定的 B 版语气参考，按自然段连读，短句合并。成音原速，按段留停顿。只在朗读层处理数字、单位和专名，试听时兼顾读音、重音与段间连贯性。不要加 Fish 标签，不访问网关，失败时查本地错误。执行 `pnpm voiceover:generate -Date 完整期号`。对照样本复听第一句、专名、数字、每组接缝和片尾，确认开场明亮、重音自然、音色稳定。发现错读或换声先查本期实际朗读输入，修复后重新对齐和复听。已有期按各自配置续做。明确指定 Fish 时建期加 `--fish`，龙安欢沿用原网关优先方式。仅 Fish 使用 1.37× 和自然语言导演标签。现有原始段与当前生成记录匹配时，用 `pnpm voiceover:resume -Date 完整期号` 恢复下游。字幕正文取锁稿，字幕、镜头和声音事件的时点取最终旁白的实际对齐。独立准备素材和封面可并行，GPU 模型和同一期写入保持串行。 [配音导演稿](tts-direction.md) · [分组与读法](tts-reading-policy.md) · [音质检查](audio-quality-policy.md) · [故障恢复](execution-and-recovery.md)

按[本期听审](episode-review.md)读取全轨，对照开头、型号、数字、单位及 `data/alignment_coverage.json` 的每处提示填写 `data/audio_listen_review.json`。用 `pnpm review:prepare --date 完整期号 --clips` 可导出全部分段和复听片段。确认多读、漏读或错读时重配受影响组并重新对齐。

先用 `pnpm motion:plan --date 完整期号` 查图解机会。按 [手机剪辑步骤](phone-editing.md) 决定使用原片、读图或 `motion_card`。把素材来源、时间、用途和当前旁白接进镜头。整片坚持「重点证据图＋主题视频主导」：只在核心事实、原话或数据处放少数几张完整证据图并配合合理动效（框选放大、拖选、玻璃凸起、滚读），不必强求每句卡点切图；其余铺垫、解释、背景与延展段优先连续播放主题相关视频一镜带过。严禁一出场就放裁切了一部分的局部条带图；一张证据图只出现一次，切走后不切回（仅文案明确 call back 时才允许回看一次）。查梗库，有合适片段才接入；点名的剪辑模板按本次要求使用。大段英文正文确实要读时才做原位翻译。 [原位翻译](source-translation-overlay.md) · [素材库](README.md)

完整 X 开场从第一帧推进到账号和正文。后段多榜共图按 [手机剪辑步骤](phone-editing.md) 用 `evidence:panels` 量分榜和图例，`read_panel` 绑定各榜名与分数。新期用 `read_focus` 绑定口播原词和必须同屏的原图区域，`fill_context` 为连续解说句接入实看的主题视频。先读 `qa/reading-director.json` 的字高与停读诊断，再按 `qa/visual-plan-audit.json` 核对镜头、局部和回看，最后看真实渲染。 [逐图构图与审看](editorial-image-workflow.md) · [动效库](effects-library/README.md) · [叙事节拍和音效](story-beat-workflow.md)

时间轴构建和预渲染会检查完整 X 的推进和停稳、同帖附件的缩略图和展开、网页录屏实际位置与 30fps 时钟。局部视图要退到完整缩略图，再展开，视频到位后才推进源帧。相邻独立图片自动上滚换图。点名分数时让原位玻璃随读数凸起，需要强调的短判断用 `text_card` 绑定原词。片头点击、翻书、马克笔、玻璃上弹、附件接收、卡片气泡跟各自动作走。逐条检查 `qa/reading-director.json` 的 `effectReview` 和 `actionSounds`，特别留意 `skipped` 的原因。速率、型号及单位仍随真实口播完整强调。修测量或素材后复用本期对齐。 [证据动效库](effects-library/README.md)

插播独立原片用本期 `data/source_inserts.json`，由真实句边界同步，旁白独立审核。正片背景、混音、音效沿用账号设置。旁白和独立插片结束后接固定关注片尾；用户明确要加结束卡时按当期配置安排在关注卡之前。 [插片](source-clip-inserts.md) · [背景和混音](background-candidates.md) · [关注片尾](follow-ending.md)

## 预览、渲染与交付

视觉检查从当前已对齐时间轴取得像素。按实际所见更新媒体及标注审查，登记证据并重建时间轴，由正式入口做预渲染检查。封面按官方 Logo 规则准备和登记，再独立检查原生构图。 [证据检查与记录](evidence-presentation.md#内部检查顺序) · [封面登记](cover-imagegen-contract.md)

1. `pnpm render:inspect --date 完整期号` 在一次批量中检查切换和特效阶段。对照原图，实看 `qa/inspection/` 中的停稳帧、手机全画幅、`douyin-feed-sheet-*` 裁边图与 `douyin-editor-sheet-*` 编辑按钮模拟。逐镜检查画面重点和阅读顺序。开场与新增、替换的图都核对首次清晰出现、停稳与重点口播帧，看有效内容是否已做到宽或高先抵对应的阅读安全边或背景边界，处理可避免的四周留白。沿用现有 `noBadCropOrBlankSpace` 和复核备注记录结果。 [图片靠边与停稳验收](editorial-image-workflow.md#图片靠边与停稳验收) 选择长页滚读时先停稳，沿同列移到下一处。视窗或按钮若挡住关键文本、型号、数值与必要上下文，调整该镜的取景和焦点后重查。复跑按输入和产物哈希核对并复用未变的检查帧与预览图；截图存在、预览成功和缓存命中只说明已取得像素。 [按画面类型检查](topic-visual-production.md#标题和版面)
2. 用 `scripts/render_episode.ps1 -Date 完整期号` 或 `pnpm render:video -Date 完整期号`。正式成片仍为 1080×1920、30fps、PNG 渲染源、H.264 CRF18、AAC、yuv420p、scale1、concurrency1。渲染与检查临时在同卷用硬链接准备静态输入，硬链接不可用时回退复制，不改变渲染设置。新期用账号系列模板和官方 Logo，分别生成 B 站 4:3 与竖版两张原生封面。 [封面](account-cover-family.md) · [平台尺寸](cover-platform-size.md)
3. 按[本期审查指南](episode-review.md)核对 `qa/visual_review.json`。最终交付前可用 `pnpm review:prepare --date 完整期号 --check` 检查填表。看当前 MP4，对照实际口播核验整片构图、节奏和阅读。按逐图指南记录实看的取景和修改。若只能看帧，完整审看 `final_visual_sequence.py` 抽取的所有序列页，按真实能力记录 `reviewMode=frame-sequence`、`fullWatchCompleted=false` 和实际所见。新期实看抖音模拟视图后填写 `mobileViewportSafe`。记录本次成片的 SHA-256，使用 `pnpm render:video -Date 完整期号 -Finalize` 校验并在本地打包。项目核对正式渲染的安全布局输入与本次 MP4 哈希。已有成片修视觉时复用合格音频与对齐，修封面时复用既有合格成片。锁稿、派生锁及视觉 QA 条件不变。 [恢复与发布](execution-and-recovery.md)

日常制作写本期目录。公共源码和制作规则的变化由 `workflow:check` 及正式各阶段识别，按已批准版本恢复有问题的公共文件，再按状态续做。

### 新期自动交付

`publish-five-v1` 的本期 `output/` 只放以下五个自动生成的文件：

| 文件 | 内容 |
| --- | --- |
| `final-ai-topic-<紧凑期号>.mp4` | 最终成片 |
| `cover-bilibili-4x3-<紧凑期号>.png` | B 站 1280×960（4:3）封面 |
| `cover-portrait-<紧凑期号>.png` | 1080×1440 竖封面 |
| `douyin-copy.txt` | 抖音发布文案（`DOUYIN_COPY`） |
| `final-narration.txt` | 锁定终稿口播 |

不生成 16:9 封面或 `WECHAT_VIDEO_COPY`。`BILIBILI_TITLE` 仍验证并锁定，写入内部 `qa/package-manifest.json`（`version: 2`）的 `bilibiliTitle`，不另交标题 TXT。有相关素材署名时，清单一并记录。

内部清单、音画同步回执、检查帧、可选预览和模板衍生版留在 `qa/`。渲染素材、时间轴、字幕、纯旁白和节目音轨等输入留在 `public/`，来源索引和制作计划等留在 `data/`，用户原件仍留在已登记的位置；都不再复制到本期 `output/`。历史期保留原配置、产物与回执，不套用五件规则，不迁移或清理。
