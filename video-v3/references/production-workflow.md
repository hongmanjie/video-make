<!-- voxcpm2-profile-20261031 -->
> 当前正式配音固定 **VoxCPM2 2B**，共享环境 `D:/CodexProject/tools/voxcpm2`。官方默认采样 CFG=2.0、10步，沿用已试听 seed42；模型 BF16、AudioVAE FP32，原文完整语义句组，原参考音色不变。本项目只加官方原生指令“语速快一些”，目标约 1.2x，**不保证精确倍率**；后期固定1.0x。不使用 speed_factor、不插字母逗号/中文谐音、不剪接词内静音。制作AI继续原项目入口，保留锁稿、身份、真实对齐及发布检查。此段与 references/tts-reading-policy.md 为当前配置；下文旧引擎/数值倍速描述仅供历史兼容，不用于新生成。
<!-- /voxcpm2-profile-20261031 -->

<!-- current-local-tts-20261028 -->
> 当前本地配音（2026-10-28，用户已选）：共享 GPT-SoVITS v5turbo，FP16、4步、CFG=0、固定 seed451830；保留本项目原参考音色与成品语速 1.2x。采用参考音频和准确提示文本生成语气，关闭旧 Index/QwenEmotion 附加分类。音频原速生成，后期只变速一次。入口与恢复见 [LOCAL-TTS.md](D:/CodexProject/video-v3/LOCAL-TTS.md)。旧 Index/Qwen 生成环境退役；独立17MB声纹评估组件与Whisper对齐保留。已交付历史期继续读取其真实旧回执，不改历史声音、成片和批准记录。新音频继续执行原有身份、完整性、对齐和发布检查，不把自动评分称为主观审听。
<!-- /current-local-tts-20261028 -->

# 制作流程

1. **研究指定仓库。** 确认 owner/repo、版本或 commit、README、实际实现和演示入口；保存真实来源、原件及哈希。开场采用清晰的真实 README 标题与作用说明，优先官方中文；按用户构图可英文标题页接中文介绍页，分别绑定原件。先看最大推进后的清晰度，别继续用低清仓库头裁图硬放大。需要重截时记录真实 URL、文件尺寸、SHA 和方式；工具明确阻断则有界恢复，不绕过限制或伪造 UI，不新增用户审图卡点。
2. **先去 X 找可核验案例。** 用项目名/仓库名与具体用途检索原作者原帖，核对项目关系，再取帖子媒体或作者所链官网/GitHub 成果；每个例子配对应原片或真实操作。没有可展示成果时 scenes 不写 example，直接进入 mechanism，不为固定三段凑假例子。基础设施项目根据实际内容决定是否演示。
3. **写稿与动画一起设计。** 固定开头“Github开源项目推荐，{name}——{tagline}，这是一个{openingDescription}的开源项目。”；作用说明写 project.openingDescription。可拆成 intro 标题页和 intro-description 介绍页，两张 type 均为 intro，完整开头按所有 intro 旁白拼接核对，不把第二张当案例。REA 依用户指定说法，正文仍说明实际工具条件。先读 motion-system.md，全片顶部固定为项目名/作用两行艺术字、真实媒体和正常字幕。开场 media.readmeIntro/readme-text-drag-v1 绑定真实源路径/SHA/尺寸、cameraBounds、side 与 selections：先整页入场，再相机主动推进并侧转，停稳后鼠标横拉选择原文，蓝底白字留在原位。第二张介绍页换另一侧旋转，再选对应介绍。cameraStartMs/cameraDurationMs 与 selections 的拖选时序独立，先推进后拖选；绝不套旧 repoSpotlight 名字条抬起或普通图表框选后放大。每个项目按实际图测量，不复制样板 ROI。图片自动向上覆盖、其他 annotations/focus 独立保留；外层使用浅绿字符扩散背景，规范见 motion-system.md。
4. **组织真实机制，再交完整初稿一次确认。** 有案例就先展示输入/操作/结果，随后按输入→关键处理→输出/条件解释机制。每个 scene、node、edge 写 sourceIds；mechanism 的 beat.visual 显式选 unpack/hub/dispatch/evidence/resolve，input/hub/output 绑定当前节点，items 绑定事实与来源，保持对象身份和因果连续，不把所有项目硬套 REA 流程。script/旁白稿.md 是完整当前稿，场景小标题不读出；project.json 是事实/画面计划。改稿后 prepare 重新绑定最新全文，真实确认后 lock 记录当前哈希；配音前拒绝旧稿，不额外请用户试听或审画面。模板文字不是用户批准。
5. **配音与字幕。** voice 读当前 B 版参考资产，固定 seed451830/完整 ICL/1.1×/增益 1.5，保留英文原词，不接 MiniMax 积分。成功分段按真实输入哈希缓存；实际失败只修受影响段的标点/语义，不换 seed 或无意义重抽。生成后解码并做最终音频真实对齐，连续 intro 各自绑定对应旁白时段，字幕沿用确认稿。客观检查不冒充主观审听。只改视觉就复用声音和对齐，本轮模板修订不调用 TTS。
6. **画面与原声独立。** 示例视频默认静音叠旁白，media.speed 只控制画面。确需独立原声片段时 scene.audioMode=source-only、narration 留空、media.audioMode=source-only；按真实 trim/speed 时长留槽，后续旁白和字幕整体顺延。画面加速不能自动加速人声，难听的 3× 语音应静音或另定独立声音处理。
7. **一批检查再导出。** render/preview 内部先批量导出 README 整体入场、相机推进/侧转、鼠标横拉中段/结束、原文蓝白选择停稳、第二张反向侧转/介绍选区，以及图片切换、其他框选、原理中段/停稳，再导出 MP4。inspect 调试可用 --scene 只查改动镜头；代码/资产/时间轴无变化且已检查时，不额外重复全量检查。实看高清原文、源坐标/蓝白字形对齐、相机先于拖选、手机指针可见、字符扩散在舞台外可见且不压过文字、实例对应、因果正确和完整比较信息。preview 是无配音模板，render 只接受确认稿＋真实对齐；封面同时给三种比例并量实际 PNG，不新增用户卡点。

## 目前的可用入口

- `scripts/run.ps1 doctor/create/prepare/lock/voice/build/validate/test`
- `node scripts/render.cjs inspect/preview/render/covers --episode 实际目录 [--format landscape]`
- 样板数据 `template/project.json`，可直接编辑的原理组件 `src/Mechanism.tsx`，封面 `src/Cover.tsx`。

## 边界与恢复

只改图/动画就复用原声音和真实对齐；仅封面改动复用 MP4。来源或动画变化仍重看受影响画面，缓存/模型成功不自动填视觉/声音 passed。相同失败条件只复查具体缺失一次，再走有根据替代；用户只在文案需要选择时决策。

本模板案例使用原作者公开原片，不称自己录制、运行或复现 REA。参考视频帧不进入 public。截图/UI 翻译优先真实内置翻译，确不可用再可编辑原位中译；中文官方 README 优先直接取用。表格/图表框选保留完整比较信息，不只剩漂亮数字。字段与命令以当前模板、类型和 --help 为准，不凭旧项目记忆猜参数。

全片顶部固定本期 project.name / —— project.tagline，解释文字留在动画内部；README 第一帧概览可见，再推进、横拉选择。原理使用深墨蓝舞台与有区分的物件、光路，按当前项目组合剖层、接通、任务流转、证据归档和结果分支，不硬套 REA；连线位于实体文字之后。外层字符扩散背景与内部不透明舞台保持分层；具体动作见 references/motion-system.md。

## 第二步：真实案例，先找再判断（2026-10-17）

案例展示的是“谁用本项目，对什么做了什么，最终看到了什么”。README 的功能图标、三联示意、工具静态面板不能代替使用成果。REA 有多个公开原片，必须优先查找真实案例；不能因为现有素材文件夹只有示意图就跳过。确实没有可展示成果的项目（例如部分 token 压缩基础设施），说明查找结果后可直接进入原理，不为固定三段凑图。

先在 X 检索“项目名/仓库名 + demo/use/case/showcase/具体功能”，追到原作者原帖；README/官网和社区合集用于核对背景、寻找作者线索与下载原件。优先顺序：原作者演示视频 → 官网真实动图 → 实际可操作录屏 → 成果图＋来源上下文 → 原帖截图。社区合集用于发现，不自动证明用了本项目；相关的 AI 逆向案例也可能没用 REA。核对原帖是否明确提及项目、画面实际展示的结果和未验证部分。找不到首个案例时换目标或素材形式，有界尝试具体路线，不同条件不空转。成功原件保存、复用，不反复下载。

一例一镜，原版演示或成果图片占主画面，配作者/来源和一句简短中文描述（谁＋做了什么＋结果），正常旁白字幕同步。全片顶部仍固定本期项目名/——作用，不添加案例序号、宣传标题。横屏可左侧短描述、右侧大媒体；竖屏短出处在上、大媒体在下，按实际源宽高保持比例，不挤成三个小图。`src/CaseStudy.tsx` 自动适配，scene.type=example 时填写 caseStudy：authorName、authorHandle、sourceUrl、description、可选 emphasis、attribution、evidenceSourceId、mediaRole。来源 URL 必须与 evidenceSourceId 对应，role 只用 demo-video/result-screenshot/interaction-recording，不用 illustration。媒体 imageWidth/imageHeight 同样适用于视频，由 prepare 实测；每段有真实 trimStartMs/trimEndMs/speed，不超原片、不靠尾帧凑时长。

描述只讲原帖与画面支持的内容；作者自述不升级成自己实测，分析画面不等于成功成品，屏幕图标变化不等于拍到了实物动作。英文原帖优先真实内置翻译；不可用时原位中译或清楚标明中文转述，不能拼造 X 认证、浏览量或作者原话。视频保留原始界面，关键操作用对应中文描述/字幕说明。原片默认静音配旁白，原声插播按既有 source-only 规则；参考博主视频只研究节奏，不冒充原作者素材。

在当期 input/case-research.json 简记查找路线、候选取舍、原帖、项目关联依据、可见结果、实际下载来源与选用范围；原件/尺寸/SHA 写 asset-provenance.json，不能把转载站写成官方。若仅取到社区托管副本如实记录获取地址。检索记录是制作 AI 内部恢复资料，不新增用户审图或逐案例审批。

本期 REA 样板：Chris 的语音输入工具（保留识别仍会漏字的局限）、爆裂队长 NEXT 的智能马桶控制面板、greco 的电视控制面板。都绑定作者原帖与 video.twimg.com 原版视频，非独立复现。空调片段因原帖未明确提 REA，不纳入本期；旧 rea-showcases.png 三联示意不再当案例。
取范围前实看最终取得的原文件连续帧，托管副本与原片可能有不同的起点和等待段。优先成品操作与可见结果，避开连接等待、加载、无关片头；metadata 相同或下载成功不等于已经看对演示。
案例默认挑 2–3 个目标和结果有区别的代表例子，每个约一两句话，按照实际旁白时长截取原片。不要为了数量堆同一用途，也不要铺满全部原帖和重复描述；拿到足够的真实例子就结束素材搜寻，进入原理制作。

原版视频必须保留。若 VFR、长 GOP 或时间戳造成 Remotion 取帧超时，先对当前选中范围生成本地剪辑缓存：原分辨率、CFR 30fps、H.264/yuv420p、较短 GOP、faststart，按原声策略处理声音；记录原件 SHA/取用范围/转换参数和缓存 SHA，场景绑定缓存的真实尺寸和0起点范围。先查出故障再处理，不要无理由重复转码；成功缓存复用。模板的三个 *-edit.mp4 已记录对应原片。

案例出处、作者、中文描述和真实媒体必须在同一张独立浅色圆角背景卡中；竖屏为卡内上文下图/视频，横屏为卡内左文右图/视频。字符扩散背景只留在卡片外，不把来源文字直接铺在绿底上；卡片内部仍保持真实媒体比例和完整信息。
案例卡单独调试可用 node scripts/render.cjs preview --episode template --cases；保留完整时间轴的绝对帧，只导出案例范围，不重新合成声音。完整预览仍用普通 preview。

## X 案例署名与正文（2026-10-17）

第二步每期都先去 X 查找案例：项目名、owner/repo、作者账号加 demo/use/case、showcase 或具体用途关键词。找到转载时回到原作者原帖，核对明确提及项目、真实成果与局限；从帖子媒体或作者所链官网/GitHub 取得原视频/成果图。复用已有来源与成功缓存。选够 2–3 个有区别的案例就停止扩搜；没有可信 X 案例写明实际检索和原因后进入原理，不因为画面空缺而编造来源。

caseStudy.sourceUrl 填 https://x.com/账号/status/帖子数字ID；authorName 是原作者显示名，authorHandle 只填账号本身、不带 @，不要把它翻译或改读成别名。原始 author.name/screen_name、oEmbed 与 URL 交叉核对，id 不截短、不省略、不自动换成其他账号。creator 仅是历史资料，不再被画面解析为作者。prepare 在渲染前检查来源域名/原帖路径、账号与 URL 一致、作者字段齐全，防止错署名或给非 X 来源贴 X 标志。

统一暖白卡内只用一行“官方黑色 X 标志　作者名　@账号”。标志保留原矢量形状，作者为深灰 Noto，账号为单独加载的 V3 Handle（本地 Georgia Italic，英文衬线斜体）。这里是本栏目设计，不声称 X 的账号默认使用楷体。中文描述为石墨灰 #27313A，caseStudy.emphasis 可写最多两处描述中实际存在的短语，使用深青强调；不通篇深绿、不整句多色、不自行增加结论。原片内的字幕/UI 保持原件。

正文、署名和媒体共用同一张暖白圆角卡。横屏左说明右媒体，竖屏上说明下媒体；顶部项目标题不变。头部依据实际加载的两套字体测量整行，作者/账号共同适配，不把 @id 单独压成小字或硬换行。检查最长中文作者名、英文账号、手机可读性、基线、卡片边距、正文末行孤字、文字与媒体是否重叠；描述过长先精简完整意思，媒体保持比例与关键语义。必要时给署名留更宽空间，不能靠删账号字符解决。

官方标志：assets/branding/x-logo.svg，来源 X 品牌素材包；账号字体 fonts/Georgia-Italic.ttf。这两项必须随当期 public/ 与根 public/ 一起可用，保证 Codex/WorkBuddy/其他制作 AI 渲染一致。实际取用地址、原件和 SHA 写入 asset-provenance.json；字体、媒体已成功加载就复用缓存。本轮样板只更新视觉，不合成声音、不改变确认稿和语音参数。
## 2026-10-21：开始前先检查素材角色和边框

入库先执行 [capture-cleanliness.md](D:/CodexProject/video-v3/references/capture-cleanliness.md)：检查并裁掉手机状态栏、底部手势条和无关编辑 UI，保留真实证据上下文。裁切先于翻译/框选坐标；视频实看首中尾，不能用一处干净截图证明全片。

关注片尾按 [follow-ending.md](D:/CodexProject/video-v3/references/follow-ending.md)：浅绿流动波纹＋深青绿关注卡；延续正片绝对帧时钟，不重置波纹。正片和片尾使用同一个系列背景组件。头像、点击→确认→收起、已批准声音和 3.6 秒独立片尾保留。片尾由 prepare/build 自动追加，不靠制作 AI 手填，不新增 TTS 或用户卡点。

清理只用 scripts/clean_production_cache.ps1，默认盘点，-Apply 才删除已列出的可重建缓存；必要依赖、原件、稿件、配音、对齐、质量回执与成片始终保留。
