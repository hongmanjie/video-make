# 证据展示与审查

新期的画面选择、靠边与停稳要求见 [逐图构图与审看](editorial-image-workflow.md)。本页说明证据完整性、展示字段和复核顺序。

新图像媒体使用 `presentationPolicyVersion: 2`。保留原图和事实所需的完整语义，字幕忠于锁稿。旧期按自身配置复现。

## 三种展示

- `evidenceView.mode=full`：完整的可读内容模块，按最终手机画面核对所讲文字、数值与对象，关键字高与停读时间按 [手机剪辑步骤](phone-editing.md) 核对。
- `overview`：交代整表、全图或整体分布，不声称每个小字都可读。保存完整上下文，并写 `readingStrategy`，说明观众看什么、关键结论由哪些清晰局部或原文承接。不能把需要观众读清的价格、引语全部改标概览来过门禁。
- `detail`：允许无损裁出与当前句子有关的完整部分，包括必要的名称、对应行列、单位、比较对象和限定条件。可省略无关区域；不可只截有利数字、漏掉改变结论的对象或脚注。保留原图、坐标、哈希，禁止重绘、拼造表格或重采样冒充高清。

概览和局部都填写 `evidenceView` 的 `claim/contextAsset/contextSha256/preservedContext/omittedContext/scopeReason/contextReviewed`。局部图表填写 `completenessReview: {status:"passed",claimContextComplete:true}`，其含义是本项结论的语义完整，不是假装全表最后一行也在局部中。全图/概览仍检查完整图表边缘、标题、轴线图例或表头末行。概括“全部九项”必须核对全部九项并展示全表概览，局部特写不得缩小实际结论范围。

`cropLineage` 保留源图尺寸、源图和裁图哈希以及像素坐标。`evidence:crop --detail` 生成真实 PNG 像素子集，仍须填写上述语义检查。`--blank-margins-only` 继续严格检查只裁空白，不能借新规则让它删掉元素。源图禁止被裁图覆盖。

允许保持纵横比的适度显示放大，填写 `displayEnlargementReason`，并在实际输出上检查 `qualityReview.magnificationInspected`。`postCaptureScale` 仍不允许大于 1；它记录源文件重采样，与显示放大是两回事。放大不会恢复已丢失细节。

新期普通可读证据不足 30px 时先换取景，30–36px 仍要实看后给出判断。可读镜头必须实测 `sourceTextHeightPx`，制作 AI 实看最终手机预览，记录 `keyTextLegible:true` 与具体 `readabilityReason`。读不清就换局部、更清晰来源或画面方案，不能把客观像素数写成主观观感。无需阅读的小脚注不与主目标文字共用阈值，但影响解释的限定条件必须保留并交代。

## 内部检查顺序

1. 开始制作前确认当前工具能查看图片、视频片段和最终 MP4。不能假定能看，也不能等整片渲染后才首次尝试。只在初稿文案处等待用户确认；主观听音不可用按 [音频质量规则](audio-quality-policy.md) 如实记录，不增加用户审听点。
2. 原图与候选视频先检查；按实际内容决定使用。围绕本期定向查确切 X 帖、官方视频和创作者片段，记录来源、看片结果和取舍。查过同题原片与补片都缺合适画面时，可以图片为主。
3. 对齐完成后构建时间轴；先运行 `render:inspect --date 日期`（可加 `--frames 90,300`），从本期 JSON 传入专用检查 Composition。它不改活动期、不调用发布门禁、不生成通过记录。不要手动改 `episode.config.json` 或 `src/episode-data.ts` 绕环。
4. 查看检查帧及手机尺寸预览，填写真实 `qualityReview`：`perceptualViewing:"performed"`、`verificationMethod:"visual-inspection"`、`observations`，并保留资产、签名及检查帧哈希。客观测量报告独立保存，不能勾选“看过”。未检查保持 needs-review。
5. 登记证据，重建时间轴，执行标准渲染包装脚本和最终成片复看。真实质量问题内部修复；不让用户补填 QA、不交静音版、不伪造 fullWatchCompleted。缺少工具能力须具体报告缺失能力，不把它包装成用户批准问题。

首次出现、需要读懂的文字必须稳定停留；半秒只用于已交代画面的回闪或无需读字的节奏。短推进后稳定阅读，不把细小截图不停缩放当成清晰度改进。极窄时间戳条不能单独承担发布事件镜头。
