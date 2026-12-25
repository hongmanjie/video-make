# AI 新闻视频编辑质量契约

这份契约把 `dbskill` 中适合本项目的四个编辑视角接进现有新闻生产链。它借鉴的是检查方法，不复制外部技能的固定问答、标题套路或平台预测。新闻事实、生产契约和旁白门禁仍然优先。

## 1. 四个视角各自检查什么

- `dbs-hook`：检查实际前 5 秒。横屏新期首句直接进入主新闻，旧竖屏在固定片头后；检查具体主体、动作、结果、兴趣点和后文兑现，不强制空悬念。
- `dbs-ai-check`：检查成稿有没有报告腔、翻译腔、均匀排比、假精确、连续“不是……而是……”、知识点堆叠、模板化转场和来源核验残渣。它默认先诊断再改写，不能把所有短句或一次正常的转折机械判成 AI 味；每个命中都要标记已改、保留理由或删除。
- `dbs-script-flow`：把旁白按自然意义切成段，检查段与段之间有没有从 A 跳到 C、背景过长、重复解释、术语未交代、长句难读和信息密度突然变化。没有必要的“首先/其次/最后”不作为结构补丁。
- `dbs-resonate`：从全文找出一个观众真正能带走的核心机制或判断，不把“信息很多”误当成重点。检查它是否减轻一个疑问、给出一个具体收益/风险、形成清楚立场、提供可传播的讨论入口，并让观众知道应该改变什么判断或动作；不做平台流量预测。

四个视角不是四次重复润色。每期应先选新闻角度和核心结论，再做 hook、AI 味、段落流和重点复核；复核发现问题后，先改旁白，再重新跑事实、只听复述、朗读和 TTS 门禁。

## 2. 每期必须落盘的记录

新期必须有 `data/editorial_review.json`，并由 `scripts/review_editorial_quality.py --date YYYY-MM-DD` 检查。它至少包含：

```json
{
  "version": 1,
  "status": "passed",
  "editorialBrief": {
    "styleModel": "mechanism-explainer",
    "voiceGuide": "references/editorial-voice.md",
    "referenceSamples": ["references/editorial-samples/qwen3.8-flash-next.md"],
    "preferenceExampleIds": ["ab-r2-approve-hard-news-lead", "ab-r1-reject-fake-significance"],
    "selectionReason": "说明为什么选这些样本"
  },
  "frontFiveSecondReview": {
    "independentUnderstandable": true,
    "concreteHook": true,
    "credibility": true,
    "promiseMatch": true,
    "oralFriendly": true,
    "bombSentenceConcrete": true,
    "bombSelectionReason": "为什么用这条新闻开场：当天反差×影响最大的选题，其他候选为什么不排第一",
    "afterIntroSentence": "横屏第 0 句，旧竖屏第 1 句的真实第一热点句"
  },
  "aiCheck": {
    "framework": "dbs-ai-check",
    "status": "passed",
    "checkedSentenceCount": 2,
    "hits": [],
    "rewriteSummary": "记录删掉或改掉的机器化表达"
  },
  "scriptFlow": {
    "framework": "dbs-script-flow",
    "status": "passed",
    "sections": [{"name": "开场事实", "sentenceIndexes": [0, 1]}],
    "unresolvedJumps": [],
    "densityDecision": "记录删减或补充理由"
  },
  "resonance": {
    "framework": "dbs-resonate",
    "status": "passed",
    "coreMechanism": "观众最终应该理解的一个变化",
    "audienceTakeaway": "观众听完会改变的判断或动作",
    "dimensions": {
      "silenceRelief": {"status": "passed", "evidence": "第 1 句给出结果"},
      "gratification": {"status": "passed", "evidence": "第 2 句说明影响"},
      "stanceFrame": {"status": "passed", "evidence": "第 2 句给出判断边界"},
      "propagationEntry": {"status": "passed", "evidence": "第 2 句有可复述的信息点"},
      "beliefAction": {"status": "passed", "evidence": "第 2 句说明用户下一步判断"}
    }
  },
  "rewriteLedger": [],
  "dbskillInvocations": {
    "required": true,
    "manifest": "data/dbskill_invocations.json",
    "status": "passed",
    "skills": ["dbs-hook", "dbs-ai-check", "dbs-script-flow", "dbs-resonate"]
  },
  "noRewriteReason": "示例旁白已在初稿阶段完成改写",
  "editorialDecision": {
    "coreTakeaway": "本期最终重点",
    "readyForTts": true
  }
}
```

上面的数字和句子索引只是一个两句旁白的示例；实际报告的 `checkedSentenceCount` 必须等于本期 `NARRATION_SENTENCES` 数量，`scriptFlow.sections` 必须覆盖本期每句。新期还必须在 `editorialBrief` 写 `styleModel`、声音指南、1—3 个真实长稿样本路径和 2—6 个偏好样本 ID；偏好必须至少包含一条用户批准和一条用户否决记录。每个模型发布类故事还要在旁白审查中标明 `storyType` 和 `performanceFocus`，有真实性能图时优先走性能对比。`hits` 可以有记录，但每项必须有 `sentenceIndex`、`status=resolved|kept-with-reason|deleted`、准确文本和处理理由；`rewriteLedger` 为空时必须写明为什么不需要改。四项 dbskill 必须先通过锁文件校验，再在 `data/dbskill/` 留下对应报告，并由 `dbskillInvocations` 绑定输入/输出哈希。空的数组、统一复制的“通过”或只写 `status=passed` 都不能绕过审查。

## 3. 前 5 秒、爆点句和文本改写的边界

横屏日报共鸣以主新闻和各条明确变化为重点，不把独立新闻编成统一心理主题。五个心理维度仍逐项诊断；不适用可写 status=not-applicable，并附具体 reason（至少 10 字）。适用项仍需真实 evidence。此例外只用于横屏心理诊断，事实、开头、文案流、声音和视觉门禁不受影响。

横屏 landscape-daily-v1 首句直接进入最强新闻；旧竖屏保持片头。前 5 秒检查实际听感，不强制悬念。兼容字段 afterIntroSentence 按布局绑定第 0／1 句。

第一条真实新闻的第一句是本期爆点句，按以下规则执行并由脚本门禁拦截：

- 选爆点：爆点等于当天“反差×影响”最大的那条新闻，不等于“最重要”的那条；`bombSelectionReason` 必须写明为什么用它开场、其他候选为什么排后面。
- 句式：尽量 30 字内说完“谁＋做了什么”；必须有具体主语和具体动作、结果、数字或原话；专有名词不超过 2 个；不含背景从句。含英文品牌名可放宽到 60 字内。
- 反面清单：禁用“今天最大的新闻是、消息称、据悉、值得注意的是、一起来看看”等空壳开头；“重磅”系情绪词自 2026-09-06 起允许，但必须锚定具体事实；爆点句不得是时间句或背景句。
- 确定性检查：`review_editorial_quality.py` 会拦截超过 60 字的爆点句和以空壳词开头的爆点句；`bombSentenceConcrete` 是编辑自报字段，必须真实核对后填写。
- 首句盲听测试：只念爆点句，不了解今天新闻的人能复述出“谁干了什么”才算通过，结果并入 `blindRetell`。

AI 味检查是编辑诊断，不是禁词替换器。`值得注意的是`、`与此同时`、`进一步布局`、`释放信号`、`官方页面显示` 等已有来源残渣和机械转场仍按生产契约处理；正常的“但是”、人物原话或必要的因果连接不能为了分数被删掉。

## 4. 真实证据图上的重点标注

当旁白要求观众看某一行、某个价格、某个数值、某个按钮或某段原话时，cue 可以写 `focusMarks`。标注类型只允许 `rect`、`circle`、`underline`、`line`、`arrow`，坐标为相对于真实源图本身的 0–1 规范化位置，并写 `sourceId`、`targetText` 和内部 `reason`；evidence 同时记录源图 `imageWidth`/`imageHeight`，渲染层按 `object-fit: contain` 的实际图像边界放置标注，而不是放在竖屏槽位的留白里。矩形和椭圆必须始终完整封口，不能使用未经归一化的固定 dash 长度做轮廓动画；长图滚动时，闭合标注只有在整个形状（含描边安全边距）完整落入可视证据槽才显示，不能被槽位边界裁成半框。渲染层只在真实证据图片上叠加透明标注层；不能用标注层补写、翻译、重排或替代来源页面。

证据页显隐、图片切换和标注切换不得带动背景、导航、标题或信息块重新入场。标注不是每张图都必须有，只有画面确实能帮助观众找到旁白所说的重点时才使用；标记了 `focusMarkRequired=true` 的 cue 则必须有有效标注。
