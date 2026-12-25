# dbskill 版本与调用证据

本项目把外部 `dbskill` 当作一个需要审计的依赖，而不是把几句“已检查”当成调用记录。

## 版本锁定

`references/dbskill-lock.json` 固定仓库、完整 commit SHA，以及三个 Skill（`dbs-hook`、`dbs-ai-check`、`dbs-script-flow`）的 `SKILL.md` 和 `agents/openai.yaml` SHA256。`project:doctor` 会调用 `scripts/verify_dbskill_lock.py`，逐文件核对当前 Codex 全局 Skill 目录。任何文件被改写、缺失或加载了另一版，项目门禁失败。

更新流程：

1. 用 `skill-installer` 从 `dontbesilent2025/dbskill` 安装三个 Skill 的同一 commit。
2. 重新计算三个 `SKILL.md` 和 `agents/openai.yaml` 的 SHA256，更新锁文件。
3. 运行 `skills:sync`（只同步项目自有 Skill）和 `project:doctor`。

不要把 `main` 这种可变分支写进锁文件；锁定的是完整 40 位 commit SHA。

## 每期调用记录

每期的 `data/dbskill_invocations.json` 记录三个 Skill 最近一次真实调用。每一项必须同时绑定：

- `executionMode: "live-skill"`：表示这次是实际加载并执行 Skill，不是只套用项目脚本里的同名规则；
- `inputFile` 与 `inputSha256`：送入该 Skill 的本期旁白/审查材料；
- `reportFile` 与 `reportSha256`：保存完整诊断结果的本期文件；
- `lockRef`、`skillSha256`、`manifestSha256`：调用时实际加载的版本；
- `invokedAt`、`invocationId` 和 `status`：调用时间、唯一记录号和结果。

真实执行后，用项目 Python 运行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 `
  scripts/record_dbskill_invocation.py --date YYYY-MM-DD `
  --skill dbs-hook `
  --input-file script/content.py `
  --report-file data/dbskill/dbs-hook.md `
  --status passed --confirm-live-skill
```

三个 Skill 都要分别记录。记录脚本会先核对版本锁，再计算输入和报告哈希；`narration:review` 对新期次要求三项记录齐全、状态为 `passed`、报告存在且哈希未变，同时保留 `narration_review.json.dbskillChecks` 作为逐项诊断结论。

这套记录能保证新期次不会在没有三个 Skill 证据时悄悄通过，也能发现 Skill 在记录后被替换。它不能从文件系统外部证明模型没有伪造报告，因此仍要保留 Codex 调用上下文、人工抽查和最终旁白门禁；它是可审计的工程门禁，不是对模型判断正确性的数学证明。
