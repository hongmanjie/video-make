# 可选外部工具

这些工具用于借鉴方法或做第二意见，不自动覆盖本项目最终旁白。

- `shuorenhua`：中文优先的 AI 味清理 skill。适合先锁数字、日期、术语、责任关系，再清理套话。项目地址：<https://github.com/MrGeDiao/shuorenhua>
- `speech-adaptation`：把书面内容改成适合听的语言，强调信息前置、压缩无关背景和拆开过长从句。项目地址：<https://github.com/jwynia/agent-skills/tree/main/skills/general/communication/speech-adaptation>
- `voice-analysis`：从 5–10 条用户认可的样稿中提炼稳定声口，适合长期积累本项目自己的句长、转场和情绪规则。项目地址：<https://github.com/jwynia/agent-skills/tree/main/skills/general/writing/analysis/voice-analysis>
- `Promptfoo`：用于比较提示词和模型输出、建立回归用例；适合后续测试“角度是否抓人、事实是否保留、是否出现机械句式”。项目地址：<https://github.com/promptfoo/promptfoo>

不把 `ViralMint` 作为当前工程依赖。它是完整的趋势发现、剪辑、TTS、发布流水线，和本项目的事实证据/强制对齐/Remotion 契约重叠，而且采用 AGPL-3.0；需要完整社媒流水线时再单独评估。项目地址：<https://github.com/openclaw-easy/ViralMint>
