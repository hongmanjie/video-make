# AI 日报制作流程

执行 [日报制作技能](../skills/ai-news-video-production/SKILL.md) 和 [生产契约](../skills/ai-news-video-production/references/production-contract.md)。新期的音频与画面规格见 [项目规则](../AGENTS.md)。下面的命令在 `D:/CodexProject/video` 运行。

## 建期与素材包

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/project_doctor.py
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/create_episode.py --date YYYY-MM-DD
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/material_pack_intake.py --date YYYY-MM-DD --pack <实际JSON路径>
```

从 [独立日报研究](daily-research-workflow.md) 取得当期包。绑定选定事实与事件，按包内素材和用户补料验收。定向补所选新闻的非 X 事实、确切原帖的翻译和同帖原片、官方 Logo。连续进展首次交代起点，后续优先讲当天变化。真实编号和轮次重置以来源为准。归因简洁、具体。

## 文案与证据

- 从 [旁白技能](../skills/ai-news-narration-editor/SKILL.md)、[编辑质量契约](../skills/ai-news-video-production/references/editorial-quality-contract.md) 和 [编辑参考](editorial-voice.md) 选相近长稿与实际用户偏好。核验选题，运行 `verify_dbskill_lock.py`，实际执行 hook、AI 腔、流畅度和共鸣诊断，保存报告及输入输出哈希。按 [平台编排](daily-platform-playbook.md) 和 [标题](heya-title-style.md) 交完整旁白及两平台标题。
- 用 `review_narration.py` 审查，再用 `export_narration_draft.py` 导出 `script/旁白稿.md`，用 `--check` 核对。用户一次确认后连续制作。已有制作指令后收到完整改稿，按 [交稿规则](narration-handoff.md) 绑定真实授权与终稿。
- 配音前用 `discover_source_media.py` 检查选定来源附件，把实际发现、采用及舍弃理由登记到 `data/visual_story_plan.json`。按 [证据选择](evidence-selection-priority.md) 和 [视觉计划](visual-evidence-workflow.md) 匹配每个具体例子的图、原片、操作与时间段。讲操作优先真实演示，图表先看完整概览，再按旁白准备 [同源框选](source-focus-workflow.md)。翻译按 [原位译制](source-translation-overlay.md)，取材先做 [净素材检查](capture-cleanliness.md)。

## 配音、对齐与画面

- 按 [MiniMax 日报入口](minimax-daily-workflow.md) 运行终稿检查、`prepare_tts_chunks.py` 和 `minimax_synthesis.py --status`。检查真实 Audio 页，提交前用 `--prepare-submission`、`--commit-submit` 绑定整篇正文、网页读回和次数，再提交一次。合成后失败优先恢复同一次结果。手动音频按 `daily_minimax_tts.py` 导入，历史本地 Qwen 按当期参数和回执续作。
- 最终音频经过 `align_voiceover.py` 强制对齐后，做 [声音检查](voice-naturalness.md) 和 [短句检查](voice-short-phrases.md)。无法实际审听时，用 `review_voice_objective.py --not-listened --reason <实际原因>` 保留客观检查和真实记录。已知音频问题继续按受影响的输入和引擎定位。
- 用 `build_timeline.py` 和 `generate_captions.py` 生成真实时间轴与字幕。字幕直接取终稿。按 [新闻画面](daily-opening-and-evidence.md)、[原片和时间轴字段](daily-landscape-visuals.md)、[首张文字图与点击声](account-motion.md) 和 [关注片尾](follow-ending.md) 编排。换证据时，固定的信息区与章节保持连续。只改视觉时复用同稿同音频的对齐和音频 QA，重做对应的画面检查。

## 预览、渲染与交付

```powershell
# 可选的开头短预览
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD -Preview -PreviewFrames 120
# 正式渲染
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD
# 制作 AI 检查当前 MP4 并写入 qa/visual_review.json 后
powershell -ExecutionPolicy Bypass -File scripts/render_episode.ps1 -Date YYYY-MM-DD -Finalize
```

正式脚本在选择期次时执行预渲染检查，再运行 TypeScript、封面和 MP4。批量验证图像入口、框选和停稳阶段、手机视图及原片首中尾。对当前成片的观察和哈希写入真实 QA，再运行最终检查和打包。只改封面时可运行 `scripts/render_covers.ps1`，核对实际输出尺寸。 [封面排版](account-cover-family.md) · [交付尺寸](cover-platform-size.md) · [Remotion](remotion-plugin-operation.md)

续做已有期先检查 `output/latest-revision.json`（如有），按其当前 MP4、props、素材与 QA 继续。各项检查以真实文件、哈希和覆盖范围为准。
