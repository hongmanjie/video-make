# video-v2 当前视觉制作规范

新期脚手架为 `visualPlan.layoutVersion=5, presentationVersion=10, directionPolicyVersion=3`。先按 [逐图构图与审看](editorial-image-workflow.md) 决定视点和阅读方式。本页的动效用于需要它的镜头。

## 重点标注用黑色鼠标拖选

先写清本镜头要强调的完整原话或完整比较项，再看实际入片原图测坐标。短语包含完整名称、数字和必要单位/条件；强调一句话就选完整句子。不能从一句话中随意截几字，也不能用大概的色块跨过相邻行。原图不足以显示完整目标时先换完整源图/同源模块，不能让标注停在画面边缘。

文本换行时，把同一个 `targetText` 拆为原图实际的 `lines[]`。各行拼合必须等于完整目标，按从上到下的顺序依次划入。首尾字、标点和必要条件随原文保留，留一点字形余量，避开相邻行。

选中文字统一用黑色鼠标从首字拖到末字，拖过的位置留平直浅蓝选区，原文字形仍可读。两条测量入口生成同一视觉效果，滚读中的文字先停稳再拖选。需要单独放大原话时可选玻璃凸起。

图表先选清楚标注对象：强调一根柱体，范围从真实柱顶到基线，不能从柱顶上方空白开始或只涂半截；强调“型号＋结果”则要同时看清对应型号、数值和比较关系。斜排标签与相邻列交错时，直接展示可读的完整比较区域，或框选后放大；框须避开相邻标签。留足完整语义后再做大取景，让相关比较区域靠到一组可用边界。 [图片靠边与停稳验收](editorial-image-workflow.md#图片靠边与停稳验收)

多行重点逐行量准真实字形，再按阅读顺序拖选。只在目标范围完全可读时使用。

### 从源图测量

在实际入片的 `public/assets` 静图上按原文逐行测量。单行可直接贴准确原文，本机 OCR 找到唯一匹配后，工具才从像素量首尾和上下边。

```powershell
pnpm evidence:measure-text --date YYYY-MM-DD --asset assets/actual-source.png --text "酒肉朋友一文不值。" --output YYYY-MM-DD/data/measured-quote.json
```

遇到重复原文、识别错误或太长的图，传 `--requests` JSON 数组。每行用完整原文 `text` 和实际截图中的 `search` 窗口，例如 `[{"text":"原图所见完整一行","search":{"x":8,"y":160,"width":425,"height":40}}]`。窗口可留白，四边放在空隙里，避开邻字或相邻行。工具在有歧义或边缘碰字时会要求重找窗口。必要时在清晰同源截图上重测。明暗识别默认自动，深色底白字可声明 `polarity: "light"`。

将回执里的 `lines[]` 原样用于 `targets[].lines`、旁白绑定的 `evidence-lift.lines` 或源图裁切的 `protectedTextRows`。拖选和玻璃凸起可直接给 `evidence:prepare-selection --measurement 文件`，也可只传准确的 `--target-text` 让工具定位单行。相机范围仍以真实语义区域为准。

```powershell
$measured = Get-Content YYYY-MM-DD/data/measured-quote.json -Encoding UTF8 -Raw | ConvertFrom-Json
@{targets=@(@{targetText=($measured.lines.text -join ''); factId='替换成本期事实ID'; lines=$measured.lines})} |
  ConvertTo-Json -Depth 10 | Set-Content YYYY-MM-DD/data/emphasis-targets.json -Encoding UTF8
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_text_emphasis.py --date YYYY-MM-DD --asset assets/actual-source.png --source-id actual-source --targets YYYY-MM-DD/data/emphasis-targets.json --preset marker-focus --reason "完整强调本段这条原话" --output YYYY-MM-DD/data/emphasis-media.json
```

图表完整区域使用 `--content-kind chart` 和 `targetKind="region"` 的实际区域。把输出并入镜头，保留事实、来源、原件和哈希。新期在建时间轴和预渲染时会重新读取源图，核对实测边缘与成片坐标，并检查滚动停稳后整行是否可见。

实际审看拖选前、拖选中途、全部完成和停稳帧及手机图。完成后需要完整覆盖目标，邻行保留原样。实看后填写原 `annotationReview` 的 `completeTargetCovered=true`、`adjacentRowsUntouched=true` 和具体观察。制作 AI 对照原图逐行复核词句。

## 首稿前查补充图片与动态

拿到主题就查补图和动态。图片从官网、官方仓库首页或 README、确切帖子补齐身份、关键事实或比较。开源工具首次亮相优先看经过核对的官方首页或 README。

- **证明当次事实。** 讲具体动作、结果或数据时，找同一作品原片、发布会对应段落、原帖附件、真实操作录屏或准确的静图证据。
- **承接开场、背景、转折和收尾。** 从旁白里的公司、产品家族、硬件、人物或应用场景出发，找同题的旧版演示、相关发布会、伙伴或创作者的真实片段。优先能连续播放并看见动作、变化或场景的素材。看片后接入实际镜头，讲到具体结果或读数时回到对应证据。比如讲某家厂商的推理芯片策略，可先用该芯片的发布会画面承接背景，报本次测速时切到对应测试结果。

两种用途各看一遍。直接演示缺失时仍有机会找到合适的补片。只收到截图的期次照此做。

新期 `MOTION_SEARCH_POLICY=topic-motion-search-v2`。在 `data/visual_story_plan.json` 原有 `motionSearch` 下填 `supplemental.image` 和 `supplemental.video`。`draft:review` 检查实查回执，配音前核对视频候选用途，构建与渲染检查选中来源和媒体是否进入实际 cue。`sourceMediaReview` 继续负责该段事实的原始素材。下例的 URL、回执和 cue ID 要用当期实际值。

```json
{"version":2,"motionSearch":{
  "queries":["实际用的项目名、官方仓库、演示名等检索词"],
  "receiptFiles":["input/media-discovery/official-demo/discovery.receipt.json"],
  "conclusion":"项目亮相用仓库首页，旁白讲操作时接官方 demo。",
  "supplemental":{
    "image":{"receiptFiles":["input/media-discovery/repo-home/discovery.receipt.json"],
      "selected":[{"cueId":"opening","sourceUrl":"https://github.com/example/tool"}],"reason":"展示项目身份和界面。"},
    "video":{"receiptFiles":["input/media-discovery/official-demo/discovery.receipt.json"],
      "selected":[{"cueId":"demo","sourceUrl":"https://example.org/demo"}],"reason":"对应旁白讲到的演示动作。"}
  }},
 "segments":[]}
```

`receiptFiles` 引用 `discover_source_media.py` 保存的页面、浏览器观察或失败快照及哈希。动态可复用已完成并校验文件的下载或录制回执。把选中的补图或视频接到相应 cue，保留实际 `captureUrl` 和入库文件。同题补片按 `context` 入库，用于实际的背景句或转场。段落的 `sourceMediaReview` 继续按实际附件填候选、采用理由和 `selectedUrl`。如果查过相关发布会、曾用过的产品场景或创作者片段，仍找不到合适的，把那些实际回执同时列入 `supplemental.video.receiptFiles` 和 `contextReceiptFiles`，用 `whyNotMotion` 简述为什么用不上，`selected` 可留空。`draft:review` 和镜头审计会提示还值得查的方向。图表和原话可以停稳展示，全片可按内容需要选用静图。

遇到无法取得的候选，设 `motionAvailability=unavailable`，`acquisitionReceiptFiles` 引用真实失败下载回执。先读错误：CONNECT 502/超时应核对实际网络路由，再按具体情况尝试同源直链、HLS 或另一个有依据的候选；不要反复改清晰度撞同一失效代理。下载与附件发现脚本现优先使用 Windows 当前启用的代理，显式 `--proxy` 仍优先；回执只记路由类型。最多 1–3 条有依据路径，保留失败历史；无法取得时内部换适用素材或完整图，继续制作。网页功能演示用真实操作录制；普通页面滚动只作为页面展示。

若 X 访问失败，同题再找官网、官方仓库 / README、发布页、维护者的演示或可录页面。X 用确切帖文 URL，帐号主页和查询页不作查阅回执。已交付旧期按自身策略复现。

## 标题和版面

顶部沿用 video-v2 原标题字体和字号，两行整体在证据区上方水平、垂直居中。第一行写谁做了什么，第二行补最重要的一项结果、影响或当前状态。通常每行约 6–12 个汉字的视觉宽度，两行合起来能独立交代新闻。例「Claude 新模型传出灰测 / 正式发布时间待确认」。猜测保留「传出」「据称」「预测」等状态，发布标题和封面独立撰写。

中区为 1080×810，图像和字幕共用成片中轴。`TOPIC.keyPoints=[]`。照片和视频可将无关外围裁去后铺满，原图需要保留宽幅时量关键主体再宽展。长图先量正文栏，再随旁白滚至目标段落。完整 X 界面先展全页，再推进到正文。超长表格和图表展示语义完整的相关范围。AA 取相关模型及比较对象的区域，读到哪个模型就原位凸起其柱内数值。 [证据动效库](effects-library/README.md)

正文素材上的中央水印默认是「今天ai圈发生了什么」。新期用得意黑常规字重、31px 和稍宽字距，仍在画幅正中淡显。文字证据约 12% 不透明度，表格和图表约 8%，其它画面约 20%。单期署名按用户给的名称填写 `TOPIC.visualPlan.watermarkText`。

母版为 1080×1920。字幕、正文和阅读动效居中于 x=540，阅读范围为 x=64–1016。允许裁边的图像铺满中区。按完整内容保留画幅时，素材等比居中，浅暖方格从两侧或上下的空隙露出。`render:inspect` 输出母版和 `douyin-feed-sheet-*`，按实测范围只模拟等宽的左右裁边。重点看同一镜头进场和停稳的完整句、图轴、数值和字幕行尾。

## 用真实视频组织段落

制作 AI 应主动把视频和动效用起来。优先把“观众能看到动作、变化和结果”作为选材与剪辑目标：拿到主题就找本题原片、X 动态附件和可录制的真实网页，下载并看过候选，再决定镜头。用户给的截图是找素材的起点。进入制作后自己完成取片、选段、测量和调用预设，不等用户提醒“加视频/加动效”，也不只在计划里写“可以使用”。

每个值得强调的叙述节点都选实际镜头来表现。讲效果播放效果原片。介绍模型、仓库、版本或功能时可侧旋推进后拖选。讲页面结构或操作过程就滚动、点击真实页面。讲图表差异可框选完整比较区。报 AA 智能指数时，逐个型号绑定原图柱与数字的玻璃放大。截图密集且正在读关键原话时，用虚化把眼睛引到完整目标。讲到决定叙述方向的判断、反差或结论时，在稳定画面用文字卡突出反转的短词短句，例如「别有用心」，随后用对应证据接住。参数量、价格等用带单位的参数卡。补充说明可穿插相关视频，读关键证据时回到清晰画面。

批量预览时主动检查“这一段有什么值得看的变化，是否还在长时间静止读图”。能用匹配原片、真实操作或重点动效改善，就在现有流程里补好；源片确实不适合时才保留静图并写清具体理由。保留必要读字停留，不用无意义缩放或固定数量凑动效。

先确定观众在这一段应该看到什么，再选运动方式。完整 X 作开场时首帧就从全界面推进到账号与相关正文，可随镜扫亮发布原句。后段多榜按 [手机剪辑步骤](phone-editing.md) 用 `read_panel` 随口播逐榜进退。其它开场选最能交代事情的原片、结果或原文。新期图表以完整视角出现，避免无关翻页或重复入场。

工具或开源项目首次出现时，循官网或作者资料核对官方 GitHub 仓库，保存首页或 README 的干净截图。开场可先展示项目名和界面交代身份，再上推切到与该句对应的原帖、发布说明或实录。项目首页负责说明它是什么，争议事实单独用对应材料。

- 旁白描述某个动作或结果：看原片并记下它实际出现的时刻，将那一帧对到相关词句，前面的过程自然播放。
- 一般说明、过渡和继续讲解时，主动找主题相关且清晰好看的动态。可用官方宣传片、同产品旧版演示、网友发布的实测或二创、相关人物、活动与产品界面。看片并确认来源、使用条件与相关性后接进现有镜头。登记 `purpose=illustration,relevance=context,role=context` 和实际出处，默认保留旁白，相关片段可跨句连续播。本次具体实测、数据或原话用对应的原片或准确证据。
- 讲到需核对的原话、数字、比较：在实际旁白锚点切到相应证据图，停稳后高亮/框选，读完再自然回到原片。事实来源留档，不要求每一句都展示原文截图。
- 没有合适动态素材才用稳定图。不要因下载麻烦、截图方便或统一风格放弃已有对应视频，也不按固定视频比例或每几秒切一次硬凑。动效围绕观众注意点设计，不能给每张图重复放大。

### 原片关键帧与真实旁白对齐

在已有 `visuals` 镜头的 `media` 中添加：

```json
{"kind":"video","asset":"assets/actual-demo.mp4","loop":false,
 "playbackRate":1,"videoSync":{"anchorText":"把文件拖进页面","sourceTimeMs":4280}}
```

`anchorText` 必须是该 cue 真实口播中的连续原文，`sourceTimeMs` 必须实看原片测得。`build_timeline.py` 从最终音频真实强制对齐解析旁白时间，自动倒推 trimStart；视频不会改动旁白速度。源片前摇或尾部不足会提示调整入镜/原片区间，不用循环或冻结掩盖。给所选片段留真实尾帧余量，最后仍检查渲染切点。普通补充原片按实际段落裁段即可，不必硬填事件锚点。

同一原片跨多个 cue 时，按最终对齐时长连续推进各镜头 trimStartMs，下一镜从上一镜实际结束处续播，不能每句都从0秒重播。给同一段持续视频留完整过程；证据图切入之后要回到有意义的后续位置。真实操作需要改节奏时选有内容的区间或调整画面速度，保持旁白及其真实对齐不动。

## 完整 X 界面与帖文截图

- 导入时实看原始布局。完整桌面或手机 X 图片保留原图宽度，系统状态栏等只在上下裁外部边界。短帖用 `pnpm evidence:import-screenshot --date 期号 --source 原件 --id 图名 --x-layout full-interface --post-bounds x,y,w,h`。长帖改用 `--reading-column x,y,width`，数值为展示图的正文起点和实际列宽。完整 X 图被裁完后再标成 `post-only` 会丢失首次推进。
- 将回执的 `userScreenshot`、`xCaptureLayout` 以及生成的 `textSelection` 或 `scroll` 整块放入该原帖的首个镜头。短帖停约 180ms，约 920ms 连续推近正文，两侧导航渐隐。长帖从全页推入通栏阅读列，正文定住才读或标，后续同图以 `from=上一镜to` 承接并保持同列。验收看全页、推进途中和落定，字幕时间照真实对齐。旁白紧接着讲同帖附件时，用 `--thumbnail-bounds` 量缩略图并展开对应原件。附件在后文承担独立证据时，放到相应旁白一次展示。 [一条命令准备展开](effects-library/README.md#从帖子缩略图展开)
- 已裁成帖文或正文的图用 `--x-layout post-only`，按阅读目的原位浅蓝、鼠标拖选、重点抬起或滚读。拖选和玻璃凸起按不同重点交替，同一段连续证据的同一句择一。 [证据动效库](effects-library/README.md)

完整大图若缺作者、必要上下文或关键字位于视窗边缘，先从本期归档原件重测，再看动效落定帧。密集长文适合选同一页上的短句，在关键旁白落点用完整字行的玻璃抬升和外围虚化；连续数句保持视窗或滑到下一段。涉及叙述本身的关键转折，可让文字卡单独强调完整短语，下一镜给对应事实。

## v3 侧旋推进＋横向勾选

正文也可走 [正面勾选与外围虚化](dynamic-editing-workflow.md#勾选时只清晰保留实际目标)；需要观众核对的比较对象、单位和关键上下文仍保持可读。

已接入 `TextSelection` 和 `side-turn-text-select-v1`，是可在开场及正文各个图片镜头复用的重点文字动效。来源可以是官网、GitHub、模型卡、发布帖或产品界面的真实截图。制作 AI 在介绍对象、切换对象或讲到值得观众记住的短语时，主动从下表选择适合的用法并落实到镜头。

| 旁白与画面时机 | 优先勾选的真实内容 | 取景与安排 |
| --- | --- | --- |
| 首次介绍一个模型，或转入另一个模型 | 完整模型名字、重要的型号后缀 | 官网发布页、模型卡或原始发布帖；先交代页面，再侧旋推进到名称，跟随介绍拖选 |
| 点出一个 GitHub 项目、转入另一仓库 | 仓库名字、必要的 owner/repo、README 项目名 | 从仓库顶部或 README 实际标题选字；完整名称与必要身份上下文可读 |
| 说明升级到哪个版本、采用哪种变体 | 版本号及其对应的完整模型/产品名 | 名称和版本一起选，或在同一视窗按介绍次序依次选；保留有区分意义的后缀 |
| 介绍一个产品、工具、团队或发布主体 | 产品名、工具名、公司/团队名称 | 用确切官方页面或发布帖中的名称建立“现在讲谁”的视觉重点 |
| 引出新能力、模式或技术关键词 | 功能名、模式名、小节标题、一句简短能力说明 | README、功能页、真实界面的标题/标签；讲操作效果时自然接原片或实际操作 |
| 强调一个关键参数、价格或限制 | 带单位、对象和必要条件的完整短语 | 在参数说明或发布原文中拖选；需要比较多行多列时使用完整区域框选放大 |
| 讲到发布者的一句关键判断或承诺 | 完整短原话及决定含义的限定词 | 用原帖/原文与对应图内中文，按实际叙述重点选字后停留阅读 |

这些用法覆盖正片多个段落，使用次数随新对象、新能力和叙述重点安排，无“只在开头/只用一次”的限制。模型名、GitHub 仓库名和版本名的首次介绍，以及正文转入另一个对象，是制作 AI 应优先检查的侧旋勾选机会。切换来源时可按版面选择左右侧旋；同一对象连续讲解时保留读字停留，重点改变后再安排下一次动作。

AI 实测原图像素，先推进，停住后用略小的黑色鼠标横向拖过真实文字，起笔同帧触发马克笔声。选择区保留原始字形，不重新打字伪造网页。`cameraBounds` 保留必要语义，`bounds` 刚好包住完整名称/短语。单个参数与单位条件一起选，图表比较继续用 `prepare_source_focus.py` 的完整比较区域框选。

同一视窗需要先介绍名称、再强调一条能力时，可使用已有 `textSelection.selections` 数组依次填写多个目标的实际 `text/bounds/startMs/durationMs`，由同一相机依次拖选；各目标完整落在 `cameraBounds` 内，时序按本镜头和实际旁白安排。跨图/跨对象时使用对应真实源图的新计划。

把同一原图的内容排到连续讲解段，依旁白滚读、推近重点或退回全图。需要再次出现时，先对照首次展示和当前的锁稿原句。`media.imageReentryAnchor` 摘录当前确实重提旧信息的短语，`media.imageReentryReason` 写明原图哪一处现在还需要看。比如「刚才第二列的 74.2 分」可以回到原榜单。「评论区聊聊」「意义非常直接」这类互动或衔接可以沿用上一镜，也可以选贴合当前话题的新画面。视频审计并排给出回看前后的真实旁白。完整 X 首见时推进到正文，回看从内容开始。原帖和附件紧接着讲时，从对应缩略图展开。局部放大后若缩略图露不全，先退回到完整缩略图可见的程度。附件视频在展开到位后从选定帧开始播放。具体调用见 [动效库](effects-library/README.md)。

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_text_selection.py --episode-dir YYYY-MM-DD --asset assets/actual-page.png --source-id actual-source --target-text "真实标题" --text-height 实测字形像素高 --bounds x,y,w,h --camera-bounds x,y,w,h --side right --reason "本段讲这个真实能力" --output YYYY-MM-DD/data/text-selection-media.json
```

命令中的坐标由制作 AI 看原图测量后替换，单位为原图像素。把输出媒体片段并入原 `CUE_DEFS[].visuals[].media`，保留 sourceId、factIds、来源与原有质量字段。源文件哈希、尺寸、区域与相机/拖选先后顺序自动验证。`textSelection` 独立承担推进与拖选。使用通栏滚读时改用停读段上的 `marker-focus`，按 [滚读和拖选设置](effects-library/README.md#长图通栏滚读) 编排。鼠标已扩大为约 88px 的黑箭头、白边和蓝色反馈光晕。

## 制作 AI 主动查找和下载 X 视频

用户已允许按本题主动找 X 原片或补充片，不需要先索要截图。通过搜索或实际网页取得确切 `/作者/status/编号`，看清作者、日期、内容和本题关系；沿用机器当前系统代理，工具也支持显式 `--proxy`。单条帖子下载入口：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/acquire_video.py --url "实际X帖子URL" --output-dir YYYY-MM-DD/public/assets/source-video --name actual-demo --download --role evidence --reason "原片具体展示什么，与本段怎样对应" --timeout 120
```

原片媒体使用 visualSourceType=x-post-video、assetKind=source-video-clip、captureMethod=source-download。无截图入口把下载回执的 targetedX（scope=exact-topic-related-source）并入 media.targetedX，再加 receiptFile 指向本期内真实回执相对路径；校验会核对实际帖子、文件哈希及 context 用途。

补充画面用 `--role context`。可加 `--start 秒 --end 秒` 选择实看片段。先查看下载回执中的实际文件、哈希、时长，再看首中尾和关键动作；下载成功不等于内容审核通过。已有用户原图可继续带 `--x-seed` 保留原有出处。一个来源失败后根据实际错误换确切候选/同源原片，保留回执，不对同一条件反复尝试；自动检索只围绕本期题材，无需用户填选片表。相关视频不必由用户预先提供。

## 真实网页滚动与点击

可以录官网、GitHub 或 Hugging Face 的真实页面。滚动脚本先让浏览器到达该帧的位置并完成绘制，再按 30fps 编码，鼠标显示实际发生的动作。

```powershell
pnpm media:record-page --url "实际官方页面URL" --output-dir YYYY-MM-DD/public/assets/page-tour --target-text "页面内实际存在的章节标题" --duration-seconds 4
```

[手机录页](phone-editing.md) 默认 360×300 CSS 像素和 3 倍采样，依据目标文字自动选起点。`--start-y` 和 `--target-offset` 可手调真实滚动范围与落点。`--clip-x` 与 `--clip-width` 按 CSS 像素选一列，保留全视口帧、裁列坐标和真实滚动轨迹。可用 `--click-selector` 点击到位时已在视窗内的对象。输出 `source-page.mp4`、原始帧及记录每帧位置和鼠标轨迹的 `recording.json`。保留原文件与回执，镜头标为 `footageType=webpage-scroll`，按原速剪出本题片段。页面距离远时选择相关章节开始，重点留可读停顿。实际拖拽和点击产生功能结果的演示，使用 `media:record-demo`，核对实际状态变化。

## 只在原文字区翻译长文章正文

大段英文正文且观众需要阅读时，用 `prepare_translation_overlay.py` 的 `source-overlay-translation` 在原图按完整段落打底及排版。对齐原正文的边界、色调、字号和字重，使用自然中文，保留型号、数字、单位、对象和条件。译文与原图同一相机滚动、缩放，任何选区不能裁半句或挤小字体。画面不放「中文译制」、图内旁注或图外白色译文面板。

图表、榜单、价格表、标签和短帖保留原样；用框选或完整局部把需要看的数据交给观众。不能自然覆盖的正文可用可读的同源原生中文，或保留原文由旁白解释。原图、英文原话与 SHA 始终留档。

## 在原检查中核对

`render:inspect` 已包含开场、侧旋终点、拖选中途/完成、框选与切换阶段。实看原尺寸和手机图：开场是否明显、鼠标是否清晰、标题是否一句看懂、关键帧是否对到旁白、补充视频是否连续自然、中文是否留在原图内。新期 visual_review 使用 `topicHeadlineClear/inImageChineseOnly/motionAndVideoMatchNarration`，取消旧 keyPoints 可读检查。只改视觉复用原声、字幕和对齐，不添加用户确认步骤；旧 MP4 不自动覆盖。
