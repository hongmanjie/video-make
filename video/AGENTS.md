# video 日报制作入口

在 `D:/CodexProject/video` 按 [制作流程](references/production-flow.md) 开工。续做先看当期 `output/latest-revision.json`（如有）、锁稿与实际回执。当前期次的用户指令优先。历史期按各自配置和回执恢复。

## 制作一期

1. 从独立云端日报 `daily-v2/issues/日期/` 取包，或使用用户交付的当期素材包。上游按云端 `daily-v2/sources.json` 采集和自动选题。制作端绑定素材包的 SHA256、入选事件和一次事实验收，定向补所选新闻的证据和官方 Logo。清楚标明传闻、预测与非官方消息的归因。对已选 X 原帖可定向取翻译视图和同帖附件。 [选题与素材交接](references/daily-research-workflow.md) · [选题口径](references/automatic-editorial-workflow.md)
2. 用日报旁白技能和固定 Heya 标题参考写稿，实际完成四项锁定的 dbskill 诊断。先交完整 `script/旁白稿.md` 与 AI 确定的两平台标题，集中确认一次。已有制作指令后收到完整改稿，直接绑定真实用户指令与终稿哈希继续。新期首句直接讲最强新闻，用户指定欢迎词时按该期授权绑定。 [旁白技能](skills/ai-news-narration-editor/SKILL.md) · [标题](references/heya-title-style.md) · [交稿](references/narration-handoff.md)
3. 配音前实际检查所选来源的图片、原片、动图与可操作页面。逐个具体例子对应真实素材。截图先清理无关界面，英文原件保留并优先取得真实中文视图，必要时用标记「中文译制」的可编辑原位覆盖。表格保留完整概览，重点局部保留比较对象、单位与条件。 [证据工作流](references/visual-evidence-workflow.md) · [净素材](references/capture-cleanliness.md) · [翻译](references/source-translation-overlay.md) · [同源框选](references/source-focus-workflow.md)
4. 新期用 MiniMax Audio speech-2.8-turbo、温暖闺蜜、语速 1.2、音量 5、音调 0。先盘点同期期内结果，提交前逐字核对网页全文与锁稿，使用提交记录守住每期一次合成。走已登录 Audio 页，受阻时按手动导入交接。英文品牌、产品和型号照锁稿原词。历史 Qwen 期次沿用当期引擎与参数。 [配音](references/minimax-daily-workflow.md) · [历史音频兼容](references/voice-naturalness.md)
5. 对最终音频做真实强制对齐与声音检查，字幕逐字取确认稿及原标点。以对齐驱动画面。新期默认 1920×1080、30fps、上限 150 秒，画面左侧是新闻要点，右侧是真实证据。完整宽图与原版演示可用宽模式。首张文字图本身要有标注，每条新选题响一次点击声，节目结束后接 3.6 秒关注片尾。 [画面](references/daily-opening-and-evidence.md) · [账号动效](references/account-motion.md) · [片尾](references/follow-ending.md)
6. 批量预览并实查手机可读性、标注对位、转场和原片连续性。正式渲染后检查当前 MP4，再 `-Finalize`。交付 MP4、原生 4:3 与 16:9 B 站封面、竖封面及发布文案。仅改画面可复用同一锁稿和同一音频哈希的声音与对齐。 [生产契约](skills/ai-news-video-production/references/production-contract.md) · [封面](references/cover-platform-size.md)

## 制作文件与项目维护

每期的原件、稿件、渲染资源、QA 和交付放在日期目录。项目的制作技能与脚本共用，公共运行环境从 [共享资源表](../shared-resources.json) 取用。修改技能、契约或 schema 后运行 `scripts/sync_ai_news_skills.py --apply`，再运行 `scripts/project_doctor.py`。

[WorkBuddy 项目入口](.codebuddy/rules/video-production.md) 使用同一套日报规则。[项目说明](README.md) 汇总目录、日常命令和历史归档位置。
