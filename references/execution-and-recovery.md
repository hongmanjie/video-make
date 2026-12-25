# 执行、状态与失败恢复

当前的 [配音导演稿](tts-direction.md)、[五件交付](production-flow.md#新期自动交付) 和 [封面尺寸](cover-platform-size.md) 统一从制作流程进入。遇到中断先查实际状态，仅恢复失效的步骤。

选材、逐例对应、原片时长和有界恢复统一见 [visual-evidence-workflow.md](visual-evidence-workflow.md)。按当前失败依赖恢复，不新增批准点。

目标是让制作 AI 自己把内部流程跑完。只有初稿确认是用户决策点；环境故障、缺中间文件、常规裁切、字幕布局、音频局部重试不新增确认。保留真实质量标准，不填假 passed，不以“严格门禁”为由把可修复工程问题交给用户。

## 先确定实际状态

以 `D:/CodexProject/video-v2` 为工作目录，在 Windows 使用 PowerShell。脚本走项目包装器和 runtime.paths.json；不先试 Bash/coreutils、系统 Python 占位符，不为了 tail/grep 不存在切换整个环境。

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_pnpm.ps1 production:status --date YYYY-MM-DD --summary
```

这默认只读取本期文件、当前绑定和阶段耗时，**不生成音频、字幕或通过报告**。--summary返回精简缺口、实际机器耗时与下一步；去掉--summary可看绝对路径、字节数、哈希和报告声明。仅在环境疑点时加--probe-runtime检查两个Python实际UTF-8输出。文件存在不等于通过，声纹通过不等于自然度通过，音频链通过不等于视频可发布。

共享脚本、渲染器、公共规则和模板用项目外的批准基线校验。发现漂移时查看 `workflowIntegrity.errors`，保留本期目录，按报告恢复共享文件。`D:/CodexProject/.migrations/video-v2-workflow/approved-workflow-source.zip` 保留已核准的文本源码供恢复。单期制作不接受变更基线作为恢复方式。本期媒体、文稿、计划、回执、正式工具生成的选期文件和梗库可正常写，旧成片仍按自己的回执核验。只有用户另行要求项目维护时才同步技能并更新批准基线。

stdout 看起来空白/截断时，先核对退出码和指定输出文件；PowerShell 默认表格可能隐藏异构对象字段。需要时加 `--output output/maintenance/YYYY-MM-DD-status.json` 保存项目级诊断（路径相对项目根目录，不能写入任一期次），然后直接读取 JSON。包装器有问题时用 runtime.paths.json 的 workflowPython 绝对路径加 `-X utf8` 执行同一脚本；不要修改生产规则以适配回显。必须保留实际命令、退出码、stderr/日志、绝对路径，才能认定执行/捕获故障；不得仅凭空 Glob/Grep 或自己写错文件断言“文件系统失真、工具编造”。

## 统一音频入口

首次生成，或原始配音生成中途打断后续跑（真实锁稿、编辑检查齐备后）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/generate_voiceover.ps1 -Date YYYY-MM-DD
```

生成器逐段保存版本 4 签名与回执。再次运行首次入口只补缺失、失败或输入变化的段，全部可复用时不加载模型。旧生成记录无完整签名不自动认作可复用；已有旧音频仅需补下游时使用下面入口，不重新跑生成器。

原始分段音频已经生成，任何下游中断恢复：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/voiceover_downstream.ps1 -Date YYYY-MM-DD
# 同义入口：run_pnpm.ps1 voiceover:resume -Date YYYY-MM-DD
```

统一运行 `voiceover_pipeline.py`：

| 阶段 | 实际入口 | 产物/条件 |
|---|---|---|
| preflight | audio_pipeline_preflight.py | 当前锁稿审查、原始段文本/音频哈希与生成记录匹配 |
| postprocess | process_voiceover.py | 最终 MP3、无损处理中间段、实测时长 |
| identity | check_qwen_voice_identity.py | 当前音频声纹报告 |
| alignment | align_voiceover.py | 真实字/句边界、观测覆盖报告 |
| continuity | check_qwen_voice_continuity.py | 当前段间连续性报告 |
| timeline | build_timeline.py | captions/cue/sources/topic，读实测时长 |
| captions | generate_captions.py | 校验已生成字幕；它不负责生成 |
| audio-quality | audio_quality.py | 全文件解码及当前音频客观 QA |

`caption_layout.py` 只是排版模块，不用它单独生成字幕。禁止跳过 continuity 后直接称“音频链完成”。

每一步有 `qa/audio-pipeline-logs/阶段.log` 和 `qa/audio_pipeline.json`，记录真实命令、开始时间、退出错误、输入输出哈希。管线每 30 秒报仍在运行，不重复启动同一期。OS 锁在进程结束时释放，锁文件保留不代表运行中。失败后修正具体原因、重跑同一恢复命令；成功且输入输出没变的步骤复用，变更或缺失的步骤重新执行。旧期没有运行回执时第一次恢复会重做下游检查和后期，**不会重生成 TTS**，也不会把已有文件自动认证成通过。

不要手改 checkpoint、哈希或 QA 状态逼过门禁。流程成功只代表音频客观检查与字幕链完成，不代表主观听过或最终发布通过。

## 具体错误怎样处理

- **Whisper 已缓存却访问网络失败：**对齐现在先离线解析完整本地缓存，并以实际目录加载，不需要手设全局 HF_HUB_OFFLINE。不会因代理 502 重新生成 TTS。只有缓存确实缺失才修复缓存，或内部执行一次 `align_voiceover.py --date 日期 --allow-model-download`，随后恢复完整下游链；不降低相似度或伪造时间。
- **缺 captions/cue/voice_continuity：**运行恢复入口，先生成再校验，不手填 JSON，不交静音片规避，不让用户选处理方案。
- **发现复读、漏句或明显不自然：** 打开绑定的真实模型输入和完整原始段定位。先检查数值、单位和句意布局。已锁稿照用，修正输入后按同样参数重新生成完整语段并重新对齐。相同输入已成功时直接复用。当前按 `AUDIO_PACE_TARGET` 检查语速，默认 5.8，单期以用户指定值为准。实际后端查生成回执。历史期读取对应回执。
- **本次试读失败时**先用[本期审查指南](episode-review.md)的分段方式复试。若确实不可用，单独登记输入工具和限制，再标 not-performed，按当期音频策略完成[客观检查](audio-quality-policy.md)。已有真实失败不可用“未审听”抹掉。语速、ASR 和声纹都不能证明细微发音自然。
- **没有素材/视频取不到：**做本题限定的来源检索，实际失败后换真实相关视频或完整图片，不强制配额、不画假证据。缺哪种具体能力就说明哪种，不能把全部工作都称作环境不可用。
- **编辑文件出错：**保留最后有效版本，做小范围修改并实际 import/校验；修复当前错误后继续。不要因一处 NameError 重写整份内容、从旧期复制未核实报告或编造版本/哈希。
- **确实无法执行/观察：**保留可复现的命令与日志，完成可独立继续的工作，汇报具体缺口和下一步。不能宣称未生成/未检查的成品达标，也不把内部失败包装成用户批准问题。

## 严格程度怎么分

必须严格：事实归因、真实用户批准与字幕原文、素材真实性和语义完整、最终可读性、真实音频时间轴、已知音频缺陷、当前产物绑定的客观 QA、真实视觉检查和发布检查。

内部自动处理：缺中间文件、常规字体排版、资料下载失败后的替换、可复现的依赖/缓存故障、流水线中断后的续跑。失败先修复，不等用户。

编辑判断包括片长、镜头数、视频比例、逐图构图和动效选择。新方向版本允许清楚的首图直接出现，文字标注由制作 AI 按内容选用。 [逐图构图与审看](editorial-image-workflow.md)

汇报只说用户关心的进度：已完成什么、还差什么、正在怎样解决。首次真实失败简述一次，后续聚焦原因变化；不连续刷“工具异常/立即重写”。最终以实际文件和检查结果为准，不能用过程日志的自我声明替代验证。

## 依赖复用与检查帧

改标题、截图或标注只影响视觉时间轴，已通过且音频输入没变的后期、身份、对齐和连续性步骤复用。真实改稿、读法、音频配置、源 WAV 或相应代码变化则使相关记录失效。preflight 仍每次真实执行；不手填复用结果。

读 `qa/visual-plan-audit.json` 的 `editorialSuggestions`。全静图是选材提醒。用真实检查帧核对可读性、构图、裁切语义与节奏，问题在本期镜头内调整并复看。 [逐图构图与审看](editorial-image-workflow.md)

`render:inspect` 默认包含首尾、镜头开始/中点，以及推近/标注进行中和停稳帧。输出在 `qa/inspection/`，复跑核对输入、代码、素材和输出哈希，复用匹配的检查帧、手机预览和总览拼图；`--force` 可重画。缓存只代表取得未变的像素，不能自动填写审看通过。抽帧不等于完整播放。

最终 `visual_review.reviewedVideo.sha256` 必须绑定当前 MP4。`-Finalize` 在真实 final 检查后生成 `artifactBindings`，打包核对当前成片、封面、公共资产和数据文件，不沿用过期 passed。未改产物无需再次渲染；缺旧版绑定先重跑 final 检查，不造绑定。客观音频与对齐覆盖报告仍须保留。

`publish-five-v1` 的内部打包清单为 `qa/package-manifest.json`（版本 2），音画同步回执为 `qa/<成片文件名>.audio-sync.json`，可选预览和模板衍生版分别留 `qa/previews/` 和 `qa/editing-templates/`。原制作输入留在 `public/`、`data/` 等实际目录，不复制到 `output/`。按原配置恢复历史期，不移动旧清单、回执或成片。


## 封面和成片的恢复

```powershell
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD
# 只改封面数据/图标时，先选择本期，再运行：
powershell -ExecutionPolicy Bypass -File scripts/render_covers.ps1 -Date YYYY-MM-DD
# 实看当前MP4后：
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD -Finalize
```

入口保留选期、pre-render 门禁和 TypeScript 检查，调用 `render_artifacts.py` 及 `render_artifacts_batch.cjs`。正式渲染和检查将 `public/` 静态资源只读地暂存到同卷的临时 Remotion 目录，优先硬链接，不支持时回退复制；不移动或改写原件，不把暂存资源写进 `output/`。仍是一次打包/Chrome，成片 30fps、PNG 渲染源、CRF18、AAC、yuv420p、scale1、concurrency1 不变。逐产物记录 `qa/render_pipeline.json` 的输入签名、输出 SHA256、真实耗时和完成状态。封面数据/专用图标变化不使视频失效；音频、字幕、媒体、共享代码、字体和实际渲染设置变化使对应缓存失效。旧期没有有效渲染回执不能自动认作缓存。

中断后重跑原入口：已真实完成且当前哈希相同的封面/MP4复用；缺文件、过期、篡改或未完成的继续生成。一个OS锁防双写；先生成临时文件，成功后替换正式产物。不会因为有旧batch回执或零退出就伪认本次成功。Force只在确需重画时使用，不为默认步骤。

final_visual_sequence也验证当前MP4、采样列表、工具及全部像素哈希后复用提取结果；缓存不是审看批准。重新渲染后必须实看新视频；同一未变视频不重复提取/重新宣称审过。具备播放感知时仍完整播放，证实只能看帧时按[本期审查指南](episode-review.md)填写 frame-sequence 和 fullWatchCompleted=false。-Finalize始终做实际final门禁，不跳过检查。

后台配音等待期间可整理独立素材、裁图与封面计划，不并发第二个GPU模型。字幕/视频时长等最终对齐。先批量render:inspect实看并集中修完再全片渲染；需要改一个动效时先检该动效阶段，不为每个小改反复渲染全片。

## 同日多期和独立原片

新主题下一期：`run_python.ps1 scripts/create_episode.py --date 2026-10-03 --next`；续跑第二期：`voiceover_downstream.ps1 -Date 2026-10-03-2`；渲染/Finalize也传同一完整期号。原始配音、QA、输出、封面均独立。渲染共享配置由控制器锁定，多期自动排队，不手切活动期抢占。期号按数字排序，不把-10当成-2之前；文件名／内部日期保留实际日期与第几期。account-series-v2 热点封面顶部仅显示“AI 热点”，不再显示日期／期号小字；历史封面维持原样。

原片插入按source-clip-inserts.md。登记data/source_inserts.json，正常下游恢复即可；改插片不重抽配音，不重新做未变的声纹/对齐。最终节目音轨为final_program.wav，纯旁白仍是final_voice.mp3。不要给旧报告手改哈希，不把新增片长伪称为漏读。旧混接期重做前先把旧original_audio_regions.json归档到input/，再恢复旁白-only音频、分析及真实对齐，随后使用新声明；不得同时存在新声明和旧original_audio_regions。

## 图片切换与开头点击的恢复

新期默认与独立原声缓存按topic-image-motion.md。正常包装器自动生成图片转场并检查源哈希；不逐镜头手写、不另加用户确认。丢openingImage/imageTransitions或源图改变只重建时间轴及失效视觉，保留声音/对齐；换开头音效只重建受影响混音，不调用TTS。原MP3与提取回执在references/sounds，点击gain固定1.0，与 BGM 电平独立。入场/覆盖与同源框选优先级在原render:inspect阶段帧/手机图检查，工具产物不自动视为实看。
