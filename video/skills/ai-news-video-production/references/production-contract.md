日报上游按[每日选题发现](D:/CodexProject/video/references/daily-selection-discovery.md)执行。账号以云端 daily-v2/sources.json 为准，覆盖用户红勾账号、Unsloth、模型厂商和编程 Agent 的官方入口。上游核对快照时效与覆盖，展开重点原帖、引用和文章链接，并在 run-record 记录实际取舍。制作端按所选包验收事实和来源。

日报欢迎词开场与选题左右布局按[daily-opening-and-evidence.md](D:/CodexProject/video/references/daily-opening-and-evidence.md)：欢迎词画面自动列出实际01/02/03…选题概要，默认新闻开场不增加口播片头；选题默认左标题/短概要、右真实证据，分句换图不挪动概要。新期DAILY_PRESENTATION_POLICY_VERSION=2自动修正普通文字误设wide；完整宽表/图表或真实演示写明visualLayoutReason才用宽模式。证据重点按真实旁白锚点连接概览/完整局部框选放大，不用空白品牌卡、摘要大字替代原件。

# AI 日报生产契约（2026-10-03）

B站封面按 [cover-platform-size.md](D:/CodexProject/video/references/cover-platform-size.md)：新期deliveryProfile=bilibili-dual-v1，原生交付4:3的1280×960和16:9的1280×720两个文件，另保留1080×1440竖封面。4:3独立排版，不从16:9裁切；render_covers自动三张、实际PNG尺寸/最终打包一起核对。1280×960是项目导出选择，不冒称官方唯一规格；旧期未声明profile维持原输出，当前2026-10-14已修复，不批量重做。仅改封面复用音频/字幕/MP4，不让用户补裁。

制作顺序补齐：锁稿后的现有素材计划先检查所选来源媒体附件，使用 discover_source_media.py 的真实回执，sourceMediaReview 记录镜头选择。仅查本题来源，不扫描账号；同页查一次，失败有界，静态图表可直接保留完整静图。历史 Qwen 的音频卡点按 references/tts-local-recovery.md 修复受影响段，保留原英文和 seed。新期 MiniMax 的合成恢复按本契约的一次合成规则执行。口播/原片节目播放完后接 references/follow-ending.md 的3.6秒账号关注片尾，固定文案与用户指定鼠标点击＋原版确认声；原声音/字幕不改，完整节目时长含片尾。首图标注、热点图片入场与日报选题点击按 references/account-motion.md 执行。

后续制作以文案对应的原版视频、真实操作和具体结果为主，逐个展示作者作品与使用例子；讲生成的视频就优先播放该作者该作品原片。具体取材、逐例绑定、工具命令、实际对齐和有界恢复统一见 [visual-evidence-workflow.md](D:/CodexProject/video/references/visual-evidence-workflow.md)。图表概览完整静止，已选同源语义局部按 source-focus-workflow.md 连续放大一次后静止，字号按真实可读性判断；成功缓存复用，失败最多 1–3 条有依据路径，同条件不重试。只改视觉复用声音与对齐，不新增用户确认或视频配额。


本契约与项目脚本是唯一执行标准；用户新指令优先。详解通过项目 references 进入，不叠加旧条款。

新期保留英文 X 原件时，旁白之外还要有同段忠实中文呈现，优先真实翻译视图，其次按source-translation-overlay.md制作原位中文覆盖层；原件仍登记supplied-x-original，不用摘要冒充完整译文；可为已选原帖取得真实翻译视图定向打开，保留英文原件，不扩大新闻范围；原位中文覆盖层按source-translation-overlay.md执行，不另设用户确认。以包内真实原图为种子定向取得同帖同作品视频，按 creator-demo-workflow 的媒体获取例外执行。

## 项目与格式

唯一项目 `D:/CodexProject/video`，每期 `YYYY-MM-DD/`，根目录仅通用工程。新期 `VIDEO_LAYOUT_PROFILE="landscape-daily-v1"`、1920×1080、16:9、30fps、上限 150 秒；旧期未声明布局使用 portrait-legacy 的 1080×1920，不批量重写、不拉伸竖屏。版本来自明确配置，不靠日期猜。

`src/daily-layouts.json` 共用新期渲染／字幕／证据 QA 几何，旧 visual-layout 保留。content、时间轴、字幕和证据证明布局不一致就失败。交付 MP4、1280×960 B站4:3封面、1280×720 B站16:9封面、1080×1440 竖封面、完整旁白和发布文案。新封面按项目 references/account-cover-family.md 使用 account-series-v2：纯淡蓝、像素字体实际日期小于主标题且清楚，竖版置顶／横版在标题右侧；两行大字、短横分割线、下方只放 1–2 个相关厂商原始官方 Logo。竖版 Logo 上移80px，与紫底“AI 热点”共用版式；无品牌、概述、零散小字。像素字体本地固定版本，只改封面标识，不改视频标题／字幕字体。不能用话题图／图表或 ImageGen 代替 Logo，也不能放大小 favicon；旧封面分支保留。

## 研究与事实

用户已授权默认自动选题。2026-10-07 新日报独立于旧定时任务，按 daily-research-workflow 从新云端 daily-v2/issues/当天/ 取得包；缺包先取包，确实不可用可做一次非 X 原始报道补充，不重新扫描 X 名单，也不要求用户挑题/补截图。制作范围 `material-pack-only`：一次验收所选事实、归因、日期、条件和连续进展，独立包绑定 pack SHA256/eventIds/实际发现，同输入复用。只定向补已选新闻的非 X 证据、图标、原版演示和会改变文案的必要更新；不在每次过门禁前重复追更。上游账号缺口不转成制作端覆盖门禁；音频、字幕、事实和真实画面质量检查不删减。

上游研究已获用户授权有限读取可访问的 X 社区爆料，按 researchXPolicy=public-best-effort 和 daily-research-access 执行。制作端 xSourcePolicy=material-pack-only：不扫描 X 账号／回复，不重新截图或要求翻译；消费素材包中的用户原图、研究端真实原帖截图或相应非 X 原始报道。用户截图保留 user-x-screenshot／user-supplied-screenshot；研究截图保留 research-x-capture／research-supplied-screenshot、真实原帖 URL、runId、capture 时间、可见文字、原件哈希和派生关系。两者分别真实审查，不能互相冒充。watchlistReview=not-required/material-pack-only，不虚构已扫描账号。旧期 user-supplied-only 继续通过原路线；研究参考视频帧不能当本期原帖原件。

非 X 官网、文档、原始报道、原版视频正常核对。状态、生效日期、币种／计费单位、比较对象和范围准确；预告被正式进展覆盖要更新。传闻用“某人称／被曝／可能”句内归因；不把多个转载当独立来源，不反复通用“尚未官宣”。来源关系、原 URL、checkedAt 和状态保存在内部。

通常 3–5 条，安静日可 1–2 条，主新闻展开、快讯短讲、不均分秒数。普通用户和工程师今天直接受到影响的价格、额度、权限、可用性、工作流变化优先比较，再看企业或行业路线，不按厂商排名。

## 旁白与标题

新期不创建或填写发音别名表，英文品牌、产品名、型号按确认稿原词直接送入 TTS，不转成中文谐音或译名，不为英文/混合型号登记而卡门禁。日期和金额的现有规范读法保留。只有真实错读才定位受影响段修复；不预先改写全部英文。

读项目 editorial-voice、本技能 editorial-quality-contract、1–3 个类型适配长稿及 2–6 条相近用户偏好；参考只能约束机制，不是事实。V4 初稿前冻结核心动作、1–4 个口播事实、必要边界、受众常识和省略项；逐句写信息增量、受众价值和来源实际支持。

新期 FIXED_INTRO=""，第一句就是最强具体新闻，品牌日期只在画面。前 5 秒审查首句；兼容字段 frontFiveSecondReview.afterIntroSentence 在横屏填写 NARRATION_SENTENCES[0]，旧期仍填 [1]。片尾可以脚手架短句或留空；写了就与末句一致，不强迫旧口号。

用户在最终改稿中指定欢迎词时优先保留，以 USER_NARRATION_INTRO_OVERRIDE 绑定实际原稿引文、当前全文哈希和理由，并仍校验用户制作授权。此时 afterIntroSentence 填第一个新闻句 [1]，frontFiveSecondReview 如实写 userIntroOverride 和 userIntroTradeoff；欢迎词缺乏具体新闻钩子时 concreteHook/promiseMatch 可为 false，不伪填 true。例外只覆盖开场风格，不豁免事实、证据、声音或发布检查，文本改变后绑定失效。

单条讲“今天变了什么→理解所需细节／背景→具体影响或必要条件”，可按切口调整。不念核验过程、科普已知常识、反复免责或空泛升维。性能说强项／弱项／总体层级与用途，不逐项念分；有真实图时优先完整图表，主对比为同图热门旗舰。performanceFocus 和 comparisonReview 继续，没图需真实 fallback。

标题读项目 heya-title-style 及固定上游技能／brief，内部比较 1–5 个有用切口，AI 自动选定，交可直接使用的两平台标题，不交选择菜单。日报以主体＋动作并列，实体／动作／冲突前置，不强凑情绪词、身体反应、分句和最低字数。抖音 ≤30 字符、B 站 ≤60 字符；超长完整改写，不截断型号或不确定性。封面提炼同一主新闻，不堆全选题。

四项 dbskill 真实执行，锁文件先校验，完整报告落 data/dbskill，调用清单绑定实际输入／输出哈希与版本。用于找问题，不套统一悬念问答，不强行把无关日报新闻合成一个心理主题。

## 确认与声音

MiniMax日报执行三条：先实际打开/读取Audio目标页面（没有标签不等于无法操作）；只从最新已确认的终稿文件读取全文，填页后读回完整value核对；每期最多一次合成，网页/API/手动/局部补句/重试共用额度，会话或修订不重置。先用scripts/minimax_synthesis.py --status盘点已有结果；消费前用--prepare-submission和--commit-submit绑定终稿、网页全文和次数。失败/超时只恢复同一结果，不自动再生成、不新增试听确认。详细命令见 [minimax-daily-workflow.md](D:/CodexProject/video/references/minimax-daily-workflow.md)。


读项目 narration-handoff、production-flow。导出 script/旁白稿.md 并 --check，一次交完整稿和自动确定的标题，停下来等用户修改／确认文案。批准绑定真实用户指令、时间与终稿哈希；沉默、默认流程、自评都不是批准。用户改稿保留合并，不能被重新导出覆盖。

已有“开始制作”等实际指令后收到完整修改稿，直接进入后续制作，不要求再说一次批准口令。确定的官方日期、入口、范围修正展示后继续；用户明确暂不制作、必须改变其角度或需要用户选择的未解决事实冲突，才暂停相应步骤。

新期日报正式配音默认 MiniMax Audio，机器参数见 references/daily-tts-profile.json，
执行见 references/minimax-daily-workflow.md：speech-2.8-turbo、温暖闺蜜
Chinese (Mandarin)_Warm_Bestie、speed=1.2、vol=5、pitch=0。不做新试听；原有
完整文案一次确认后，内部连续完成正式声音、真实对齐、字幕、证据、封面、终检和交付。

prepare_tts_chunks.py 复用原有锁稿/编辑/来源检查，导出 input/minimax/ 的全文与交接。
能操作用户已登录的Audio浏览器时直接生成和官方无水印下载；其他环境自行维护登录。
没有浏览器能力或缺登录时检查一次、交准确手动说明，用户可自行生成并交原件，AI填
真实参数来源后 daily_minimax_tts.py 导入、继续制作。不能仅因不是Codex就放弃可用
浏览器，也不反复等登录、偷偷换付费API/HD/Qwen。Audio声贝与API余额不承诺互通。

生成端1.2与音量5明确记录，后期速度1.0、原停顿/气息保留，仅按实际响度做常数增益，
以已接受的约-19.8LUFS为基准、真峰值上限-1.5dBTP；不得再固定乘2.5或叠1.06倍速。
系统音色没有Qwen克隆参考/seed/测试音色激活，不能要求它通过旧克隆门禁。真实原件、
设置回执、文案和文件哈希、完整解码/削波、至少0.90的实际ASR、漏读/插句/复读和
真实句边界/逐句测量仍执行。听音不可用时诚实not-performed；缺陷/陈旧QA仍须修复。

历史 VOICE_SOURCE=faster-qwen3-tts-local-icl 的期次按 voice-naturalness.md 保留其
实际B版中文参考、准确逐字稿、完整ICL、原采样、固定seed380627与1.06倍速及身份/
连续性检查，不追溯改写历史音频与批准哈希，不把新默认复制给热点video-v2。

## 字幕和真实时间轴

字幕取确认稿逐字保留数字／标点，CAPTION_NUMERIC_STYLE=verbatim；TTS 读法独立，不用 ASR 文本替原文。最终后期音频强制对齐后生成 cue／字幕，不能按字数或固定秒数估时。除总相似度外仍拦四字以上疑似漏句、插句与连续复读。

caption_layout 按对应布局实际字体宽度，一行放下不拆两行，优先完整逗号分句，太长才拆，保护型号／数值单位，合并一两字／标点／过短尾卡。存 lines/fontSize/layoutVersion，横屏绑定 layoutProfile；渲染照此显示，不每卡淡入移动。逐字比对只忽略排版空白。

## 画面、截图和原版视频

细节见项目 daily-landscape-visuals。浅蓝点阵、左侧具体标题＋1–2 个短信息块、右侧真实证据／演示、底部稳定字幕。完整宽图／演示可 evidence-wide；同 sceneKey 不重播信息块，证据切换不重播背景、标题和导航。场景数与画面持时按理解需要，不设半秒闪图或固定切换次数。

图片同槽位切换使用固定整卡轻移淡化：36px、最长 360ms，短镜头最多占连续图片时长 18%，不延长真实时间轴。源图保留完整像素与画布安全边距，同图跨句不重复，几何变更不平移旧槽位；视频不冻结为退出层、不重播。首证据立即显示，字幕不参与滑移。取消证据卡顶部装饰短线；点阵 12px/s 上移和淡蓝光晕慢漂移只由通用配置控制。动效绑定旧图来源、资产、前 cue、时间边界和配置哈希，变更后 rebuild timeline；当前 MP4 真实检查转场中间及停稳后的图边、文字和视频连续性，不新增用户确认。

每个事实章节至少有匹配真实证据，特定行／数值／按钮／原话对应具体 cue。证据只用真实网页、包内用户 X 原图／研究端原帖截图、PDF、官方图／原版视频／真实视频帧；禁止生成来源。记录来源 ID、事实角色、尺寸、capture provenance 和哈希。

图表／表格只能裁无关纯空白，完整保留标题、全部行列、比较对象、轴线刻度、图例、脚注和来源；chart_whitespace 保守检查，原件／坐标／哈希与无损像素 lineage 留档。文字图可选完整语义模块，保留必要身份、正文和时间上下文，不拼两条推文残片、不为日期裁窄条。读不清先清晰源／完整模块／宽模式，不删改变结论的图中元素或伪写可读。

关键字字号只作诊断，按真实手机画面检查可读性；evidence_quality 生成实际槽位和手机证明，横屏按 960×540 等效画布检查。原图完整性、原生清晰度、最终显示与手机可读性分别实看。证明绑定原图、目标字、布局和槽位，改一项旧报告失效，生成器不自动 passed。

所有英文证据尽量有中文呈现，包括包内用户／研究 X 图。优先真实原生中文／同页或原帖实际翻译视图；确实失败或渠道不可用，记录真实原因，先制作标“中文译制”的可编辑原位覆盖层；无法安全覆盖才在原图外显示忠实“原文中译”，不能仅配中文旁白。保留各自采集依据和英文原件，只定向打开已选原帖，不扩大新闻范围、原件不改写，允许可编辑原位中文译制层，禁止AI重画证据。同帖同作品原视频按 creator-demo-workflow 的种子媒体例外获取。focusMarks 坐标相对源图 0–1，绑定 sourceId／targetText／reason；透明指引不补字、不重排、不遮关键字。闭合形状完整可见，滚动时含描边安全边距完全进入槽位才显示。

原版片段 videoMedia 保存来源、SHA256、实际尺寸、trim、shotId。purpose=evidence 证明真实发布／产品演示；价格、引语、跑分保留可读静态图。purpose=context 仅相关过渡，不能满足 required 事实证明。默认静音叠本期旁白，不改片段速度或混入 TTS；连续句共享 shotId，源长足够，不自动循环／冻结凑秒数。daily_video_media 生成首中尾／手机证明，真实检查并绑定哈希。无需画面显示素材身份、“资料／伪证据”、sourceId 或 QA 标签。

## 发布与依赖复用

没有真实资产／来源／实际音频时间戳不能选择或渲染。render_episode.ps1 内选择步骤执行一次 pre-render，不另手动重复；项目 Remotion 与 Chrome 是运行时，插件只指导，不借示例升级依赖。新横屏 PNG 中间帧、CRF18 H.264 保持文字质量。

同一制作 AI 检查当前 MP4 和首中尾：标题、字幕、证据匹配、主体清晰／居中、裁切和标注；声音依当前音频绑定的客观 QA 或真实审听记录，不把无感知的播放说成已听。visual_review 绑定当前文件哈希，重渲染重看。随后 -Finalize 检查打包，不能停在音频或要求新批准。短片不代替全片检查，不只换报告哈希。

仅画面修改不改旁白／TTS／对齐，重做受影响证明与当前 MP4 检查。换音频则声音报告、对齐、字幕时间和 cue 失效；同输入／同哈希／同覆盖的真实报告可复用，不只看 status。先修失败项及依赖，不反复全流程试错。

修改 Skill、契约、schema 后 sync_ai_news_skills.py --apply，再 doctor。旧期资产和交付物保持原样。

选题／归因／默认标题／固定动效按 `references/automatic-editorial-workflow.md` 执行。上游 AI 自动研究与排序，非官方披露、预告、预测参与同一价值比较；正文归因不反复免责。初稿交全文与自动确定的两平台标题，只等用户修改／确认文案，不再让用户选择样式。新期选题／标题／动效版本与脚手架一致。

## 2026-10-12：当前画面与短句修复规则

按项目 references/source-focus-workflow.md 执行真实同源全图→语义局部的鼠标框选后连续放大与420ms固定大小揭幕入场，计划由时间轴自动生成；表格/图表保留完整概览，局部保留比较对象/型号/单位/条件，停稳后阅读。按 references/selected-original-post-workflow.md 为已选新闻补确切原帖及同帖附件，替代摘要大字卡；已登记URL一次定向读取、失败一次有据回退、不扫账号，不伪装用户/研究截图，不加审批。 日报B站封面按cover-platform-size.md原生交付4:3的1280×960及16:9的1280×720，另保留竖封面，旧期仅兼容原尺寸。短句起声/收尾和气息按 references/voice-short-phrases.md：新期breath-preserving-v1保留正常停顿及低音量尾音，只缩确实安静的超长间隔；实际活动raw源比较，原始声已生硬则局部标点/语义上下文修复，不能只整体加速。 仍只有完整文案一次用户确认，内部复用合格声音/对齐和缓存；不把ASR、抽帧或完整解码称为审听/完整主观观看。

当前执行 [evidence-selection-priority.md](D:/CodexProject/video/references/evidence-selection-priority.md) 的素材优先级及中文证据v2；此规则覆盖旧英文X只由旁白/要点解释的例外。首图420ms固定大小揭幕；同源局部鼠标按住框选后顺滑放大，实际自动入片并检查。
## 2026-10-21：净素材与系列片尾

入库先执行 [capture-cleanliness.md](D:/CodexProject/video/references/capture-cleanliness.md)：检查并裁掉手机状态栏、底部手势条和无关编辑 UI，保留真实证据上下文。裁切先于翻译/框选坐标；视频实看首中尾，不能用一处干净截图证明全片。

关注片尾按 [follow-ending.md](D:/CodexProject/video/references/follow-ending.md)：淡蓝流动波纹＋深海蓝关注卡；延续正片绝对帧时钟，不重置波纹。正片和片尾使用同一个系列背景组件。头像、点击→确认→收起、已批准声音和 3.6 秒独立片尾保留。本次优化只更新模板/工作流，不重抽配音、不覆盖已交付成片。

清理只用 scripts/clean_production_cache.ps1，默认盘点，-Apply 才删除已列出的可重建缓存；必要依赖、原件、稿件、配音、对齐、质量回执与成片始终保留。
