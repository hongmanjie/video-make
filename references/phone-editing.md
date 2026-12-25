# 从图片和文案开始剪一条热点

适用新期 `READING_DIRECTOR_VERSION = 1`。先走 [制作流程](production-flow.md)。制作 AI 自行取材、选择和复查。用户给出明确终稿时原话锁定，缺证据或缺动态时在本题内查找，保留原文件。下列参数由制作 AI 填。

## 先看手机上的可见范围

新期由脚手架按完整期号在 E 薄荷点阵 `mac-dots` 与 D 蓝图方格 `mac-grid` 之间轮换，从 E 开始。同日加期也轮换。整期只用一款，续做读取当期设置。历史期按原配置复现。

新期程序化示意图默认 `TOPIC["visualPlan"]["diagramTheme"] = "mac"`。用 `motion_card` 的 `flow` 讲调用过程、`keys` 讲界面操作、`compare` 讲同口径数值。沿用口播锚点和音效，窗口、指针与强调动作由组件绘制。真实操作和原始数据仍要给证据。切回旧版示意图用 `"classic"`。

[背景选项](background-candidates.md)按本期指定的名字选择。例如薄荷点阵用 `TOPIC["visualPlan"]["backgroundMotion"] = "mac-dots"`。整期保持同一背景，重建时间轴后看标题、字幕和证据区的手机裁边预览。背景与动效风格可独立选择。

新期 `diagramTheme="mac"` 同时控制流程、操作、数值图、短语和参数卡片、原位玻璃。继续用 `text_card`、`read_focus`、`read_panel` 等既有接口，原句、单位、声效和口播锚点沿用原规则。多项卡片最多三行，原位玻璃在停稳后查小数点、首尾字符、相邻行和右侧按钮。长表格先推近，再凸起数字。

- 宽幅普通静图先等比放到安全宽，只有测得两侧有纯色空白才继续放大。图像最多 1080 宽或 810 高。安全区外用底色或边缘色带延展，不复制文字。高图顶满上下。透明、动图、滚动、拖选、玻璃和已有机位等保留各自坐标，避免标记错位。查看 `qa/reading-director.json → studio.surfaces` 的宽高、留白与偏移。图像本身读不清时仍需按旁白推近。
- 在按钮模拟图上检查数字、行尾、单位。若横向普通静图的关键字确实被挡，可在本期素材定义后填 `TOPIC["visualPlan"]["controlSafeAssets"] = ["assets/example.png"]`，正文会放在 x=64–878，底色仍铺满。可用于普通宽图及其同一机位的原位玻璃，框和底图一起避让，改后重看字高和小数点。带运镜的图单独取景。单停点正文如需避让，用 `read_focus(post, "口播锚点", [x,y,w,h], glyphPx=实测字高, controlSafe=True)`。框内保留完整上下文与少量边距，原图和鼠标框选保持原位，停稳后框内放在 x=64–878。字高不足 30px 时换取景或换原件。分榜、玻璃、拖选、附件展开和多停点请分开处理。

## 让口播带动图解

锁稿后运行 `pnpm motion:plan --date 完整期号`。命令按常见操作词给出可直接改写的调用，无法判断时不自动添加。看素材后再选。把示例中的 clip 换成当前镜头的媒体变量，放在绑定 visuals 之前。旧期若显示 helperAvailable=false，明确改版时可从 studio_design 导入 motion_card，需 presentationVersion=12 和 READING_DIRECTOR_VERSION=1。

```python
clip = motion_card(clip, 2, "看屏幕", "点鼠标", "敲键盘", style="flow")
clip = motion_card(clip, 3, "语音打断", "动鼠标", "连按两下 Esc", style="keys", hold_ms=900)
chart = motion_card(chart, 5, "甲模型 65分", "乙模型 47分", style="compare")
```

- 三行是独立示例。flow 用在先后步骤，keys 展示按键和操作，auto 在二者中选。compare 只对同口径、同单位、带名称的非负数值按零基线比较。不能把不同榜单或倍数与百分比画在一起。单位要逐项出现在锁稿里。避免硬套，原话不符就保留原图读数。
- 选同一句里依次出现、各自唯一的 2–3 个短语，每项不超过 12 字。比如动作链、输入输出或讲清数据差距。展示概念的片段才用动画。保留实操、原文、必要上下文和数据证据的阅读时间，不能把图解当成真实录屏。只强调一个词时保留 text_card。不要每句叠图解。
- 按最终对齐时间逐个入场，词首至少相隔 200 毫秒。最后一项停留 600–1800 毫秒。有撞镜头或遮挡时先缩短停留或移到另一句。查 `studio.diagrams`、`studio.suggestions`、`actionSounds` 和实际手机帧，核对同词气泡声和末项完整停留。

## 手机画面复查

新期使用 `presentationVersion=12`。三端共用 1080×1920 竖版，保留 1080×810 中区、标题和字幕中轴。按抖音发布页实测，每侧约 52px 可能看不到，再留 12px。普通证据、录屏和字幕放在 x=64 至 1016。标题和中区底板不跟着缩。背景视频可铺满，操作和重要文字要实测 `stageSubjectBounds` 或按证据录屏放置。

- 先看真实字高。推文、榜单、正文太小，优先换高清窄列或按讲述推进局部。完整 X 及分榜由工具保护全景和正文。分榜在可读范围内给右侧按钮腾空间，必要时拆换更清晰的原图。严禁手工拉宽、裁掉句首或删除图例。
- 卡片跟真实短语进场。带数字时点亮一组数值，保留完整句义。玻璃沿用原图，动的只是局部透镜。避免在观众读图时同时上卡。相邻图上滚、附件展开、鼠标拖选和各自声音仍按原触发点安排。
- `render:inspect` 先看 `sheet-*`，再看 `douyin-feed-sheet-*` 的左右裁边和 `douyin-editor-sheet-*` 的半透明工具遮挡。后者只模拟此次编辑页，顶部选音乐与编辑按钮不写入视频。发布端界面因入口和手机而变。重点避开右侧互动区，复看账号、句首末、列名、数值与单位，勿为躲编辑器临时控件整体移动标题。

## 一　找补片，先看原片再选

```powershell
pnpm media:scout --date 完整期号 --query "公开产品名 实测动作 demo" --url "已核对的官方发布页"
```

- 首稿前执行。可重复传 `--url`。只传公开关键词，别把私有文案传给搜索引擎。默认找指定页面内的图片、GIF、APNG、视频和播放器，再查 YouTube、B 站。仅查页面用 `--pages-only`。默认预取前两条同页直链动图或视频，`--fetch 0` 只查，最多 3 条。需要 X 时按 [确切帖文](selected-original-post-workflow.md) 定向核查，单独用 `media:search-video --source x` 找线索。
- 看 `qa/media-scout-*.json`。先看 `acquisition.preview` 六帧图，再看原片动作首尾。优先同一作品的演示、同页动图、实际操作。前代宣传、相关创作只能作解说背景。预取件是待选素材，`assetName` 可直接交给 `video_media`，`trimEndMs` 是真实片尾。声画、来源及适用范围仍须自己判断。直链或平台失败看 `failures`，保留失败记录，继续核对其他平台和发布页。只查到线索时不要填成已看原片。
- `searchFiles` 是未核对的搜索列表。选中线索后打开原页查证，按 [取材与入库](topic-visual-production.md) 下载。把实查的页面和下载回执、选择或舍弃原因写进 `data/visual_story_plan.json`，逐一绑定实际 cue。没有合适动态就明确记录，不循环一秒动图凑时长。

## 二　每个段落先找一个观看目标

| 旁白在讲什么 | 首选画面 | 何时换 |
| --- | --- | --- |
| 完整 X 截图开场 | 首帧完整，直接进到账号、发布句和整段相关正文，停稳可用黑色鼠标拖选发布句 | 约 1.47 秒到位，停稳至少 1 秒。正文太长改用阅读列 |
| 后段同图多榜 | 全图、单榜、全图、下一榜。读数时分数原位凸起，图例跟随 | 榜名定位，读完对应分数和单位再退出 |
| 数字、价格、表中差距 | 表头、单位、条件和被比较对象同屏，原图框选 | 同源多处沿图移动，一次读一组。AA 智能指数分数沿用专用玻璃 |
| 演示具体功能 | 同版本、同作品原片，先发生操作再出现结果 | 在原片量动作时刻，用 `videoSync` 对口播词 |
| 铺垫、解释、延展 | 一段连贯的同题实拍、动图或官方演示 | 保留动作起因与结果，跨句续播，下一条证据再切 |
| 一页里多段原文 | 只走需要读的几段，停稳后读 | 还在滚时不叠选择或玻璃，不一路滚到片尾 |

## 三　给出原图和重点词，交给时间轴算取景

### 换图和声音怎么选

相邻的两张独立图片直接排好即可。旧图按原比例上滚，新图从下方跟入，入镜帧响翻书声。默认根据镜头时长、后续框选和阅读时间缩短，最长 760ms。需要快上滚用 `image_switch="quick"`，瞬间切入用 `"snap"`，明确需要无声直切才用 `"cut"`。同图跨句沿用同一机位。遇到同帖附件，先退到完整缩略图，再原位展开，响接收声。视频展开后才开始播放。

| 口播需要观众看到什么 | 制作时怎么做 | 自动发声的时点 |
| --- | --- | --- |
| 来源和一句原话 | 首镜完整 X 用下例 `highlightPx`，普通原话用 `textSelection` 拖选 | 第零帧点击，黑色鼠标起笔响马克笔 |
| 图表里的一组比较和一个读数 | `read_panel`，顺序和实际讲述一致 | 框选按下时点击，读分数时玻璃上弹 |
| 普通截图里的一处型号、数字或短语 | 停稳的 `read_focus` 传 `liftPx`，静图或滚读停点用 `evidence-lift` | 原图像素开始凸起时响上弹声 |
| 一句值得记住的判断、反差或参数 | `text_card` 跟读原词，可连续出现 1–3 张 | 每张卡的词首帧响气泡 |

### 首镜是完整 X

导入用 `--x-layout full-interface --post-bounds x,y,w,h`，量账号、发布句和相关完整段落。默认从第 0 帧的全图开始推，机位平顺停在正文。无需手写开场时间或叠翻页。长帖用 `--reading-column` 先推再沿正文往下读。若要停稳后用小黑鼠标拖选原句，用下面的 `read_focus` 取代空的导入推进，工具自动接管无拖选的镜头。不要先推到名字再退回去找正文。

```python
# 仅用于 2559×1144 的本例原图。contextPx 包住正文区，highlightPx 仅包住发布句
opening = read_focus(post, "3B", [757, 10, 850, 596], glyphPx=27, highlightPx=[757, 214, 342, 29])
```

### 后段讲同一张图上的多个榜单

白底、榜与榜间有清晰留白、底部单行共用图例的柱状图，先量分格。下例 4 列 2 行，5 个系列，第 5 个图例是本段讲到的模型。每张图重新确认格子数、颜色与图例顺序。

```powershell
pnpm evidence:panels --date 完整期号 --asset assets/benchmarks.png --columns 4 --rows 2 --series 5 --selected 5 --output 完整期号/data/panels.json
```

```python
import json
from pathlib import Path
grid = json.loads((Path(__file__).resolve().parents[1] / "data/panels.json").read_text(encoding="utf8"))
# chart 是已登记的完整原图，content_kind="chart"。依照实际口播顺序添加。
proof = read_panel(chart, grid, None, "JobBench", "16.4分")
proof = read_panel(proof, grid, None, "DRACO", "64.2分")
proof = read_panel(proof, grid, 5, "SWE-bench Pro", "67.8分")
```

- `None` 按唯一榜名匹配。OCR 漏字、读错版本或口播用别称时，实看原图再填从 1 开始的格号，从左到右、从上到下。核对每项的榜名、色块、分数。识别值与口播冲突先查证，确认是识别错误才给该项 `verifiedScore=True`。
- 榜名和分数取自同一句，数字带实际读出的单位。重复词可给 `sentenceNumber`。把最终的 `proof` 赋给这几句连续镜头，包含开头交代全图的引导句。相同原图只用一次，不能给各句分别生成单点计划。时间轴等上一项读完，拉回原图，再推进下一榜，最迟在读分数时就位。读数过密时提前引入全图或减少停点，不能改配音速度。
- 停稳时保持整组柱和标题。原图图例按原顺序换行显示，分数位置从同色柱测量。分格不可靠、非柱状图或带复杂坐标轴时按下节量完整比较范围。AA 智能指数专用柱图仍按原有玻璃效果处理。

默认在 `read_panel` 的数字首帧抬起原图读数，读完后随镜头收起。若原图上的密集数字会被玻璃挡住，给这一项传 `scoreGlass=False` 保留轻标亮。图表来自上一条帖子的附件时，保留入库的 `attachmentReveal`，把同一个带分榜的媒体复用到各句。程序会先拉回、打开附件，再框选第一榜。若报时间不足，提前进附件或让第一项晚些入镜。

### 文字卡和普通玻璃

```python
# 第 1 句含唯一的“3B的小模型”。复用同一张原帖时只出一次卡。
opening = text_card(opening, 1, "3B的小模型")
# 跨句原片可以把结论放在讲述对应句，短语必须与该句锁稿逐字对应。
clip = text_card(clip, 4, "本地运行", "不用联网", hold_ms=900)
```

先让观众读完原文，再用一句短卡收束重点。卡片可在原片或停稳的图片上出现，避开拖选、玻璃、转场和关键演示。两个短语分别对齐自己的词首。需要单独排版、参数名、跨句卡片时，沿用 `data/story_beats.json` 的 `labels`，同一组只声明一次。

需要玻璃时，`read_focus(post, "3B", [757,10,850,596], glyphPx=27, liftPx=[757,214,342,29])` 会在说到 3B 时凸起同一张图里的完整发布句。`liftPx` 按原图像素量，选择完整原句或数值和单位，先核实词首时画面已停稳。同一停点在玻璃与拖选中选一种。密集正文只读单句时可以在 `evidence-lift` 里用 `attention="blur-context"` 和 `attentionReason` 柔化周围。需保留对照的图表和段落保持清晰。

新期使用 `read_focus` 处理密集推文正文时，鼠标框选阶段只柔化框外，推近后恢复清晰。开场 `highlightPx` 拖选原句或 `liftPx` 原位凸起时，周围短暂虚化，所选文字保持清晰。单纯开场推进保留全图清晰。原句必须独立可读，依赖相邻条件时加 `contextBlur=False`。对照图表、分榜和表格不虚化。旧式 `textSelection` 仍可用 `attention="blur-context"`、`attentionReason` 与 `contextHoldMs` 指定暂时虚化。

### 后段读普通原图

1. 从实际原件量关键字墨迹。可让工具定位原文，`--keep` 补充身份、条件、对应行列的包围框。四个数依次为**原图像素左、上、宽、高**。工具会把原文字形与保留区合并。OCR 找不到唯一行时用 `--requests` 逐行给实际搜索窗，见 [文字测量](topic-visual-production.md)。检查建议框，不能只保留数字或半句。
2. 在完整图的 `readability` 填真实 `targetText` 和 `sourceTextHeightPx`。复用 `read_focus`，或将测量输出的 `readFocus` 并入全图媒体。保留出处、原件哈希和原图布局。超出原像素显示时，实看锐度并写明 `displayEnlargementReason` 和 `qualityReview.magnificationInspected`。避免把导入时生成的 `textSelection` 与 `readFocus` 叠在一起。已有可读的拖选、玻璃或长图滚读优先沿用。别给局部加 `cut` 跳过全图。
3. 以下是旧期原图的实测例子。换图后重新测量，勿照搬坐标。

```powershell
pnpm evidence:measure-text --date 完整期号 --asset assets/nb43-official-x.png --text "我们发布 Nanbeige4.3-3B！" --anchor-text "Nanbeige4.3-3B" --keep 753,9,390,247 --output 完整期号/data/line.json
```

```python
# post 是已登记完整原图，demo 是已实看的同题视频
proof = read_focus(post, "Nanbeige4.3-3B", [753, 9, 390, 247], glyphPx=27)
# 这一句从头展示证据时用 cue["media"] = proof
# 句中才换图时用以下写法。切入词与重点词相同，工具会提前给全图和框选留时间
cue["visuals"] = [visual(demo), visual(proof, anchor_text="Nanbeige4.3-3B")]
```

- 同图要看第二处，继续对 `proof` 调一次 `read_focus`，使用另一句真实原词和另一组实测坐标。将最终结果跨句复用。词重复时给 `sentenceNumber`，从 1 开始。第一处先全景再框选。相邻正文直接平移，跨度较大时给第二处加 `pullBack=True`，中途拉回原图再推近。图表默认拉回，特别相近的比较组可用 `pullBack=False`。框选按下时响点击声，平移和拉回保持连续。首词太早时优先把全图放到前一小句，或让开场直接展示本身已清楚的完整材料。
- 手工框选图表时每个停点传 `chartContext`。图用 `plot/xAxis/yAxis`，表用 `headers/comparison`，按需加 `legend/units`。每项都是原图矩形，系统取并集。若并集过大，先找单项原图或移动端表格，再考虑分组。原帖后接同帖视频时按原有 `attachmentReveal` 量缩略图，系统从最后一个停点拉回再打开。切掉图例和对照会改变证据含义。AA 智能指数用专用玻璃。原位玻璃和同步文字卡可以接在取景停稳后，结束后再移动。
- 解释段连续几句都没有配图时，用 `fill_context(CUE_DEFS, ["cue-03","cue-04"], clip)`。clip 由 `video_media(..., purpose="illustration", relevance="context", trim_end_ms=实测片尾)` 创建。只填连续空位。时间轴自动续到下一源帧。若时长不足，换长片或在自然转折处换一段。实际展示的功能动作对应 `videoSync={"anchorText":"实际口播词","sourceTimeMs":实看动作时刻}`，另行编排。

## 四　只录需要读的那段网页

```powershell
pnpm media:record-page --url "真实发布页" --target-text "页面上唯一的关键原文" --duration-seconds 4 --output-dir 完整期号/input/page-a
```

默认 360×300 CSS 像素，3 倍采样，逐帧抓取，30fps。自动选附近起点、限制移动速度、检查目标是否被遮挡，给落点保留至少 1.15 秒。重复文字用 `--target-selector` 限定正文。字太小先试 336×252 或在原站换合适的阅读布局。桌面页用实测 `--clip-x` 和 `--clip-width` 时同时设适合阅读的 `--height`。不能把全桌面缩成一张小页。页面不需要滚动就用原图。

把输出 MP4 原样放入本期 `public/assets`，`captureReceiptFile` 指向实际 `input/page-a/recording.json`，`footageType="webpage-scroll"`。按本句时长录，保留原生速度。时间轴核实剪完后是否还有 30 帧停读，跨句按连续源帧合并。吸顶栏、网站浮层和左右裁字仍看手机帧。

## 五　修完再交付

`pnpm timeline:build --date 完整期号 --duration-from-analysis`。先看 `qa/reading-director.json` 的 `effectReview`，按镜头和目标原文核对是否漏了读数玻璃、拖选或短卡。建议项供取舍，无需凑次数。`actionSounds` 按真实帧列出自动配声，`skipped` 说明冲突，先调整镜头或动作位置，保护原声和词首。对照最终混音的 `storySounds` 和开头点击回执，再听 MP4。检查字高、口播帧、落稳帧和静止帧数，按报错改镜头。新期以 1080 宽成片的关键字墨迹 30px 为下限，普通推近目标 44px，短句可到 56px。只介绍结构的全景和专用放大镜另行实查。新框选停读至少 30 帧，普通可读静图扣完进场和动作至少 24 帧。这些是剪辑默认值，不能代替实看。

`pnpm render:inspect --date 完整期号` 对照原件看全图、动作、词首和停稳后的窄屏帧。再看当前 MP4 的切口、连续动作、音效和字幕。填写原有检查及 `continuousMotionReviewed`。只用帧序列时如实记录。回到 [正式交付](production-flow.md#预览渲染与交付)。
