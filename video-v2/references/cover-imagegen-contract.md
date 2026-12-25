# AI 单热点封面合同

video-v2 新期 `deliveryProfile=publish-five-v1` 按 [平台尺寸](cover-platform-size.md) 输出原生 1280×960（B 站 4:3）与 1080×1440 竖版 PNG；不生成 16:9 封面。脚手架、Remotion 画布、真实 PNG 和发布包一致，不让用户手动裁切。16:9 及更早的横版画布按各自历史配置保留，仅改封面不重做音频、字幕或 MP4。

新期仍用 `coverStyle=account-series-v2`，具体见 [同账号封面规范](account-cover-family.md)。单热点与日报共用字体、标题层次和官方 Logo 规则，用淡蓝底日期／深紫底“AI 热点”区分。封面不是新闻证据，图层只用相关厂商的原始官方 Logo／品牌图标，不使用热点图片。

## 版式

- B 站 4:3 与竖版各自原生排版：顶部单一标识、两行大字、短横分割线、下方 1–2 个厂商 Logo。竖版 Logo 组保持上移 80px 的布局，按 [同账号封面规范](account-cover-family.md) 套用。
- 热点标识只放“AI 热点”，两张都用本地 Fusion Pixel 12px monospaced zh-Hans 像素字体，84px。历史 16:9 的右侧标识区与 72px 字号只用于复现旧版。不再放品牌、日期、单热点角标、“真实证据”、概述或底部小字。内部 date 和文件名仍记录实际日期及完整期号。像素字体仅用于此封面标识，视频字体保持。
- `cover-data.json.titleLine1` 与 `titleLine2` 是封面两行主标题。新期每行通常控制在 4–6 个汉字等效宽度，过长时先缩写，不把字号缩成小字。
- 新期两行标题每行不超过 7.9 个等效宽度；不填写 brand、eyebrow、subtitle、overview。derived:lock 不再要求新封面概述，仍绑定大标题和封面版本；视频自身摘要、顶部文案与要点继续锁定。
- 新期 `cover-data.json.icons` 必须是 1–2 个相关厂商原始官方 Logo；每项记录 `asset`、`assetKind=official-logo`、真实 `sourceUrl`，建议记录 `sourceId`、`label` 与 `provenance`。label 只内部使用，不作为小字显示。
- 热点为深紫底／白色与浅紫标题，日报为纯淡蓝底／深色与蓝色标题；相同排列顺序和 Logo 承托面。

## 底图与来源

- 新期不调用 ImageGen，Remotion 绘制深紫底、细色边和统一布局，没有多余角标。
- 官方 Logo 文件位于 `public/assets/`，保持原始比例／原色；原始 SVG 优先，位图单 Logo 最短边至少 480px、双 Logo 384px。不能放大小 favicon、截图、头像、生成图或用话题图替代厂商 Logo。
- 现有历史期次的 GPT Image 底图和 `cover-imagegen.json` 旧记录保留，不为迁移规则改写历史；旧校验分支继续可读。
- `cover-imagegen.json` 文件名为历史兼容名称。新期写入 `version: 2`、`coverStyle: "account-series-v2"`、`mode: "daily-shared-base"`、`generator: "Remotion"`、`execution: "native-cover-layout"`、`baseStyle: "single-topic-indigo"`、`baseColor: "#0d1631"` 和 Logo 类型／真实哈希；运行 `cover:register` 完成 provenance 注册。原 daily-shared-v1 与 GPT Image 历史分支继续可读。

## 检查

发布门禁按本期配置解码并检查实际 PNG 尺寸，核对大标题、1–2 个本地官方 Logo、来源 URL、类型／文件哈希和封面登记清单版本。实看 Logo 对应主标题里的厂商，声明字段不代替身份核对。封面变化后重渲本期配置的封面并看全图和缩略图；不因此重做不变的音频、字幕、视频证据时间轴或 MP4。
