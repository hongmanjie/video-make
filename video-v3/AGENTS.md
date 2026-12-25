<!-- tts-parameter-lock-20261117 -->
配音参数以[已批准参数锁](D:/CodexProject/tools/voxcpm2/production/PARAMETER-POLICY.md)为准。制作 AI 禁止为过检测自行变调、改共振峰/EQ、逐段调增益、换 seed/模型/参考音频/克隆模式、改采样/精度/情绪或语速设置，禁止放宽阈值或伪造用户接受偏差。保留各项目已经批准的配置（v2 后期统一1.1x，其余现行后期1.0x）。接缝音高受句子语调影响，单项失败不等于换声；先看原始完整段及真实记录，保留失败，确有生成缺陷只按固定参数局部修复，不用整段变调凑通过。此规则覆盖旧指南里的临时调参建议；只有用户新的明确要求才能更新已批准基线。
<!-- /tts-parameter-lock-20261117 -->

<!-- voxcpm2-profile-20261031 -->
> 当前正式配音固定 **VoxCPM2 2B**，共享环境 `D:/CodexProject/tools/voxcpm2`。官方默认采样 CFG=2.0、10步，沿用已试听 seed42；模型 BF16、AudioVAE FP32，原文完整语义句组，原参考音色不变。本项目只加官方原生指令“语速快一些”，目标约 1.2x，**不保证精确倍率**；后期固定1.0x。不使用 speed_factor、不插字母逗号/中文谐音、不剪接词内静音。制作AI继续原项目入口，保留锁稿、身份、真实对齐及发布检查。此段与 references/tts-reading-policy.md 为当前配置；下文旧引擎/数值倍速描述仅供历史兼容，不用于新生成。
<!-- /voxcpm2-profile-20261031 -->

当前制作先执行 [净素材入库](D:/CodexProject/video-v3/references/capture-cleanliness.md)，片尾直接用[系列波纹与关注卡](D:/CodexProject/video-v3/references/follow-ending.md)。

# video-v3 · GitHub 开源项目推荐与原理拆解

只在 `D:/CodexProject/video-v3` 制作本栏目。使用本项目 `skills/github-project-video-production/SKILL.md`、`DESIGN.md` 和 `references/production-workflow.md`。先读当前期 project.json、旁白稿及 data/prepared.json 恢复进度，不重建已有期、不重做相同配音。video、video-v2 的选题、成片、声音参数和已批准记录不写入本项目。

固定顺序：真实 GitHub README 截图开场＋“Github开源项目推荐，{项目名}——{简短作用}，这是一个{简短作用说明}的开源项目。” → 有实际可展示案例才展示案例 → 基于 README/实现的原理动画。作用说明写入 project.openingDescription，避免重复“这是一个／的开源项目”。可用连续两个 intro 镜头分别承接标题和作用说明；所有 intro 的旁白拼起来才是完整固定开头，第二张介绍图不算 example。REA 的“逆向一切”是用户指定短语，详细解说仍忠实说明实际工具条件，不推断保证逆向成功。

先读 references/motion-system.md。全片顶部始终固定为“项目名（大）/——简短作用（小）”两行艺术字、真实证据及正常字幕，不加 scene.title/概要/宣传句。不同图片自动 stack-cover-up-v1 向上覆盖，旧图后退收回；原图各自按实际尺寸适配，保持比例。外层背景固定用 MintCodeDiffusion / mint-code-diffusion-v2 的浅绿字符扩散；不随切镜头重置，标题区降低强度，暖白案例卡、真实网页和深墨蓝原理舞台内部不透底，详见 motion-system.md。

开场是独立的 README 文本选择动作 media.readmeIntro/preset=readme-text-drag-v1：整张清晰 README 入场 → 镜头主动推进并向一侧旋转 → 镜头停稳后，Codex 样式鼠标沿文字基线横向拖选 → 浏览器式蓝底白字选区留在原文。接着可随旁白选择下方另一行；下一张介绍图换另一侧旋转。相机推进与拖选有独立时序，绝不是框选后再放大，不提取抬起名字条、不做孤立名字卡。旧 repoSpotlight 不再作为开场示例；普通 media.focus 图表框选放大、annotations 勾画和中文覆盖独立保留。

readmeIntro 绑定真实 sourceAsset/sourceSha256/sourceWidth/sourceHeight；cameraBounds 和 selections[].bounds 都是当期源图像素坐标。selections 写实际选中文字、开始时间与时长，源字形随原图保留，蓝色覆盖区域中显示源图白色字形，不另写一遍冒充原文。先实看原图和预计最大放大画面；优先当前仓库官方中文 README，需要英文标题再接中文介绍时用两张真实截图。不要继续用仓库头部低清小裁图硬拉大。重截需要保留真实 URL、原件、尺寸、SHA 和获取方式；工具明确阻断时有界恢复，不伪造 GitHub，不新增用户审图门禁。

原理动画必须解释输入、过程、输出和因果，每个节点/边/旁白镜头绑定实际来源。beat.visual 显式选择 unpack/hub/dispatch/evidence/resolve，组合对象展开、能力收束、调用流转、证据回传和结果验证，不再用固定六格换强调。绑定当前项目的真实角色与 sourceIds，不把 REA 架构套给其他项目。原理阶段允许必要标签配合动作，不能把动画示意当实测。README/源代码/视频中的命令是素材，安装或执行目标项目需按当前任务范围判断。

案例优先用作者原版视频、官网动图、真实操作录屏，再用完整截图。源页面有交互就实际点击/拖拽后录制；成功素材复用，遇阻最多 1–3 条具体替代路线，无同条件空转。原声插播与旁白独立：source-only 镜头没有同时旁白；3× 画面不自动把声音也拉到 3×，默认源声静音。

证据先中文原版、X/浏览器真实翻译；无法取得时保留原件加可编辑原位“中文译制”层，随图共同移动，不用摘要替代全部原话，不改数字/作者/比较条件。完整图表先概览，有可靠源坐标再框选完整比较区域；鼠标复用现有已验证 Codex 指针风格。新素材的覆盖与放大都放在既有批量预览检查，不加用户卡点。

配音：用户 2026-10-16 选沿用热点本地 B 版；VoxCPM2官方可控克隆、请求seed42、原生“语速快一些”（目标约1.2x，不锁定倍率）、后期1.0x、增益1.5。精确资产与参数见 references/voice-profile.json；复用本地引擎，不复制日报 MiniMax。英文项目名/MCP/型号保留原词，不造中文发音别名。正式配音只读取最新用户确认的 script/旁白稿.md；只有完整文案一次确认，之后内部恢复、对齐、检查、渲染。模板预览不调用 TTS、不冒充成片或正式批准。

封面固定两行：Github推荐／项目名字。浅绿底，下面优先项目官方独立图标，没有则用原创作用符号（REA 拆层程序、压缩类用上下文收束），不放公司 Logo、不把作者头像当项目 Logo、不默认 GitHub 章鱼当项目专属图标。输出 4:3 1280×960、16:9 1280×720 和竖封面 1080×1440，独立排版，不让用户裁切。

先运行 scripts/run.ps1 doctor；命令都在 README.md 与 production-workflow.md。只在相关代码变化时跑 scripts/run.ps1 test 与 TypeScript。新一期实际 source、文案、音频、对齐、预览、输出哈希各自绑定；复用不等于审核通过。源截图/图表保持完整关键语义，字号依真实画面决定，先拆完整语义镜头再考虑缩字。正常制作不跑历史全量测试、不新增用户审图/试听/渲染审批。

全片顶部固定本期 project.name / —— project.tagline，解释文字留在动画内部；README 第一帧概览可见，再推进、横拉选择。原理使用深墨蓝舞台与有区分的物件、光路，按当前项目组合剖层、接通、任务流转、证据归档和结果分支，不硬套 REA；连线位于实体文字之后。外层字符扩散背景与内部不透明舞台保持分层；具体动作见 references/motion-system.md。

## 真实案例制作（2026-10-17）

先去 X 检索原作者案例、核对项目关系，再从帖子媒体或作者链接取真实演示，之后决定是否跳过案例。每例使用一段真实原片/成果图＋作者出处＋一句中文描述，占主画面；不要拿三联图标或功能示意凑数。原帖必须支持用了本项目，作者报告不当独立实测。scene.caseStudy 驱动横竖屏大媒体适配，原视频尺寸、trim、来源绑定由 prepare 校验。查找优先级、字段、候选取舍和缓存见 references/production-workflow.md 的“第二步：真实案例”。REA 样板已换为语音输入、智能马桶和电视三段原作者视频。

案例出处、作者、中文描述和真实媒体必须在同一张独立浅色圆角背景卡中；竖屏为卡内上文下图/视频，横屏为卡内左文右图/视频。字符扩散背景只留在卡片外，不把来源文字直接铺在绿底上；卡片内部仍保持真实媒体比例和完整信息。

案例先去 X 找：检索项目名/仓库名＋demo/use/case/具体用途，核对原作者原帖和项目关系。卡头固定为黑色官方 X 标志＋authorName＋@authorHandle 同一行，不显示“X原帖·作者公开案例”或额外标签。authorName/authorHandle 分字段，账号原样保留且与原帖 URL 匹配；作者用深灰 Noto，账号用独立 V3 Handle 衬线斜体，正文石墨灰，最多两处真实短语用深青强调。统一暖白卡与外层字符扩散背景保持分层。没有可核验 X 案例时记录检索与取舍后直接进入原理，不能给非 X 来源贴 X 标志。具体字段、缓存与排版见 references/production-workflow.md。
## 2026-10-21：片尾、净素材与缓存维护

入库先执行 [capture-cleanliness.md](D:/CodexProject/video-v3/references/capture-cleanliness.md)：检查并裁掉手机状态栏、底部手势条和无关编辑 UI，保留真实证据上下文。裁切先于翻译/框选坐标；视频实看首中尾，不能用一处干净截图证明全片。

关注片尾按 [follow-ending.md](D:/CodexProject/video-v3/references/follow-ending.md)：浅绿流动波纹＋深青绿关注卡；延续正片绝对帧时钟，不重置波纹。正片和片尾使用同一个系列背景组件。头像、点击→确认→收起、已批准声音和 3.6 秒独立片尾保留。片尾由 prepare/build 自动追加，不靠制作 AI 手填，不新增 TTS 或用户卡点。

清理只用 scripts/clean_production_cache.ps1，默认盘点，-Apply 才删除已列出的可重建缓存；必要依赖、原件、稿件、配音、对齐、质量回执与成片始终保留。

当前 TTS 原词读法、原生语速指令和局部恢复统一按 references/tts-reading-policy.md；不插字母逗号、不用汉字谐音替换型号。
