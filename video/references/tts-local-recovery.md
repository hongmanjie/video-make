# TTS 卡点：只修失败输入，保留声音与原稿

MiniMax日报执行三条：先实际打开/读取Audio目标页面（没有标签不等于无法操作）；只从最新已确认的终稿文件读取全文，填页后读回完整value核对；每期最多一次合成，网页/API/手动/局部补句/重试共用额度，会话或修订不重置。先用scripts/minimax_synthesis.py --status盘点已有结果；消费前用--prepare-submission和--commit-submit绑定终稿、网页全文和次数。失败/超时只恢复同一结果，不自动再生成、不新增试听确认。详细命令见 [minimax-daily-workflow.md](D:/CodexProject/video/references/minimax-daily-workflow.md)。

现行日报TTS入口：references/minimax-daily-workflow.md 与 daily-tts-profile.json。新期MiniMax speech-2.8-turbo/温暖闺蜜/speed1.2/vol5/pitch0，直接正式生成或手动音频导入；不新做试听，不叠旧Qwen1.06/静音压缩。本文Qwen参考、seed与分段条款仅用于既有Qwen期次；事实、声音内容、真实对齐、证据、动效与终检仍执行，热点参数不变。

英文仍按确认稿原词送入 TTS，不创建发音别名表。日期、金额沿用现有规范；本文件只处理已经实测的漏读、截断、复读，不预先改写所有句子。不为修复加用户确认。

## 先区分原因，再改变输入

先查同一原话、相同声音和参数是否已有通过完整 ASR 的原始音频。只修起声/短标题时，优先保留已合格正文，避免因一个停顿重新合成整段。允许在实际测得的静音语义边界保留原 PCM，记录来源、生成/对齐回执及哈希、实际截取时间；原声没有相应词或没有安全边界就不能这样做。新标题与保留正文仍要重新核验整段内容、声纹/接缝和真实对齐，不能只按字数/时长放行。

临时分组合成不自动变成新的章节或最终语义分段；同一原段落可以按真实 PCM 重组，保留每个来源片段和生成/截取关系。短标题的语调应与原有相同词句比较，不能把“标题比正文高”直接判为换人，更不能自动变调整段以凑分。保留实际诊断及正常完整段落检查，不降低声音/内容门槛。已合格缓存可用时不再调用慢解码路径；若必须诊断，先限定受影响的真实小段和有界时间，超时回到合格缓存或按既有规则准确报告，不能整段盲跑数分钟。

检查实际生成日志、失败 WAV、原句及已经有的 ASR/对齐观测，定位最后完整读出的词和缺失尾句。字数/字每秒/文件存在只能诊断，不能证明读完。只有实际达到解码 token 预算的记录才能称为长度限制；未记录 token/EOS 的旧运行应标原因未确定。不要把 CUDA graph 的缓存长度和 max_new_tokens 混称为单段硬上限，也不要用 min_new_tokens 强迫无意义续读。

本次日报 2026-10-10 的实测记录：159 字网络安全段在两种后端都提前结束；97/62 的分组也在 “Cyber Mission” 引号附近失败；同一确认稿按句10（50字）及句11–12（109字）分组后完整生成，前者用 torch-parity、后者用 cuda-graph。生成设置 maxNewTokens=4096。这支持“分组/解码会影响提前结束”，不足以证明单纯模型硬长度限制。保留完整成功音频，不重新试这个已修好的期。

最多走三种有依据的**不同输入**，每种仅生成一次，固定声音、参考、采样和 seed：

1. 已确认卡在引号/特殊标点：只处理失败段的 TTS 专用标点。`quotes` 将双引号换为空格；也可用 `punctuation --text-file` 把实测卡点处逗号改为句号/句间换行。保持词、数字、大小写、版本号、日期金额读法和顺序完全一致。不能改产品名为中文音译。
2. 仍漏读或实际达到预算：把失败段按完整语义句组拆开，使用 `split --split-before` 的真实句子索引。不把其他已成功段一起重分组，不靠全局减字数/换 seed 扫描。单句需要更明确停顿时先用标点专用修复；不可擅改已确认旁白、字幕或造重复 sentenceIndexes。
3. 分组后仍有确定缺陷：读具体日志；日报已部署 `--torch-parity` 可用于这一失败段的解码差异诊断。热点没有这个入口，不猜旗标或换声音。确实不可恢复时准确报告失败位置及已经完成的独立准备，不无限等待同一任务。

每次修复后要核对**缺失尾句确实出现**、没有复读，并继续现有声纹身份、整段/接缝、音高/响度、真实对齐检查。不能只因生成更长就放行，也不能伪造审听通过。可复用当前 ASR/对齐观测；需要重测时针对真实失败段，不追加无关全片复审。

## 两项目的实际入口

在对应项目根目录执行，制作 AI 填实际期号/失败段/原因，用户不填表：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/repair_tts_chunks.py --date YYYY-MM-DD --chunk-id tts-03
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/repair_tts_chunks.py --date YYYY-MM-DD --chunk-id tts-03 --action quotes --reason "已有观测：在具体引号处漏读尾句" --apply
# 仅当该失败段确实含有这些完整句子；不是每期固定拆这里。
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/repair_tts_chunks.py --date YYYY-MM-DD --chunk-id tts-03 --action split --split-before 11 --reason "修复标点后仍漏句；按语义隔离句10与句11–12" --apply
```

省略 `--apply` 只预览变更。`punctuation` 读取本地 UTF-8 文本，通过程序验证词/数字/英文与版本 token 完全保留。相同输入拒绝重试；持久计划 `input/tts_repair_plan.json` 绑定原输入哈希和句子索引，prepare_tts_chunks 会重新应用，不再被制作入口覆盖。批准稿、显示字幕及其锁不变。

修复命令备份旧 manifest/计划/失败 WAV 到 `input/tts-repairs/`；只移走被替代失败段，其他 WAV 和 chunkId 不动。拆组生成 `tts-03-a`、`tts-03-b`，其后仍是原来的 tts-04。按命令输出的 regenerateOnly 精确生成。拆后若只有一个子组仍失败，用原 parent --chunk-id 加 --group（从1开始）调整该组标点，只失效这一个子组的 WAV。`--apply` 没有生成新音频，退出不等于通过。

热点：`generate_voiceover.ps1 -Date 实际期号 -ChunkId 实际失效ID列表`，不用全片 Force；随后走 voiceover_downstream.ps1。日报：沿 production-flow 的真实本地 Qwen 命令，重复 `--chunk-id` 指定新失败组，保留锁定的 380627、完整 ICL；只有确有需要才给这段 `--torch-parity`。日报生成记录现在按段保存实际 decodeBackend，避免混合后端恢复只留下一个全局标签。

音频变化后，仅失效的后处理、身份/连续性、真实对齐、字幕和时间轴继续；视觉资料与锁稿不重做。日报合法短修复组由**有效修复计划和原因**提供例外，不再要求人为加一个无意义长度门禁；句组完整、故事边界、声纹和内容检查仍执行。
