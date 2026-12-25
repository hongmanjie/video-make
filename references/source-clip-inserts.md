# 原片作为独立内容片段

普通素材视频配旁白时继续使用现有 CUE_DEFS/visuals，视频静音播放。不因为选用了视频就停止旁白。用户要求听现场原声，或原片本身需要观众独立观看时，使用正式插片方式；不逐期修改静音、声纹、漏句或时长门禁。

## 登记和生成

原片照常登记来源、factIds/用途、原件哈希及手机清晰度。画面仍走当前证据区、版式和真实质量审核，不加资料角标。把最终选段的完整 video_media 对象放进本期 `data/source_inserts.json`：

```json
{
  "version": 1,
  "inserts": [
    {
      "id": "original-1",
      "afterSentenceNumber": 9,
      "keepOriginalAudio": true,
      "reason": "让观众完整听到这一段现场应答",
      "media": {
        "kind": "video",
        "asset": "assets/creator-original.mp4",
        "sourceId": "实际已登记的来源ID",
        "trimStartMs": 0,
        "trimEndMs": 12000,
        "loop": false,
        "transition": "cut"
      }
    }
  ]
}
```

示例 media 只展示关键字段，实际复用完整 video_media 对象，保留 captureUrl、factIds、whyThisFrame、purpose/relevance、qualityReview 等原有字段。不要新增空旁白或改变已确认稿。afterSentenceNumber 从1开始；插片位置取下一句的真实观测起点，最后一句后则取旁白实际 PCM 结尾。原片裁段按30fps边界与音轨一致，时长来自实际采样，不把66.67ms取整为67ms而多要一帧。

运行原有 `voiceover_downstream.ps1 -Date 完整期号`。build_timeline 自动调用 source_inserts：保持旁白 MP3、后期分析、声纹、连续性和对齐原件不变，生成独立无损 `public/voiceover/final_program.wav` 和 `data/source_insert_build.json`；旧期 Remotion 使用此节目音轨；新期 `TOPIC_SOUNDTRACK_POLICY_VERSION=1` 会继续自动生成独立 `public/voiceover/final_soundtrack.wav`，通过 `cue.renderAudioFile` 渲染，纯旁白与 `final_program.wav` 保留供独立检查。所有 source-only 插片（含 `keepOriginalAudio=false`）同时暂停 BGM，结束后从原位置续播，背景读取同一暂停后的音乐时钟；普通配旁白的视频不暂停。视频继续静音，防止原声播放两遍。不要在 Remotion 或外部再次叠加 BGM，详见 [background-candidates.md](background-candidates.md)。

准备后的资产按1×播放；视觉速度在准备阶段按用户要求确定，不套历史旁白变速或重复1.5倍增益。最多±6dB常数电平匹配、-1.5dBFS峰值保护和3ms边缘缓变；现场真实停顿保留。原声不同说话人不参与 本期旁白声纹判定。旁白参数以当前[配音规则](tts-reading-policy.md)为准。

后续字幕和镜头按实际插入采样时长后移，旁白字幕在插片期间消失，恢复后逐字显示确认稿；编号要点保留。原片中文字幕按内容需要做对应台词的独立翻译与原片音轨实际对齐，不混入确认稿/TTS，不按中文字数猜台词时间；无字幕素材可直接展示。一个位置需要连续多段时，先整理成有真实来源记录的连续片段；不凑数量或频繁切换。

## 检查和恢复

- 旁白语速、响度、声纹、连续性、漏读/复读与对齐继续检查，不能靠插片豁免。
- 节目轨全程解码、削波、峰值、实际时长及旁白空档检查。仅允许真实原片内部静默；片段前后不延长豁免到相邻句子；700ms接缝/旁白上限仅考虑检测日志两端取整产生的1ms测量误差，不为所有静音放宽阈值。原声长静默不会通过降低全片平均RMS误伤已合格旁白。
- 时长是旁白加全部独立片段；用户上限按成片检查。视频实际裁段、来源与时间轴必须对应；字幕不跨入原片。
- 图片、图表、动效、清晰度及首尾/切点/全片审看保留；原片不豁免黑帧或解码失败。
- 改片段/位置/源文件只使相关时间轴和渲染缓存失效，配音、身份、连续性和真实对齐可复用。续跑不会覆盖插片。删声明后重建恢复纯旁白。
- `publish-five-v1` 将纯旁白 MP3、对齐与节目轨 `public/voiceover/final_program.wav` 留在 `public/`，插片计划和构建记录留在 `data/`，QA 回执留在 `qa/`；不复制到 `output/`。旧期发布包沿用原配置和路径。不要把 WAV 改后缀冒充 MP3。 [五件交付](production-flow.md#新期自动交付)

2026-10-01 已完成期的旧 `original_audio_regions.json` 作为历史兼容：实际总音轨/原片哈希、区间与来源必须正确，不与实测旁白重叠；只豁免源片自己的时段。新期不手动混进 final_voice.mp3，不给旧声纹、分析或对齐报告手改哈希。重做旧插片期时，先将旧original_audio_regions.json归档到input/，再从原始TTS恢复旁白-only链、登记新插片；历史交付不批量改写。


## 用户要求快放演示（画面速度与原声分开）

普通B-roll仍配旁白；观众要独立看作品/听现场时才用上面的source_inserts。即使原片静音，独立演示也可以让旁白与旁白字幕让位，不用生成空白TTS句。`keepOriginalAudio=false`表示节目轨在该时段静音，是正常声明，不是音频失败。

先一次性准备真实选段，不在Remotion和混音中重复加速：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/prepare_demo_clip.py --source '2026-10-14/input/user-videos/original.mp4' --start-ms 21000 --end-ms 36000 --speed 3 --audio mute --output-root '2026-10-14' --output '2026-10-14/public/assets/demo-3x-muted.mp4' --receipt '2026-10-14/data/media-receipts/demo-3x-preparation.json'
```

命令的原片路径/选段按实际来源替换，不照抄例子。工具保留原件，实际编码30fps、全解码计帧，并记录来源、工具、设置和输出哈希；相同真实依赖直接复用。15秒3×成为5秒/150帧。`--audio mute`为默认，直接剥离音轨，别先生成松鼠音再静音。`original`仅允许1×；明确需要快放且保留音轨时用`time-stretch`保音高，但快语音仍可能不适合观看，不能凭解码通过宣称好听。需要听清原声则保留1×或选更短的完整片段，视觉和原声策略分别确定。

把回执`insertion`里的实测trimStartMs/trimEndMs/keepOriginalAudio与preparedPlaybackRate=1.0用于原有登记，配上准备后真实asset/sourceId与原来源说明。原片实际加速倍数在准备回执保留，播放再设1×。声明后仍由build_timeline生成节目轨、移动字幕/镜头；制作AI检查插片前后恢复、字幕空开、音轨有无与用户要求一致。不新增用户卡点，也不改旁白QA报告哈希。

演示准备使用操作系统锁，进程中断会自动释放；磁盘上的.prepare.lock只记录诊断信息，文件仍在不代表仍有任务。遇到实际并发提示先看现有进程/日志，不另开重复编码或转问用户。
