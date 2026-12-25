# video AI 新闻日报

先看 [开工入口](START-HERE.md)、[项目规则](AGENTS.md) 和 [制作流程](references/production-flow.md)。

新期做多新闻横屏日报，1920×1080、30fps，默认从最强新闻开讲。云端研究包交给制作端一次验收。完整旁白与两平台标题确认后，走 MiniMax Audio 网页或手动导入，按最终声音对齐字幕、真实证据与原片，再渲染封面和成片。历史竖屏和本地 Qwen 期次沿用自己的配置。

| 路径 | 用途 |
| --- | --- |
| `YYYY-MM-DD/` | 当期的 `input` 原件、`script` 稿件、`data` 回执与时间轴、`public` 渲染素材、`qa` 及 `output` 成片 |
| `daily-v2/issues/` | 从独立上游取回的素材包和交接 |
| `scripts/`、`src/` | 日报制作入口、校验和 Remotion 组件 |
| `references/`、`skills/` | 日报工作流、素材规格和技能 |
| `public/` | 建期时分发的账号公共资产 |
| `output/minimax-synthesis-budget/` | 跨期保存的 MiniMax 次数回执 |
| [共享资源表](../shared-resources.json) | 共享模型、工具、运行环境与系列资源 |

常用命令在本目录执行。

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/project_doctor.py
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/create_episode.py --date YYYY-MM-DD
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD
# 实看当前成片并记录 QA 后执行
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD -Finalize
```

[维护归档](../.migrations/video-organize-20261127/README.md) 保存旧调试、研究试跑、试音、历史入口和迁移前版本。缓存日常用 `scripts/clean_production_cache.ps1` 先预览，`-Apply` 清理列出的可重建缓存。
