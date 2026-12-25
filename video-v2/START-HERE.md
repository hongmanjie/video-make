# video-v2 制作入口

新题只使用本期完整期号内的工作文件与共享材料。禁止默认翻阅、复制其他期的脚本、审核、选材或交付记录当模板。查结构用脚手架与[本期审查指南](references/episode-review.md)。用户明确指定跨期复盘时按指定范围查看。配音对齐后、成片渲染后运行 `pnpm review:prepare --date 完整期号`。用本次会话的媒体输入工具（如反重力 read_file）分别试读当前 MP3 和 MP4。能听就听全轨并逐项复听，能连续看就看完整成片。两种能力独立核实，交付时按实际范围说明。

从 [项目规则](AGENTS.md) 和 [制作流程](references/production-flow.md) 开始。新建用正式脚手架，已有期先用 `pnpm production:status --date YYYY-MM-DD --summary` 查真实进度，同日多期传完整期号。

- [旁白编辑](skills/ai-topic-narration-editor/SKILL.md) · [配音导演稿](references/tts-direction.md)
- [给图和文案后的手机剪辑步骤](references/phone-editing.md) · [取材与入库](references/topic-visual-production.md) · [逐图构图与审看](references/editorial-image-workflow.md) · [素材与动效](references/README.md)
- [预览、渲染与交付](references/production-flow.md#预览渲染与交付) · [续跑与恢复](references/execution-and-recovery.md)
