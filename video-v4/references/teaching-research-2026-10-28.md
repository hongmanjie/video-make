# 教学样例研究与课程修订｜2026-10-28

本次任务是核对课程是否兼顾本人学习与公开视频，并研究热门教学的设计。没有调用配音、没有制作新版完整视频，也没有改写待用户润色确认的第1期正文。

## 研究范围与证据

读取作者的课程正文、图解说明、视频介绍、课程目录和一手技术资料。YouTube完整播放页的正文提取受限，未声称逐帧看完全部视频。下列热度是本次检索返回的原视频元数据快照，不是2026-10-28实时排行榜；部分作品是持续传播的经典，并非最近刚发布的热门。不得把播放量当作完播率、涨粉量或因果证据。

| 样例 | 发布日 / 检索快照播放量 | 实际可核对的设计 | 适用于v4的取舍 |
|---|---|---|---|
| [3Blue1Brown：Large Language Models explained briefly](https://www.youtube.com/watch?v=LPZh9BOjkQs) | 2024-11-20 / 约761万 | [作者正文与图解](https://www.3blue1brown.com/lessons/mini-llm/)从一个未完成的对话讲起，连续追加生成内容，再解释候选概率、参数训练与Transformer。作者明确把这一课定位为后续详细课的入口。 | 借鉴先建立整体机制、同一份输入持续变化、概览之后再深入。天气例子继续原创；不照搬电影脚本比喻，不把近8分钟的信息量硬塞进3分钟。 |
| [Andrej Karpathy：Deep Dive into LLMs like ChatGPT](https://www.youtube.com/watch?v=7xTGNNLPyMI) | 2025-02-05 / 约963万 | [作者主页](https://karpathy.ai/)明确分一般观众与技术动手两条线路；Deep Dive负责理解底层，Zero to Hero承担更深入的实现，应用示例另有视频。 | 同一知识主线提供公开视频与自学实验两种交付；不要求一段短视频同时完成原理介绍、代码实现与工程排障。 |
| [IBM Technology：What are AI Agents?](https://www.youtube.com/watch?v=F8NKVhkZZWI) | 2024-07-15 / 约177万 | 作者介绍聚焦从单个模型到组合系统、数据库和外部工具之间的关系。 | 先解释为什么任务需要模型之外的组件，再解释Agent循环；不能把Agent泛化为更强的聊天模型。此项依据视频介绍，未据此声称观察了全部镜头。 |
| [IBM Technology：What AI Agent Skills Are and How They Work](https://www.youtube.com/watch?v=Lg-meK5IU8Q) | 2026-04-20 / 约42.5万 | 作者以真实工作所缺少的过程知识为入口，解释Skills、LLM、RAG、MCP。 | 用同一任务说明组件分别补什么能力，避免只报缩写、堆组件图；Skill、工具与协议分开点名。此项依据作者介绍。 |

补充图像/视频方向：[Welch Labs客座3Blue1Brown的原片](https://www.youtube.com/watch?v=iv-5mZ_9CPY)，[作者页面](https://www.3blue1brown.com/lessons/diffusion-models/)确认发布于2025-07-25，范围是CLIP、扩散及文本到图像的数学。原片ID从作者页面的嵌入链接核对；本次未取得可靠的原片实时播放数，也未取得完整可读课程正文，不用二手摘要冒充完整镜头研究。后续制作图像单元时再定点拆解，不把标题中的“视频”当作时序建模已全部讲清。

B站检索可找到[官方双语LLM入门](https://www.bilibili.com/video/BV1xmA2eMEFF/)等入口。部分检索结果混合单条视频、合集或频道的播放数字，因此不拿这类混合数字排序。抖音本次没有取得足够可靠的可比热度数据，不声称已评出抖音同类榜单。

## 对现有课程的判断

主线覆盖LLM、VLM、图像模型、视频模型，再到Agent、工具、检索、状态、记忆、协作、评测和上线，适合作为“先入门后工程”的路径。四类模型的讲授顺序是教学安排，不是架构继承关系。图像和视频模型不能全都归成同一种扩散实现；VLM也不能全部归成固定图像描述加文本。

需要补强的是学习验收与知识分层，而非只加术语。看懂动画不自动等于会做工程；公开视频负责让机制可复述，自学配套负责让人实际改条件、读结果、定位失败。两者共享事实与贯穿例子。

## 已采纳的完善

1. 保留46期核心顺序和制作ID。把少数不直观的主题名换成标准说法：注意力机制、语义向量、智能体循环、结构化输出、工具协议、多智能体；发布标题则使用本期真正解决的问题，正文顶部仍只显示4–5字主题。
2. 每个模块增加可执行的小实验与理解检查，见curriculum/课程完善方案-2026-10-28.md。视频不强行插入完整代码课，也不把实验结果捏造成已运行。
3. 补入5个有前置位置的进阶候选：推理进阶、扩散与流、电脑操作、长程运行、智能体训练。不打乱核心编号，不要求等到第46期才讨论前沿；满足前提后按资料成熟度穿插。它们是候选主题，不代表已制作或已验收。
4. 评测和权限从首次工具使用就出现具体例子，后面专课再深入。避免让观众先学复杂自主行动，最后才知道怎样验证与限制。
5. 讲机制采用“目标/现象→可追踪输入→关键变化→输出→改一个条件检验”的因果结构。对象保持来源、名称和身份；镜头推进由概念状态改变触发，不靠反复弹卡、小幅缩放或机械逐句切屏。
6. 每期设计时分别写“必须讲清”“一句话交代”“留到后续”。不设机械的新名词数量上限，也不为形式删掉理解当期所必需的组件名。

## 第1期的具体审查建议

当前修订2有约1893字符、73个字幕语义段，仍待用户润色确认。目标是解释“一段回答如何逐步生成”。建议主画面与时间投入集中在：前文影响候选→选出一个词元→追加回上下文→继续生成与停止。分词器和嵌入层仍按用户要求准确点名，但完整切分实验留第2期；注意力、训练、推理与幻觉本期只交代支撑整体路径所需的作用和边界，后续单期再拆。

这是一项审稿建议，没有据此覆盖用户正在润色的正文，没有重新合成，也没有把尚未实施的画面优化描述为已完成。

## 进阶内容的一手依据

- [DeepSeek-R1论文](https://arxiv.org/abs/2501.12948)：推理能力与强化学习的代表研究；“推理过程”需区分inference与reasoning，不把输出中的思考文字等同于完全可观测的内部机制。
- [Flow Matching论文](https://arxiv.org/abs/2210.02747)：噪声到数据路径及向量场的代表训练框架；与扩散存在联系，但不能直接混同所有目标、采样器和模型。
- [Anthropic：Building effective agents](https://www.anthropic.com/research/building-effective-agents)：工作流与模型动态决策的区别、简单组合模式、何时不需要Agent。页面提醒2024年的工具生态已有变化；API实现应核对当前资料。
- [Anthropic：Effective context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)：当前上下文的选择、维护和长期任务的信息管理。
- [Anthropic：Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)及[Managed Agents架构](https://www.anthropic.com/research/managed-agents)：长程运行、环境、持久状态与模型调用外部运行系统。厂商方案作为实例，不上升为全部Agent的唯一实现。
- [Microsoft Agent Lightning仓库](https://github.com/microsoft/agent-lightning)及[2026-08技术报告](https://arxiv.org/abs/2608.17528)：把运行轨迹接入训练的实例；不在本课程方案里复述未经复现的效果数字，也不要求初学者立刻开展大规模训练。
- [Hugging Face Agents Course](https://huggingface.co/learn/agents-course/unit0/introduction)：理论单元、动手、用例和最后评测的组合，可借鉴学习活动设计；不把框架调用教程直接搬为v4的原理动画。

研究资料按2026-10-28记录。后续具体一期仍应核对一手材料与实现版本；不把经典参考称为当期最新技术。
