# 早期视频与证据标注记录

以下章节保留当时的用语及参数，供对应历史期查阅。新期的取材、画幅、中文处理和读图方式以 [当前制作流程](production-flow.md)、[视觉制作](topic-visual-production.md) 和 [逐图构图](editorial-image-workflow.md) 为准。配音见 [当前导演稿](tts-direction.md)。

## 历史原文

## 2026-09-29：重点动效、舒展裁图、音乐点阵与提速

图片入场/切换以topic-image-motion.md为当前约定：新期首图680ms内强入场、不同图片向上覆盖，同源框选放大优先，原标记/译制保留。首文本默认marker-focus完整重点逐行蓝色选区；下文push-highlight/underline是保留的可选效果，不恢复为首文本默认。其余媒体、背景或执行流程见 `references/visual-rhythm-and-efficiency.md`。新期第一张文字证据本身（后面的重点图不能替代）必须实际使用预设并检查，纯视频不凑图；派生文字图不得裁成过窄碎条。新期默认已采纳的深紫字符扩散 purple-code-rhythm，波纹传播/消退 1.2×，旧 rhythmic-dots 可显式切换。固定 BGM 以最终配音有效 RMS 的 32% 内置成片，零秒一次已选鼠标点击；停止旁白的独立插片暂停音乐并续播，新版背景跟随同一音乐时钟，详见 background-candidates.md。检查帧共用打包/浏览器，固定 seed42、复用有效音频，不批量扫 seed 追门槛余量。覆盖下文旧的“动效全部建议”和“点阵只静止”，不改变真实 QA、不新增用户确认、不重做历史期。

## 2026-09-26：作者原版演示与简明初稿

优先遵循项目根目录 `references/creator-demo-workflow.md`：从用户具体推文截图定向定位并获取同一作者、同一作品的原视频，允许该范围的 X 检索/访问/下载，不扩展新闻扫描；这覆盖旧的 X 全面禁访下载条款。新闻输入仍为 user-supplied-only。V5 素材不显示来源/资料身份角标，相关信息只在内部留档。案例型初稿先用具体成果抓住注意，再讲可见细节和关键做法，保持简单清楚；初稿前就寻找核心演示，不等锁稿后才发现无片可用。只在完整文案初稿处等用户一次确认。

# 视频选材与证据动效

此规范补充 media-sourcing-and-quality.md、visual-v5.md。只在初稿等用户一次确认，选片与动效均由制作 AI 内部完成。

## 发布会新闻先找回放

用户只提供推文截图也要主动找本题视频。发布会、产品上线或功能演示：先查看本次活动官网/直播页，再找官方频道本次 keynote、分场回放或官方独立 demo。OpenAI 可从 https://openai.com/live/ 、https://openai.com/devday/ 和 https://developers.openai.com/learn/videos 进入；检索带实际年份、活动名、产品名，不凭旧链接猜本次 URL。X 仅按 creator-demo-workflow.md 定向定位同一作者同一作品原视频，不扩展新闻扫描。

找到后核对活动年份、上传者与产品版本；用章节、字幕或实际拖动定位对应演示/发言，看片段后决定是否采用。不能把搜索摘要当作已经看过视频。下载工具输出章节和字幕语言用于定位，不把字幕自动当作事实确认。

优先级：本次直接对应的演示/发布片段 → 同产品或当事人的相关资料 → 有具体解释作用的场景视频 → 稳定的相关图片。不是只要有回放就整段铺底，也不只截一个演讲者静态截图。关键原话、价格和图表用真实图片，背景介绍、衔接或能力过程优先实际视频。按叙述段落连续用一个片段，不逐句换镜，不规定视频比例。

用户所称“伪证据”按说明性画面处理：purpose=illustration、relevance=context、whyThisFrame 写关联；不能算独立事实证据。往届身份仅在内部记录；靠选材与准确旁白保持事件关系，V5 不显示 contextLabel。同一视频中只挑与当前句子有关系的部分，来源和真实原片时间区间留档。

## 获取工具

已安装本地独立媒体运行时，不更换 Qwen 或 Remotion。依赖固定在 tools/media-requirements.txt，缺失时用项目 workflowPython 执行 `-m pip install --target tools/media-runtime -r tools/media-requirements.txt`。

所有命令从项目根目录用 `scripts/run_python.ps1` 调用：

```powershell
# 已找到的实际视频链接；只读元数据，取得时长、发布者、章节等
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/acquire_video.py --url 实际链接 --output-dir 日期/input/video-sources --name keynote-metadata --reason 对应本题的理由
# 确认片段后下载；start/end 是原片真实秒数，不是成片旁白时间
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/acquire_video.py --url 实际链接 --download --start 600 --end 612 --output-dir 日期/public/assets --name keynote-demo --reason 对应的演示或发言
# 已有本地原片：精确截段，保留原片哈希，输出静音 H.264
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/acquire_video.py --local 原片绝对路径 --start 600 --end 612 --output-dir 日期/public/assets --name local-demo --reason 当前画面用途
```

下载会留下 receipt，记录来源、上传者、日期、原片范围、本地时长/像素与哈希，失败也留具体原因。每次使用独立 name，不覆盖原文件/失败记录。已下载区间的 cue 使用本地 trimStartMs=0、trimEndMs≤receipt.localRangeMs[1]，不要再填一次原片的 600 秒。登记 SOURCES/evidence 与 qualityReview 仍走现有流程；工具不会自动标成官方或审看通过。

单次获取默认最多 120 秒，超时停止此次下载及子进程并留失败记录；不会无限卡住制作。普通网络超时可有限重试，登录/反爬限制直接换来源。Windows 系统已有网络代理自动沿用，不输出代理配置、不另行配置账户。

“有链接”“可下载”“所选片段清楚且合用”是三件事。遇到未开播、回放未公开、登录/地区/反爬限制，不循环空等或让用户补素材；有限尝试同主题官方独立演示、另一原始公开来源，仍无合适视频则用图片并在本期镜头计划记录实际尝试与回退原因。不要绕过访问限制。是否有回放只能在本次制作时实际确认。

## 固定证据模板

默认为开头的有效证据、正文最重要的落点选择一两次强调；是编辑默认，不是必须凑够的配额。普通图在入场/换图完成后保持静止，视频不额外加图片推近。不要照抄参考片中推近到裁掉正文边缘的处理。

| 名称 | 效果 | 使用位置 |
| --- | --- | --- |
| marker-focus / push-highlight | 原图静止，完整重点按原图换行依次划入平直浅蓝选区；每行约 420–440ms，全部完成后保留 | 开头的关键原话、决定新闻角度的完整句子 |
| underline | 原图静止，平直细下划线在实测目标行字形下方留小间隙，420ms 内划入，保持到镜头结束 | 金额、日期、很短的重点原话 |
| focus-box | 原图静止，淡紫完整细框在 180ms 内显现，不逐边绘制、不闪烁 | 对比项、表格中的完整行或关键结果 |

完整目标与逐行测量以 [topic-visual-production.md](topic-visual-production.md) 的重点标注一节为准。色块固定浅蓝 `#236FEA`、25% 透明度，直角矩形，无上下描线或起伏边缘。只用在字形本来清楚的截图，不改源图、不补字；深色图或色块降低对比时换 underline/focus-box。多行原话用同一完整 targetText 的 lines 逐行测量并顺序标完，不能只标半句或波及相邻行。图表完整柱体从柱顶到基线；型号、数值、比较关系一起读得清，交错标签用完整区域框选。不用箭头乱指、弹跳、反复呼吸或逐字动画。

在本期 content.py 导入 `from evidence_presets import apply_evidence_preset`，将已有真实 media 传入：

```python
media = apply_evidence_preset(
    media, "push-highlight",
    targets=[{"x": measured_x, "y": measured_y, "width": measured_w, "height": measured_h,
              "targetText": "原图实际文字", "factId": "本句已有事实ID"}],
    reason="开头强调这句原话为什么构成本期新闻",
)
```

坐标为源图 0–1，保留 sourceId、factId、targetText。helper 生成现有 focusPush/callouts 字段，自动清除旧质量批准；图片、边框和标注共享变换。圈/框仍完整闭合；仅新增 highlight 和 underline 的单次 sweep。startMs/drawMs 是镜头内动效时间，不是用来猜口播位置；若必须在念到某词时启动，先用实际对齐 anchorText 开始该 visual，再调用模板。

保持重点所需的阅读时间，不为了播完模板延长配音或塞半秒闪回。相邻镜头继续同一图同一重点时合并保持，不重复套入场。渲染检查包含推进开始/结束、色带扫过中途和停留帧，以及手机尺寸；先看实际画面，再保存真实 qualityReview/annotationReview。工具记录、模板和自动测试均不能替代实际审看。

制作时读 build_timeline 自动生成的 qa/visual-plan-audit.json。无动效/全静图建议需做编辑判断：选择合适模板或连续视频，已有画面足够清楚则在制作笔记说明，不硬凑。render:inspect 自动覆盖动效中途与停稳帧，哈希未变的像素可复用，质量批准不可自动复用。
