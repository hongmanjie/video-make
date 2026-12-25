# 每期独立的听审与成片审看

适用于 `episode-media-v1`。下列命令里的“完整期号”取自本次建期结果，保留同日后缀。路径均相对本期目录。内部检查由制作 AI 完成，无需用户另行审批。

## 不找上一期当模板

新题运行 `pnpm episode:create --date YYYY-MM-DD --next` 自动分配当日空闲期号。续做用 `pnpm production:status --date 完整期号 --summary`。新建或续做都只看指定期的工作文件。整个项目搜索时限定 scripts、references、skills、src 和本期。用户明确要求跨期回顾时，只看指定的内容。背景轮换由脚手架自行处理。

| 需要填写 | 本期文件和可用依据 |
| --- | --- |
| 选题、审稿、技能记录 | 本期 data/topic_selection.json、narration_review.json、dbskill_invocations.json 的初始字段和[旁白编辑技能](../skills/ai-topic-narration-editor/SKILL.md)。只登记本次真实操作。 |
| 选材、分镜、动效 | 本期 data/visual_story_plan.json、story_beats.json 和 script/content.py 内置函数。参照[选材](topic-visual-production.md)、[节拍样例](examples/story-beats.example.json)和[动效库](effects-library/README.md)。 |
| 标题与封面 | 本期 data/title_candidates.json 和 public/cover-data.json，见[标题规则](heya-title-style.md)及[封面规则](cover-imagegen-contract.md)。 |
| 听审与画面审看 | 下方命令直接生成当期完整待填表。遇到缺字段先看生成器、字段注释和校验错误。 |

## 先实际读取，再写结论

1. 配音对齐后运行 `pnpm review:prepare --date 完整期号`。打开输出的 read 路径。用本次会话中能把媒体送入模型的工具，如反重力的 `read_file`，实际读取最终 MP3。能听音频、能连续看视频、能看静帧分别核实。调用播放器、拿到文件大小、转写结果或二进制都不能证明自己听过。
2. 正片渲染完成后再运行同一命令，单独尝试读取本期 MP4。文件太长或只返回一段时先分段，核对实际覆盖范围。换会话后遇到前一次的“不可用”，先在本会话重试。未变化且已真实完成的同一期检查可复用。
3. 两表独立填写 `probe.tool`（实际工具）、`probe.result`（available 或 unavailable）和 `probe.detail`（这次实际得到什么）。可用时 limitation 留空。确实无法完成相应输入时填写 limitation。工具清单没有对应输入用 no-input-tool，在 detail 写明查了哪些输入能力。实际读取失败用 read-error，写明具体失败和尝试过的可行替代。只能取得部分内容用 partial-input，注明能看到或听到的范围。不能因为一项不可用就跳过另一项。
4. 客观报告仅描述自身测量。只按实际所见写结论，不能依据示例、历史说明或脚本默认值宣布没有能力。工具返回音视频而自己没有检查，保持 pending，继续核查。

## 旁白表 data/audio_listen_review.json

- 先听完整的 public/voiceover/final_voice.mp3，再对照锁稿听开头、型号、数字、单位和相邻语义组。表中 listenWindows 自动列 opening、每个 pronunciation（含相互重叠的提示）和每个 join。新期魔性配音另有 `deliveryReference`、`delivery` 及按需出现的 `delivery-end`。先听共享样本，对听本期首句、每组指定位置与片尾。注意重点词是否有力度、数据段是否泄气、各组是否像同一人一口气在讲。`needsAttention` 只表示需重点复听。按实际声音逐项填 observation。asr 是转写提示，不能直接当作听到的内容。
- 需要拆段或定位时运行 `pnpm review:prepare --date 完整期号 --clips`。fullTrack 给出按顺序可拼回整段的 WAV，focus 是每一处复听片段。只听 focus 不能算全听。开头或衔接有异常时也检查 qa/voice-prosody.json、qa/fish-selection.json。
- 确实听完且合格后，写 listeningMethod、notes 和各检查项。fullListenCompleted、auditionReviewed 及 checks 的各项均为 true，status 才能记 passed。观察要说明具体词、实际声音和判断依据。例如转写把某个型号拆成两段，就记听到的读法以及连接处是否多了音节。无法判断时继续核实。
- 有实际问题写 failed，保留出错音频与 affectedChunks 的 chunkId 和 rawSha256，修复对应原段后重新对齐复听。禁止用降级路径覆盖失败。
- 尝试后仍然无法实听，status 写 not-performed，两个布尔值与 checks 全 false，observation 留空，在 probe 和 notes 说明实际限制和已覆盖范围。按原策略继续客观检测。交付明确说明未完成听审的范围，不要求用户代听。

## 画面表 qa/visual_review.json

- 能从头到尾看完实际成片时，reviewMode 填 playback，fullWatchCompleted 填 true，playbackUnavailableReason 留空。留意对白、切图、混音、提示音落点及结尾。没有声音输入时只记录看到的内容。
- 仅返回稀疏帧或无法连续看完时，运行 `pnpm review:sequence --date 完整期号`，再运行 `pnpm review:prepare --date 完整期号`。逐张实看 availableSheets 的全部联系表和原尺寸重点帧，用相对路径逐个填 reviewedSheets。reviewMode 填 frame-sequence，fullWatchCompleted 填 false，写具体的 playbackUnavailableReason。sequencePerceptualViewing 填 performed，在 sequenceObservations 写实际所见。程序绑定本期序列回执，不自动勾选任何页。
- 两种方式都要在 representativeFramesChecked 里填前、中、后三段各一处实际时间 atMs（整数毫秒）和 observation。实看手机安全边、操作按钮模拟图、动态及两张原生封面，逐项核对 checks。在 notes 说明具体镜头、文字可读性或修过的地方，实际通过后才填 status 为 passed。无法看图时保留未完成状态。

## 检查与交付

用 `pnpm review:prepare --date 完整期号 --check` 只读自查填表情况。用 `pnpm render:video -Date 完整期号 -Finalize` 校验全部输入、序列像素和交付。交付总结分开报告实际听审方式、实际画面检查方式和客观检测。不要把抽帧写成连续播放，不要把未听写成听感合格。

文件、期号、复听提示或时间变了，重新准备相应记录，旧记录保存在本期 qa/review-history。工具不会替制作 AI 审批，也不能从表格证明模型内在感知。无此策略的历史期沿用自身回执。
