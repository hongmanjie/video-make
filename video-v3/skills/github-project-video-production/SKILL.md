---
name: github-project-video-production
description: 在 D:/CodexProject/video-v3 制作 GitHub 开源项目推荐与原理拆解视频，真实 README 文本选择开场，有真实使用例子才展示，再用源代码/README 支持的 Remotion 动画解释机制；浅绿字符扩散背景与用户选定的热点 B 版本地配音。
---

<!-- tts-parameter-lock-20261117 -->
配音参数以[已批准参数锁](D:/CodexProject/tools/voxcpm2/production/PARAMETER-POLICY.md)为准。制作 AI 禁止为过检测自行变调、改共振峰/EQ、逐段调增益、换 seed/模型/参考音频/克隆模式、改采样/精度/情绪或语速设置，禁止放宽阈值或伪造用户接受偏差。保留各项目已经批准的配置（v2 后期统一1.1x，其余现行后期1.0x）。接缝音高受句子语调影响，单项失败不等于换声；先看原始完整段及真实记录，保留失败，确有生成缺陷只按固定参数局部修复，不用整段变调凑通过。此规则覆盖旧指南里的临时调参建议；只有用户新的明确要求才能更新已批准基线。
<!-- /tts-parameter-lock-20261117 -->

<!-- voxcpm2-profile-20261031 -->
> 当前正式配音固定 **VoxCPM2 2B**，共享环境 `D:/CodexProject/tools/voxcpm2`。官方默认采样 CFG=2.0、10步，沿用已试听 seed42；模型 BF16、AudioVAE FP32，原文完整语义句组，原参考音色不变。本项目只加官方原生指令“语速快一些”，目标约 1.2x，**不保证精确倍率**；后期固定1.0x。不使用 speed_factor、不插字母逗号/中文谐音、不剪接词内静音。制作AI继续原项目入口，保留锁稿、身份、真实对齐及发布检查。此段与 references/tts-reading-policy.md 为当前配置；下文旧引擎/数值倍速描述仅供历史兼容，不用于新生成。
<!-- /voxcpm2-profile-20261031 -->

当前制作先执行 [净素材入库](D:/CodexProject/video-v3/references/capture-cleanliness.md)，片尾直接用[系列波纹与关注卡](D:/CodexProject/video-v3/references/follow-ending.md)。


唯一项目 `D:/CodexProject/video-v3`。先读项目 AGENTS.md、DESIGN.md 与 references/production-workflow.md；已有期先看 project.json、script/旁白稿.md、data/prepared.json 与输出记录恢复，不从头重复制作。

画面必读 references/motion-system.md。全片顶部始终固定为两行艺术字“项目名（大）/——作用（小）”、真实媒体和正常字幕，不加概要/案例标题。图片自动向上覆盖，旧图后退收回，第一帧 README 概览直接可见，各张按实际尺寸适配。外层默认 MintCodeDiffusion / mint-code-diffusion-v2 浅绿字符扩散，按全片绝对帧连续播放；标题区降低强度，暖白案例卡、真实网页和深墨蓝原理舞台内部不透底。详细规范统一见 motion-system.md，不逐镜重建背景。

2026-10-17 起开场默认 media.readmeIntro/preset=readme-text-drag-v1：真实清晰 README 整体入场→相机主动推进并侧转→停稳后 Codex 样式鼠标沿文字基线横拉→浏览器式蓝底白字留在原文。下一张介绍页换另一侧转向，再拖选对应介绍，可随旁白继续选择下方句子。源路径/SHA/尺寸、cameraBounds、selections 的原文与源像素 bounds 全部绑定当前截图；cameraStartMs/cameraDurationMs 与 selection.startMs/durationMs 独立，先推进再拖选。蓝白选区用真实源字形，不另写一遍冒充原文。禁止套旧 repoSpotlight 名字条抬起卡片、普通矩形框选后放大或细线圈名当新开场。普通 media.focus 图表框选、annotations 勾画、原位中译仍独立保留；视频不套图片转场，此次不迁移 video-v2。

先实看源图与预计最大放大效果。优先官方中文 README，用户指定英文标题页接中文介绍页时分别用真实截图；不要继续用低清仓库头小裁图硬拉大。图太小/模糊/位置不合适就尝试重截并记录实际 URL、原件、尺寸、SHA、方法；工具明确阻断就有界恢复，不绕过限制、不伪造 UI，不谎称重截成功，不新增用户审图门禁。参数直接参考当前 template/project.json，但每期重新测量 ROI。

固定口播“Github开源项目推荐，{name}——{tagline}，这是一个{openingDescription}的开源项目。”；project.openingDescription 只写简短作用说明。可拆两个连续 type=intro 镜头分别讲标题/用途，全部 intro 旁白拼起来校验完整开头，第二张不算 example。REA 的用户指定短语保留，后续说明实际支持范围与工具条件。接着有真实可展示案例才用对应原片/录屏/截图，没有就直接原理。最后 beat.visual 组合 unpack/hub/dispatch/evidence/resolve，表现对象展开、工具接通、任务/证据流动、结果验证，必要中文标签跟动作出现。所有角色、物件、场景绑定当前真实来源，不用固定六框图反复换强调，不把 REA 架构套给其他项目、不以动画冒充实测。

案例优先作者原版视频、官网动图、真实交互录屏，再完整截图。讲操作就实际操作并记录结果，失败有界回退，成功素材缓存复用。能翻译尽量用真实中文/内置翻译，不可用才原位中文译制；表格图表框选保留全部关键比较信息。封面固定“Github推荐／项目名字”，浅绿底，下方优先官方项目图标，没有则原创作用符号，不放公司 Logo。

完整旁白一次用户确认是唯一用户制作卡点。2026-10-16 用户选择热点本地 B 版：完整 ICL、seed451830、1.1×、增益 1.5，精确资产见 references/voice-profile.json。只读最新已确认稿，保留英文原词，不建发音别名表；合格分段复用，实际失败才局部修复。原声插播与旁白分开，画面加速不自动加速人声。

先 scripts/run.ps1 doctor；create 建期，prepare 绑定实际图与文案，lock 登记真实确认，voice 本地生成并真实对齐，inspect 批量看图，render 正式导出，covers 同时给 4:3/16:9/竖封面。preview 仅无声模板，不调用 TTS、不当正式批准；命令以 --help 为准。检查实际原文/鼠标/相机顺序、蓝白选择对齐、字符扩散的层次与横竖屏可读性。只改视觉复用声音与对齐，不加用户审批；本轮模板修订不合成声音。

全片顶部固定本期 project.name / —— project.tagline，解释文字留在动画内部；README 第一帧概览可见，再推进、横拉选择。原理使用深墨蓝舞台与有区分的物件、光路，按当前项目组合剖层、接通、任务流转、证据归档和结果分支，不硬套 REA；连线位于实体文字之后。外层字符扩散背景与内部不透明舞台保持分层；具体动作见 references/motion-system.md。

案例步骤必须先检索再决定是否跳过：一例一镜，原作者真实演示/成果大画面＋作者出处＋一句中文描述（谁用本项目做了什么、可见结果）。禁止三联图标、功能示意凑案例；相关逆向帖子未明确项目关系不得说用了本项目。先在 X 查项目名/仓库名+具体功能的原作者案例，再沿原帖取媒体或作者所链成果；原视频→官网动图→真实录屏→成果图→原帖截图。填写 scene.caseStudy 的 authorName/authorHandle/sourceUrl/description/emphasis/attribution/evidenceSourceId/mediaRole，prepare 实测视频尺寸，trim 不超原片。input/case-research.json 与 asset-provenance.json 留原帖、原片、依据、范围、候选取舍，成功素材复用。无可展示成果才跳过，不新增用户审批；详见 references/production-workflow.md 的“第二步：真实案例”。

案例出处、作者、中文描述和真实媒体必须在同一张独立浅色圆角背景卡中；竖屏为卡内上文下图/视频，横屏为卡内左文右图/视频。字符扩散背景只留在卡片外，不把来源文字直接铺在绿底上；卡片内部仍保持真实媒体比例和完整信息。

案例先去 X 找：检索项目名/仓库名＋demo/use/case/具体用途，核对原作者原帖和项目关系。卡头固定为黑色官方 X 标志＋authorName＋@authorHandle 同一行，不显示“X原帖·作者公开案例”或额外标签。authorName/authorHandle 分字段，账号原样保留且与原帖 URL 匹配；作者用深灰 Noto，账号用独立 V3 Handle 衬线斜体，正文石墨灰，最多两处真实短语用深青强调。统一暖白卡与外层字符扩散背景保持分层。没有可核验 X 案例时记录检索与取舍后直接进入原理，不能给非 X 来源贴 X 标志。具体字段、缓存与排版见 references/production-workflow.md。
## 2026-10-21：片尾、净素材与缓存维护

入库先执行 [capture-cleanliness.md](D:/CodexProject/video-v3/references/capture-cleanliness.md)：检查并裁掉手机状态栏、底部手势条和无关编辑 UI，保留真实证据上下文。裁切先于翻译/框选坐标；视频实看首中尾，不能用一处干净截图证明全片。

关注片尾按 [follow-ending.md](D:/CodexProject/video-v3/references/follow-ending.md)：浅绿流动波纹＋深青绿关注卡；延续正片绝对帧时钟，不重置波纹。正片和片尾使用同一个系列背景组件。头像、点击→确认→收起、已批准声音和 3.6 秒独立片尾保留。片尾由 prepare/build 自动追加，不靠制作 AI 手填，不新增 TTS 或用户卡点。

清理只用 scripts/clean_production_cache.ps1，默认盘点，-Apply 才删除已列出的可重建缓存；必要依赖、原件、稿件、配音、对齐、质量回执与成片始终保留。

当前 TTS 原词读法、原生语速指令和局部恢复统一按 references/tts-reading-policy.md；不插字母逗号、不用汉字谐音替换型号。
