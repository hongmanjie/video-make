# Remotion 与 Codex 插件协作约定

本文件定义本项目中“Remotion 项目运行时”和“Codex Remotion 插件”的边界。它不是新的生产流程；本项目的 `AGENTS.md`、生产契约和脚本门禁仍是最终准则。

## 一句话分工

- 项目里的 `remotion`、`@remotion/cli`、`@remotion/media`、`@remotion/captions` 和 Chrome 是真正执行代码、预览和渲染 MP4 的运行时。
- Codex Remotion 插件是给制作 AI 使用的指导层，帮助它选择 Remotion API、写数据驱动组件、处理已有音频、字幕、Studio 和渲染命令。
- 插件不会替换 `node_modules`、不会因为 Skill 文档中的版本号自动升级项目，也不负责来源截图、TTS、音色克隆或发布门禁。

插件 Skill 可能按比项目更新的 Remotion 版本编写。不要把插件或 Skill 的版本号当作升级指令；需要新 API 时，先检查本项目实际安装版本，并把依赖升级作为单独的工程变更。所有 `remotion` 与 `@remotion/*` 包必须保持同一版本。

## 插件可以做什么

可以在需要时参考当前会话中的插件 Skills：

- `remotion:remotion-best-practices`：帧驱动动画和时间插值；
- `remotion:remotion-markup`：Remotion/React 组件组织；
- `remotion:remotion-interactivity`：可编辑交互元素；
- `remotion:remotion-captions`：字幕数据和字幕呈现；
- `remotion:remotion-studio`：Studio 预览；
- `remotion:remotion-render`：渲染命令和渲染排错。

插件可以帮助修改本项目代码，但任何通用建议都必须服从本项目的 JSON 数据源、新闻证据、当前布局 profile、音频对齐和 QA 规则。新日报横屏，历史竖屏按原配置保留。

## 插件不提供什么

Remotion 插件不自带中文 TTS、音色克隆、配音模型、配音后期或网页 TTS。Remotion 能够把已经存在的 WAV/MP3 放入时间轴、调节音量/裁切/速度，并在渲染时编码到视频；音频文件必须先由项目的配音流程生成。

Remotion 生态中的 Whisper/ElevenLabs 相关包主要用于把已有语音识别结果转换为字幕，不能替代本项目的 Qwen3-TTS 配音链。除非用户明确要求，不要为本项目新增这些包或切换配音服务。

## 本项目的正确调用顺序

1. 先完成事实核验、旁白审查和用户确认的终稿；
2. 使用本项目的本地 Qwen3-TTS 流程生成配音，并完成试听、身份/连续性检查和后期处理；
3. 用最终音频做强制对齐，再生成 `captions.json` 和 `cue.json`；
4. 让 Remotion 按本期 JSON 读取画面、已有配音和字幕；
5. 使用本项目的 `render_episode.ps1`、发布门禁和最终 QA。

日报项目的配音是本地 `upset-girl-icl`；普通工作流脚本使用 `scripts/run_python.ps1`，渲染使用 `scripts/render_episode.ps1`。不要因为插件示例出现 `npx remotion` 就绕过这些项目脚本。

## 版本检查

需要确认项目运行时版本时，从项目根目录执行：

```powershell
pnpm exec remotion versions
```

在 Windows 找不到可用系统 Python 时，使用：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/project_doctor.py
```
