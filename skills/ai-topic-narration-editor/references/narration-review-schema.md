# 旁白审查记录 schema

`data/narration_review.json` 至少包含：

```json
{
  "version": 2,
  "status": "passed",
  "topicId": "topic-01",
  "editorialBrief": {
    "file": "input/editorial-brief-2026-08-29.md",
    "angleOwner": "user",
    "humanAngle": "用户给出的标题、冲突或因果判断；没有则留空并把 angleOwner 写为 codex",
    "coreQuestion": "本片只回答的一个问题",
    "durationProfile": "standard-explainer"
  },
  "editorialReview": {
    "voiceGuide": "references/editorial-voice.md",
    "externalReferenceSamples": [],
    "storyPlan": "简述观众应听懂什么、各段如何递进、必要背景和实际样本组织方法的应用，不写逐句表",
    "audienceTreatedAsAdult": true,
    "noUnrequestedLifeAdvice": true
  },
  "factProtections": [
    {"factId": "fact-01", "claim": "允许表达", "sourceIds": ["source-01"], "boundary": "不能扩写成什么"}
  ],
  "comparisonReview": {
    "applicable": false,
    "candidatesInSameEvidence": [],
    "selectedComparator": "",
    "selectionReason": "",
    "sharedTasks": [],
    "relativeSummaryOnly": true
  },
  "dbskillInvocations": {
    "required": true,
    "file": "data/dbskill_invocations.json"
  },
  "dbskillChecks": {
    "dbs-hook": {"status": "passed", "note": "开头为何能独立成立"},
    "dbs-ai-check": {"status": "passed", "note": "清除了哪些机器化表达"},
    "dbs-script-flow": {"status": "passed", "note": "段落和口播密度如何通过"}
  },
  "globalChecks": {
    "oneTopicOnly": true,
    "factsPreserved": true,
    "sourceResidueCleared": true,
    "aiToneCleared": true,
    "relativePerformanceOnly": true,
    "fullColdReadCompleted": true,
    "audioOnlyRetellPassed": true,
    "highRiskNamesPrepared": true,
    "firstSentenceIndependent": true,
    "englishProperNamesOnly": true,
    "editorialIntentPreserved": true,
    "audienceKnowledgeRespected": true,
    "uncertaintyIntegrated": true
  }
}
```

`editorialBrief.durationProfile` 只能是 `quick-news`、`standard-explainer`、`deep-dive`，并与 `TOPIC.durationProfile` 一致。

用户直接给出完整文案时使用 user-provided。无需历史范文、写作简报或 dbskill 记录，保留 topicId、factProtections 与 globalChecks 的 oneTopicOnly、factsPreserved、fullColdReadCompleted、audioOnlyRetellPassed、highRiskNamesPrepared 五项真实检查。代写使用的外部样本登记在 editorialReview.externalReferenceSamples。

时长档位只作篇幅建议；用户明确上限另写 `TOPIC.durationLimitSeconds`。关键词、来源口吻和句式重复扫描在 policy 5 中给出诊断提示，由编辑实际判断；事实保护、口读、真实技能报告仍须完成。

锁稿前按 [一次直出的口播规则](D:/CodexProject/video-v2/references/tts-reading-policy.md) 从头顺读：范围说「八十到一百」，明确单位与比较对象。证据确认是 token/s 才写「每秒……个 token」，输入与输出的价格分别说清。把「倍压＋英文名」写成自然的完整比较句；有足够证据才报倍数。AI、GPT、品牌和型号保留原英文，不加字母间逗号或汉字谐音。锁定原稿和字幕保持原样；代码仅在 TTS 输入中规范明确的 TPS 整数区间、日期和金额。 `spokenAliasPairs` 只用于有历史别名的旧期。新的 `speechDraftHints` 是生成前的诊断提示，无需逐句填别名。

不再要求 `selectedAngle` 开头候选、`targetAction`、`flowRiskSegments`、`sentenceReviews`、结构化 `metaphors` 或 `closingType`。这些字段即使出现在旧期次中也不会作为新流程门禁。

需代写的期次必须把 `dbskillInvocations.required` 设为 `true`，并在 `data/dbskill_invocations.json` 为 `dbs-hook`、`dbs-ai-check`、`dbs-script-flow` 各记录一次 `live-skill` 调用。记录需绑定输入和完整诊断报告的 SHA256、锁定 commit 和调用时的 Skill SHA256；`narration:review` 会复核这些哈希和文件存在性。旧期次没有此字段时保持向后兼容，但重新编辑旧期次应补齐记录。

状态只有所有仍启用的编辑检查真实完成后才能写 `passed`。version 2 的三个新增检查分别判断是否保留用户意图/默认事件解释、是否省略观众已知旧常识、是否将必要不确定性自然融入叙述；不是靠关键词或字数代替编辑判断。storyPlan 用一段话记录正向叙事意图及样本如何实际应用，不能只列样本编号。

初稿交付前运行 `draft:review --date YYYY-MM-DD`，复核旁白、真实 dbskill 记录和黑鸦发布标题。它只跳过用户锁稿，不代表用户批准；新期 PUBLISH_TITLE_POLICY_VERSION=2 由 AI 内部选定并检查抖音／B 站标题，不能把标题选择留给用户。旧期未声明该版本保留原检查方式。核对交付文本与 content.py 一致；初稿可先把 status 填为编辑审查通过，narration_lock 仍保持 needs_user_approval。锁稿后仍运行正式 narration:review。代码只能检查记录与文件，不能保证故事讲得好，必须先按用户意图完成真实编辑判断。

`data/narration_lock.json` 绑定实际指令、终稿和文件摘要。用户自带终稿用 user-provided，AI 稿原样批准用 user-approved-unchanged，用户改稿用 user-edited。改稿材料仅限当期。


2026-09-21：用户明确授权的纠错可记录 source=user-authorized-repair，并保存原稿/原锁，不冒充用户亲自改稿。音频 policy 2 见 references/audio-quality-policy.md；视觉 focusPush 和 afterPreviousMs 见 references/visual-v5.md。
