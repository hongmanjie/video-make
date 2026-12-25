# 当前独立日报研究入口（2026-10-07）

新日报的有效规则为 [daily-research-workflow.md](daily-research-workflow.md)、独立 daily-v2/ 与 chatgpt-daily-brief-prompt.md v6。上游一次采集和研究，制作端一次验收所选包，不再扫描账号。旧任务、旧 latest/、旧时间和以下调试记录仅为历史，不作为新流程指令。

# 社区爆料研究与 Chat／Work 执行（2026-10-04，历史记录）

用户希望自动发现常发爆料的 X 博主。此更新允许上游公开来源研究；制作阶段继续直接复用素材包，不把研究搬回渲染阶段。预测可以未兑现，不能编造发言或把推测写成已经发布。

## 固定发现顺序

1. 快读当日参考作者文字稿、视频简介和 RSS，提取强遗漏，不拿参考稿当事实。B 站网页受阻时，可读取其公开视频元数据和实际画面；不能谎称看完。橘鸦 HTML 正文可读就用正文，Markdown 导出失败不影响研究。
2. 按 daily-source-radar.json 快查社区整理、模型入口监测、爆料者和负责人。用户名来源于实际画面／链接，蓝标不等于官方或可靠。没有准确 handle 不猜；发现新原作者后加入当期来源记录。
3. 结合非 X 原始报道、原作者博客／作品、官方模型目录、Arena、模型仓库和代码更新。重大预告、作品、模型痕迹参加同一价值比较，不要求新闻先官宣。
4. 按主 24 小时新动作排序；必要时回看 72 小时。first-coverage 只用于尚未用过的强漏题并注明实际日期；已经讲过的题没有新发展不重复。“今天核验完成”不是 todayDelta。

每人最多两次搜索；每个访问路线一次，受阻只换一个合理路线。登录、429、空白或验证码如实记录 login-required / blocked / unavailable；不要循环刷新、绕过验证码、搬运浏览器 Cookie 或编造“没新闻”。有可读非 X 原始报道，按该报道归因；只有搜索摘要或无出处转述则留 discovery-only，不能标为原帖已读。实际读到的报道明确引用具名来源与原帖，可以用 reported-claim：保存这篇报道的 url/publisher/basis、readStatus=opened-and-matched、实际 openedAt、originalPublisher 和 originalUrl；报道页可作证据，但不计作第二个独立信源，也不升级底层预测的确认状态。

## Chat 与 Work

### 当前执行选择（2026-10-05）

Codex 云端首次完整任务已产出素材包，但用户截图明确报告当前定时入口不能绑定该环境。因此固定采集使用 GitHub Actions，原云端“AI圈日报素材包”经已授权 GitHub 连接消费数据，保留原非 X 研究与自动选题。

两次真实 GitHub 云端运行已通过：`37223194917`、`37223420745`。首次正式包为 `executionMode=github-actions`、五个账号读取成功，226 条去重线索（56 条 24h、170 条回看），文件／ZIP 校验通过。main 工作流已配置每天北京时间 13:07、13:22 采集。首次到点触发和后续长期覆盖仍需真实运行记录，不能由 push 试跑推断已经按时触发。

用户明确授权后，原日报对话完成了小型交接测试：固定 `04bd7c27f7bb3a61e336fc876bccef56457a7642` 提交读取正式 manifest、Markdown、JSON，实际报告两条作者／时间／原帖链接样例。该对话回复已更新原有云端任务为每天 13:30 开始、目标 14:00 交付、任务 ID 未变且已启用；没有新建重复任务。此日程信息的依据是原对话更新结果，本地没有直接管理该云端日程，也没有验证未来首轮触发。GitHub 采集、AI 读取、原任务更新与未来实际产出分别记录，不混称全部定时运行已实测。

单账号临时失败不阻断全部素材包：允许使用已校验的 partial 数据，缺失账号仍保留。全来源失败、进行中、过期、文件／ZIP 不一致会失败，不把旧结果当新包。两次采集提供刷新机会，不保证第二次一定恢复。私有仓库 latest 与 Git 历史保存采集来源，ZIP 产物保留七天；最终 AI 成品包仍需原任务实际生成，不能把来源归档冒称素材包已持久归档。

具体交接说明见 `../tools/codex-cloud-debug/connect-existing-daily-task.md`，读取增补见 `../tools/cloud-x-collector/handoff-prompt.md`。

### Work 直接联网的历史诊断（2026-10-04）

当时先诊断 Work 云端联网失败，GitHub 方案暂缓部署；此历史部署状态已被上述 10 月 5 日进展取代。诊断证据与受控对照见 `cloud-work-network-diagnostic.md`。用户截图已实看，默认与两个单站规则均为“始终允许”，没有可见阻止条目；原云端却仍报保存的用户权限阻止普通页。用户批准新建纯云端任务后，新任务于北京时间 22:39:49 打开并读到 `example.com`，但 FxEmbed 接口仍报客户端拦截，Shell 仍声明网络受限。普通网页路线已部分确认可用，目标接口尚未接通；生效策略与同步原因仍未知。

- 本地 HTTPS：已实际收到 FxEmbed 账号时间线、搜索与单帖 JSON；原始响应及哈希见 `../../.migrations/video-organize-20261127/archive/video/output/x-access-probe-20261004/round2/observations.json`。这只是访问能力的观察，不代表长期稳定、完整新闻核验或自动交付已接通。
- 云端 Shell：用户设置已开启网络访问，但 `exec_command`／Python 读取接口和 `example.com` 均在 HTTP 响应前报 `Operation not permitted`。用户诊断记录见 `../../.migrations/video-organize-20261127/archive/video/output/x-access-probe-20261004/cloud-work-user-report-115119.json`。
- 云端浏览器：原任务 FxEmbed 被客户端拦截，普通页被工具安全策略拒绝；新建纯云端任务已实际打开普通页，接口仍报 `net::ERR_BLOCKED_BY_CLIENT`，未读到 JSON。最新记录见 `../../.migrations/video-organize-20261127/archive/video/output/x-access-probe-20261004/cloud-work-fresh-task-diagnostic.json`。浏览器具备部分公网网页访问能力，目标 API 阻断的具体来源仍未知；不将一个接口的结果推断为所有网站或账号不可用。

停止在相同条件下重复这两条云端路线；不靠换域名、代理、控制台脚本规避权限拦截。有效权限或运行环境确认改变后才重新验证。原定时任务保持原状，本地说明文件的更新不等于云端任务已修改。

用户已明确要求电脑关机后也自动采集，本地常驻任务不能作为最终方案。已准备实现见 `../tools/cloud-x-collector/README.md`，后续实际部署与原任务更新见本页 10 月 5 日记录。交接增补见该目录 `handoff-prompt.md`；不把任何本地验证写成云端自动化成功。

采集保留实际正文、作者、时间、引用关系、媒体 URL、原始响应和 SHA256；24h 主池与 24–72h 回看分开。采集器去重，不替 AI 决定新闻价值；性能、泄露、预告与用户变化继续按原自动选题规则比较。账号缺页、限流、服务码错误或传输失败显式登记，旧包、回放或进行中的包不能冒充新一轮。GitHub 定时可能延迟或漏触发，以实际执行时间为准，预留补跑机会。先继续正常交付现有可读非 X 来源与用户附件，不将访问失败写成“账号没有新闻”。

API JSON 只作研究原始数据，保留实际作者、ID、正文、时间、引用关系、来源和原始响应；它不等于实看原帖或原始推文截图，不能据此填写 `originalPostRead=true` 或重绘“证据原件”。真实图像／视频仍需来源、完整语义和画面 QA。爆料读取成功不代表底层消息已确认，正文照实际来源归因。

Chat 的定时任务适合有稳定可读网页的文字研究。Work 能用批准的浏览器、工具和文件流程，适合整理真实素材包，但换成 Work 不保证特定网站可访问。云端 Work 使用独立云端浏览器，不自动继承电脑上的 X 登录；可用的登录能力依计划、地区、发布进度和工作区权限而定。登录状态可能保留，但网站仍可能阻断。桌面本地 Work 可用支持的本地浏览器；本地资源步骤需要电脑在线、应用运行。

直接浏览器路线若以后重新采用，仍需在获准环境读取少量目标并保存真实结果；它不是当前 GitHub 交接的前置步骤。未验证实际定时运行前，不声称长期无人值守已稳定。本地文件修改不会直接更新原 Chat 任务。

只读研究，不关注、点赞、转发、发私信或发布内容。网站访问权限与登录在产品实际提供的流程里完成，不能在聊天里索取密码。受阻时交付可读渠道的包，缺失的账号单独列出，不要求用户挑题或为了完整覆盖补做整个研究。

官方能力依据（实际读取于 2026-10-04）：[定时任务](https://learn.chatgpt.com/docs/automations)、[Work 浏览器](https://learn.chatgpt.com/docs/browser)、[桌面浏览器扩展](https://learn.chatgpt.com/docs/chrome-extension)。没有官方对 X 成功率或这位用户账号可用性的保证。

## 上游原帖图的制作交接

上游实际打开原帖后保存未经重绘的截图，保留头像／账号、可见正文和日期上下文；翻译文本另存。截图 receipt 至少含 screenshotId、runId、capturedAt（含时区）、method=original-post-browser-capture、originalPostRead=true、postUrl、visibleText、originalFilename、包内原件路径和 SHA256。字段陈述实际发生的操作，不因导出程序运行就变成 passed。

制作端使用：sourceOrigin=research-x-capture，verificationBasis=research-supplied-screenshot；evidence.assetKind=x-screenshot，captureMethod=research-provided-reference，captureUrl 为实际完整原帖 URL。原件复制到 public/assets/research-x/，researchCapture.originalAsset / originalSha256 指向真实原件；合法裁图保留 cropLineage，实看原件和手机证明，关键内容实际可读／完整语义模块等画面检查继续。

researchScreenshotReview 逐图记录实际采用决策、对应 sourceId、原因与 checkedAt。它与 userScreenshotReview 分开。translationMode=original，translationStrategy.method=research-supplied-screenshot，uiCheckStatus=not-required-material-pack，attempted=false、attempts=[]；记录实际语言、可见中文和观察，保留原件，并按 [中文证据](source-translation-overlay.md) 提供真实中文视图或忠实译制。制作端不捏造第二次浏览器翻译检查。非 X 页面仍走原有翻译路线。

原帖未打开，或只有参考视频／转载截图时，不生成上述 originalPostRead=true receipt。可以追可读的原始报道并用该页面作为证据；原作者作品要取得其真实片段和来源。不能把别人的整期视频裁成我们的证据原件。

## 参考差距

实读 BV1txHz6LEad 的公开简介、12／28／48／70／94／120 秒帧。开头使用 Codex Updates 社区推测、Tibo 内嵌回复、Md Ismail Sojal 的 Kimi／Fable 帖，以及 AI Tracker Bot 的模型目录线索。这证明应补发现入口，不证明每条爆料真实。12 秒的 Tibo 可见回复只说下周将发布内容；Astra 型号是外层账号的推测，不能写成“Tibo 确认 Astra 下周发布”。
# 2026-10-07 当前入口：独立日报云端流程

新日报不使用下方历史记录中的旧“AI圈日报素材包”、旧 latest/ 或旧 v5.6。当前名单、结构、一次制作验收和连续进展见 daily-research-workflow.md，提示词为 chatgpt-daily-brief-prompt.md v6。新 GitHub daily-research.yml 已实际完成 35 账号采集（32 可用、3 缺失），新云端对话为 6ac6502b-9f48-83ea-bea6-eb55ec6f79eb；原生日程状态以该文件的实际读回记录为准。

GitHub 采集→云端 AI 用 connector 研究整理→daily-v2/issues/ 与 state/ 持久化→制作端一次校验所选包，不再次扫描账号。查旧 schedule 日志发现多次晚于下午交付目标，新流程增加一次 push request 刷新，按 actual requestId、时间与哈希确认，不能依赖 cron 必定准点。PC 关机运行由云端调度实现，Codex 桌面本地任务不是替代品。部分账号失效后上游一次非 X 回退，其余继续；API 原文不是截图。

以下为历史调试和旧流程记录，只作诊断依据，不作为新任务指令。
