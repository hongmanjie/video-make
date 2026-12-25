# 封面尺寸与交付配置

## 新期：B 站 4:3 与竖版

新脚手架在 `public/cover-data.json` 设置 `deliveryProfile=publish-five-v1`。自动交付两张独立构图的 PNG，不生成 16:9 封面：

- `cover-bilibili-4x3-<紧凑期号>.png`：**1280×960（4:3）**，用于 B 站 4:3 槽位。上方“AI 热点”、两行大标题、短分隔线、下方 Logo。
- `cover-portrait-<紧凑期号>.png`：**1080×1440**，用于竖封面，不与 B 站 4:3 混用。原有竖版布局不变。

`src/cover-layouts.json` 是 Remotion、渲染入口和最终 PNG 检查的共同尺寸来源。各按原生画布排版，不从另一比例裁切，不拉伸、改名冒充或让用户手工补裁。1280×960 是项目的清晰度与版式选择，不宣称是官方唯一像素要求。

仅修封面走 `scripts/render_covers.ps1 -Date 完整期号`，复用合格音频、字幕和 MP4。实看两张全图及缩略图，核对“AI 热点”、标题、Logo 身份和比例。解码和尺寸检查仍纳入原有 final 检查与打包，不新增用户确认。 [封面版式](account-cover-family.md) · [五件交付](production-flow.md#新期自动交付)

## 历史兼容

`deliveryProfile=bilibili-dual-v1` 的旧期维持原有三张：B 站 4:3、`cover-landscape-<紧凑期号>.png`（`landscapeProfile=bilibili-16x9-v1`，1280×720，B 站 16:9）和竖版。无 `deliveryProfile` 的旧期按原有布局与交付回执复现，包括未标横版配置时使用的旧 1146×716 画布。不转换历史配置、不批量重渲染、不清理历史输出。

2026-10-14 用户截图的白色裁剪框实测约 838×627，约 4:3，右上“16:9 封面”字样并不能证明白框也是 16:9。B 站[投稿使用实录](https://www.bilibili.com/opus/987453835114971145)记录两个比例独立设置及移动端重复裁剪，是作者亲历而非官方规格公告。[官方投稿入口](https://member.bilibili.com/platform/upload/video/frame)。
