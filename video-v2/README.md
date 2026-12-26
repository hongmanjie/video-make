# video-v2 · 单热点视频

在本目录把完整文案和原图交给制作 AI，使用 [入口说明](START-HERE.md) 和 [新期流程](references/production-flow.md)。每期工作目录为 episodes/完整期号，正式交付只取该期审核通过的 output 子目录。模型、配音、审核与缓存均在本地运行。

- [44 种动画参数](animations.json) 和 [分镜结构示例](example.json) 供制作 AI 选用。示例数字仅供演示。用户无需写配置。
- [标题与封面](references/heya-title-style.md) 分开配置片内标题、封面和平台文案。保留 88 px 横向边距、两款默认动态背景、B 版配音与固定增益混音。
- `pnpm project:doctor` 检查当前生产链，`pnpm workflow:check` 核对批准基线。旧根目录日期期按 [旧流程](references/legacy-production-flow.md) 续做，旧版 Remotion、历史选材工具与 `pnpm legacy:doctor` 保留供复现。

## 本机依赖

Git 只发布正式源码。原始头像、字体、品牌素材、音轨、配音参考、私有配置、模型、各期原件、审核与成片仍由本机保管。克隆源码后先恢复这些授权资源及工作区共享工具。runtime.example.json 为路径示意，不能覆盖现有 runtime.paths.json。新机需要 Windows、Node、pnpm、Chrome、PATH 上的 FFmpeg 和 ffprobe、本地 OCR、共享 VoxCPM2 / Whisper 和配套 Python。外部服务密钥不进仓库。

安装依赖用 `pnpm install --frozen-lockfile`，首次或变更背景后运行 `pnpm wallpaper:build`。本机还需 public/fonts、public/topic-marks、references/voice、shared 下的账号头像/片尾提示音/底乐及 fx 下的动作音效。新机恢复后按维护授权核对生产文件、同步技能与建立本机基线。日常制片不重建基线。

维护回归用 `pnpm lint`、`node make.cjs --test` 和 `pnpm motion:gallery`。后两项在隔离的 tests 中运行，使用生成的演示图。正式制作没有对测试目录、试制目录或其他期脚本的依赖。
