# 当前配音：VoxCPM2 官方原生方案

2026-10-31 用户采用已试听的 VoxCPM2，并确认采用官方原生语速指令。当前项目为 `video-v3`。

- 唯一共享环境：`D:/CodexProject/tools/voxcpm2`；统一读取 `production/config.json` 和项目 runtime.paths.json / tts.config.json。
- 模型：官方 VoxCPM2 2B；源码固定 cce58a5b59303c9bd63d12f23afe6a49a4a80c59，权重固定 32279effe8c19989596f05d353d1447f51d9e915，官方源码未修改。
- 采用官方默认采样 CFG 2.0、10 steps，seed42 与已采纳试听一致；normalize=False、denoise=False、load_denoiser=False。其余生成默认值保留，包括官方内部 badcase retry；不自行扫描 seed。
- 精度：模型 BF16、AudioVAE 按官方 FP32。Windows 使用官方 optimize=False 路径；没有量化或第三方编译补丁。
- 克隆：原参考音色不变。有语速指令时采用官方“可控声音克隆”示例，仅传 reference_wav_path；准确转写仍作为来源记录保留，不混入 prompt_wav_path/prompt_text 续写接口，避免把控制指令念成正文。无指令的原速历史试听采用官方 ultimate cloning，两条路径不能混用。参考原件/声纹编码器/历史试听不改。
- 本项目只在实际模型输入开头加 `(语速快一些)`。这属于官方控制指令，不是口播正文，不写进字幕。目标约 1.2x，仅为节奏意图，不是可验证的固定倍率；不能宣称数值模型内1.15x已实现。
- 公开 generate API 没有数值 speed_factor。全部项目后期1.0x；禁止 FFmpeg atempo、重采样变调或剪接停顿来补足目标倍率。
- 中英混合正文和数字保留终稿原词，使用模型原生多语种前端；不做汉字别名/谐音、不插 AI/GPT 字母间逗号、不拆词单独生成。每个完整语义句组一次生成，既有完整句/段分组和局部恢复入口保留。
- 继续原项目制作命令。代码统一绑定新生成器；`voxcpm2-generation.json` 记录原稿哈希、真实模型输入、指令、模型快照、参数、参考音频、请求seed/官方实际seed、时长、显存和输出哈希。
- 匹配签名的成功原始音频直接复用；损坏/变更的组才重生成。不同引擎/指令不可冒充可复用。换声后必须重新真实对齐，不能复用旧时间戳或篡改批准哈希。
- 历史已交付音频、字幕、成片和旧参数保留；显式重新生成时才激活本配置。旧 QA 按原声明兼容，不批量改写期次。
- 保留已有身份、内容完整性、连续性、解码与发布检查。ASR、解码和哈希检查不等同主观审听，不自动宣称自然度/音色相似度合格。

| 项目 | 官方原生语速指令 | 节奏目标（非精确倍率） | 后期速度 |
| --- | --- | --- | --- |
| video-v2 | 稍快一点 | 约 1.15x | 1.0x |
| video-v3 | 语速快一些 | 约 1.2x | 1.0x |
| video-v4 | 语速略快一点 | 约 1.1x | 1.0x |
| wechat-video | 语速略微快一点 | 约 1.06x | 1.0x |

WebUI：`D:/CodexProject/tools/voxcpm2/start-webui.ps1`，本机地址 http://127.0.0.1:9873。界面调用同一生成器、参数与共享GPU队列，请求完成释放模型。环境检查使用 runtime 绑定的 production/doctor.py，--full 只读校验完整模型哈希。
