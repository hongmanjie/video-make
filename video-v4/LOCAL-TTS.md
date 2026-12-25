# 本地教学配音

新建期默认使用**龙橙 v3.1 修复原版**。`lesson.json` 固定写入 `voiceRoute=voxcpm2-local` 和 `voiceProfile=references/voice-profile-longcheng-v31-fixed-107.json`。只用已处理好的 1.07× 参考音，成音保持 1.0×，不另加语速指令，不访问网关。已有期保留原配置，用户提供的成音优先。

先执行 `voice --episode 完整期号 --dry-run`，确认新期显示 `longcheng-v31-fixed-107-local`。合成后核对 `input/tts_chunks.json` 和 `data/voice-source.json`，复听接缝、专名和数字。

[龙橙参考音](references/voice/longcheng-v31-fixed-107/reference.wav) 与 [逐字稿](references/voice/longcheng-v31-fixed-107/reference-transcript.txt) 共用同一份修复原版。详细参数、读法与切回旧男声的方法见 [配音策略](references/tts-reading-policy.md)。

共享环境见 [VoxCPM2 部署记录](D:/CodexProject/tools/voxcpm2/DEPLOYMENT.md)。

WebUI 启动：`D:/CodexProject/tools/voxcpm2/start-webui.ps1`，地址 http://127.0.0.1:9873。所有项目共用 GPU 排队，生成结束释放模型。speakerEvaluationPython 当前仍是独立评估用途，不能据此判断TTS仍用旧模型；17MB声纹编码器和Whisper是检查/对齐工具，不删除。
