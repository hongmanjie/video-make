# 给下一期的镜头手册

新期使用 `closeUp=true`。开工先读 [真实界面、实物与操作音](interface-and-sound.md)。按当前平台实机或官方图重建软件操作，在制作记录和发布说明里区分模拟与实测。通读全稿，主动查找涉及人物、硬件、具体物体的原始照片，核对身份、年代、来源和用途再选用。人物资料照静态呈现。用 source-plate 做真实素材与操作位置联动。全片不留小字，1080p 的程序文字实际至少 48 px，字幕通常 56 px。逐镜检查截图、图内文字与所有可见标签，字小就重排、拆镜、局部放大。动作音按需要选用已有、新合成或有使用依据的外部音效，复听落点和旁白。看 qa/interface-lab/index.html 的当前样片。

先看 [11 条参考片逐片索引](../qa/direction-lab/index.html)。其中旧样片保留用于对照。每条保留四个内部研究画格，点图可跳到本机原片时间。再看 [原声重排](../qa/interface-lab/voice-mix.mp4)、[读图演示](../qa/interface-lab/director/demo.mp4) 和 [邮件路径](../qa/interface-lab/mail-route/demo.mp4)。后两支只有操作音。示例使用自编情境，不代表产品实测。下载目录的参考视频仅供内部研究。

## 先做一个值得看的实验

1. 用户只说继续或下一期，运行 `./scripts/run.ps1 next`。有活动期先续做。否则按备选题推荐，开工用 `./scripts/run.ps1 start --topic mail-proof`，ID 换成本次结果。
2. 用户给出选题就围绕原题。已有对应条目用 `next --topic ID` 和 `start --topic ID`。新问题由制作 AI 拟一个稳定的英文 ID 和封面主题（可用 Nginx 这类短名），原话保存进策划卡。例如 `./scripts/run.ps1 next --topic agent-wait --title 工具超时 --idea "Agent 一直在等工具，怎么判断它卡在哪？"`。把 next 换成 start 才建期。不要让用户维护 JSON 或再选一次题。若同题已交付，先分清复做与新的切入点，绝不覆盖旧期。
3. 先看当期 `data/shot-brief.json` 里的 teaching。按原题讲清用途、正常原理与加深例子，再看可用镜头和演示。首屏从结果、错误、实物、一个正在执行的动作中选。写一句观众能验证的猜想，再设计一次只改一个条件的检验。先核验一手资料，标明录屏、模拟界面、比喻和实际观测各自的边界。起稿前就想清楚最难讲的部分能画出什么。
4. 写入 lesson.json 的旁白、场景和 visualAnchor 后，用 `./scripts/run.ps1 direct --episode 完整期号` 生成 `data/shot-options.json`。这是按词义线索提供的候选清单。挑适合连在一起的镜头，按讲解需要跨句合并或自行设计，别机械地每句切一次。选定动作和对象交接写进原有 motion-plan.json。按原流程提交完整旁白，确认后合成。无人要求时保持 Fish 教学 1.15 倍，已有合格配音继续复用。
5. 把开头五秒缩到手机横屏大小静音看一遍。此刻谁在做什么，哪里不对，下一步要验证什么？三项都说不出来就先重排。第一屏避免摆好整套空面板。把下一步才需要的对象留到那句话出现。前 30 秒交付一项具体发现。音效让点击、错误、结果更清楚，给口播让位。
6. 通过实物或界面建立直觉，在对象内部解释机制，最后返回同一情境复验。叙事顺序可自由改。换画面先想清楚上一镜留下哪一个词、编号、颜色或形状，下一镜怎样认出它。照片要带时间与出处，模型要说明在比喻什么。结尾让观众带走方法或一道能自己答的小题。

## 多风格视觉选型矩阵（按题材挑选最适合的动画种类）

参考片之所以每期都好看，是因为**不拿一套画风硬套所有题材**，而是按当下要讲的对象自由混搭最贴切的表现形式。本项目内置三套舞台皮肤（`mist` 清透现代架构 / `ink` 深黑蓝内核与高并发 / `paper` 暖米纸生活比喻与历史资料）和五类导演级动画模块，制作每期时应主动挑选最佳组合：

| 动画种类 | 适用场景 | 推荐皮肤与组件 |
|---|---|---|
| **架构与实时数据流** | 网络请求、反向代理、负载均衡、消息队列、并发阻塞/事件循环 | `mist` / `ink` + `CameraRig` 连续推拉 + `Flow` 动态数据包与拥堵/分流粒子 + `Metaphors` 机架服务器 |
| **立体拆层与空间结构** | Docker 镜像分层、协议栈、上下文/缓存结构、模型层次 | `ink` / `mist` + `layer-model` 等距拆层 + 侧边代码/配置高亮联动 |
| **生活比喻与历史资料拼贴** | 建立直觉（楼房与房间号、总前台与后厨、档案抽屉）、人物/年代史料 | `paper` 暖米纸底 + `Metaphors` 拍立得资料照与实体道具 + 虚线批注 |
| **真实界面与终端特写** | 软件操作、浏览器报错、抓包字段、命令执行与双终端对照 | `mist` / `ink` + `source-plate` / `terminal-run` / `mac-chat` / `mail-route` |
| **时间轴与预渲染实物模型** | 帧率采样、声画对齐、连续物理动作与慢放回看 | `mist` + `ink` + `time-lens` + 预渲染三维/着色器静帧 |

**超越参考片的四个关键动作（含苹果设计语言 + Onda 物理动效升级）**：
1. **苹果瓷白工作室为主色调（Bright-First）**：新期默认以纯净高亮瓷白台面（`mist`：`#ffffff → #f6f8fb → #e9eef6`，无噪点背景网格）为主视觉，仅在深层内核/终端特写时切入高质感暗黑陶瓷（`ink`），让整片拥有 Apple Keynote 级通透与留白呼吸感。
2. **连续曲率超椭圆 + 物理厚度 + 双层软阴影 + 桌面微倒影（`AppleSurface.tsx` + `figma-squircle`）**：卡片禁止退化成“1px 细线扁框”，统一采用 `figma-squircle` 连续曲率圆角（`cornerSmoothing: 0.65–0.68`）、底部 10–16px 实体瓷质厚边、双层 Contact+Ambient 物理软阴影与柔和桌面微倒影（暗色卡片配顶部高光切边与底部深阴影）。
3. **克制有重量感的 Onda/Apple 动效（`smoothSpring` / `APPLE_TIMING`）**：严禁背后乱窜的高速圆点、无意义装饰横线和廉价高频闪光；入场改用无夸张回弹的过阻尼丝滑落位（`cubic-bezier(0.16, 1, 0.3, 1)`），流光扫过保持 **1.35–1.5s 宽柔慢扫**，动效只在承载因果时发生。
4. **同一空间内的连续摄影机推拉（`CameraRig`）与分级字号层次**：先给全景建立空间锚点，讲到内部原理时推进放大钻进模块内部，讲完拉远回全景；底部字幕 56 px（三皮肤自适应高对比度），次级/代码标注 26–36 px（标注 `data-secondary-text` / `data-code-text`）。

## 按要讲的动作选工具

| 观众需要看清什么 | 可以怎么演 | 参照片段 |
|---|---|---|
| 工具到底做了什么 | mac-chat 输入、流式回复，再把结果交给真实回执、mail-route 或新的应用窗口 | JSON 209.6 秒，CMD 5.5 秒 |
| 一个结论有没有证据 | photo-focus 呈现整图，光标框选带单位的区域，再推近。保留相邻比较项，表格需要时带上表头和图例 | 乱码 1.4–5.5 秒，HTTPS 2.7–6.8 秒 |
| 操作错在哪 | terminal-run 完整输入、报错、局部高亮、改变输入、验证。命令来自示意文本，无需执行。真测另存原始记录 | 端口 6.8 秒，Docker 115.5 秒 |
| 内部结构如何影响结果 | layer-model 展开层次，抽出变化的部分后合拢。没有层次关系时另画路径、时间轴或场景 | Docker 57.8 秒，消息队列 317.2 秒 |
| 为什么眼前少了东西 | time-lens 让同一份动作在两种观察条件下重放，留出思考时间 | 原声重排 13–33 秒 |
| 请求、回执和处理结果有何不同 | mac-exchange 跟踪小票，mail-route 跟踪同一封信，其他题可另画路径 | Kubernetes 6.8 秒，哈希 137.7 秒 |

同一构图里可以多次改变主角。具体证据值得停住时停住。避免用循环波纹、空泛弹窗、放大整个画布或铺满无关粒子凑连续运动。上表不规定组件数量或使用顺序。已有组件讲不清时，按本题新做一个可重复取帧的 SVG、Canvas 或三维模型，接入 src/landscape/index.tsx、src/types.ts 和校验。复用缓动、光影、字号和入场习惯即可。

## 可运行样例

在项目根目录运行。样例 JSON 外层是渲染器的 props，正式期只取其中 lesson.scenes 的单个对象和必要素材。替换示例文字、来源、时间与 beatId，保持已确认旁白原话。示例本身没有发布授权和完整证据链。

| 命令 | 示例 | 产物 |
|---|---|---|
| `npm run preview:mail` | [邮件状态](../examples/mail-route.json) | qa/interface-lab/mail-route/demo.mp4 |
| `npm run preview:shots` | [读图、模拟终端和拆层](../examples/director.json) | qa/interface-lab/director/demo.mp4 |
| `npm run preview:lens` | [动作轨迹与采样实验](../examples/time-lens.json) | qa/interface-lab/time-lens/demo.mp4 |

- 新期默认 `stage=desktop`、`direction=cinema`，1920×1080、60fps，常用坐标系 1800×700。正片全程无顶部标题、系列名、期数或模拟角标。标准场景在中间安全区，保留软件自身的工具栏和底部字幕。用 `scene.shot.look` 选 `mist`（清透浅灰蓝）、`ink`（深黑蓝科技内核）或 `paper`（暖米纸生活比喻与史料）。移除 direction 可以复现旧桌面。无须动历史期。
- 近景版自动选择操作音，可用 `scene.shot.sound=false` 关闭，音源在 public/models/foley 和 public/models/desk-audio，触发映射在 src/landscape/director/Accents.tsx 和 accents.json。和画面一起跟随真实语句起点。旧版未启用时沿用纯旁白，使用用户原声前按其要求保留原始文件。检查合成后的声音，避免频繁响铃。拟声和示意波形不能冒充原记录。
- 所有 motionCues 都用所属场景的 beatId，估稿时 at 是场景内秒数。实际成音后读取该句的真实起始时间。若动作放不下，调整镜头和锚点，必要时新写更短动作，保持原声原速。选点、展开、读数分别留时间。完整脚手架用 check 校验，落地前按真实对齐重新校验。

### 换成自己的原件

在项目根 PowerShell 调用项目 Python。矩形为原始像素的左、上、宽、高。支持正向静态 PNG、JPEG、WebP。示例使用用户给过的八榜图。每张图按出现、框选绑定两个提示点，当前样例用两个已量字高的局部。素材按哈希存档到本期原件区和渲染镜像，输出当期 data/photo-*.json。新素材在当期另记来源、拍摄或查阅时间和使用范围。保留必要上下文，跨区域引用时添加独立图例或另作专用画面。

```powershell
$runtime = Get-Content runtime.paths.json -Raw | ConvertFrom-Json
& $runtime.workflowPython -B scripts/photo-shot.py --episode 完整期号 --file public/models/study/chart.png --capture --start 794 0 342 181 --rect 920 0 217 165 --point 1090 95 --glyph 13 --source 用户原图 --credit 用户素材 --use 内部演示
```

- terminal-run 的四个锚点对应输入、返回、改写、验证。output 一至四行，highlight 从零算。模拟终端只渲染文字。
- layer-model 的四个锚点对应合体、分开、抽层、还原。layers 从上到下二至五层，active 从零算。mail-route 的五个锚点对应助手声明、查看草稿、提交、服务受理、送达。真实产品状态需要另外取证。
- time-lens 专用于去而复返的短时事件。依次绑定原片、慢放、降采样、关闭回看、左右两帧、丢失片段、听觉线索、展开区间、加密回看。shot.track.frames 按时间排列 8∶5 静帧，首尾保持静止原位，动作留在垂直中央 76%。before 和 after 是事件两侧的采样时刻，start 和 end 是实际发生范围，review 的中心与事件中心相同。演示的波形是示意，窗口外沿用动作端点。真实片段有其他运动时需要按源视频时间读真实帧。
- 杯子、桌面、手指、杯把、光照和遮挡来自 [模型着色器](../scripts/models/tabletop.glsl)，由 [Python 脚本](../scripts/models/tabletop.py) 预渲染 181 张 WebP。换模型可另建着色器和素材目录。正式出片直接使用已算好的帧，重建才需 ModernGL 和可用 OpenGL 3.3。示例操作音可用 scripts/study-audio.py --tones 重新生成。
- 封面继续使用已有 MechanismStill，同一镜头选真实完成状态。可用单元名为 evidence、terminal、layers、player、settings、pair、audio、burst、draft、transfer。先检查目标单元在所选时刻可见。

## 现有检查流程里增加的复看项

照 START-HERE.md 生成连续检查片和 hold-analysis.json。新增 direction.metrics 和 direction.flags，实看对应区间。主体变化统计的口径与 11 条本机片一致。它只能定位段落，背景转场也会影响结果。整片变化偏小、首屏长停、长时间同一场景等会被标注。允许同场景连续讲解，也允许为阅读停留。不要靠闪屏或频繁剪切提高数字。

在已有 qa/motion-review.json 中增加 directionNotes 对象。opening 写出前五秒实际看见的矛盾，result 写出观众能从画面验证的结果。逐项以 flags 中的 key 为键写实看说明，指出对象、时刻、变化或停留理由。原有长停检查、证据文件和完整声音复核照常保留。脚本不会替人填写通过结论。换了素材、声音、文本、源码或对齐就按新签名重审。

