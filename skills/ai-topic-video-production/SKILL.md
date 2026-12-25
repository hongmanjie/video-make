---
name: ai-topic-video-production
description: 在 D:/CodexProject/video-v2 制作、修复或核验单个 AI 热点视频及其项目工作流，涵盖取材、锁稿、本地魔性 B 配音与可选 Fish 网关、证据剪辑、字幕、封面和交付。
---

# AI 单热点视频制作

新题只使用本期完整期号内的工作文件与共享材料。禁止默认翻阅、复制其他期的脚本、审核、选材或交付记录当模板。查结构用脚手架与[本期审查指南](D:/CodexProject/video-v2/references/episode-review.md)。用户明确指定跨期复盘时按指定范围查看。配音对齐后、成片渲染后运行 `pnpm review:prepare --date 完整期号`。用本次会话的媒体输入工具（如反重力 read_file）分别试读当前 MP3 和 MP4。能听就听全轨并逐项复听，能连续看就看完整成片。两种能力独立核实，交付时按实际范围说明。

从项目的 [统一入口](D:/CodexProject/video-v2/START-HERE.md)、[项目规则](D:/CodexProject/video-v2/AGENTS.md) 和 [制作流程](D:/CodexProject/video-v2/references/production-flow.md) 开工。续做传完整期号，先查询本期状态；按用户要求的范围复用已通过的文稿、声音、对齐或成片。

用户直接给出完整文案和图片时，以提供的文案为终稿。原样保存为本期 input/narration-user-final.txt，按自然句同步到 NARRATION_SENTENCES，保持 NARRATION_SOURCE 为 user-provided。只使用本期素材和共享制作资源，跳过起稿、写作技能评审与二次确认，不生成历史范文。

用户要求代写口播稿时使用 [旁白编辑技能](D:/CodexProject/video-v2/skills/ai-topic-narration-editor/SKILL.md)。涉及取景或改画面时阅读 [逐图构图与审看](D:/CodexProject/video-v2/references/editorial-image-workflow.md)，实际核对渲染与手机画面。配音、封面、失败恢复和交付按制作流程中的对应章节执行。

新期默认使用**本地魔性 B 版**。锁稿后运行 `pnpm narration:directions --date 完整期号`，听返回的 `prompt`，保留自动生成的空指令计划。使用 Loyal AI 试听选定的 B 版语气参考，按自然段连读，短句合并。成音原速，按段留停顿。只在朗读层处理数字、单位和专名，试听时兼顾读音、重音与段间连贯性。不要加 Fish 标签，不访问网关，失败时查本地错误。对照样本复听第一句、专名、数字、每组接缝和片尾，确认开场明亮、重音自然、音色稳定。发现错读或换声先查本期实际朗读输入，修复后重新对齐和复听。自动评分不能代替实听。已有期按各自配置续做。明确指定 Fish 时建期加 `--fish`，龙安欢沿用原网关优先方式。仅 Fish 使用 1.37× 和自然语言导演标签。 [配音导演稿](D:/CodexProject/video-v2/references/tts-direction.md)
