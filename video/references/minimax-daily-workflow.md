# 日报 MiniMax：先尝试页面、只用终稿、每期一次｜2026-10-13

每期最多一次MiniMax合成。网页、API、用户手动生成、局部补句、重试、重开会话
和同一期修订共用这一次额度；失败、超时、取错稿也不能自动再合成。本期
2026-10-13已有20:51的配音，保留用户后来明确批准的复用，不再调用。

固定 speech-2.8-turbo、Chinese (Mandarin)_Warm_Bestie（温暖闺蜜）、
speed=1.2、vol=5、pitch=0；配置见daily-tts-profile.json。仅日报适用，热点不变。

## 先盘点已有结果，再实际尝试页面

制作AI先运行，不需要用户提供新的音频或审批：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/minimax_synthesis.py --date YYYY-MM-DD --status
```

已用/已有配音/状态不确定：从本期缓存、原始下载、MiniMax历史找回同一结果。
重下、导入、复用和本地后期不消耗新的合成次数；不得点“重新生成”，不得为了
过检查把旧音频哈希改成新稿哈希，也不得删次数记录、改期号或建修订绕过限制。

尚未用：查看本会话实际浏览器工具，优先操作可用的Codex内置浏览器。存在目标
标签就读它；没有MiniMax标签时，主动打开 https://www.minimax.cn/audio/text-to-speech 。
当前只开Google AI Studio、未看到MiniMax标签、尚未选择浏览器，都不算无法操作。
不从旧对话猜未登录，不把“只检查一次”理解为只盘点现有标签。

用当前工具实际观察目标页登录、编辑、型号与音色状态。登录可用就继续；只有
目标页确实要求登录、页面受阻，或实际发现本会话没有浏览器能力，才说明具体
缺口并提供手动交接。缺工具先检查可用/可发现工具，不能只因当前模型是Luna、
没预先打开标签或没有API Key就要求用户交语音。不复制cookie/token，不自动切
付费API、HD、Code默认型号或Qwen。

由制作AI记录真实尝试（实际观察必须替换，不要求用户写JSON）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/minimax_synthesis.py --date YYYY-MM-DD --record-access available --attempted-url https://www.minimax.cn/audio/text-to-speech --tool cua-browser --evidence "实际打开/读取目标页的工具观察与登录状态"
```

需登录用login-required，受阻用page-blocked；仍须提供目标URL。只有工具确实
缺失才用browser-tool-unavailable并保存实际能力检查证据。manual分支在浏览器
可用时失败，不能把人工交接当默认。

## 最后确认的版本进入唯一提交文件

最新已展示且用户确认/继续的定稿优先；确认前用户原文、AI改稿前版本、素材包
正文和旧聊天草稿不得拿来合成。先同步最新定稿到NARRATION_SENTENCES、
script/旁白稿.txt与.md及真实授权/handoff，再运行原编辑/来源检查。
存在旧文件或未同步改稿时内部修正；批准稿没变不再要求用户确认。

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/export_narration_draft.py --date YYYY-MM-DD --check
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_tts_chunks.py --date YYYY-MM-DD
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/minimax_synthesis.py --date YYYY-MM-DD --prepare-submission
```

这些命令不生成音频，不扣声贝。它们核对真实批准、最终审阅文件、当前语句和
input/minimax/narration.txt哈希，生成input/minimax/submission.json。
已有额度已用完会明确返回canSynthesize=false，继续复用。

浏览器操作者从submission.json读取text字段填网页，禁止在浏览器代码中手写
旁白、复制旧聊天字符串，或仅凭句数/字符数/看到首尾就称匹配。若当前工具
支持本地文件读取，可用fs.readFile读取该JSON；字段ID来自当前实际UI，不能
复用另一期编号。不用私有端点、隐藏页面状态或浏览器凭据操作。

填好后，按当前工具支持的可见UI/表单读取方式，读回文本框完整实际value，
保存为input/minimax/web-text.txt；不能复制源文件冒充网页读回。实看Turbo、
精确音色ID、1.2/5/0，保存observed-ui的settings.json。AX摘要截断全文时用工具
支持的完整读取/文本选择方式核对，不能凭摘要放行。不匹配就先换正确全文再读回。

## 唯一一次点击前登记

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/minimax_synthesis.py --date YYYY-MM-DD --commit-submit --route browser --web-text-file "YYYY-MM-DD/input/minimax/web-text.txt" --settings-record "YYYY-MM-DD/input/minimax/settings.json"
```

命令再次检查最新批准、文件和网页全文（仅容许CRLF及首尾空白差异）、实测
参数，并原子创建原期号的次数记录。成功后紧接着只点击一次生成。快照陈旧、
旧稿、HD或倍率错误在登记前失败，不消费额度；内部修正再检查。

请求发出后，页面慢、模型截断、质量失败、下载菜单异常，都不能再点或换路线。
只等这次结果、读取历史、重新下载同一结果并留实际日志。确有不可修复缺陷时
报告具体情况；“继续”“修图”“重新渲染”不是追加声贝授权，也不自动要求
用户重配。只有用户另行明确允许额外合成，才按新授权处理。

次数文件在output/minimax-synthesis-budget/原期号.json。会话/修订不重置，并发
最多一个登记成功；崩溃留下的半条记录也不自动放行第二次。记录包含当时全文
和哈希，不能事后覆盖成新文案冒充提交正确。

## 手动只在实测不可操作后使用

记录真实页面/工具缺口后才交input/minimax/README.md及唯一终稿。制作AI在
手动交接前用同一prepare-submission与--commit-submit --route manual登记额度；
用户只复制该完整定稿、固定参数、生成一次并官方无水印下载，无需写JSON或
再试听。用户原件也计本期一次，已有配音时不要再次要求用户生成。

已单独授权API凭据及计费时，仍固定型号/音色/倍率和最终payload，共用额度；
Audio声贝、Code/M Plan积分与API余额不承诺互通，当前流程无需API Key。

## 导入、后期和检查

优先官方MP3(无水印)。下载菜单出错先找回同一结果，不重新合成；保留原件及
标识，不自行剪水印。制作AI填真实settings.json后：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/daily_minimax_tts.py --date YYYY-MM-DD --import-audio "实际原始下载文件.mp3" --route browser --settings-record "YYYY-MM-DD/input/minimax/settings.json"
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/align_voiceover.py --date YYYY-MM-DD
& D:/CodexProject/tools/voxcpm2/.venv/Scripts/python.exe D:/CodexProject/tools/audio-analysis/analyze_voice_prosody.py --date YYYY-MM-DD
```

导入把实际已有音频登记为额度已用。历史提交没有网页核对记录时如实记录，
不编造已按新规则检查。用户明确要求沿用现有声音时，保留真实指令与事实差异；
AI不能自行把错稿当作新确认稿、事后改哈希或掩盖事实冲突。

后期1.0倍速、保留源气息/停顿，仅按实测常数增益维持约-19.8LUFS、真峰值上限
-1.5dBTP，不叠旧Qwen1.06倍速或固定2.5增益。系统音色无需Qwen克隆参考/seed/
试听。解码、削波、实际ASR内容、句边界和逐句测量仍检查，ASR不等于审听。
可感知时真实检查，不能时review_voice_objective.py诚实not-performed。
接着build_timeline、generate_captions及原证据/动效/封面/渲染/终检。合成后不能
用“只修失败段”再耗一次；可做不改口播内容的本地修复及已有结果恢复。

依据：[Audio声贝范围](https://www.minimax.cn/audio/doc/payment-policy.html)、
[官方TTS型号与参数](https://platform.minimax.cn/docs/api-reference/speech-t2a-http)。
本次巩固未调用合成，不增加声贝开销。
