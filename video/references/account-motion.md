# 账号固定动效与点击声｜2026-10-11

这是用户强制的新期默认，使用已有目标坐标、质量审查和真实对齐，不增加用户确认或独立审批。`create_episode.py` 写 `ACCOUNT_MOTION_POLICY_VERSION=2` 和 `data/account_motion_policy.json`；标记使遗漏配置常量也不能跳过。历史成片不批量迁移。

## 首张文字证据必须标注

按实际播放顺序找第一张以文字为主的真实图片；开头是照片/视频时从后面的第一张文字图开始。该图本身必须有一次实际划入的下划线、透明高亮或框选，后面的重点图不能替代。全片只有真实演示/视觉图时不凑截图。`contentKind=text/mixed` 或未分类但 readability=text/mixed 按文字图处理；图表另按完整性规则，不能把文字帖误标 visual 来绕过。

热点继续调用 `evidence_presets.apply_evidence_preset`，绑定当前原图、sourceId、factId、targetText 和逐行实测源坐标；日报调用 `daily_text_preset.apply_daily_text_preset(cue, targets, reason)`，targets 是源图归一化 x/y/width/height/targetText，输出既有 focusMarks，下划线在文字下方划入。修改后清除旧标注审查，内部实看实际入片的中途和停稳帧，再填写既有 annotationReview / focusMarkReview。不能只填 effectPreset、放一个静态框、删标注过门禁或假填看过。

先完成来源媒体发现与首图目标，`prepare_tts_chunks` 提前报告具体缺少标注的图 ID/路径与修复函数，避免配音后才补。`build_timeline` 绑定原像素与目标签名，pre-render 对实际首图再次验证；框画完之后至少有700ms稳定阅读。时间不足就合并同源连续展示或简化标注，保持真实口播/字幕时间，不加无意义停顿。不重复跑同条件门禁。

## 热点第一张图片入场

热点新期首图按video-v2/references/topic-motion-and-speech.md使用460ms固定尺寸卡片收齐；旧mask-reveal-v4仅兼容旧期。日报不套用热点首图版本，仍使用本项目已有图片入场。入场不能替代首张文字图强调或同源框选放大；真实视频照常播放。

## 日报每个新选题点击声

时间轴在实际每个新 chapter 的第一条新闻 cue 生成一个 `uiSounds` 事件，使用用户视频1的第一次鼠标点击 `references/sounds/follow-click-first.wav`，约180ms、volume 0.6；开头静音已去除，原速度与音色保留；开始时刻就是该选题生效的帧。不在同章的每次换图/每句话重播，不给片尾算一次选题。`LandscapeDaily` 和历史竖版主入口均播放这些事件，静音检查模式不播声。不是等鼠标动画播完才开始新闻。

声音事件绑定实际资产SHA256、帧边界和章节；缺失/重复/错位均要求重建时间轴。配音源、音色、seed、对齐和声音身份QA保持不变。关注声见 [follow-ending.md](follow-ending.md)，不是给正文加背景音乐。

## 检查与恢复

新期保留现有一次文案确认。丢时间轴内部 rebuild，缺共享头像/声音用 provision 恢复；不要重新抽TTS或重对齐。首图、标注中途/停稳、真实选题切换、关注按下/确认/收起都进入实际检查帧与最终帧序列。提取帧不等于批准，实看后记具体观察。全片正式渲染前集中修好局部，复用未改变的源、声音与检查产物。

## 2026-10-12：同源局部连续放大

按[source-focus-workflow.md](source-focus-workflow.md)的五类目的选择。同源概览→完整局部使用pointer-select-focus-v2：靠近、按住框选、释放、连续放大合计最长950ms/目标镜头30%，随后停稳；文字画线/色带微推近与首图入场均不能替代它。退回概览用same-source-focus-v1，真实操作用原片/录屏。自动绑定精确源像素与裁切；在已有检查中实看按下、框成、放大中途、停稳和手机图，不增加门禁。