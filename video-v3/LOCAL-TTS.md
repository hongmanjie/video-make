# 当前本地配音入口

<!-- voxcpm2-profile-20261031 -->
> 当前正式配音固定 **VoxCPM2 2B**，共享环境 `D:/CodexProject/tools/voxcpm2`。官方默认采样 CFG=2.0、10步，沿用已试听 seed42；模型 BF16、AudioVAE FP32，原文完整语义句组，原参考音色不变。本项目只加官方原生指令“语速快一些”，目标约 1.2x，**不保证精确倍率**；后期固定1.0x。不使用 speed_factor、不插字母逗号/中文谐音、不剪接词内静音。制作AI继续原项目入口，保留锁稿、身份、真实对齐及发布检查。此段与 references/tts-reading-policy.md 为当前配置；下文旧引擎/数值倍速描述仅供历史兼容，不用于新生成。
<!-- /voxcpm2-profile-20261031 -->

共享环境：[VoxCPM2 部署记录](D:/CodexProject/tools/voxcpm2/DEPLOYMENT.md)。详细固定参数、语速限制、恢复与历史兼容见 [tts-reading-policy.md](references/tts-reading-policy.md)。

| 项目 | 原生指令 | 节奏目标（近似） | 后期速度 |
| --- | --- | --- | --- |
| video-v2 | 稍快一点 | 约 1.15x | 1.0x |
| video-v3 | 语速快一些 | 约 1.2x | 1.0x |
| video-v4 | 语速略快一点 | 约 1.1x | 1.0x |
| wechat-video | 语速略微快一点 | 约 1.06x | 1.0x |

制作AI继续使用本项目原命令；新生成器、解释器、配置与医生检查已接入项目运行时。保留各项目原参考音色、既有响度规则、锁稿、声纹、真实对齐与发布检查。旧期不批量重做。

WebUI 启动：`D:/CodexProject/tools/voxcpm2/start-webui.ps1`，地址 http://127.0.0.1:9873。所有项目共用 GPU 排队，生成结束释放模型。speakerEvaluationPython 当前仍是独立评估用途，不能据此判断TTS仍用旧模型；17MB声纹编码器和Whisper是检查/对齐工具，不删除。
