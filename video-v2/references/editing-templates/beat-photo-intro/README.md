# 图片卡点片头

用户提供图片并明确要求使用「图片卡点片头」时调用。图片按用户顺序逐张快速进场：进场约 0.17 秒，落定后各停 1 秒。最后一张也先停 1 秒，再在同一张图内约 0.4 秒推近用户指定原话，保持 2 秒，最后约 0.33 秒模糊切回正片。静音卡点；仅使用正片自带的声音，可用于本期无 BGM/无音效的安排。照片完整显示，不压缩变形；特写来自原图，保留文字和真正的出处。

## 制作 AI 调用

1. 保留用户提供的原图，按指定顺序存入本期 `input/opening-montage/`。阅读最后一张图，按它的实际像素框出用户指的完整原话。不要用新文字冒充原截图，也不要自动从梗库替换其中图片。
2. 复制下列结构为本期 `input/opening-montage/plan.json`。每张图是相对本期 input 的路径；`mainVideo` 是本期 output 根部已有的 1080×1920 / 30fps 成片文件名。`userInstruction` 填真实用户要求。`quote` 坐标按最后一张图实际测量（下面数字只示范字段）。
   
   ```json
   {
     "version": 1,
     "template": "beat-photo-intro",
     "userInstruction": "用户明确要求的片头与素材顺序",
     "mainVideo": "final-ai-topic-期号.mp4",
     "photos": ["opening-montage/01.png", "opening-montage/02.jpg"],
     "quote": {"text": "用户指定的原话", "x": 24, "y": 200, "width": 390, "height": 66}
   }
   ```

3. 执行 `pnpm media:template use --date 完整期号 --plan 完整期号/input/opening-montage/plan.json`。若本机用项目包装器，则执行 `powershell -ExecutionPolicy Bypass -File scripts/run_pnpm.ps1 media:template use --date 完整期号 --plan 完整期号/input/opening-montage/plan.json`。
4. `publish-five-v1` 的衍生结果另存 `qa/editing-templates/beat-photo-intro-<签名>/`，包括带片头成片、独立片头和回执，不加入 `output/` 的自动交付。历史期保持原 `output/editing-templates/` 路径，不迁移。正片的原始 MP4 保持不变。模板程序核对正片像素帧序列和音轨只作时间偏移；不要把这份衍生剪辑的回执冒充原成片的发布记录。交付前检查 10 张或实际张数的停留点、最后一张原图、原话特写及虚化接入后的第一帧。外置字幕若另行交付给该修订版，须整体延后片头时长；原成片内嵌字幕已随画面共同顺延。

本模板不改变配音、语速、口播文本、BGM 或封面。正片有音频时，它从真正切回正片的画面帧开始。