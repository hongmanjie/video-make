# 早期 V5 视觉数据与复核记录

以下章节保留当时的用语及参数，供对应历史期查阅。新期的取材、画幅、中文处理和读图方式以 [当前制作流程](production-flow.md)、[视觉制作](topic-visual-production.md) 和 [逐图构图](editorial-image-workflow.md) 为准。配音见 [当前导演稿](tts-direction.md)。

## 历史原文

新期证据动效、两行标题和中央水印按 [topic-visual-production.md](D:/CodexProject/video-v2/references/topic-visual-production.md) 执行，截图类型、原片接续与动作落点见 [证据动效库](D:/CodexProject/video-v2/references/effects-library/README.md)。

现行逐图取景和动效按 [逐图构图与审看](editorial-image-workflow.md) 执行。方向 v3 的首张文字图标注和同源框选由制作 AI 按内容选用。下文有强制标注的说明适用于旧期。

## 2026-09-29：重点动效、舒展裁图、音乐点阵与提速

媒体、背景或执行流程以项目 `references/visual-rhythm-and-efficiency.md` 为最新约定。新期第一张文字证据本身（后面的重点图不能替代）必须实际使用预设并检查，纯视频不凑图；派生文字图不得裁成过窄碎条。新期默认已采纳的深紫字符扩散 purple-code-rhythm，波纹传播/消退 1.2×，旧 rhythmic-dots 可显式切换。固定 BGM 以最终配音有效 RMS 的 32% 内置成片，零秒一次已选鼠标点击；停止旁白的独立插片暂停音乐并续播，新版背景跟随同一音乐时钟，详见 background-candidates.md。检查帧共用打包/浏览器，固定 seed42、复用有效音频，不批量扫 seed 追门槛余量。覆盖下文旧的“动效全部建议”和“点阵只静止”，不改变真实 QA、不新增用户确认、不重做历史期。

## 2026-09-26：作者原版演示与简明初稿

优先遵循项目根目录 `references/creator-demo-workflow.md`：从本期截图、链接或主题主动定位并获取原片/补充视频，允许本题范围的 X 检索/访问/下载；具体作品仍保持同一作者、同一作品；这覆盖旧的 X 全面禁访下载条款。本期相关 X 素材允许制作 AI 主动查找/下载。V5 素材不显示来源/资料身份角标，相关信息只在内部留档。案例型初稿先用具体成果抓住注意，再讲可见细节和关键做法，保持简单清楚；初稿前就寻找核心演示，不等锁稿后才发现无片可用。只在完整文案初稿处等用户一次确认。

## 2026-09-24：发布会回放与固定证据动效

涉及视频选材或证据动效时，读取项目 `references/video-and-emphasis.md`。发布会新闻主动找本次官方回放/独立 demo，核对年份和片段；使用 acquire_video.py 获取元数据与真实视频并保留 receipt，不能把找到链接当作下载成功。找不到合用片段则内部换相关资料或稳定图片，不新增用户卡点。相关资料画面使用 illustration/context，身份信息仅在内部记录，画面不额外加角标。

关键图片可直接调用 evidence_presets.apply_evidence_preset：push-highlight（轻推近后淡红高亮）、underline（下划线划入）、focus-box（完整细框显现）。通常开头或正文重点用一两次，不作配额、不逐图动效。新增 highlight 的透明色带与 underline 可单次 sweep；圈/框仍完整闭合，覆盖旧的 type 仅三类要求。动效与原图共享坐标、读字时停稳，保留实际源图及手机渲染检查。

## 2026-09-23：局部证据、真实检查与连续制作

先读项目根目录 `references/evidence-presentation.md`。本节覆盖旧的“图表只能裁空白”“禁止显示放大”“所有字形必须 36px”和手工切换活动期建议。新图像使用 presentationPolicyVersion=2：区分完整可读图、全图概览和语义完整的局部；存原图、精确裁切坐标与哈希，不重绘或伪造高清。新期媒体顶边，关键内容在手机窄窗内复核。`render:inspect` 独立生成检查帧，不改活动期，不依赖尚未完成的发布质量记录。实看后记录观感，不能以像素测量冒充查看。仍只在文案初稿处等用户确认，音频主观审听不可用不增加用户卡点。

仅有语速通过不能证明无漏句或复读。继续 audio policy 3，不另加 ASR 转写轮次或总相似度内容门禁；现有强制对齐中没有观测依据的长中文短语必须拒绝补造时间戳，内部修复受影响段后重对齐。用户指出的“同一天／发布”断点和“十…十美元”属于局部修复点；不要通过压缩所有短静音或改写字幕掩盖。显式小额货币读法仅在 TTS 层规范为连续中文，确认稿与字幕原样保留。

默认按叙述段落稳定用图或相关视频，不按每句换镜、不频繁图视频交替。时间戳是辅助信息，不单独裁成碎条；相关/次相关真实视频均支持，次相关注明用途，不能冒充本次产品效果。实际找过仍没有合适素材时可保持一张相关完整图片，不凑视频比例。

# V5 视觉数据与复核

新期 `TOPIC.visualPlan` 使用 `layoutVersion: 5`、`backgroundMotion: "purple-code-rhythm"`、`rhythmOffsetMs: 0`、`directionPolicyVersion: 2`；已采纳背景的 1.2× 波纹与固定 BGM 同步规则见 background-candidates.md。旧 rhythmic-dots 路由/组件保留可切换。旧 static/aurora 保留原静态显示。上部艺术字保留。证据槽仍为 1080×820，移动至 y=380；几何映射不变。字幕区 y=1220，要点区 y=1410，底部保留平台安全空间。

新期 `TOPIC.keyPoints=[]`，底部用于字幕。两行主题标题、正文水印、图内翻译和动效与旁白的匹配在原 `visual_review` 中实看。

图片效果 `imageEffect` 可为 `none` 或 `gentle-reveal`。后者只用于无关键文字、无标注的真实视觉图片，完整 contain 画幅从 0.97 放至 1；不裁掉边缘。视频沿用真实 trimStartMs/trimEndMs 与静音播放。取不同片段可以复用原视频，每次说明 whyThisFrame。

标注对象保留 `{id,type,x,y,width,height,sourceId,factId,targetText,reason,startProgress,endProgress}`。x/y/width/height 都是原图的 0–1 坐标；type 只准 box/circle/underline。显示完整闭合轮廓，用透明度出现，不用会留下半个框的描边动画。只用于 contain、居中的图片；阅读时保持稳定，短暂 focusPush 时标注与图像共同变换。

`annotationReview` 需绑定 `assetSha256`、`signature` 和 `renderedFrame`（本期实际校验帧路径）、`renderedFrameSha256`，并保留现有五项观察布尔值与 status。signature 由 `scripts/visual_v5.py` 的 `annotation_signature(media)` 计算，涵盖原图尺寸、展示方式、标注内容。正式门禁检查文件哈希；画错、遮字、落在留白、标注与旁白不符由制作 AI 看实际帧后修正。工具只能证明绑定一致，不能证明语义正确。

无复核记录时正式画面不显示标注。用仅供内部校验的 `--props` 中 `annotationInspection: true` 渲染标注帧；主渲染封装不传此参数。先保存校验帧并检查，再填写记录、注册证据、运行正式检查。不要把 `needs_review` 自动改成 passed。

V5 同一 cue 内的第二个及后续 visuals 通常填 anchorText；有明确编辑用途的短闪例外见下文。anchorText 选本句中唯一出现的一段文字。build_timeline 用最终音频 referenceCharTimings 找切换时刻；第一镜头从 cue 开始。不得用 startProgress 估算口播位置。新增来源类型 official-image / product-ui / source-article / source-image / source-video，后两类保留真实来源身份，不伪称官方。

最终音频、对齐文件、content.py、cue、字幕与 topic/sources 由 data/timeline_build.json 绑定哈希。改标注或要点后重新 build_timeline；只有音频或旁白改变才重新生成对应音频/对齐，视觉修改不虚构新的口播时间。用户截图 capturedAt 未知时留空，registeredAt 仅表示本地登记时间。

制作默认视频主导、重点图片切入；支持相关/次相关说明性视频。来源范围与清晰度要求以 `media-sourcing-and-quality.md` 为准。新期每次素材使用必须有 purpose/relevance 和实际 qualityReview；视频须填明确 trimEndMs。记录签名由 probe_media_quality.quality_signature(media) 计算。


## 信息聚焦与短特写

按 [visual-reading-and-story.md](visual-reading-and-story.md) 以整段观看目的组织画面。一张图或一段视频可跨多个 cue；语句边界不是新镜头。文字涂色不再缩放全图，旧 focusPush/gentle-reveal 字段保留读取但渲染不执行装饰推近。需要比较局部时才用真实同源 SourceFocus，保留完整语义；用户要求的长截图则固定倍率连续阅读。

长图 scroll 可与同一源图上的标注共用：from=to 停稳，或 holdStartMs 覆盖绘制全过程；目标完整进入视口才显示。标记期间不追着文字滚动，不叠加 camera/focusPush。scripts/prepare_scroll_reading.py 从原件实际像素生成多 cue 阅读补丁，随后按现有真实 QA 检查。保留来源、单位、比较对象及图例，改变动效必须使旧视觉审核失效。

新信息先留足理解时间。长帖不要求观众读完，只展示当前要读的关键句；停留依据最终口播、文字量和实际预览判断，不统一规定半秒、五秒或每隔几秒切一次。0.5 秒闪现适合重复画面的回闪、无需读字的反应或纯视觉节奏点，不作为首次展示重要反驳原话的默认时长。

同 cue 后续 visual 优先用 anchorText 绑定音频。确需短闪时可用 `afterPreviousMs:500,editorialReason:"此前已展示的画面回闪"`，从上一镜头实际开始起 500ms 切换，且落在真实对齐 cue 内；不据此估算口播时间。短镜头直接切入，避免淡化占用阅读时间。每次媒体使用仍检查来源、清晰度和实际呈现。

## 切换与可读性

新期图片切换按topic-image-motion.md：首图evidence-rise-v1固定尺寸上揭；不同图片stack-cover-up-v1向上覆盖；相同asset不重播，同源SourceFocus计划优先排除覆盖，各图按实际尺寸独立contain。无此新策略的历史V5保留cut/dissolve旧逻辑；视频边界仍沿用既有处理。不能把普通换图当作原图到局部的框选引导，不把两页文字叠化。

文字、图表与表格填写 `readability: {mode:"text",targetText:"实际关键字",sourceTextHeightPx:实际测量值}`。机器按真实安全区尺寸计算字形高度；新期按 [手机剪辑步骤](phone-editing.md) 检查关键字高和停读，完整图/概览/真实局部的实际可读性按 evidence-presentation.md 执行；记录计入质量签名。不要用行距或猜测代替实测字形高度。

## 背景层与素材细框

单热点保持深紫底：新期默认紫色字符扩散 purple-code-rhythm，波纹 1.2×、歌曲拍点原速；旧点阵 rhythmic-dots 与 static/aurora 均保留独立路由，不批量改历史期。正式 BGM、零秒点击与独立插片暂停/续播按 background-candidates.md。正文素材区透出统一背景，不再叠大块暗色横带或模糊截图铺底。图片与视频统一淡紫 1.5px 细框和轻阴影，框在真实 contain 边界外侧 4px，不覆盖源像素、不用圆角裁掉四角。保留既有 24px/8px 安全区与证据清晰度。构建时间轴时实测图片和视频尺寸，用相同矩形放置边框、素材及标注；旧缺尺寸的视频暂以安全槽描边，重建后自动准确贴合。此调整不增加切镜、入场动画或新的确认点。
