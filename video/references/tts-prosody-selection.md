# TTS语气、气息与模型选择｜2026-10-13

MiniMax日报执行三条：先实际打开/读取Audio目标页面（没有标签不等于无法操作）；只从最新已确认的终稿文件读取全文，填页后读回完整value核对；每期最多一次合成，网页/API/手动/局部补句/重试共用额度，会话或修订不重置。先用scripts/minimax_synthesis.py --status盘点已有结果；消费前用--prepare-submission和--commit-submit绑定终稿、网页全文和次数。失败/超时只恢复同一结果，不自动再生成、不新增试听确认。详细命令见 [minimax-daily-workflow.md](D:/CodexProject/video/references/minimax-daily-workflow.md)。

2026-10-13用户已结束试听并要求固化：后续日报按 minimax-daily-workflow.md 和 daily-tts-profile.json 默认MiniMax Audio正式配音，speech-2.8-turbo、Chinese (Mandarin)_Warm_Bestie、speed=1.2、vol=5、pitch=0。本次只接入规则与流程，没有生成新音频或改历史成片。热点仍保留B版Qwen/seed451830/1.1；下文小样、1.15等是历史比较回执，不能覆盖现行参数。1.7B和IndexTTS仍未实跑。


## 用户指定的MiniMax模型、音色和费用策略

当前日报已选 speech-2.8-turbo 与试听过的 Chinese (Mandarin)_Warm_Bestie（官方名温暖闺蜜，用户称温柔闺蜜）。本次不再寻找Podcast_girl或更换音色、升级HD。历史选型偏好与公开音色表结论保留供以后明确选型使用；Audio声贝有限，成功音频复用。新期生成前实看完整参数，页面默认值不能当已核验参数。

用户要求保持当前音量、语速改1.2：后续生成端speed=1.2、vol=5、pitch=0，不做新试听。已接受的历史vol5等效试听来自vol2原件额外常数增益2.5，约-19.8LUFS/真峰值-4.81dBTP，无削波，并非重新云端vol5生成。后续导入按实测常数增益保持这一响度基准和峰值上限，不能再固定乘2.5或叠旧Qwen1.06倍速。最新试听指针仍如实指向历史1.15音频，不把元数据改为未生成的1.2；现行配置以daily-tts-profile.json为准。

后续正式制作优先用户已领取声贝的Audio页面，缺可操作登录时可手动生成/导入。Audio声贝、Code/M Plan积分、API余额/语音资源包分别记录，不能承诺互通；网页折扣不直接套给API。此前2026-10-13核对的API Turbo价格为2元/万计费字符，汉字计2字符，实际付费调用前仍核对账户权益。

固定制作若采用API，明确传入model与voice_id，按新闻/完整意群生成并缓存原件、参数、文本哈希和回执；成功段复用，只修失败或确有听感缺陷的段。同模型/音色并无页面必然更好或API必然更好的已测结论；API的优势是参数固定、自动落盘和有界恢复。不逐短句拼接，不批量添加长停顿/吸气；几百字小样/常规稿在同步HTTP长度范围内即可，不为它增加长文任务门禁。网页下载权益以本账号实际界面为准。本账号已实测通过官方MP3(无水印)选项成功下载，没有额外扣声贝、订阅或充值；后续日报优先这一官方选项，不能因为早期条款提到带水印就默认无水印不可用。若已有权益发生变化，记录实际限制，不自动开通付费。

用户听到的末尾“嘀嘀嘀”来自第一次选择MP3(有水印)的原件：ASR末句结束后约30.3秒测到高纯度1kHz音调，结合官方API对末尾音频节奏标识的说明，支持平台音频水印归因，不能当成文案尾部/模型截断反复重抽。现已通过官方MP3(无水印)入口下载新小样，没有自行移除标识，也不移除AIGC元数据。原件和下载类型都留存。API的aigc_watermark默认false，与网页下载选项分别记录；Audio声贝仍不承诺可支付API。

MiniMax Code宿主有内置mcode-tools Connector，可先 tools --keyword synthesize_speech、再 tool <实际tool_name> 查schema，最后 call <实际tool_name> --args-file <JSON文件>。它依赖宿主提供的短期OAuth认证环境，不是任意PowerShell中可复用的网页登录或Audio声贝API。mmx是另一套官方CLI，支持 --model speech-2.8-turbo、--voice 和 --text-file，但使用其自身支持的账户权益。当前免费Code试用工具未暴露/返回底层模型；不能用未知型号的Code回执宣称满足用户Turbo要求。

本次Audio用户自行登录后显示10000声贝；只生成一次同稿Turbo＋温暖闺蜜小样，合成端语速1.1、音量1.5、声调0，余额9831，实际扣169声贝。免费带水印MP3原件已下载，时长30.765秒，完整解码及本地ASR观察覆盖末句，尚无Codex主观审听；不凭这些指标称语气已修好。没有新订阅、充值、音色复刻、后期变速、额外增益或水印去除，没有替换正式声音。文件、参数、内容观察和证明在 ../../.migrations/video-organize-20261127/archive/video/output/tts-prosody-20261013/minimax-audio-turbo-audition.json 与 minimax-audio-turbo-result.png；此前Code/Qwen试听保持原件。

用户改为语速1.15、音量2后第二次同稿生成，余额9831→9662，又扣169声贝；使用官方MP3(无水印)下载，没有额外扣声贝。新原件28.087秒，44.1kHz、单声道128kbps，完整解码与本地ASR观察覆盖末句，未做后期增益或变速、未主观审听、未替换成片。此为保留的第二次云端合成原件；当前默认和试听版本见本页最新设置及latest，latest指向 ../../.migrations/video-organize-20261127/archive/video/output/tts-prosody-20261013/minimax-audio-latest.json；首版1.1/1.5及Code/Qwen文件保留为历史比较。

用户再次反馈音量偏小后，当前latest已指向本地vol5等效WAV及 minimax-audio-turbo-audition-1p15-vol5-equivalent.json；额外增益2.5（约+7.96dB），没有重新生成或再扣声贝。网页后续参数已设vol=5、speed=1.15，截图为 minimax-audio-turbo-parameters-1p15-vol5.png；网页播放器里原来已经生成的音频仍是原件，本轮新版试听应使用本地WAV。

依据：
- Audio声贝用途/下载权益：https://www.minimax.cn/audio/doc/payment-policy.html
- API计费/字符口径：https://platform.minimax.cn/docs/guides/pricing-paygo
- API系统音色表：https://platform.minimax.cn/docs/faq/system-voice-id
- 账户实际音色查询：https://platform.minimax.cn/docs/api-reference/voice-management-get
- HTTP模型/停顿与气息参数：https://platform.minimax.cn/docs/api-reference/speech-t2a-http
- Code Connector用法：https://github.com/MiniMax-AI/minimax-code/blob/main/packages/local-runtime/assets/skills/mcode-tools-master/SKILL.md
- Code宿主认证：https://github.com/MiniMax-AI/minimax-code/blob/main/packages/mcode-tools-host/README.md
- mmx明确模型/音色参数：https://github.com/MiniMax-AI/cli/blob/main/src/commands/speech/synthesize.ts

## 先定位自然度问题

停顿数量正确、ASR读全、音色身份相近，都不能证明语气、换气或接缝自然。2026-10-12日报修订的真实标题输入是“欢迎收听今天的 AI 晚报。Tibo。28天更新。之day 7。”；用户反馈“之”与“day7”之间过长、带单音节卡顿，仍为未解决听感缺陷。原稿确实是28天，不能把用户举例的“8天”自动当成事实变更。

这段至少有输入韵律问题：标题式串词被硬分成碎句，“之day 7”也不是自然独立句。短片段的起声/句末和中英切换更难连贯，增加句号或后贴静音并不等于修复。异常单音节来自原始生成、后处理还是拼接，要对照同一真实raw和最终音频定位；没有实际听音能力不凭描述下定论，不再写“听感已解决”。已知反馈见该期qa/listener-feedback-20261013.json，客观检查不能把它清空。

锁稿前将标题信息改成口播意群，例如“Tibo 的28天更新，来到第7天。GPT-6.1 Sol，默认上下文……”；事实/编号仍核验，品牌和型号保持原英文。day7是日序表达，可在初稿中写“第7天”，这不等于把模型名改成中文谐音；已批准正文不擅改，先前只授权修标点时仍保持原词。字幕分行不是TTS切段，优先完整语义句组，别把连接词或一个英文词独立生成。

参考音频的说话方式也影响克隆韵律；保留音色与改善叙述风格分开评估。后期保留真实尾音和正常气息，不每句强贴长静音/吸气音，不用整体加速掩盖短句跳变。日报具体静音策略见voice-short-phrases.md；热点保持自己当前后处理，不因本页讨论自动迁移。

## 候选和可验证能力

| 候选 | 官方能力与本项目取舍 |
| --- | --- |
| Qwen3-TTS 1.7B Base | 可沿用参考音频+文字的克隆方法，适合与现有0.6B作同参考比较。Base官方能力表没有正式instruction风格控制；CustomVoice/VoiceDesign是不同模式，不能把它们的语气控制能力直接算到Base克隆上。参数更大不保证这个短句更自然，也不保证本机更快。 |
| IndexTTS 2.5 | 官方2026-08-10发布，支持中英等5语种、细粒度情绪、语速和读音控制，声音身份与情绪控制可分别评估。它是另一个需安装和接入的本地引擎，适合作为语气控制候选，不先改两项目正式配音。 |
| MiniMax Speech 2.8 HD/Turbo | 当前同步API明确提供这两个型号；支持指定停顿和正常换气等标签，HD/Turbo分别用于质量、速度成本比较。云端不占本机模型显存，但实际自然度、原声保留、响应与失败率仍需同稿实测；标签能控制动作，不能代替自然叙述。 |
| 云端Qwen-Audio-3.0-TTS-Plus | 用户提供的洛奇流程视频画面显示这个型号与longanlingxin/龙安灵心；阿里云当前官方音色表也列出此中英系统音色，模型支持instruction和细粒度标签。它与本地0.6B/1.7B Base不是同一个模型；系统音色试听会改变当前B声音，克隆结果须单独比较，不能推断所有参考作者都用它。 |

选择意见：优先比较云端Qwen-Audio-3.0-TTS-Plus的参考视频组合和MiniMax 2.8 HD，前者回答能否接近参考听感，后者作为另一路可控云端样本。要保留本地方案时先比较Qwen 1.7B Base；若重点是保留音色同时调整语气，再比较IndexTTS 2.5。这个顺序是测试建议，不是已经听过后的质量排名。保留现有0.6B原版作为基线；当前声音问题先修意群，不能单靠换模型。

## MiniMax额度和成本，避免混淆

2026-10-13查询的中国开放平台按量价格：2.8 HD为3.50元/万计费字符，Turbo为2.00元/万计费字符；一个汉字算2字符，英文、标点、空格等各算1字符。1000汉字纯正文约0.70元/0.40元，未含标点、重试、试听和新音色费。快速复刻或音色设计每个9.90元，首次用该音色合成时计入；不要把每次普通TTS调用都算成重新复刻。

MiniMax Audio官方中国付费服务协议说明登录后有每日限时免费声贝，免费权益包括带水印下载；全球Audio条款说明免费权益可能包含有限克隆/API服务，具体可变。公开条款没有在此核实出用户账户当前固定赠送数额，也没有核实出中国开放平台TTS按周/按月稳定赠送的固定额度。Audio的声贝、Design的创作权益、开放平台API余额/订阅是不同权益口径，不能未经核对就承诺互通；有免费试听不等于日常发布和自动API制作免费。

MiniMax Design官方公开页可免费开始创作，未公布可直接用于这里TTS API的固定每周/月赠额。网上4000/10000等互相冲突的数字不作为制作预算。具体账户赠金和是否覆盖所选API需看实际账户权益；本节公开资料研究没有登录账户、上传参考、付费调用或下载模型，后续Code实际试用单独记录在下文。

补充可核验的云端试用：阿里云官方价格表显示qwen-audio-3.0-tts-plus在华北2（北京）按1.4元/万计费字符，汉字同样计2字符，1000汉字约0.28元，另计标点/重试/自定义音色。该地域公布1万字符试用额度，有效期为开通百炼或模型发布日起90天内（较晚者为准），不是每月/每周刷新；本次没有核实用户账户还有多少余额。其他地域不直接套用此试用权益。

## 历史选型方法（仅以后用户明确要求重新比较时使用）

在实际进行选型时，用同一约30–45秒完整新闻段，包含一个自然的短句、中英型号、数字单位和完整句末；另外比较原题式串词与自然口播版本，以区分输入问题和模型问题。克隆候选用同一清晰参考及其准确文字，系统音色结果另行注明。保留原始WAV和统一有限响度处理后的版本，先听raw再听后处理；不把合成端语速和后期倍速叠加。

比较：意群轻重、句内/句末停顿、中英过渡、突然单音节/重复/漏读、气息尾音、原声身份、首个音频和完整完成耗时、失败重试成本。ASR只校验内容。新候选按各自支持的生成参数留真实回执，不把另一个引擎的seed/实验instruct冒充可用参数。未听到样本的项目写not-performed；有用户反馈的缺陷保留。复用样本和成功段，不新增试听审批或整期重做；确定选择后再接入正式工作流、验证对齐与时间轴。

官方来源：

- Qwen模型能力/克隆入口：https://github.com/QwenLM/Qwen3-TTS
- IndexTTS现行版本与情绪控制：https://github.com/index-tts/index-tts
- MiniMax同步TTS及停顿/换气标签：https://platform.minimax.cn/docs/api-reference/speech-t2a-http
- 中国开放平台价格/计费字符/复刻：https://platform.minimax.cn/docs/guides/pricing-paygo
- 中国Audio免费权益：https://www.minimax.cn/audio/doc/payment-policy.html
- 全球Audio免费权益：https://www.minimax.io/audio/doc/paid-service-terms.html
- Design公开产品页：https://design.minimaxi.com/
- 云端Qwen型号能力：https://help.aliyun.com/zh/model-studio/qwen-audio-3-0-tts-plus
- 云端Qwen音色表：https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list
- 阿里云地域价格与试用：https://help.aliyun.com/zh/model-studio/model-pricing

## 本次M Plan免费入口实际试用

用户截图和2026-10-13官方页面表明，Free档支持MiniMax Code网页/桌面/CLI及有限图像、声音能力，外部API Key接入栏为“—”。免费入口是https://agent.minimax.cn/；Design是另一个产品入口，不能把该表误当成Design或开放平台按量API的赠额。

本次用户自行登录后，网页账户显示M Plan未订阅、400积分；生成一次174字同稿音频后为361积分，整个Agent任务共消耗39积分，页面未拆分语音单项费用。没有新订阅、充值或音色复刻。试听文件与正文/工具回执/ASR观察在D:/CodexProject/.migrations/video-organize-20261127/archive/video/output/tts-prosody-20261013/；它不是已批准成片，也没有清除原期用户听感缺陷。

免费Agent的synthesize_speech工具没有显示/返回底层TTS型号，不能把这个样本称为Speech 2.8 HD。工具报告的音色是Chinese (Mandarin)_Wise_Women、语速1.0；原始MP3下载后已完整解码并客观检查读到了末句。原件保留；试听副本仅调整有限常数音量，不剪静音、不补吸气、不改变音高/速度。Codex没有主观审听，不用时长或ASR分数证明语气自然。可复用已选音色，不必每次列全音色库；免费额度不足就停止，不转付费路径。

IndexTTS2.5官方代码另有低显存细节：小于10GiB启用低显存路径；WebUI选半精度，默认跳过QwenEmotion，仍有参考情绪/向量控制。非流式长于40字符时内部按标点以40字符为目标分段、逐段合成并合并输出；这不是一次提交文本或模型的硬上限，无标点长片段在这层可超过40字符。段间额外静音interval_silence默认200ms且可调，下游仍有token预算，token不等于字符。不要机械建立“每40字一段”门禁，不凭提高token参数就声称改掉硬编码的低显存40字符目标；接入时保护完整意群、型号和小数，并实测拼接。8GB机器有试跑路径，但这种拆段方式本身也可能影响气口，不能承诺装好就更自然。具体显存峰值、Windows依赖和完整意群拼接要同稿实测，先用独立环境，不改当前Qwen安装。

入口来源：https://www.minimax.cn/m-plan?tab=individual_monthly

官方低显存源码：https://github.com/index-tts/index-tts/blob/main/webui.py 与 https://github.com/index-tts/index-tts/blob/main/indextts/infer_v2_5.py
