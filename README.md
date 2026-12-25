# CodexProject 目录与共享资源

四个视频项目的制作入口保持原样。模型和通用运行环境只保留根目录一套；位置表为 [shared-resources.json](shared-resources.json)。

| 位置 | 用途 |
| --- | --- |
| `models/VoxCPM2` | 本地 TTS 权重、AudioVAE、分词器与配置 |
| `models/speaker-encoder` | 声纹检测权重与配套加载代码，约 17 MB |
| `models/whisper` | 字幕识别用 faster-whisper small、medium，各一套 |
| `tools/voxcpm2` | 官方源码、共享 TTS Python 环境、参数锁、生成器和 WebUI |
| `tools/alignment-runtime` | 字幕识别依赖，供工作流 Python 使用 |
| `tools/media-runtime`、`tools/media-bin` | 媒体采集依赖与工具 |
| `tools/audio-analysis` | 语音诊断脚本 |
| `tools/daily-research`、`tools/cloud-x-collector`、`tools/codex-cloud-debug` | 共用取材工具 |
| `assets/video-series` | 日报与单热点共用的锁定标题资料、字体、头像和音效 |
| `.cache/gpu` | 共用 GPU 排队锁 |

`video`（日报）继续使用 MiniMax 网页/手动导入声音，只迁移它本地使用的识别、检测和取材工具。`video-v2`、`video-v3`、`video-v4` 与 `wechat-video` 使用共享 VoxCPM2，保留各项目已批准的音色和语速。模型大小、采样、参数锁没有因迁移改变。项目内的参考音色属于制作资产，保留在原项目。

系列共用文件在 D 盘采用 NTFS 硬链接，项目路径与文件哈希可继续用于原来的检查。同一共享文件更新会影响各链接路径，改文件前先确认涉及哪些制作项目。只服务单一项目的源码与参考资产继续从各项目维护。

## 检查与使用

继续使用各项目原有的 `voiceover:generate` / `tts:generate`、对齐及渲染命令。共享模型完整检查：

```powershell
& D:/CodexProject/tools/voxcpm2/.venv/Scripts/python.exe -B -X utf8 D:/CodexProject/tools/voxcpm2/production/doctor.py --full
```

打开共用 WebUI：

```powershell
& D:/CodexProject/tools/voxcpm2/start-webui.ps1
```

新增公共权重写入 `models`，新增公共工具写入 `tools`，随后更新位置表及使用它的项目配置。不要在每期 `input` 下下载第二套 Whisper，也不要在项目中再建 VoxCPM2 模型目录。

## 清理与迁移记录

预览缓存清理，确认列出的内容后加 `-Apply` 执行：

```powershell
& D:/CodexProject/tools/maintenance/clean_workspace_cache.ps1
```

2026-11-17 迁移直接移动资源；旧模型位置和过渡链接已移除。`.migrations/shared-resources-20261117` 只保存小型迁移证明、旧代码、检查结果和测试音频，不备份模型权重。历史音频及生成记录保持原样，由精确哈希证明允许迁移后的原始段复用，避免因路径变化重新合成。

完成记录见 [.migrations/shared-resources-20261117/STATUS.md](.migrations/shared-resources-20261117/STATUS.md)。
