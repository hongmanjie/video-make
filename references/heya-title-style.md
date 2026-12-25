新期证据动效、两行标题和中央水印按 [topic-visual-production.md](D:/CodexProject/video-v2/references/topic-visual-production.md) 执行，截图类型、原片接续与动作落点见 [证据动效库](D:/CodexProject/video-v2/references/effects-library/README.md)。

# 默认发布标题：自动确定，不交选择菜单（2026-10-04）

用户已授权制作 AI 决定标题和视觉风格；完整旁白仍须交用户修改／确认。标题改动不替代或虚构旁白批准。先实际阅读锁定的 references/heya-upstream/SKILL.md 与 references/heya-upstream/references/00-llm-brief.md，保留真实 readAt 和哈希；下述项目适配覆盖上游的字数下限、强词配额和荒诞后果。

单点 采用 “同一主体＋动作；一句重点结果／反差”，不加无关第二新闻或日报栏目标记。最强主体和动作放前面，重点描述紧随；强词偶尔使用且必须有事实锚点，不造 CEO 反应、群体灾难或全面碾压。传闻在相应分句保留“被曝／疑似／或将／预测／据某媒体报道”，不能只在简介里声明。

内部比较 1–5 个有用切口，自动选一个，selectedBy=ai-auto。交稿展示自动确定的两平台标题即可，不询问用户选编号、风格或动效。用户主动提供标题优先，selectedBy=user 必须绑定其实际指令；仍检查真实依据和长度。

新期 PUBLISH_TITLE_POLICY_VERSION=2。记录 policyVersion=2、platformTitles.douyin（≤30 字符）、platformTitles.bilibili（≤60 字符）、containsRumor 及事实锚点；抖音标题与同行标签合计 ≤55 字符。以上是项目的保守发布预算，不是对每个平台界面上限的保证。文字、英文、数字、空格、标点都计数；超长重写、删弱主题或移日期栏目到简介，不截断型号或不确定性。

选中候选 `text` 作抖音标题，随抖音发布文案写入 `douyin-copy.txt`；`BILIBILI_TITLE` 仍作 B 站标题，沿用同一验证和派生锁。`publish-five-v1` 在 `qa/package-manifest.json` 的 `bilibiliTitle` 提供该标题，不另生成标题 TXT；旧发布包按原配置复现。顶部两行、封面短句另从同一重点提炼，不把发布标题硬塞进画面。保留实际技能读取记录和事实依据；不编造诊断或选定记录，不为标题额外调用未安装的技能。 [五件交付](production-flow.md#新期自动交付)


视频顶部标题单独按 topic-visual-production.md 撰写：只用两行清楚说明本期主题，主体＋具体变化/问题，通常每行6–12个汉字的视觉宽度。发布标题的情绪钩子不机械移到顶部，不显示底部编号概述。
