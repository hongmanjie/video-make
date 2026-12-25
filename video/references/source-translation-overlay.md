# 原位中文译制覆盖层

## 制作顺序与真实性

原生中文／官方中文版 → 当前原帖 X 自带翻译或浏览器真实翻译 → 无法获得真实译后截图时的可编辑原位中文覆盖层。先复用已有同源真实结果；一次有效尝试与实际工具限制可复用，不虚构按钮操作，不新增用户批准、TTS或第二个制作卡点。复杂图形、纹理底色或布局无法安全覆盖时才回退旁侧忠实中译；旧 `parallel-translation` 继续兼容，不批量重做历史成片。

原位层是编辑性“中文译制”，不是原站提供的中文截图，也不是AI重画图片。保留真实英文原件、原始尺寸、来源URL及SHA256，原文件不覆盖；覆盖层始终可编辑、可关闭，并实际显示“中文译制”标识。不能把译制捕获登记为用户／研究原件或浏览器翻译成功。

## 译制区域

逐个选择完整英文文字模块，用同一背景的遮罩完整替换模块中的英文与对应忠实中文；避免中英残字叠印、只翻半句、把摘要当全段翻译。`sourceExcerpt` 必须对应完整被替换原话，`chineseText` 不能增删关键含义。作者、日期、品牌／模型名、数值、币种、单位、指标、比较对象、条件及证据结构不伪造，必要原词放入 `protectedTokens` 并保留原样。图表只处理安全的文字区域，不涂改数据线、柱形、表格结构或数值。

先实际测量已安装字体的字形宽高、换行与行高，再决定矩形和字号。不能挤成小字、裁句、隐藏溢出或遮挡相邻证据；放不下就扩大至安全的完整模块、用忠实较短表述保全语义，或沿原有镜头展示多个完整模块。仍不安全则旁侧忠实中译。原尺寸、最终槽位与手机图在已有批量预览一次检查，不以生成成功自动批准。

## Helper 与数据

使用 `scripts/prepare_translation_overlay.py --help` 查看实际命令参数；以当前已选原图、真实原话和区域准备覆盖层，不再每期手写渲染层。覆盖声明的核心结构如下，矩形与字号均为**原始完整源图像素**：

```json
{
  "sourceMedia": {
    "asset": "assets/source-original.png",
    "kind": "image",
    "contentKind": "text",
    "sourceLanguage": "en",
    "captureMethod": "browser-screenshot",
    "captureUrl": "https://example.com/actual-selected-source"
  },
  "fontFile": "C:/Windows/Fonts/msyh.ttc",
  "attempts": [
    {
      "method": "browser-translation",
      "status": "unavailable",
      "observation": "替换为本次实际观察到的翻译入口失败或工具限制，不能照抄本示例。"
    }
  ],
  "reason": "替换为本次真实无法取得原生译后截图的原因。",
  "regions": [
    {
      "id": "paragraph-1",
      "x": 120,
      "y": 180,
      "width": 900,
      "height": 150,
      "sourceExcerpt": "The actual complete English passage.",
      "chineseText": "与本区域完整原文一一对应的忠实中文。",
      "fontFamily": "Microsoft YaHei",
      "fontSize": 36,
      "lineHeight": 1.35,
      "padding": 6,
      "color": "#171717",
      "backgroundColor": "#ffffff",
      "protectedTokens": []
    }
  ],
  "outputBundle": "data/translation-overlays/selected-source.json"
}
```

保存为计划后运行 `powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_translation_overlay.py --date YYYY-MM-DD --plan 实际计划.json`。输出 `media` 中的 `viewerTextTreatment` 使用 `mode=source-overlay-translation`、`sourceAssetSha256`、`sourceWidth`、`sourceHeight` 和上述源像素 `regions`；哈希及尺寸由 helper 读取原件，不手编。将输出媒体接入原镜头即可，终稿声音不变。工具按声明字号实测，放不下会提示调整完整模块，绝不自动缩到小字。

范例坐标与字号仅说明字段，不得复制到其他来源；以 helper 输出及实际图像测量为准。保留已有 `viewerTextTreatment.attempts`／选材记录中的真实方法、状态与观察；原件SHA、译制区域、原话及保护内容绑定同一来源。

## 框选、裁切和相机

`SourceFocusPlan.translationOverlay` 携带同一源图的覆盖声明。中文层与原图、标注共用同一缩放、位移与可见窗口，不能让原图放大而中文层固定在屏幕上。overview/detail 沿用同一原件哈希、同一覆盖层和源坐标；裁切后相对坐标由源图相机换算，不拿译后网页的重排坐标混用英文原件。

每个译制模块在最终 crop 中必须整块进入或整块排除；相交却被切成半句时扩大真实选区或换完整模块，不能暗中截字。框选终点仍保留所讲型号、指标、单位、图例、比较对象与条件。只重建受影响视觉／时间轴与检查，已有文案、声音和真实对齐不变。
