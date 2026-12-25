# 用户提供 X 截图的日报交接（2026-09-09 起）

2026-09-09 起用户截图路线替代制作端 X 账号扫描、至少三个账号、访问测试、浏览器二次核验、实时重新截图和 X 翻译 UI 检查要求。2026-10-04 用户新增上游社区爆料研究：上游可有限读取公开原帖或已获授权的登录会话，保留真实原帖截图与回执；制作端仍不扫描 X，只消费素材包。本文的用户截图字段只用于实际用户附件，研究截图走末节独立路线。非 X 追更、画面清晰度、事实归因、旁白确认与音频门禁继续适用；旧期报告不追溯改写。

## 云端接收和交付

2026-09-10 补充：制作端默认 `productionResearchScope=material-pack-only`，每日非 X 新闻采集和厂商覆盖由上游完成，制作 AI 不重新扫新闻、不扩充包外候选。允许的联网是为包内选题或用户后续补料定向补证据图/官方图标、解决影响旁白的具体疑点、追查实质状态更新；优先包内直链，每次写明缺口，解决即停。没有实质变化或新疑点时，锁稿/渲染不触发重复全量核验。仅用户明确要求补搜遗漏新闻时才扩大非 X 检索。重排权限限于包内入选/候选/删题与用户后续补料。topic_selection.json 的 radarFollowUp 可登记 checked=true、scope=["material-pack", "user-followup"] 及实际包内复核结论，不伪称执行全网雷达。

手机截图默认由制作 AI 自动裁切 UI：去顶部状态栏/导航栏和底部输入框/导航/手势条，保留所讲发言主体、账号身份、正文、日期和必要上下文。内嵌发言可单独取出，外层评论不得冒充原话。原件和裁切派生记录保留；低清与已遮挡的文字不能靠裁切恢复。高价值可追溯传闻允许入选，缺少官网公告不是自动延期理由；“被曝/某人称/可能”在句内完成归因，内部“不能说公司已官宣”不复制进旁白/画面，也不要求每条加“还没官宣”。

唯一提示词是 `references/chatgpt-daily-brief-prompt.md` v5.5。接收截图的聊天与定时执行任务使用实际可访问的同一上下文，或把文件放在任务实际可访问的项目／持久存储中。不得假定另一聊天的附件自动共享；聊天记忆不是图片文件存储。上游研究读取的原帖和用户截图共同排序，均可入选，不以官网是否官宣为准。

收到 X 新闻截图时保存原件、生成稳定 screenshotId、更新截图索引并回复真实保存状态；操作说明图/错误截图不作为新闻。原帖日期、接收时间、可见文字和缺失上下文分开记。无原帖 URL 允许留空，不编造 ID。未知来源或截断的文字不能自行补全。

日报触发后统一比较用户截图和非 X 原始来源；重要截图新闻可以新增、置顶或替换弱题，未入选的保留具体原因，旧事无新进展不重复计为今日消息。输出实际文件：`AI日报/YYYY-MM-DD/` 下的 Markdown、`素材清单.json`、`制作交接说明.md`、`screenshots/` 原图，另生成包含这些文件的 ZIP 和单独 Markdown 下载附件。原图跨日期引用时复制原件到本期目录，保持原接收信息和字节。读回文件、核对 ZIP 内容与图片引用后才报告交付成功；文件夹能力或原图不可用要明说，不制造下载链接。

## 制作端

1. 解包到本期 `input/`，实际查看素材清单和原图。将用于画面的原件复制到 `public/assets/user-x/`，计算哈希；可读性不达标时先用包内另一张合格图，或明确需要用户补什么，不自动去 X 搜图。
2. 不搜索 X，不访问原帖补核验，不扫描回复和引用，不测试 X 连通性。包内原图可直接作为该条可见发言的证据。来源依据写 `user-supplied-screenshot`，不能写 live-verified、已访问原帖或已经查全上下文。报价/预测/传闻/跑分自称保持归因，不能因用户提供图片就自动升级为已证实产品事实；非 X 独立来源可用于核实实际影响。
3. 仍自主评估包内候选、用户后来补图及非 X 追更，决定新增、替换和重排并写理由。完整初稿与标题交用户；确认后如需实质改稿，遵守原来的用户确认停点。
4. 保留原件，允许合规裁切及透明指引标注；不重绘、不后期盖译文。英文原件保留；新期优先真实中文视图，实际不可用时原图外显示明确标为“原文中译”的忠实译文，旁白/字幕不能代替中文画面。仍检查原图完整性、账号和相关上下文、图表几何、关键内容的实际可读性与手机预览，不为此伪造 DPR 或浏览器操作记录。

## 项目数据记录

以下 original/attempted=false 字段为原件 provenance 与旧期兼容示例，不代表新期可跳过中文呈现。新期额外按 evidence-selection-priority 的 chinese-evidence-v2 绑定真实中文视图或单独忠实中译；attempts 只记录真实发生的渠道，不自动填三个 UI 检查。

2026-09-09 至 2026-10-03 脚手架及仅用户图的兼容路线，`data/topic_selection.json` 使用以下字段。2026-10-04 起新脚手架默认用末节的 `material-pack-only`，保留同一个真实用户截图复核项：

```json
{
  "xSourcePolicy": "user-supplied-only",
  "watchlistReview": {
    "status": "not-required", "reason": "user-supplied-only",
    "minimumAccountsChecked": 0, "accounts": []
  },
  "userScreenshotReview": {
    "status": "needs_review", "checkedAt": "",
    "items": []
  }
}
```

实际逐图复核后填 `checkedAt` 与 `status=passed`；每个 items 记录 screenshotId、sourceId（入选必填）、decision（selected/deferred/duplicate/outdated/not-used）、reason。未收到 X 新闻截图时 items 可空，但必须实际检查接收清单，不能把附件读取失败当成零截图。新期不再要求最低账号数。普通选题排序和证据匹配继续检查。

`SOURCES`/`sources.json` 每条用户 X 来源保留原来的 source_id、标题等字段，增加：

```json
{
  "sourceOrigin": "user-x-screenshot",
  "verificationBasis": "user-supplied-screenshot",
  "screenshotId": "x-20260909-001",
  "url": "user-attachment://x-20260909-001",
  "postUrl": null,
  "claimStatus": "attributed-statement"
}
```

这只是字段示例，不是已收素材。screenshotId 只用英文字母、数字、连字符和下划线。实际有完整原帖 URL 时可使用该 URL 并保留 postUrl；没有就用对应 `user-attachment://screenshotId`，它是附件标识，不是 HTTP 网页也不是下载链接。发布者、时间、可见正文、实际接收时间及未知项在 sources 中留档，不能填造网页访问时间或独立核验记录。

每个对应 evidence 保留现有 sourceId、evidenceUse、qualityReview、readability、framingReview 等真实检查，增加以下字段（所有占位需替换，勿直接宣称通过）：

```json
{
  "assetKind": "x-screenshot",
  "captureMethod": "user-provided-reference",
  "verificationBasis": "user-supplied-screenshot",
  "screenshotId": "x-20260909-001",
  "captureUrl": "user-attachment://x-20260909-001",
  "captureProvenance": "实际用户附件名、接收批次、包内路径",
  "assetRole": "full",
  "userScreenshot": {
    "originalFilename": "实际附件名.png",
    "receivedAt": "实际接收时间 ISO 8601",
    "originalAsset": "assets/user-x/实际原图.png",
    "originalSha256": "实际计算的原件 SHA256"
  },
  "translationMode": "original",
  "translationStrategy": {
    "mode": "original", "method": "user-supplied-screenshot",
    "sourceLanguage": "en", "targetLanguage": "zh-CN",
    "attempted": false, "attempts": [],
    "uiCheckStatus": "not-checked-by-user-policy",
    "nativeChinesePageChecked": false,
    "xNativeTranslationChecked": false,
    "browserTranslationChecked": false,
    "visibleChinese": false,
    "observation": "实际看到的图片语言和内容状态",
    "fallbackReason": "旧期原件状态示例；新期还须真实中文视图或原图外忠实中译"
  }
}
```

若图中已有中文，填写实际 sourceLanguage、visibleChinese=true 及 visibleChineseExcerpt。translationMode=original 在该路线指“保留用户所供图片状态”，不声称用户截图之前是否使用翻译。`assetRole=crop` 时 cropLineage.sourceAsset 必须指向 userScreenshot.originalAsset；其他裁切几何及像素门禁保持原有要求。全图证据哈希必须等于保留原件哈希。用户 X 特例不允许被用于非 X 网页绕过其原生中文或浏览器翻译检查。

## 上游研究原帖截图（2026-10-04 起）

获取渠道与执行预算见 `daily-research-access.md`。仅原帖真实读取并留存原图的材料使用此路线；搜索摘要、新闻转载、参考视频截帧分别按其实际来源处理，不冒充原帖截图。上游带来的是发言证据，爆料内容仍保留其来源和预测状态。

新脚手架默认 `xSourcePolicy=material-pack-only`，`watchlistReview` 的 status=not-required、reason=material-pack-only、minimumAccountsChecked=0、accounts=[]。`userScreenshotReview` 仍实际查看用户材料后填写；`researchScreenshotReview` 另记实际 checkedAt、status 与 items（screenshotId/sourceId/decision/reason）。没有研究图可用 not-required、reason=no-research-captures、items=[]，不能把读取失败登记成无候选。

研究来源增加 `sourceOrigin=research-x-capture`、`verificationBasis=research-supplied-screenshot`、独立 screenshotId 和真实原帖 `url`。对应 evidence 使用 `assetKind=x-screenshot`、`captureMethod=research-provided-reference`、同样的 verificationBasis/screenshotId、精确原帖 captureUrl 与实际 captureProvenance。`researchCapture` 保存 runId、带时区的 capturedAt、originalFilename、originalAsset、实际 originalSha256、visibleText、postUrl、method=original-post-browser-capture、originalPostRead=true；未真实完成不能填 true。

原件复制到本期 `public/assets/research-x/`。全图证据须与原件字节一致，裁图 cropLineage.sourceAsset 须指向原件；原帖绑定检查账号和 status ID，不能用同一 X 域名下的另一条帖替代。翻译保留真实截图状态：translationMode=original，translationStrategy.method=research-supplied-screenshot、uiCheckStatus=not-required-material-pack；制作端 attempted=false、attempts=[]，三项 UI checked=false，sourceLanguage/visibleChinese/observation 按实看填写。用户图与研究图不得共用虚构的接收记录；手机证明、完整模块、文字阈值与其他画面门禁照常执行。

## 2026-10-12：已选原帖的定向证据补齐

制作AI允许为包内已选新闻读取已登记确切原帖并保存真实截图/同帖附件，详见 selected-original-post-workflow.md。仍不扫账号、回复、无关候选，不要求用户或上游重新供图，不伪造来源。此有界补证据路线覆盖旧“制作端只能消费已有X原图”的笼统限制；用户/研究已有截图继续按各自真实来源复用。
