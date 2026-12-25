# 独立选题与 macOS 演示

**先把题讲明白。** 用户只说“讲讲 X”，原题照录，封面可用 Nginx 等短名。按[口播标准](narration-style.md)，让第一次听说它的人知道它是什么、有什么用。先看一个正常例子，拆开决定结果的那一步，再用同一原理讲透一个更难的例子。报错、参数或面试题不能顶替主题。若用户明确问故障或细节，就正面回答该问题并补齐必要背景。新稿填 lesson.teaching，prepare 后通读 data/teaching-review.md，先改听不懂的句子再交全文。

新期使用 `closeUp=true`。开工先读 [真实界面、实物与操作音](interface-and-sound.md)。按当前平台实机或官方图重建软件操作，在制作记录和发布说明里区分模拟与实测。通读全稿，主动查找涉及人物、硬件、具体物体的原始照片，核对身份、年代、来源和用途再选用。人物资料照静态呈现。用 source-plate 做真实素材与操作位置联动。全片不留小字，1080p 的程序文字实际至少 48 px，字幕通常 56 px。逐镜检查截图、图内文字与所有可见标签，字小就重排、拆镜、局部放大。动作音按需要选用已有、新合成或有使用依据的外部音效，复听落点和旁白。看 qa/interface-lab/index.html 的当前样片。

每期先读 [镜头手册](shot-direction.md)，按本期问题自由组合窗口操作、真图局部、物体比喻、终端和程序化建模。先看 qa/direction-lab/index.html 中与本题相近的动作和样片。第一屏就做一次可见的演示，暂时不需要的面板等讲到再入场。把同一对象从现象带入原理，再回到结果核验。现有库不合适时为当期写新动作，不要求套齐几种形式。

用户指定的题优先。库外原题由制作 AI 拟短名，用 `./scripts/run.ps1 start --topic 英文短名 --title 主题短名 --idea "用户原题"` 开工。没有指定按 next 续做或推荐。建期后先看 data/shot-brief.json 的 teaching，初稿写入场景和旁白后运行 `./scripts/run.ps1 direct --episode 完整期号` 读逐句备选。以实际讲解为准。正式检查片的 hold-analysis.json 增加 direction.flags，在 motion-review.json 的 directionNotes 记录 opening、result 和提示段的实际观察。

## 先选一个观众遇得到的问题

从项目根运行 `./scripts/run.ps1 topics` 看已策划的问题，`topics --all` 也列备课索引。新热点可直接加进 [pitches.json](../curriculum/pitches.json)，复制一条独立卡即可，知识编号可多选或留空。每次起稿前结合用户选题、最近作品、实际证据和能做出来的演示检查排序。参考案例仅提供表达思路。

1. 先辨别用户要了解一种东西，还是要解决一个具体问题。前者先演示用途，后者可先呈现问题。自选题也要给出新观众能听懂的起点。
2. 只改一个条件，用同一个对象让因果关系看得见。给出观众可以自己回答的小题。
3. 收在本期能复用的判断方法和适用边界。无需上期回顾、下期预告、固定问候或串课。
4. 熟悉度、首屏反差、可迁移性、演示准备度各评 1–5 分，权重默认 3、3、3、1。分数是可调整的编辑判断。发布后按同平台的留存、收藏、分享与新增关注复盘。卡片只提供创意，制作前核验来源、版本、原始输入和输出。

`next` 只看推荐。用户指定优先，用 `next --topic tokenization` 查看指定题。没有指定时优先续做 activeTopic，其次按策划分排序。已交付跳过。只有知识条目时先补策划卡，避免按知识编号自动开课。

`./scripts/run.ps1 start --topic mail-proof` 正式开工，自动分配制作编号，建目录并保存 pitch.json。再次 start 同一题会续做，原稿和声音保持原样。切换到旧稿用 `start --topic tokenization`。旧 002 已保留编号，可以先做其他题。已有成片要修订时沿用原 ID 直接检查，别用 start 重开。低层 create 支持用下一个空闲编号建立独立专题并自动登记。新期号按建期顺序分配，平台发布时间自由安排。

[知识索引](../curriculum/knowledge.json) 保留旧 46 题材料和迁移时快照。旧案例表里的编号只供查资料。[制作登记](../curriculum/course.json) 管理实际期号、选中项和交付状态。按 [制作入口](../START-HERE.md) 继续。完整口播只等一次确认，审核过的声音与对齐按原规则处理。

## 怎么选动画

- 对话、工具执行、代码结果优先用 `mac-chat`。对话只是开端，右边必须提供可检查的变化。只需要展示对话时可省略结果窗。
- 分词、模型内部计算等沿用 token-*、llm-* 或新写 SVG 场景。同一例子可从界面走入机制，再回到验证。讲具象比喻时用杯子、信封、数据块等对象承担状态变化。别让聊天记录代讲整期。
- 新建默认 `stage=desktop` 配 `direction=cinema`，横屏 1920×1080、60fps，主舞台 1800×700。去掉 direction 回到旧桌面，再设 `stage=classic` 可用燕麦底。老稿未标注 stage 时沿用原样。示意界面内的名字、聊天、回执均为演示。实测结论另附可复现证据，禁止拿模拟画面冒充产品记录。

## 直接复用

[实例 JSON](../examples/studio.json) 可复制 scenes 里的 chat 和 motionCues 结构。替换成本期文字、完整来源和实际 beatId，按本期计算 start、end 与场景内相对秒。实例为短样片，不能作为锁稿、对齐或完整生产输入。Studio 打开 StudioChat，或运行 `npm run preview:studio` 输出带提示音的 [演示](../qa/studio-restart/mac-studio.mp4)。提示音只用于该演示，正式旁白轨保持原有校验。

对话用 model、prompt、reply，可选 highlight，须为 reply 原句内连续文字。依次配置三个口播动作，输入、点发送、回复。分屏场景再加两处，打开结果、改变条件。按钮填写 action、changeLabel、followup。三个结果组件分别为：

| panel.kind | 内容 | 用途 |
|---|---|---|
| mail | recipient、subject、body | 保存草稿→提交发送，区分服务提交和实际送达 |
| rose | before、after 从 3、5、7、9 中取不同数值 | 代码和曲线共用一个参数，展示计算结果 |
| inspect | title、rows、before、after | 对比请求、日志、上下文等，最多四行，每行是字段、旧值、新值 |

例如讲输入里有没有保留偏好，可以把同一场景的 chat 换成下面这段。

```json
{
  "model": "Nova · 点单助手",
  "prompt": "我说过不要香菜，记得吗？",
  "reply": "我没看到这条要求。",
  "highlight": "没看到",
  "action": "查看输入",
  "changeLabel": "加入历史偏好",
  "followup": "已补回约束",
  "panel": {
    "kind": "inspect",
    "title": "本次模型输入",
    "rows": [["任务", "点一碗面", "点一碗面"], ["偏好", "空", "不要香菜"]],
    "before": "输入缺少偏好",
    "after": "现在能读到偏好"
  }
}
```

分屏提示和回复各不超过 20 个中文字符，纯聊天约 29 和 30 字。长段拆动作，优先让观众看清重点。调用 check 和 prepare 先查长度与锚点。实际对齐后再次检查时间，若不足，重选旁白锚点或重排演示，勿改声音速度。封面取图用 chat 或 result 单元，先查目标出现时刻。保留全片检查、交付、主观审听和授权要求。

## 请求怎样往返

用 `mac-exchange` 表现从客户端到服务端的请求、落单与回执。复制 [咖啡例子](../examples/exchange.json) 的 exchange 数据，每个事件绑定一句独立的口播起点，至少给一次往返 2.55 秒。运行 `npm run preview:exchange` 或查看 StudioExchange。

- client 和 service 是两扇窗口。item 用 coffee 或 receipt。每次请求标明 label、业务 key、服务端记录 receipt 和回执是否丢失 lost。
- 1 到 3 次请求，最多两条不同记录。请求次数跟发送走，物件数量只跟实际记录走。相同回执重用已有物件，不同回执新增。演示不去重的服务时可给同一键两条记录。
- lost 表示服务端已执行、回执丢失。请求根本没有到站时要另画中断，不能套用此例。真实服务的去重条件、保留期、参数限制按当期证据解释。封面可选 client 或 service。
