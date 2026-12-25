# 动画代码地图

系列舞台由 [Lesson.tsx](../src/Lesson.tsx) 统一提供。1920×1080、60fps。[蓝白桌面与聊天分屏](independent-studio.md)、经典燕麦白 ASCII、主题、字幕及封面取图位置按 [设计规范](../DESIGN.md) 和系列参数读取。正文在同一张底上安排对象和标签。图内的小底、网格和轨道服务当前图解。

## 生产里已有的代码

| 要用什么 | 入口与适用场景 |
|---|---|
| 请求与回执 | mac-exchange 按实际记录显示咖啡或票据。见 [参数实例](../examples/exchange.json)。 |
| 桌面交互 | mac-chat 按 3 或 5 个口播锚点播放输入、发送、回复、打开、改变条件。见 [参数实例](../examples/studio.json)。 |
| 系列外观与文字 | Lesson.tsx 的 Paper 和字幕布局，series-profile.json、design-study/SeekBuddyAscii.tsx、SeriesCover.tsx。开场话题和本期机制由各自场景提供。 |
| 横屏组件 | [Stage.tsx](../src/landscape/Stage.tsx) 有矢量标签、盒、路径和模型图形。语言生成的候选、抽样和回接在 landscape/LanguageMechanisms.tsx 与 LanguagePractice.tsx，可回看动作的因果关系。 |
| 局部动作 | [mechanism-motion.ts](../src/landscape/mechanism-motion.ts) 的 cueProgress 按指定秒数做平滑起止，travel 按进度移动同一个对象，可走微弧。第 02 期真实使用它们做切分落位、拼接与对照。 |
| 与旁白和封面连动 | [scene-time.ts](../src/scene-time.ts) 通过动作的 beatId 读取已对齐句首。未成音时用设计秒数。LessonFilm 与 MechanismStill 共用时钟和 [横屏场景表](../src/landscape/index.tsx)。早期语言生成镜头按当时已验收时序运行。 |
| 同场景多用途 | [tokenizer-scene.ts](../src/landscape/tokenizer-scene.ts) 从数据、当前秒数和锚点输出 SVG。浏览器实测实验、短样片、下一期设计稿和最终封面可以共享状态定义。浏览器和短样片走压缩时间轴，完整稿另外走旁白时间轴。 |

第 02 期运行 npm run preview:tokenizer 重建静音机制样片和浏览器实验。Studio 中 TokenizationLessonDraft 使用全稿设计时间。可回看同一输入两次切分、词元编号还原字节、固定规则加空格三个动作。按本期用途选保留的对象、落点和视觉高亮。

## 新一期的实际着手方式

1. 从准备展示的一个对象开始，例如一串字、一张照片或一件工单。列出它在动作前后的两个状态、哪句话引发变化，以及何处需要停稳。把它们写进本期 motion-plan.json 并接在自己的景别里。
2. 先实现一个能拖动定位的关键镜头。词元与连接适合 SVG，真实高密度格点可用 Canvas，必须展示空间遮挡时再试 WebGL。短例子选最能读懂对象结构的实现。
3. 再把场景加到 landscape/index.tsx 与 SceneKind。短预览验证已走通的结果和条件对照，走出一版声音后用真实起点重对。局部动作常从约 0.5–0.8 秒试起。前景没变化时，把读图或等待保留在观众确实需要的位置。
4. 用手机尺寸确认第一关注点和辅助字。复查前景、真实旁白和结果是否共同解释当前环节。封面取同场景完成态，发布前按 [正式动效检查](continuous-teaching-motion.md) 抽查原帧率轨迹。

新的注意力图、视觉局部匹配、扩散和 Agent 工具反馈等场景仍要按本期的模型、数据、因果顺序和口播创作。可用下表决定先动什么。

| 机制 | 对象保留什么，什么发生变化 |
|---|---|
| 注意力 | 固定所选层／头与当前位置，变更一处前文，显示可见域和实测关系。颜色之外保留位置编号。 |
| VLM 与 CLIP | 追同一张图或同一个局部。VLM 的答案随问题或位置变，CLIP 的分数和排序随查询变。 |
| 扩散、流与时序 | 保留同一个样本、有明确编号的步骤与调度器。反馈用状态更新演出，前后使用同一比较尺度。视频在同一坐标追角色和遮挡。 |
| Agent 与 RAG | 跟同一个任务、请求或来源条目走。程序收到工具结果后才触发下一步。检索结果中的片段和回答引用一直能追索。 |
| 性能、精度与成本 | 用同一批输入和单位，变动一个设置。画真实指标和失败样本。 |

参考视频如何转成这些动作、哪些是历史画面，可查 [端口片与历次参考复盘](reference-study-2026-11-30.md) 和 [归档](../archive/README.md)。
