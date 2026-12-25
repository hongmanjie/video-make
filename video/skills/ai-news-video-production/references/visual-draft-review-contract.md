# 冷上下文成片复核契约（历史文件：2026-09-06 起新期次停用）

> 自 2026-09-06 起新期次取消冷复核，改用当前制作 AI 同上下文完整播放 + `qa/visual_review.json`
>（见生产契约 §8）。本文件仅保留给 2026-09-06 前已用冷复核的期次复核兼容与可选对照实验，
>不再进入日常发布门禁。

本契约用于日报草稿 MP4 渲染后的独立视觉复核。它是正式发布门禁，不要求用户填写 JSON；旧的影子人工对照实验仍可保留作模型评估，但不再承担日常质量控制。

## 启动与隔离

1. 根制作 Luna 运行 `visual-draft:prepare --date YYYY-MM-DD`，生成 `qa/visual-draft/manifest.json`、首尾帧以及每个 cue 的代表帧。
2. 根 Luna 用 `spawn_agent` 启动 `fork_turns="none"` 的全新上下文审查者，只传 manifest、白名单中的 MP4/原始证据/抽帧和本契约；不得传作者对话、自检结论、选图理由或预期答案。
3. 审查者完整看 MP4，再逐 cue 比较口播、原始证据和 start/focus/end 帧，只写 `data/visual_draft_review.json`，不修片。根 Luna根据报告修片、重渲染、重新准备 packet，并启动新的冷上下文复核。
4. 报告绑定 manifest 和当前 MP4 的 SHA256；重渲染、字幕、cue 或来源变化后旧报告自动失效。只有当前报告 `status=passed`、`overallVerdict=pass` 才能通过 final 门禁。
5. 用户只评审最终视频，可直接用自然语言反馈，不需要接触 JSON。

## 每个 cue 必检

每项写 `pass`、`fail`、`not-applicable` 或 `uncertain`：

- `evidenceMatchesNarration`：图与本句事实直接对应。
- `singleVisualFocus`：当前画面只有一个阅读焦点。
- `criticalContentReadable`：账号、标题、关键正文、数字、单位在手机画面直接可读。
- `translationUsedWhenAvailable`：英文 X 优先检查并使用 X 自带翻译；英文网页优先原生/同页中文，其次浏览器翻译。可用却仍显示英文即失败。
- `xPostAndRelevantCommentsReadable`：主帖和保留的相关评论都可读；无关评论不保留。
- `noExcessWhitespace`：去掉 X 左右及最后相关评论下方的大白边。
- `sourceResolutionAdequate`：没有低清小图硬放大，文字无糊化/像素化。
- `subjectCenteredAndDominant`：主帖、文章标题或事实段居中并占主导；不能把全文缩成一张小纸片，也不能让主题偏右。
- `annotationDoesNotCoverText`：圈框线不压字、不画到错误行或文字上方。
- `annotationTargetsCurrentFact`：标注命中当前事实，不指空白或无关内容。
- `annotationComplete`：圈框闭合、线完整；拿不准就不画。
- `textEvidenceStaticAndFullyVisible`：文字图默认静态，只允许有事实落点的长图向下滚动。
- `motionPreservesIdentityAndEdges`：开始/焦点/结束帧都不因缩放丢掉账号、正文、图边或单位。
- `sourceIdentityAndContextVisible`：来源身份与必要上下文仍在。
- `captionAndTransitionClean`：字幕、切换、首尾无错位、残影、闪黑或半画标注。

今天的固定回归项：英文 X/网页未翻译；X 靠左且右/下留白；评论长截图字太小；低清截图放大仍不可读；文章主题偏右；下划线压字或画到字上方；圈框指空白/不闭合；静态文字被无意义推拉。

## 报告格式

报告字段与 `scripts/validate_visual_draft_review.py` 一致：`version`、`kind=visual-ai-draft-review`、`status`、`overallVerdict`、`episodeDate`、`manifestSha256`、`reviewedVideoSha256`、`reviewedAt`、`repairIteration`、`reviewerIsolation`、`globalChecks` 和逐 cue `items`。每个 item 必须覆盖 manifest 的全部 `reviewedFrameIds`、15 个检查键和 `issues`。issue 使用 `critical/major/minor`、具体 frameId、问题、必改动作与 `resolved`。

只要有 `fail`、`uncertain` 或未解决的 `critical/major`，必须输出 `status=needs_repair`、`overallVerdict=revise`，不得伪造通过。全局检查必须包含并在通过时全部为真：`fullVideoWatched`、`videoStartClean`、`videoEndClean`、`allCueTransitionsChecked`、`allCueSourceAssetsCompared`、`allIssuesRepairedOrAcceptedMinor`。
