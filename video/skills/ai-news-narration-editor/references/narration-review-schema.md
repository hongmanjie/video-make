# 旁白审查记录

`data/narration_review.json` 是每期终稿的事实、角度和朗读编辑记录，不是画面显示内容。新期还必须有同级的 `data/editorial_review.json`，专门保存 `dbs-hook`、`dbs-ai-check`、`dbs-script-flow` 和 `dbs-resonate` 的实际复核结果；它不能用本文件的 `status` 代替。

## 必填项

- `version` 必须与 `content.py` 的 `NARRATION_REVIEW_VERSION` 一致；新期固定使用版本 4；历史版本 3 继续按原 schema 验证，不回写；
- `editorialBrief` 必须写 `styleModel`、`voiceGuide`、1—3 个真实存在的 `referenceSamples`、2—6 个 `preferenceExampleIds` 和选择理由。偏好 ID 必须存在于 `references/editorial-examples.jsonl`，并至少包含一条 `user-approved` 与一条 `user-rejected`；长稿和偏好样本都是编辑声音参考，不是事实来源；
- `status` 必须为 `passed` 才能进入 TTS；
- `stories` 必须覆盖每个事实章节；
- 每个故事必须写 `storyType`；模型发布、模型升级和开放权重故事（`model-release` 或 `model-open-weight`）还必须写 `performanceFocus`。有可核验性能图时使用 `{"mode":"comparison","cueIds":[...]}` 并绑定性能对比 cue；确实没有可用性能图时才使用 `{"mode":"fallback","reason":"...","searchScope":"..."}`；
- 每个故事至少 2 个真正有区别的 `hookOptions`；版本 3 中每项必须同时写 `text` 与 `focus`，并至少覆盖两个不同编辑焦点，不能只换同义词；
- 每个故事必须写一个适合本条新闻的 `narrativeMode`，例如 `result-first`、`action-first`、`quote-first`、`conflict-first`、`number-first` 或 `boundary-first`；
- `selectedHook` 必须等于最终旁白中该章节的第一句；
- `blindRetell` 必须能说出主体、动作、结果和实际影响；
- 版本 4 每个故事必须写 `editorialSelection`：`coreAction`、`salienceReason`、1—4 条 `spokenFacts`、`materialBoundary`、`audienceAssumptions` 和 `omittedFacts`。没有需要口播的边界时 `materialBoundary` 写 `none`；没有假设或省略项时对应数组写 `[]`。`omittedFacts` 每项记录 `fact` 与不口播的具体 `reason`；
- `factClaims` 必须记录事实句及其 `sourceIds`；
- `sourceIds` 必须存在于本期 `SOURCES`/`sources.json`；
- `sentenceReviews` 必须逐字覆盖该章每一句终稿；每项记录 `sentence`、`purpose`、具体 `informationGain`、`audienceValue`、`sourceIds` 和 `sourceSupport`。`informationGain` 只允许 `new-action`、`scale-or-status`、`cause-or-mechanism`、`direct-impact`、`necessary-boundary`、`needed-context`。`sourceSupport.type` 为 `direct` 时写来源直接支持的原文/图表位置；为 `derived` 时写由哪些来源事实推导出的结论；为 `editorial` 时只能是不增加新事实的组织或边界表达。仅绑定一个来源 ID 不等于来源支持了整句话。允许的用途为 `hook`、`what-changed`、`comparison`、`impact`、`boundary`、`needed-context`、`price`、`availability`；无法说明信息增量和受众价值的句子应删除；
- 精确到小数的 `B/GB/TB` 规格只有确实改变可用性、部署成本或购买决定时才能口播，并在 `spokenNumberReasons` 记录原样 `token` 与理由；模型名已含 `27B` 时不得再念无意义的小数参数量；
- 含 `comparison` 画面的性能章节必须有 `comparisonReview`：至少两个同图候选，每项写 `name`、标准 `role`、`reason`、正整数 `sharedMetricCount` 和 `selected`；主对比至少有 3 个共同测试项并唯一选中。`selectionBasis` 必须含 `same-evidence`，并至少含 `frontier-strength`、`market-relevance`、`current-popularity` 之一。主对比的 `role` 应为 `frontier-leading`、`frontier-popular` 或 `market-benchmark`；上一代和同系列模型只作补充。只有同图确无合格头部对象时，才能同时写 `noQualifiedFrontierOnEvidence=true` 与具体 `exceptionReason`；
- `comparisonReview` 还必须记录 `strongerOn`、`weakerOn`、`overallLevel`、`evidenceSourceIds`，并将 `exactScoresSpoken` 设为 `false`；终稿必须直接点名主对比模型；
- `readAloudPass` 必须为 `true`，`readAloudNotes` 记录实际完成的文字朗读检查与具体发现，不冒称音频已审听。新期不创建或填写发音别名表，英文品牌、产品名、型号按确认稿原词直接送入 TTS，不转成中文谐音或译名，不为英文/混合型号登记而卡门禁。日期和金额的现有规范读法保留。只有真实错读才定位受影响段修复；不预先改写全部英文。 `spokenAliasPairs` 不再必填，不要求空数组；历史字段可保留，不参与 TTS 改写。`Qwen3.8-27B` 等混合型号可按原词进入 TTS。`globalChecks.factsPreserved`、`mechanicalPatternsCleared`、`audienceValueChecked`、`factValueChecked`、`boundaryNecessityChecked`、`audienceAssumptionsChecked`、`connectorLogicChecked`、`sourceResidueCleared`、`fullColdReadCompleted` 和 `followUpChecked` 仍必须为 `true`，并记录 `followUpCheckedAt`；
- `globalChecks.priceAndApiCheck`、`globalChecks.performanceCheck` 只能写 `passed` 或 `not-applicable`。它们是条件门禁：本期涉及 API/价格或性能/榜单时必须写 `passed`，不涉及时写 `not-applicable`，禁止为了让字段通过而硬塞对应选题。
- “这是用户自己的说法，官方没有确认/尚未确认”属于禁止进入终稿的通用免责声明。句内已经归因时不再重复；同样禁止在单项基准或第三方信息后追加“这只是一项基准，不能代表所有任务都领先”“这是第三方信息，不能代表官方也是这样说的”这类没有具体对象的泛化免责声明。官方状态确实构成必要边界时，必须写清尚未确认的对象，并在对应 `sentenceReview` 与 `materialBoundary` 中说明它具体改变哪一项金额、时间、范围、资格、责任或可信度；否则删除这句。
- 新期 `editorial_review.json` 必须由 `scripts/review_editorial_quality.py` 检查通过：前 5 秒、AI 腔、段落流和核心重点四项都要指向实际旁白，不能只写空泛的“已检查”；`dbskillInvocations` 必须绑定四项 live-skill 调用记录。

## 编辑原则

钩子可以有反差，但不能制造事实。角度卡是内部取舍工具，不是旁白问答模板；相关性可以落到普通用户、开发者、行业竞争、产品预期或公共讨论，也可以只把事件本身讲清楚。背景最多补 1–2 句，只补与当前变化直接相关的旧信息。清理 AI 味时优先删掉姿态层、套话、抽象名词、重复纠偏和来源核验残渣，例如“页面把它标成、官方表格显示、表里还有”；保留真正改变判断的数字、日期、限制条件和责任主体。“这意味着”等连接词不做机械禁词，但后句必须是前句直接支持的具体后果。性能表由编辑先读完，再翻译为“强在哪、弱在哪、总体什么水平”，不逐项报分。
