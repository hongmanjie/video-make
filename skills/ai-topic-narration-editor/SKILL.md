---
name: ai-topic-narration-editor
description: 为 D:/CodexProject/video-v2 的单个 AI 热点写、改、审查或锁定自然中文口播，保留用户角度和事实。
---

# 单热点旁白编辑

用户直接给出完整文案和图片时，以提供的文案为终稿。原样保存为本期 input/narration-user-final.txt，按自然句同步到 NARRATION_SENTENCES，保持 NARRATION_SOURCE 为 user-provided。只使用本期素材和共享制作资源，跳过起稿、写作技能评审与二次确认，不生成历史范文。 此时直接回到制作流程的锁稿步骤。下文只用于代写。

按 [项目制作流程](D:/CodexProject/video-v2/references/production-flow.md) 进入写作阶段，使用 [账号编辑判断](D:/CodexProject/video-v2/references/editorial-voice.md)、[多作者写作参考](D:/CodexProject/video-v2/references/multi-author-writing-guide.md) 和 [旁白审查字段](references/narration-review-schema.md)。执行前核对 [三个编辑技能的版本锁](D:/CodexProject/video-v2/references/dbskill-lock.json)。

任务是把用户给的推文和材料所指的事情循序渐进讲清。先读出整组素材的事件主线，再确定观众听完应理解的变化和关系；默认观众持续关注 AI，不需要重讲熟悉型号的历史。用户未指定角度时也不自动选择“哪些是真的”。只有用户要求或有直接矛盾证据且确有新闻价值时，才做辨伪主线。材料中的说法仍按来源强度归因，核验在幕后完成。保留用户给出的角度、冲突、类比和判断中有事实支持的部分。不同内容用不同组织方法，短更新短讲，必要因果展开，不固定句数、时长或开头模式。

代写时可按需选用外部写作参考，只记录真实使用过的 externalReferenceSamples，不跨期复用新闻事实。

日期、主体、金额、资格、比较口径、引语与因果保持准确；传闻在句内归因，不塞通用免责声明。模型能力讲任务强弱与总体层级，不逐项读跑分。名词只在推动解释时保留。避免报告套话、基础常识填充和无事实的行动建议；词语扫描是诊断，必要归因与具体边界可保留。

交稿前实际调用 dbs-hook、dbs-ai-check、dbs-script-flow，保存输入、完整输出、版本与哈希。完成事实保护、口读、只听复述、首句独立与高风险读法准备。无需 dbs-resonate、逐句结构表或固定开头多方案。初稿交付前运行 draft:review：检查意图、递进、观众常识、事实和标题，不要求 narration_lock 或选定标题。三个 dbskill 的输入同时带主编简报和正文；不能让它们强化一个已偏离用户意图的选题。正式 narration:review 在真实锁稿后仍运行。

先保存 input/narration-ai-draft.txt，交完整分段 script/旁白稿.md 和自动确定的平台标题，只等一次用户修改或批准。按 references/heya-title-style.md 实际读取锁定黑鸦 Skill，给 AI 自动确定的两平台标题，与顶部双行标题分开；用户已有标题可直接使用。黑鸦是默认风格，不机械堆情绪词。标题 anchorNote 说明事实依据。

原样批准使用 user-approved-unchanged；合并用户改稿使用 user-edited，保留最终原文。仅重剪画面或补动效时，用户原稿和已锁正文逐字复用。改稿材料只留在当期目录。锁稿前按 [一次直出的口播规则](D:/CodexProject/video-v2/references/tts-reading-policy.md) 从头顺读：范围说「八十到一百」，明确单位与比较对象。证据确认是 token/s 才写「每秒……个 token」，输入与输出的价格分别说清。把「倍压＋英文名」写成自然的完整比较句；有足够证据才报倍数。AI、GPT、品牌和型号保留原英文，不加字母间逗号或汉字谐音。锁定原稿和字幕保持原样；代码仅在 TTS 输入中规范明确的 TPS 整数区间、日期和金额。

从锁稿生成简明主题标题、摘要、发布文案和独立封面标题，TOPIC.keyPoints 保持空数组，再运行 derived:lock。初稿获准后继续内部制作，不新增试听批准。锁稿后的配音、画面和交付回到 [制作流程](D:/CodexProject/video-v2/references/production-flow.md)。

用户明确授权纠正已指出的问题时，记录 `source=user-authorized-repair`、实际指令和改动对照。只修授权范围；用户亲自改稿和制作 AI 根据授权纠错的记录分别保存。
