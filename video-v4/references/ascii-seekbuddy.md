# SeekBuddy 字符流动

2026-11-18 用户确认采纳 SeekBuddy 字符流动为 video-v4 的课程默认背景，从第 02 期《词元切分》起自动使用。

制作模板沿用燕麦白 #EFE9DC、1920×1080、60fps。背景使用固定 8×16 像素字格，字母数字在各自的格子里错峰替换。大面积明暗带按录屏节奏弯曲和移动。

## 预览

- [纯背景循环](../archive/project-previews/output/ascii-seekbuddy-20261118/ASCII-SeekBuddy-纯背景.mp4)
- [第01期画面叠加样片](../archive/project-previews/output/ascii-seekbuddy-20261118/ASCII-SeekBuddy-正片叠加预览.mp4)

Studio 对应 `AsciiMotionPreview` 和 `AsciiLessonPreview`。纯背景展示录屏的明暗幅度，教学画面给底部字幕减淡背景纹理。

## 复用

`src/series-profile.json` 的 asciiMotion 默认选 `seekbuddy`，`LessonFilm` 会自动按主题和字幕叠加。历史课程可在课程索引为单期固定 `reference2`。第01期的已交付成片固定使用原背景。

`SeekBuddyAscii.tsx` 播放 `public/design-study/ascii-seekbuddy-density.bin` 数值场。录屏取样为 24Hz，显示时插值到 60fps，16 秒循环。首尾使用 2.25 秒平滑交叠。文字另行生成。测量覆盖录屏主体约七成字格，侧栏、标题、输入区和提示按钮排除，遮挡内沿可见波形延续。采样说明及文件校验见 `src/design-study/ascii-seekbuddy-field.json`。

从项目根目录用 `node scripts/render-ascii-seekbuddy-preview.cjs` 复出两段预览。只有在源录屏需要重新取样时才用 `scripts/extract-seekbuddy-ascii-field.py` 并传入该 MP4。
