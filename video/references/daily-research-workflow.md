日报上游按[每日选题发现](D:/CodexProject/video/references/daily-selection-discovery.md)执行。账号以云端 daily-v2/sources.json 为准，覆盖用户红勾账号、Unsloth、模型厂商和编程 Agent 的官方入口。上游核对快照时效与覆盖，展开重点原帖、引用和文章链接，并在 run-record 记录实际取舍。制作端按所选包验收事实和来源。

2026-11-24 已更新 GitHub 采集配置，并在原 ChatGPT 云端任务保存和读回新版说明。实际任务 ID 为 6ac7129622148190b6b916edc5028d22，处于已开启，按中国时间每天 13:30，读回的下次执行为 11 月 25 日 13:30。账号范围为 28 个用户指定账号和 19 个经核实的模型及编程 Agent 官号。按需试采已绑定本次清单，见云端运行与清单。 [运行 45344947793](https://github.com/hongmanjie/ai-news-source-collector/actions/runs/45344947793)

# 独立日报研究与制作交接（2026-10-07）

独立日报使用仓库 [ai-news-source-collector](https://github.com/hongmanjie/ai-news-source-collector) 的 daily-v2/，不加入原“AI圈日报素材包”，不读写原 latest/ 或旧任务记忆。2026-10-08重建记录的配置入口为 [云端日报任务重建](https://chatgpt.com/c/6ac6fde7-c704-83ea-bd7b-1b51a947db48)。下面的历史部署记录不代表日程当前启用。

## 历史状态：清理并重建（2026-10-08）

旧独立日报 6ac658f23f988191969f75224e96ca6a 和原日报 6a91d206078481919264ba86aea1d81a 都已由个人原生云端 automations 工具读回 is_enabled=false。旧独立研究对话已归档并出现在归档列表；原“AI圈日报素材包”对话的归档请求仍超时，不能写成已归档。采集仓库、云端采集程序、历史素材和系列状态保留。

当前个人原生日程 create/update/run_now 没有 model、allowedModels 或推理档位字段，list/peek 的保存记录也没有这些字段。这个结论仅限本次实际暴露的个人接口，不能推广为所有云端 UI 都不支持。Team Task 的高级模型设置、本地 cron 的 model 字段和提示词里的模型名字均不能代替本任务保存值。用户期望 gpt-6-luna；是否接受平台自动选择模型正在确认。新日程尚未创建，未启动试跑。配置记录见仓库 daily-v2/automation/rebuild-20261008.json 和 model-verification.json；后续以真实读回的新回执更新状态，不用“已发送指令”充当启用成功。

两段云端流程：GitHub Actions 读取公开第三方 API 并保留原文/作者/时间/引用/真实哈希；新 ChatGPT 云端任务通过 GitHub 连接消费数据、查公司官方消息、自动比较和核验新闻，输出可制作的素材包。两段都不依赖本地电脑。Codex 云端开发环境曾用于联通调试；它不是每天 AI 编辑任务必须绑定的执行器，Work 的 Shell 限制也没有被假定解除。

## 任务内容与模型核验（2026-10-08）

2026-10-08 的历史清单包括 @ClaudeCode1、@CodexResets1、@ArtificialAnlys、@NFT_Chen、@thsottiaux。2026-10-19 修订了观察范围。当前每次运行直接读取 main 的 daily-v2/sources.json 与研究契约，详情和账号身份依据以当前清单为准，逐期保存实际 coverage。

2026-10-08 发现部署仓库的 task-prompt.md、research-contract.md 以及五个来源说明字段实际有中文替换字符，而本地原稿正常。已恢复 UTF-8 原稿并通过 GitHub connector 固定到真实提交逐字读回；既有来源句柄、身份依据 URL、日程、连续状态与历史素材未被替换。源码修复会由原任务下一次读取当前入口生效，不能把仓库文件更新声称为平台任务面板已经保存新的提示词。

模型分两层：GitHub Actions 的 Python 采集不使用 GPT；ChatGPT 云端 AI 才使用模型。用户希望固定 gpt-6-luna。2026-10-07 原生 automation receipt 返回 id、prompt、schedule、is_enabled、conversation_id 等字段，未返回 model/reasoning；当前桌面 automation 工具的本地 cron model 字段不能拿来证明云端模型已保存。对话发送成功也不是配置修改完成。

只在真实的该云端任务模型字段/设置或运行元数据读回后，才能报告模型已固定。保存模型能力和结果于 daily-v2/automation/model-verification.json；在该证据出现前不能宣称已固定。提示词中的“使用 Luna”、所谓 allowedModels 列表，以及关联对话当前选择均不能代替保存与读回。允许的模型取决于任务类型、账户和工作区支持，不能靠提示词扩大。后续配置在“云端日报任务重建”对话完成，不再给已清理的旧日报或只负责调试仓库的 Codex 云端对话发送任务更改。

## 历史部署证据（2026-10-07）

独立采集已实际成功运行：[run 37632787638](https://github.com/hongmanjie/ai-news-source-collector/actions/runs/37632787638)，2026-10-07 13:58:22 UTC 生成，35 个账号中 32 个成功，248 条 24h 线索、110 条回看；ClaudeCode1、MiniMax__AI、ChatGPTapp 为本次缺失，status=partial。partial 允许正常交付可用内容，不冒充全账号成功。新云端对话已完成首次研究并持久化 5 条主新闻、4 条备选、MD/JSON/ZIP 和连续进展。新原生云端任务 ID 6ac658f23f988191969f75224e96ca6a，经 automations_create/list 读回确认 isEnabled=true，Asia/Shanghai，关联本新对话。首次日程为 2026-10-08 13:30；目标 14:00。配置和手动首轮已验证，首次定时执行尚未发生，不把目标时间当准点保证。

小文件修复后 [run 37637058114](https://github.com/hongmanjie/ai-news-source-collector/actions/runs/37637058114) 再次实际通过：2026-10-07 14:29:09 UTC，32/35 账号，244 条 24h 线索。已下载并核对 sources-report.json 与真实 manifest 的 SHA256。GitHub file API 对超过 1 MiB 的 leads.json 会不给 inline content，不能误判为无新闻或反复重试；新回执文件、分组索引与采用单帖均可单独读取。读取新闻快照时固定到同一真实 commit，期间 main 更新不混用内容/哈希。核验记录见 ../../.migrations/video-organize-20261127/archive/video/output/independent-daily-research-20261007/verification.json。

## 目标日程与入口

GitHub 独立工作流 daily-research.yml 的预采集时间为北京时间 12:18、13:11。现有云端任务每天 13:30 启动，目标 14:00 交付。GitHub 定时启动可能延迟。快照非本日、超过两小时、覆盖名单不符或不可用时，AI 即提交一次 daily-v2/requests/current.json 触发采集，最多等 8 分钟，绑定实际 requestId。等候期间查官方更新，快照不可用时继续用实际可读的发布、更新日志和具名原始报道，记录缺口。

原任务 ID 6a91d206078481919264ba86aea1d81a 与其旧对话不包含新结构/名单，两条旧日报当前均停用。新任务须通过新云端对话的原生定时工具创建并读回，桌面本地 cron/heartbeat 不能满足关机运行，因此不是本流程调度入口。网页版 ChatGPT 的“定时任务”管理实际已保存的云端日程；配置对话与每日运行对话的身份分别记录，不把配置对话创建成功说成日程已启用。

## 素材包和持久记忆

- daily-v2/sources.json：用户账号、社区入口、具官方身份依据的公司账号、公司官网/日志频道。源列表不是事实确认。
- daily-v2/latest/：本次真实 API 快照、分组 index、posts 全文、raw 和 manifest。短 preview 只作发现，入选前读全文与引用。
- daily-v2/state/series.json：系列起点、目标、实际编号、重置、分轮和带来源的当天变化。
- daily-v2/state/events.json：本新流程已交付事件；不冒充用户批准或已发布视频。
- daily-v2/issues/日期/：实际素材 MD、JSON、制作交接和本期研究记录，存储 commit 可追溯；用户仍得到可下载文件。

每日选 3–5 条主新闻，安静日可 1–2 条，不强制均分长度。泄露/预告和正式发布同池比较价值，准确句内归因。每条给今天变化、关键事实/条件、解释顺序、为何值得讲、可用原始图或原版片段、后续连续性。内部联系和检查日志不代替面向观众的主线，素材包不是批准稿。

## 连续进展怎么写

初次报道解释承诺，例如某负责人要连续 28 天改进产品；后来直接讲今天改了什么，可自然带“这轮来到第 N 天”。必须有实际起点、编号/计数规则和计数重置依据，日历、功能条数不能作编号。resetScope 分 usage/content/counter/unknown，只有有明确原文的 counter 重置才开新 segment；用量/额度/活动重置保留原发布编号。本次实际原始 API quote 已核验 Tibo 的 28 天承诺与 Day 1 起点，Day 2/reset 后仍说“明天 Day 3”，因此不能改成 Day 1。未知编号不阻塞正确的新变化，留 day=null 并省略数字。当天无增量不自动入选。标题要说明重置对象，例如“Codex额度重置”，避免“第2天重置”让人误会发布编号清零。

## 制作端一次验收

先取得真实 material-pack.json 和 md，建期后执行：

```powershell
& ./scripts/run_python.ps1 scripts/material_pack_intake.py --date YYYY-MM-DD --pack 实际素材包.json
```

这只绑定实际包 SHA256，status=needs_review，不伪填事实已核验。制作 AI 读所选消息及来源支持，校验事实、归因、日期、必要条件和 continuity 一次，在 data/topic_selection.json.materialPackReview 填 checkedAt、verifiedEventIds、result、status=passed；accountRescanPerformed=false。selectedStories 的 eventId 必须来自包中主池/候补。radarFollowUp 是包内后续变化检查，不是重新访问账号。

```powershell
& ./scripts/run_python.ps1 scripts/material_pack_intake.py --date YYYY-MM-DD --check
```

同包、同选择的真实验收可复用；改文件/选择会令旧绑定失效，仅复核改变内容。制作端不重新搜索名单、时间线、回复或原帖翻译。仅为已选新闻补非 X 原始事实证据、高清 Logo、原版演示和实质更新；以包内真实原图为种子取得同帖同作品视频，按 creator-demo-workflow 的媒体例外执行，解决即停。后续制作默认多用具体对应原片/真实操作，每个作品和例子逐个配画面，见 visual-evidence-workflow.md。原声默认静音叠旁白，真实文字证据与视频用途区分，API JSON 不重绘成推文证据。其余旁白一次确认、音色、字幕、真实证据清晰度和最终成片 QA 保留。

API 文本可作为有完整回执的 attributed sourceClaim（relation=api-text），不得写成实看原帖或底层已发布确认。原始作者和 postId 必须与回执匹配；rawSha256、snapshotManifestSha256、HTTP/service code 和 rawPath 实际保留。画面仍需要真实页面、原版媒体或截图，不能把 API 回执当图片。

制作 sourceClaim 使用工程 claimStatus 枚举；首次包已有描述性状态时，一次验收中映射为 confirmed / official-plan / attributed-statement / original-report / product-trace / leak / prediction，原描述保留 sourceStatusDetails。真实第一方原始网页记 original，独立评测记 independent；已确认新闻可有 API 辅助引用，但非 API 原始依据仍必需。API SOURCES 单条保持 attributed-statement 等归因状态，不能直接复制整个新闻的 confirmed。回执支持相对 raw/ 或完整 daily-v2/latest/raw/ 路径，均不允许越界。
