# 教学旁白

新建期默认使用**龙橙 v3.1 修复原版**。`lesson.json` 固定写入 `voiceRoute=voxcpm2-local` 和 `voiceProfile=references/voice-profile-longcheng-v31-fixed-107.json`。只用已处理好的 1.07× 参考音，成音保持 1.0×，不另加语速指令，不访问网关。已有期保留原配置，用户提供的成音优先。

## 龙橙本地制作

- 制作前核对本期已确认的完整旁白。先执行 `voice --episode 完整期号 --dry-run`，确认新期显示 `longcheng-v31-fixed-107-local`。合成后核对 `input/tts_chunks.json` 和 `data/voice-source.json`，复听接缝、专名和数字。
- 参考音和续读音都用 `references/voice/longcheng-v31-fixed-107/reference.wav`，搭配同目录的 `reference-transcript.txt`。该文件已按 1.07× 保音高处理，源文件 `source-fixed.wav` 只供追溯。勿改用网克版或再次加速。
- 本地 VoxCPM2 使用 CFG 2、10 步、seed 42、BF16 模型和 FP32 AudioVAE，关闭降噪和文本归一化。无 Fish 标签，无额外语速指令。正式旁白按原速合并，执行响度处理。实际语速随正文变化。
- 每组尽量在完整句处结束，目标约 225 字，上限 305 字。需要分组可用 `voiceChunking.breakBeforeBeatIds`。Nginx 在朗读层使用 engine X，同组后面紧跟中文句时用逗号衔接，字幕、路径和原稿保持原样。
- 缓存放在当期 `input/local-longcheng/`，逐段校验文本、音频、模型参数与参考摘要。失败时先排查本地错误。换声后重新真实对齐，更新字幕和动画锚点。纯视觉修改沿用同稿合格声音。
- 若用户明确想换回之前的本地科普男声，保留 `voxcpm2-local`，仅把本期 `voiceProfile` 设为 `references/voice-profile-minimax-explainer-v2.json`。历史无显式配置的期次保持原逻辑。

## 旧期 Fish 配音

仅已选择 `fish-teaching-115` 的旧期按该期音色和网关配置继续。此前的 MiniMax 科普男声 v2 使用 1.08×，未指定音色的 Fish 期使用原温暖闺蜜设置。龙橙限本地使用。

- 复用 video-v2 的公网客户端和本地筛选工具。只在整篇授权后合成。prepare 写入 input/fish-plan.json，input/tts_chunks.json 供本地兜底。整期只用一条简短中文 fishDirection，默认像跟朋友讲清一件有趣的事。场景切换可以连续读，强制分段用 voiceChunking.breakBeforeBeatIds。完整句靠近 225 字分组，最多 305 字。
- 两条候选，有必要时试第三条。先检查本地 ASR、静音、复读和参考音，再按全片接缝选择，原速保留。查看 qa/fish-selection.json、qa/fish-gateway.jsonl 和 data/voice-source.json。逐个听接缝及关键词，转写可能混淆同音字。选择失败查看 issues，再运行 voice。实听仍有问题时在 lesson.json 设置 `"fishRetakes":{"tts-02":1}`，再次重抽递增该数字，其他组复用缓存。重新对齐后再编排动作。

## 旧期温暖闺蜜本地兼容配置

以下语速指令仅用于旧版温暖闺蜜本地配置。龙橙和清亮科普男声均无此指令。

- 唯一共享环境：`D:/CodexProject/tools/voxcpm2`；统一读取 `production/config.json` 和项目 runtime.paths.json / tts.config.json。
- 模型：官方 VoxCPM2 2B；源码固定 cce58a5b59303c9bd63d12f23afe6a49a4a80c59，权重固定 32279effe8c19989596f05d353d1447f51d9e915，官方源码未修改。
- 采用官方默认采样 CFG 2.0、10 steps，seed42 与已采纳试听一致；normalize=False、denoise=False、load_denoiser=False。其余生成默认值保留，包括官方内部 badcase retry；不自行扫描 seed。
- 精度：模型 BF16、AudioVAE 按官方 FP32。Windows 使用官方 optimize=False 路径；没有量化或第三方编译补丁。
- 克隆：原参考音色不变。有语速指令时采用官方“可控声音克隆”示例，仅传 reference_wav_path；准确转写仍作为来源记录保留，不混入 prompt_wav_path/prompt_text 续写接口，避免把控制指令念成正文。无指令的原速历史试听采用官方 ultimate cloning，两条路径不能混用。参考原件/声纹编码器/历史试听不改。
- 本项目只在实际模型输入开头加 `(语速略快一点)`。这属于官方控制指令，不是口播正文，不写进字幕。目标约 1.1x，仅为节奏意图，不是可验证的固定倍率；不能宣称数值模型内1.15x已实现。
- 公开 generate API 没有数值 speed_factor。全部项目后期1.0x；禁止 FFmpeg atempo、重采样变调或剪接停顿来补足目标倍率。
- 中英混合正文和数字保留终稿原词，使用模型原生多语种前端；不做汉字别名/谐音、不插 AI/GPT 字母间逗号、不拆词单独生成。每个完整语义句组一次生成，既有完整句/段分组和局部恢复入口保留。
- 继续原项目制作命令。代码统一绑定新生成器；`voxcpm2-generation.json` 记录原稿哈希、真实模型输入、指令、模型快照、参数、参考音频、请求seed/官方实际seed、时长、显存和输出哈希。
- 匹配签名的成功原始音频直接复用；损坏/变更的组才重生成。不同引擎/指令不可冒充可复用。换声后必须重新真实对齐，不能复用旧时间戳或篡改批准哈希。
- 历史已交付音频、字幕、成片和旧参数保留；显式重新生成时才激活本配置。旧 QA 按原声明兼容，不批量改写期次。
- 保留已有身份、内容完整性、连续性、解码与发布检查。ASR、解码和哈希检查不等同主观审听，不自动宣称自然度/音色相似度合格。

WebUI：`D:/CodexProject/tools/voxcpm2/start-webui.ps1`，本机地址 http://127.0.0.1:9873。界面调用同一生成器、参数与共享GPU队列，请求完成释放模型。环境检查使用 runtime 绑定的 production/doctor.py，--full 只读校验完整模型哈希。
