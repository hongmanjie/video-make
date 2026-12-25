# 大段英文文章：在原文字区自然替换

video-v2 新期使用 `CHINESE_EVIDENCE_POLICY="chinese-evidence-v3"`。先根据画面判断观众是否真的需要阅读大段英文正文。图表、榜单、价格表、按钮、单个标签、短帖及型号不加译文，读数或重点靠完整证据、框选和旁白。现有官方中文及用户提供的实际中文图可以直接用。

1. 读懂正文及前后文，把需要展示的完整段落译成自然中文。顺序和断句允许按中文表达调整，保留原话的语气、否定、限制和归属。数字、单位、价格、型号与比较对象逐项回看原文，避免直译腔或把一句判断改成确定事实。
2. 在原文所在的文字区按段落测坐标，取样原底色，匹配字重、行距、色值、左边界和原版式。完整盖住对应英文，中文排进同一块。不能残留重影、挤成小字、遮图或改数据。画面不加「中文译制」、旁注、角标或图外面板。保留来源、原图、哈希、完整英文及译文数据，编辑层不冒充原站原图。
3. 实看实际镜头与手机尺寸。放不下就换能完整呈现的同源局部，或缩短画面展示范围后准确翻译整段。底色复杂、边界不清或正文放不下时，用清晰的同源原生中文；否则保留英文并在 `articleTranslationFallbackReason` 写清原因，由旁白解释。

## 制作入口与数据

英文／中英混合的文字型截图，设 `sourceTextScope=article-body` 表示符合上面的长正文，或设 `short-text` 表示原样显示。图表和表格不需要此字段。用 `scripts/prepare_translation_overlay.py` 测量译文；把输出的 `media` 用于本期镜头。区域和字体均按**未放大的真实源像素**填写：

```json
{
  "sourceMedia": {
    "asset": "assets/source-original.png",
    "kind": "image",
    "contentKind": "text",
    "sourceLanguage": "en",
    "sourceTextScope": "article-body",
    "captureMethod": "browser-element-screenshot",
    "captureUrl": "https://example.com/actual-selected-source"
  },
  "fontFile": "C:/Windows/Fonts/msyh.ttc",
  "reason": "镜头需要读官方文章中解释发布条件的完整段落。",
  "regions": [{
    "id": "paragraph-1", "x": 120, "y": 180, "width": 900, "height": 210,
    "placement": "replace", "contentRole": "body-text",
    "sourceExcerpt": "复制该区域对应的完整英文段落。",
    "chineseText": "填入对应该段原文、已经逐项核对过的自然中文。",
    "fontFamily": "Microsoft YaHei", "fontSize": 36, "fontWeight": 400, "lineHeight": 1.4,
    "color": "#171717", "backgroundColor": "#ffffff", "protectedTokens": []
  }],
  "outputBundle": "data/translation-overlays/selected-source.json"
}
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_translation_overlay.py --date YYYY-MM-DD --plan 实际计划.json
```

输出以 `viewerTextTreatment.mode=source-overlay-translation` 和 `policy=chinese-evidence-v3` 标识，政策名在数据里，不显示角标。每个完整段落一个区域；`protectedTokens` 放必须照写的源型号、数值等，`protectedRegions` 可提供绝对不能盖住的原图数据矩形。坐标、色值和字号按实测，不照搬示例。工具只检查原图绑定、容纳和必要保护词；准确、通顺与像不像原排版要实看。

## 原图、相机与老成片

`SourceFocusPlan.translationOverlay` 随原图及标注使用同一框选、位移和缩放，同一原图的概览／细节用同一套内容和样式。真实局部必须完整保留或完整排除各段正文，不准在选框边缘切半句。只改画面用原先声音和真实对齐。历史期的译文回执与原 MP4 保留，旧版覆盖层只用于复现。
