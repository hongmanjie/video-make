中文证据按 [source-translation-overlay.md](D:/CodexProject/video/references/source-translation-overlay.md)：原生中文优先，其次真实X／浏览器自带翻译；无法取得真实译后截图时用可编辑原位中文覆盖层并标“中文译制”，保留英文原件与SHA，复杂底色／图形不能安全覆盖才旁侧忠实中译。覆盖层与原图共用框选／缩放相机，模块完整进出选区；真实失败一次复用，不新增用户审批或TTS。

# 已选新闻的原帖证据优先｜2026-10-12

已选新闻来自某人的明确发言，优先采用该条原帖、同帖配图/视频，替代第三方摘要卡或只有几个大字的概括。制作范围仍是本期已选来源；允许为补这张证据定向打开已经登记的确切原帖，不扫描账号、时间线、无关回复或新增新闻。这个例外覆盖旧“必须有用户截图/上游原帖图才可回到 X”的笼统限制；不要求每期重新核验已保留的真实原件。

网页读一次并保存实际正文、作者、日期、URL、观察时间与原始截图。失败最多换一条有依据的同帖渠道，仍不可读则记录原因，采用包内真实原图/可追溯报道，不生成假原帖、不无限重试。英文证据尽量翻译：先原帖内置/浏览器真实翻译，实际不可用则先用标“中文译制”的可编辑原位覆盖层，复杂图形／底色无法安全覆盖才旁侧忠实中译。记录真实失败一次，不把译制层冒充原站翻译，不用AI重画来源，不以旁白解释替代中文画面。截图原生尺寸、字形高度按实际测量，不虚构高清、DPR或浏览器操作。

`register_selected_x_capture.py --date 实际期号 --source-id 实际来源ID --post-url 已登记原帖 --file 实际截图 --observation-file 实际观察JSON --name 唯一名 --reason 具体取材理由` 保存原件/哈希/尺寸及捕获回执，输出 sourceFields/evidenceFields。观察JSON包含实际 `url`、`observedAt`、`method`、`articles[0].text`。命令只整理已经发生的采集，不上网、不自动批准质量、不改文案。

来源记 `sourceOrigin=production-selected-x-capture`、`verificationBasis=selected-original-post-read`；证据用 `captureMethod=selected-source-browser-capture`，绑定 `selectedXCapture.receiptFile`。明确标识制作AI采集，不伪装用户附件/上游研究。全图与原件字节一致；局部保留真实无损 cropLineage。验证精确作者/status ID、原件哈希、实际尺寸和观察记录。来源改进不自动升级帖子里的传闻或预测为官方确认。

内部实看原帖、最终槽位和手机图。需要突出原话/数字时，先全帖交代身份，再按 source-focus-workflow 连续放大到语义完整局部。缺图不会强制用户填空截图审查；实际用户附件仍逐张审核。选择/事实/媒体/手机质量审核复用原有入口，不加新的用户确认。

同帖原视频可以用已登记截图作真实种子：acquire_visual_media.py 的 targetedX 使用 `seedOrigin=selected`、`seedFile=登记的原图绝对路径`、`seedReceiptFile=同一期捕获回执绝对路径`、原帖URL和具体matchReason；完整回执、原件哈希、尺寸和精确帖子绑定仍验证。不要将制作AI采集伪填user/research。它只允许这一已选帖的附件，不能据此扫描账号或回复；旧用户/研究种子继续复用。

当前执行 [evidence-selection-priority.md](D:/CodexProject/video/references/evidence-selection-priority.md) 的素材优先级及中文证据v2；此规则覆盖旧英文X只由旁白/要点解释的例外。首图420ms固定大小揭幕；同源局部鼠标按住框选后顺滑放大，实际自动入片并检查。

中文捕获操作与复用按 [chinese-capture-execution.md](chinese-capture-execution.md)：当前原帖可见“显示翻译”就实际使用并核实译后视图；网页正文截图和不可网页翻译的附件分开判断，不把当前期content_overrides中的通用unavailable工厂作为后续模板。原件与译后截图各自保存，译后图自己的裁切、标注和手机证明重新绑定；不追加配音或确认。
