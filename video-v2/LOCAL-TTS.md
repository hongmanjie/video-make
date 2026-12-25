# 当前本地配音入口

<!-- voxcpm2-profile-20261031 -->
> 新期默认使用**本地魔性 B 版**。锁稿后运行 `pnpm narration:directions --date 完整期号`，听返回的 `prompt`，保留自动生成的空指令计划。使用 Loyal AI 试听选定的 B 版语气参考，按自然段连读，短句合并。成音原速，按段留停顿。只在朗读层处理数字、单位和专名，试听时兼顾读音、重音与段间连贯性。不要加 Fish 标签，不访问网关，失败时查本地错误。已有期按各自配置续做。明确指定 Fish 时建期加 `--fish`，龙安欢沿用原网关优先方式。仅 Fish 使用 1.37× 和自然语言导演标签。 [配音导演稿](references/tts-direction.md)
<!-- /voxcpm2-profile-20261031 -->

## 模型、调用入口和音色

| 内容 | 位置 |
| --- | --- |
| 模型权重 | [VoxCPM2 模型目录](../models/VoxCPM2/) |
| 共享推理代码和参数 | [generate_chunks.py](../tools/voxcpm2/production/generate_chunks.py) · [config.json](../tools/voxcpm2/production/config.json) |
| 本项目生成入口和运行路径 | [generate_voiceover.ps1](scripts/generate_voiceover.ps1) · [runtime.paths.json](runtime.paths.json) |
| 龙安欢 | [参考 WAV](references/voice/longanhuan-20261203/reference.wav) · [转写](references/voice/longanhuan-20261203/reference-transcript.txt) |
| 魔性配音 | [参考 WAV](references/voice/magic-voice-20261204/reference.wav) · [转写](references/voice/magic-voice-20261204/reference-transcript.txt) |

音色名称和默认值由 [profiles.json](references/voice/profiles.json) 管理。共享 Python 环境和启动说明见 [VoxCPM2 部署记录](../tools/voxcpm2/DEPLOYMENT.md)。详细固定参数、语速限制、恢复与历史兼容见 [配音规则](references/tts-reading-policy.md)。

video-v2 网关使用当前 Windows 用户的 DPAPI 凭证，支持进程环境变量 `VIDEO_V2_XT_API_KEY` 覆盖。API 地址和加密凭证位置以运行路径表为准。

## 指定单期音色

建期不传参数使用本地魔性 B。指定龙安欢时建期传 `--voice longanhuan`。Fish 期内两种音色可通过显式的 `-Voice` 选择。本地 B 不随换音色请求转到公网。

```powershell
pnpm episode:create --date YYYY-MM-DD --voice magic-voice
pnpm voiceover:generate -Date YYYY-MM-DD -Voice magic-voice
```

音色选择作用于整期旁白。锁稿后先运行 `pnpm narration:directions --date YYYY-MM-DD` 并写导演稿。重新生成后按新音频复查声纹、连续性和字幕对齐。只修同一音色的某个语段时，用 `-ChunkId`。 [导演稿写法](references/tts-direction.md)

| 项目 | 原生指令 | 节奏目标（近似） | 后期速度 |
| --- | --- | --- | --- |
| video-v2 新期 | 魔性 B 双参考，CFG 1.78，10 步，seed 42 | 语气样本为原 A 样本的 0.906 倍速 | 原速，保留段内停顿 |
| video-v2 历史 B 版 | 稍快一点 | 本期已记录的目标 | 按本期回执 |
| video-v3 | 语速快一些 | 约 1.2x | 1.0x |
| video-v4 | 语速略快一点 | 约 1.1x | 1.0x |
| wechat-video | 语速略微快一点 | 约 1.06x | 1.0x |

制作AI继续使用本项目原命令；新生成器、解释器、配置与医生检查已接入项目运行时。按期次固定的 VOICE_ID 选择配音预设，使用该期的锁稿、响度、声纹、真实对齐和发布流程。

WebUI 启动：`D:/CodexProject/tools/voxcpm2/start-webui.ps1`，地址 http://127.0.0.1:9873。WebUI 试听使用模型原始语速，成片由项目统一定速。各项目共用 GPU 排队，生成结束释放模型。17 MB 声纹编码器用于说话人验证，Whisper 用于对齐。

2026-11-07 存储整理：v2/v3/v4 的声纹检查统一复用 VoxCPM2 的 Python，仍使用原来的独立17MB声纹权重和检查阈值，实测五项身份分数与旧环境完全一致。旧 GPT-SoVITS 的生成权重、Python环境与解释器已清理，其目录保留少量共享辅助代码、参考音频和历史源码/记录。small/medium Whisper 两种对齐模型保留，重复权重通过硬链接共用同一份字节，原路径继续可用。
