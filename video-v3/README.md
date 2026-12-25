<!-- voxcpm2-profile-20261031 -->
> 当前正式配音固定 **VoxCPM2 2B**，共享环境 `D:/CodexProject/tools/voxcpm2`。官方默认采样 CFG=2.0、10步，沿用已试听 seed42；模型 BF16、AudioVAE FP32，原文完整语义句组，原参考音色不变。本项目只加官方原生指令“语速快一些”，目标约 1.2x，**不保证精确倍率**；后期固定1.0x。不使用 speed_factor、不插字母逗号/中文谐音、不剪接词内静音。制作AI继续原项目入口，保留锁稿、身份、真实对齐及发布检查。此段与 references/tts-reading-policy.md 为当前配置；下文旧引擎/数值倍速描述仅供历史兼容，不用于新生成。
<!-- /voxcpm2-profile-20261031 -->

<!-- current-local-tts-20261028 -->
> 当前本地配音（2026-10-28，用户已选）：共享 GPT-SoVITS v5turbo，FP16、4步、CFG=0、固定 seed451830；保留本项目原参考音色与成品语速 1.2x。采用参考音频和准确提示文本生成语气，关闭旧 Index/QwenEmotion 附加分类。音频原速生成，后期只变速一次。入口与恢复见 [LOCAL-TTS.md](D:/CodexProject/video-v3/LOCAL-TTS.md)。旧 Index/Qwen 生成环境退役；独立17MB声纹评估组件与Whisper对齐保留。已交付历史期继续读取其真实旧回执，不改历史声音、成片和批准记录。新音频继续执行原有身份、完整性、对齐和发布检查，不把自动评分称为主观审听。
<!-- /current-local-tts-20261028 -->

<!-- current-local-tts-20261026 -->
> 当前配音配置（2026-10-26，用户已授权迁移）：使用共享 IndexTTS-2.5，默认文字自动情绪（官方 QwenEmotion，alpha=0.1）、语音 BF16、固定种子 451830；本项目成品语速固定 1.2x。实际入口、命令与恢复办法以 [LOCAL-TTS.md](D:/CodexProject/video-v3/LOCAL-TTS.md) 为准。原参考音色保留。下文旧 Qwen 生成命令、完整 ICL 采样参数只供历史核验，不用于当前生成；Qwen 声纹评估与微信读书共用依赖仍保留。迁移不构成旁白确认、试听或发布批准。
<!-- /current-local-tts-20261026 -->

# video-v3

GitHub 项目推荐＋真实使用例子＋原理拆解。Remotion 4.0.499；浅绿字符扩散背景的独立栏目，配音沿用用户选定的热点本地 B 版 1.1×。

`template` 基于 REA 官方资料、真实 GitHub/README 截图构建，尚未确认旁白、未合成语音。原理是原创解释，案例使用原作者公开演示视频；参考视频只用于分析动作与节奏。

## 从哪里开始

制作 AI 先读 [AGENTS.md](AGENTS.md) 和 [制作流程](references/production-workflow.md)。本机已有 Node、Chrome、FFmpeg、本地 Qwen/Whisper；具体位置在 runtime.paths.json，可单独改。

```powershell
# 在项目目录，普通检查不加载语音模型
scripts/run.ps1 doctor
scripts/run.ps1 prepare --episode template
scripts/run.ps1 test

# 当前 Node 未加入 PATH 时，使用 runtime.paths.json 中的 nodeExecutable
node scripts/render.cjs inspect --episode template
node scripts/render.cjs preview --episode template
node scripts/render.cjs covers --episode template

# 新一期；同日第二期使用日期-2
scripts/run.ps1 create --date 2026-10-17 --repo https://github.com/owner/repo --name 项目名 --tagline 简短作用
```

创建后在 project.json 写本期真实事实、来源和 `openingDescription`（只填“可以帮你……”这一段作用说明）。固定口播为“Github开源项目推荐，{name}——{tagline}，这是一个{openingDescription}的开源项目。”；可用两个连续 intro 镜头分别讲标题和用途，完整开头按全部 intro 合起来校验。准备完成后交完整 script/旁白稿.md 一次确认，收到真实确认再记录：

```powershell
scripts/run.ps1 lock --episode 2026-10-17 --instruction "本次用户实际确认内容"
scripts/run.ps1 voice --episode 2026-10-17 --dry-run
scripts/run.ps1 voice --episode 2026-10-17
node scripts/render.cjs inspect --episode 2026-10-17
node scripts/render.cjs render --episode 2026-10-17
node scripts/render.cjs covers --episode 2026-10-17
```

--dry-run 只验证声音资产与指令，不合成。voice 复用热点独立生成引擎，仅写当前期，不选择或改热点期次。正式时间轴使用最终声音真实强制对齐，preview 估计时长不能带入发布版。只改视觉不再配音，本轮 README 开场模板修订不调用 TTS。

输出在本期 output/；横视频加 --format landscape，写 output/landscape/；covers 同时输出 4:3、16:9 与竖版。Remotion Studio 默认展示 REA 模板，换期时指定该期 JSON input props 与 public 素材目录，自动检查/渲染会自行选择素材。

动效字段见 [motion-system.md](references/motion-system.md)。2026-10-17 开场采用独立 `media.readmeIntro/readme-text-drag-v1`：清晰 README 整体出现→相机推进并侧转→鼠标沿文字横拉→蓝底白字留在原文；下一张介绍页换另一侧转向并选对应句子。相机和拖选时序独立，不使用旧的“框选后抬起名字条”。MintCodeDiffusion 浅绿字符扩散背景常驻，详见 motion-system.md；图片向上覆盖、普通图表 focus/勾画/原位中译保留；机制由 5 种真实对象动作组合。全片顶部固定为项目名大字/作用小字、真实媒体与正常字幕。

模板预览仅用于看结构与动作，不是正式 REA 成片，实际时长和哈希看本期 output 的验证记录。调试单镜头可用 `node scripts/render.cjs inspect --episode template --scene intro`；render/preview 内含检查图，无变化时不重复整批 inspect。

全片顶部固定本期 project.name / —— project.tagline，解释文字留在动画内部；README 第一帧概览可见，再推进、横拉选择。原理使用深墨蓝舞台与有区分的物件、光路，按当前项目组合剖层、接通、任务流转、证据归档和结果分支，不硬套 REA；连线位于实体文字之后。外层字符扩散背景与内部不透明舞台保持分层；具体动作见 references/motion-system.md。

## 真实案例制作（2026-10-17）

先去 X 检索原作者案例、核对项目关系，再从帖子媒体或作者链接取真实演示，之后决定是否跳过案例。每例使用一段真实原片/成果图＋作者出处＋一句中文描述，占主画面；不要拿三联图标或功能示意凑数。原帖必须支持用了本项目，作者报告不当独立实测。scene.caseStudy 驱动横竖屏大媒体适配，原视频尺寸、trim、来源绑定由 prepare 校验。查找优先级、字段、候选取舍和缓存见 references/production-workflow.md 的“第二步：真实案例”。REA 样板已换为语音输入、智能马桶和电视三段原作者视频。
案例段无声预览：node scripts/render.cjs preview --episode template --cases。来源、作者、短描述和原媒体共用一张浅色卡片，字符扩散背景留在卡外。

案例先去 X 找：检索项目名/仓库名＋demo/use/case/具体用途，核对原作者原帖和项目关系。卡头固定为黑色官方 X 标志＋authorName＋@authorHandle 同一行，不显示“X原帖·作者公开案例”或额外标签。authorName/authorHandle 分字段，账号原样保留且与原帖 URL 匹配；作者用深灰 Noto，账号用独立 V3 Handle 衬线斜体，正文石墨灰，最多两处真实短语用深青强调。统一暖白卡与外层字符扩散背景保持分层。没有可核验 X 案例时记录检索与取舍后直接进入原理，不能给非 X 来源贴 X 标志。具体字段、缓存与排版见 references/production-workflow.md。
