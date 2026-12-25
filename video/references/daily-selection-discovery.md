# 日报选题发现与来源清单｜2026-11-24

上游为私有仓库 hongmanjie/ai-news-source-collector 的 daily-v2。生产项目为 D:/CodexProject/video。

当前清单以 sources.json 为准。2026-11-24 使用用户截图的 27 个红勾账号及 @UnslothAI，共 28 个指定账号。额外 19 个为模型厂商及编程 Agent 官号，最终 X 清单 47 个。官方入口包括 Codex、Claude Code、Antigravity、Qoder、WorkBuddy、CodeBuddy、Cursor、Copilot 等产品的发布页、更新日志或 Releases。有明确关联的 AI 内容才进入选题，个人发言按本人身份归因，预测市场只提供具名信号。

采集脚本从实存文字和引用生成 review-queue.json，manifest 绑定来源清单 SHA256 和产出文件。模型发布、价格/配额、下架、长任务、原始测试和有内容的短链接优先阅读。上游打开重点全文、引用、文章和原版媒体，并比较其余有价值候选。旧快照缺队列时直接读分组索引。

新闻价值按影响、惊喜、观众兴趣、时效、真实画面和讨论度综合判断，官方身份不加分。重大新模型线索可排在例行小功能、旧文档或治理新闻之前；alpha、撤回、无发布日期或未官宣不是自动排除条件。一个可追溯具名来源即可用自然归因报道，不把多次转载算独立证实。只读到作者说法用attributed-statement，真检查原始代码/响应后才用product-trace；预测、传言和计划保持各自状态，标题不删“被曝/或将”。

上游run-record.editorialReview记录实际索引/队列路径、重点候选postId/eventId、selected/alternative/deferred和一句具体理由，同事件合并。sourceSnapshot绑定真正使用的commit、manifest哈希、时间及coverage。记录属于原研究自检，不新增审批或制作门禁。主24小时选强题，24–72小时首次覆盖强题注明真实日期和first-coverage；已报道则须新进展。过期快照按原有一次刷新规则处理，读不到不写成“无更新”。

制作端先读 selectedStories、alternatives 和待制作期适用的补遗，对采用事实、归因、日期、连续性验收一次，定向补原始证据和原版媒体。历史锁稿、音频和成片按原期记录处理。

10 月 19 日的 Aurora 三个代号补遗存于 daily-v2/issues/2026-10-19/editorial-addendum.json 和 .md，保留为历史审计。原 API 文本只提供可追溯文字，图像按真实取材规范处理。

build_registry.py 校验当前清单及官号依据。sync_project_references.py 同步本地雷达和研究指令。平台启用与下次运行以实际任务面板读回为准。
