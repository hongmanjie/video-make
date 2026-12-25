---
name: ai-news-video-production
description: 将 AI 新闻素材包制作成横屏日报，兼容历史竖屏与本地 Qwen 期次。覆盖选题验收、中文旁白、MiniMax 配音与导入、真实证据、对齐字幕、Remotion、官方 Logo 封面和发布检查。用于 D:/CodexProject/video。
---

# AI 日报制作

在 `D:/CodexProject/video` 按 [项目规则](D:/CodexProject/video/AGENTS.md)、[制作流程](D:/CodexProject/video/references/production-flow.md)、[平台编排](D:/CodexProject/video/references/daily-platform-playbook.md) 和 [生产契约](references/production-contract.md) 执行。新期先跑 `scripts/project_doctor.py`，再用 `scripts/create_episode.py --date YYYY-MM-DD`。续旧期先看 `output/latest-revision.json`（如有）及实际回执。

1. 取独立云端 `daily-v2/issues/日期/` 素材包，用 `material_pack_intake.py` 绑定实际输入和所选事件。云端账号以当次 `daily-v2/sources.json` 为准，制作端一次验收入选事实、日期、归因和连续进展，定向补证据、同帖同作品原片和官方 Logo。 [每日选题](D:/CodexProject/video/references/daily-selection-discovery.md) · [素材交接](D:/CodexProject/video/references/daily-research-workflow.md)
2. 写稿使用本地日报旁白技能、[编辑质量契约](references/editorial-quality-contract.md) 和 [标题规则](D:/CodexProject/video/references/heya-title-style.md)。实际完成锁定的四项 dbskill 诊断。导出完整 `script/旁白稿.md` 与 AI 确定的两平台标题，等一次文案确认；已有制作指令后收到完整改稿可绑定真实授权继续。
3. 配音前检查所选来源的媒体，记录实际发现和取舍。逐例对应真实画面，优先原片、官网动图或 X 附件，讲操作时优先真实演示。先入库检查，现有图表应保留完整概览，语义局部从同源原图框选，中文使用真实译图或忠实的原位译制。 [证据流程](D:/CodexProject/video/references/visual-evidence-workflow.md) · [入库](D:/CodexProject/video/references/capture-cleanliness.md) · [框选](D:/CodexProject/video/references/source-focus-workflow.md) · [翻译](D:/CodexProject/video/references/source-translation-overlay.md)
4. 从最新确定稿导出并核对全文。MiniMax 固定 speech-2.8-turbo、Chinese (Mandarin)_Warm_Bestie、speed 1.2、vol 5、pitch 0。先用 `minimax_synthesis.py --status` 检查已有结果，打开并实际检查 Audio 页，逐字读回提交文本，用 `--prepare-submission` 和 `--commit-submit` 绑定后提交。每期一次额度覆盖网页与手动流程，后续只恢复同一结果。按实际页面访问情况走下载或手动导入。 [MiniMax 音频流程](D:/CodexProject/video/references/minimax-daily-workflow.md)
5. 最终音频强制对齐，检查逐句覆盖、复读与声音质量，缺审听能力按实际保留客观检查。字幕忠于终稿和标点，按真实音频定时。新期横屏 1920×1080、30fps，默认首句直接讲最强新闻。常规左要点右证据，完整宽图或原片按需用宽模式。落实首张文字图的实际标注、新选题点击声和节目后 3.6 秒关注片尾。 [声音质量](D:/CodexProject/video/references/voice-naturalness.md) · [画面](D:/CodexProject/video/references/daily-opening-and-evidence.md) · [动效](D:/CodexProject/video/references/account-motion.md) · [片尾](D:/CodexProject/video/references/follow-ending.md)
6. 实看原图、关键动作与停稳帧、手机可读性和原片连续性。运行 `scripts/render_episode.ps1 -Date YYYY-MM-DD`。制作 AI 审查当前 MP4 并将真实观察与当前哈希绑定，再用 `-Finalize` 完成检查和打包。新期交 MP4、B 站 1280×960 和 1280×720、竖封面 1080×1440 及发布文案。 [封面](D:/CodexProject/video/references/cover-platform-size.md)

历史 Qwen 期次保留其 B 版参考、seed 和实际处理参数，未声明布局的旧期兼容竖屏。已有结果按真实文件和哈希复用，视觉修改可复用同稿同声音的音频与对齐。普通脚本用 `scripts/run_python.ps1`，声纹／韵律 QA 使用根目录共享环境。修改 Skill、契约或 schema 后运行 `scripts/sync_ai_news_skills.py --apply`，再跑 doctor。缓存维护使用 `scripts/clean_production_cache.ps1`。
