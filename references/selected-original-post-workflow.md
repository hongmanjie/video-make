中文覆盖按 [原文原位翻译](D:/CodexProject/video-v2/references/source-translation-overlay.md)：只译镜头需要观众阅读的大段英文文章正文，按完整意思写自然中文，匹配原图背景、字号和版式，在原文字区完整覆盖。图表、榜单、价格表、短帖、按钮、单个标签和型号保留原样。画面不出现「中文译制」、旁注或图外译文板。保留原件、网址、哈希和原文；实在盖不自然就用可读的同源中文或保留英文用旁白讲清。

# 已选新闻的原帖证据优先｜2026-10-12

已选新闻来自某人的明确发言，优先采用该条原帖、同帖配图/视频，替代第三方摘要卡或只有几个大字的概括。制作范围仍是本期已选来源；允许为补这张证据定向打开已经登记的确切原帖，不扫描账号、时间线、无关回复或新增新闻。这个例外覆盖旧“必须有用户截图/上游原帖图才可回到 X”的笼统限制；不要求每期重新核验已保留的真实原件。

网页读一次并保存实际正文、作者、日期、URL、观察时间与原始截图。失败最多换一条有依据的同帖渠道，仍不可读则记录原因，采用包内真实原图或可追溯报道。短帖用原图；确实需要读的大段英文正文才在原文字区覆盖中文。截图尺寸、字形高度按实际测量，不虚构高清、DPR 或浏览器操作。

`register_selected_x_capture.py --date 实际期号 --source-id 实际来源ID --post-url 已登记原帖 --file 实际截图 --observation-file 实际观察JSON --name 唯一名 --reason 具体取材理由` 保存原件/哈希/尺寸及捕获回执，输出 sourceFields/evidenceFields。观察JSON包含实际 `url`、`observedAt`、`method`、`articles[0].text`。命令只整理已经发生的采集，不上网、不自动批准质量、不改文案。

来源记 `sourceOrigin=production-selected-x-capture`、`verificationBasis=selected-original-post-read`；证据用 `captureMethod=selected-source-browser-capture`，绑定 `selectedXCapture.receiptFile`。明确标识制作AI采集，不伪装用户附件/上游研究。全图与原件字节一致；局部保留真实无损 cropLineage。验证精确作者/status ID、原件哈希、实际尺寸和观察记录。来源改进不自动升级帖子里的传闻或预测为官方确认。

内部实看原帖、最终槽位和手机图。需要突出原话/数字时，先全帖交代身份，再按 source-focus-workflow 连续放大到语义完整局部。缺图不会强制用户填空截图审查；实际用户附件仍逐张审核。选择/事实/媒体/手机质量审核复用原有入口，不加新的用户确认。

同帖原视频可以用已登记截图作真实种子：acquire_visual_media.py 的 targetedX 使用 `seedOrigin=selected`、`seedFile=登记的原图绝对路径`、`seedReceiptFile=同一期捕获回执绝对路径`、原帖URL和具体matchReason；完整回执、原件哈希、尺寸和精确帖子绑定仍验证。不要将制作AI采集伪填user/research。它只允许这一已选帖的附件，不能据此扫描账号或回复；旧用户/研究种子继续复用。

证据顺序与长英文翻译按 [证据优先级](evidence-selection-priority.md)。帖文需要展示完整页面时保留全宽并用正文推进。独立截图切换和同源框选以现行动效库及实际帧为准。 [动效库](effects-library/README.md)
