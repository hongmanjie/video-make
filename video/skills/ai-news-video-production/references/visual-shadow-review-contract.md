# 视觉 AI 影子审查契约

这项审查只用于评估“成片中的真实证据是否选对、裁对、标对并且看得清”。它是正式渲染后的非阻断旁路，不属于发布 QA，也不修改旁白编辑链。

## 不可改变的边界

- `scripts/release_check.py` 不读取本契约中的任何文件；影子包、报告或人工对照缺失、失败、跳过都不能阻断发布。
- `scripts/package_episode.py` 不复制影子包、影子报告或人工盲评记录。
- 审查者只能诊断，不能修改证据、cue、旁白、成片，不能触发重新渲染，也不能把建议写回正式 QA。
- AI 报告在人工盲评提交前保持封存。根智能体不能提前打开、转述问题或据此修片。
- OCR 不是默认步骤；只有具体文字、数字或目标位置存在争议时，才作为补充核对。

## 1. 准备审查包

正式 MP4 已存在后运行：

```text
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_visual_shadow_review.py --date YYYY-MM-DD
```

命令从正式 MP4 的 30fps 绝对帧号抽帧，而不是按近似时间 seek：

- 没有动态证据的 cue：抽取中点帧；
- 包含 `evidence.scroll`、`focusMarks`、`camera`、`pan`、`zoom`、`motion`、`animation` 或同类动态字段的 cue：抽取稳定开始帧、焦点帧和稳定结束帧；
- 两侧稳定帧避开 cue 转场边界，焦点帧位于 cue 中点；短 cue 无法容纳稳定边距时降级为单一焦点帧。
- 每个内部 cue 边界还要显式保存两侧真实转场帧：前 cue 的 `transition-out = ceil(endMs × fps / 1000) - 1`，后 cue 的 `transition-in = ceil(startMs × fps / 1000)`；两个 `frameId` 分别归属前、后 cue。非帧对齐毫秒不能先取整成近似时间；若某个绝对帧与稳定帧、焦点帧或另一边界帧相同，允许复用同一次 decode，但仍保留各自 cue/role 的 frameId。

输出位于 `qa/visual-shadow/`。`manifest.json` 根字段固定为 `mode: "shadow"`、`blocking: false`、`kind: "visual-shadow-review-package"` 和 `releaseGateIntegration: "none"`，并以期次日期和最终视频/cue/captions/sources 的锁定哈希生成确定性 `runId`；不得写入会令同一输入漂移的当前时间。它优先锁定 `public/` 中正式渲染使用的 cue、captions、sources 快照，并记录三者的路径和 SHA-256；只有正式快照缺失时才依次回退 `data/`、`output/`。默认或显式 `--video` 解析后的真实路径都必须位于本期 `output/` 内，拒绝期次外、项目根目录或其他期次的 MP4。最终 MP4 必须同时通过 1080×1920、`avg_frame_rate=30`、`r_frame_rate=30` 和真实 `nb_frames` 检查；`nb_frames` 缺失或不可读时必须拒绝，不能用时长推算帧数后宣称 CFR。真实帧数与未取整的视频流时长乘以 30 的差值最多 1 帧，并记录 SHA-256、时长、尺寸和帧数。另保存全片 frame 0 和最后一帧；每个 cue 只保存实际口播文本、时间、来源、来源 URL、动态原因、同一证据跨 cue 的连续关系、原始证据路径，以及每张抽帧的绝对帧号和 SHA-256；不得把 `fact`、`factDetails`、`points` 等作者预期结论送给冷审查者。证据元数据只提供 `captureMethod`、`translationMode`、去掉理由字段的 translationStrategy 和图片尺寸，绝不包含 `whyThisFrame`、`reason`、`note`、`selectionReason` 或 `fallbackReason`。所有 evidence asset 与 crop lineage 必须位于本期目录内，任意本机绝对路径不得进入白名单。动态 cue 不直接取高概率处于转场的边界帧：在两侧使用 `clamp(cue 时长 × 8%, 250ms, 500ms)` 的稳定边距；短到放不下两侧边距时只取焦点帧并明确降级。`scroll` 只有在合法的 `from/to` 实际不同才算动态；`camera/pan/zoom` 等也必须存在实际值变化，空对象或相同起止值不能多抽帧。cue 若提供合法 `animationTiming` 三点则按其绝对时间或 offset 抽取；否则 manifest 必须把帧标成代表性采样，不能宣称是精确动画落点。

同目录的 `manifest.sha256` 是报告唯一允许绑定的清单哈希。若规范位置的 AI 报告或 comparison 已存在，准备命令只允许在生成出的 manifest SHA 完全相同时幂等重跑；不同则必须先显式归档旧 run，命令会在替换现有审查包前拒绝。绝不能覆盖 manifest 后留下绑定旧 SHA 的报告或 comparison。即使 SHA 相同，只要 AI 报告或 comparison 已存在，也禁止用 `--reset-human-review` 重置人工记录，或在人工记录丢失后重新创建所谓盲评；必须把整套旧 run 一起归档，避免已公开答案污染新人工记录。

## 2. Luna 启动冷上下文审查者

当根执行器为 GPT-5.6 Luna 且多智能体工具可用时，根 Luna 调用 `spawn_agent`：

```text
task_name: visual_shadow_reviewer
fork_turns: "none"
```

省略模型覆盖以继承当前 Luna。禁止使用 `fork_turns: "all"`。只向子智能体传递以下白名单：

1. `qa/visual-shadow/manifest.json`；
2. manifest 明确列出的成片帧；
3. manifest 明确列出的原始证据文件；
4. 本契约和 `visual-shadow-report.schema.json`。

不得传递前面对话、选图理由、标注坐标设计理由、自检结论、正式 QA 结果或期望它通过的暗示。子智能体按 cue 检查：证据与口播匹配、首选来源是否合理、来源身份和必要上下文、文字可读性、翻译必要性、裁切、单一焦点、滚动落点，以及圈/框/横线/箭头是否完整并指向事实。子智能体的最终对话回复只能说明“报告文件已写入”和状态，不得回显 verdict、问题、分类、数量或建议；人工盲评完成前，根 Luna 不得通过 `read_thread`、打开文件或要求子智能体复述来读取报告内容。

子智能体只写 `data/visual_ai_shadow_review.json`，遵守 `visual-shadow-report.schema.json`，并固定：

```json
{
  "mode": "shadow",
  "blocking": false,
  "visibility": "sealed-until-human-review",
  "reviewer": {
    "freshContext": true,
    "forkTurns": "none",
    "authorContextReceived": false
  },
  "automation": {
    "mayModifyAssets": false,
    "mayBlockRelease": false,
    "mayTriggerRerender": false
  }
}
```

每个 cue 的报告还必须写 `reviewedFrameIds`，且恰好覆盖 manifest 为该 cue 列出的全部帧；诊断项包含 `transitionOverlap`，防止把仍处于转场遮挡的画面当成稳定成片。`verdict=pass` 时必须没有 issue 且没有失败检查；非 pass 或存在失败检查时至少写一条可核对 issue。每个非 `other` issue 的 category 必须对应一个 `fail` 或 `uncertain` 检查，每个 `fail` 检查也必须有同类 issue，不能让 verdict、checks 与 issues 互相矛盾。

报告的 `manifestSha256` 必须等于 `manifest.sha256`。审查完成后可运行验证器；在人类盲评完成前，验证器只返回封存状态，不打印 issue 数量、分类或结论：

```text
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/validate_visual_shadow_review.py --date YYYY-MM-DD
```

如果当前环境没有 `spawn_agent`、没有可用并发槽或调用确实失败，只能记录真实的 `skipped` 或 `blocked`：

```text
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/validate_visual_shadow_review.py --date YYYY-MM-DD --record-status skipped --reason "当前运行环境没有多智能体能力"
```

不得由根智能体冒充独立子智能体填写 `completed` 报告，也不得复制正式 QA 结论充数。

## 3. 人工盲评与解封对照

准备命令首次运行时会创建 `qa/visual-shadow/human-blind-review.json`。人工只查看正式 MP4、manifest 中列出的成片帧和原始证据，先独立填写问题；此时不读取 AI 报告。完成后把 `status` 改为 `completed`，填写 `submittedAt` 和实际 issues。

人工提交时必须明确写 `sawAiReportBeforeSubmission: false`；否则不构成盲评。提交后再运行：

```text
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/validate_visual_shadow_review.py --date YYYY-MM-DD --compare
```

验证器先确认人工记录与 AI 报告绑定同一个 manifest，再按 `cueId + category` 做粗粒度匹配并生成 `data/visual_ai_shadow_comparison.json`，区分 TP、FP、FN，给出 precision、recall、critical recall、关键问题漏报和按类别统计。这个口径不等同于逐缺陷语义匹配；同一 cue 同一类别里的两个不同问题会被视为一个键。comparison 只写 `humanDeclaredBlind: true`，表示人工提交者作出了未提前查看 AI 报告的声明；在没有可验证 receipt 与时间顺序时，不得把它描述成技术上已证明的盲评。对照结果用于决定未来是否转正，不会进入正式发布门禁，也不会自动修片。

建议至少连续影子运行 3 期后再评估。严重问题漏报、总命中和误报应按问题类别观察，不能因为单期结果直接改成硬门禁。
