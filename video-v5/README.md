# video-v5 物理课下课以后

默认做无口播的生活篇，先让人看明白眼前的事，再让人认出自己经历过的事。想只看一个复杂原理如何发生，直接说“这期做纯知识动画”。两种模式都先试拍最值得回看的动作。

**纯知识篇**　[这圈珠子里，哪一颗在绕圈？](episodes/005-orbit/output/005-orbit.mp4) · [封面](episodes/005-orbit/output/cover.png) · [公式与分镜](episodes/005-orbit/story.md) · [检查范围](episodes/005-orbit/qa/review.md)

32 秒，60 fps。先追一颗珠子，拆到两个反向转动的半径，再把标记换到对面。结尾同时展示十二条直径。可参考[运镜和人物动作](references/movement.md)选用其中的工具。

**生活篇**　[第四期音乐保持原动态版](episodes/004-frame/output/004-frame-steady.mp4) · [音乐独立性实测](episodes/004-frame/qa/steady/qa/music-check.json) · [8 秒人物动作试拍](studies/stride/qa/motion-0-384.mp4)

**第四期原始版**　[电影放得这么顺，胶片为什么要一停一走？](episodes/004-frame/output/004-frame.mp4) · [封面](episodes/004-frame/output/cover.png) · [推导与分镜](episodes/004-frame/story.md) · [声画复查](episodes/004-frame/qa/review.md)

这期 45 秒，48 fps。12.75 秒看金销入槽，20 秒看同一根轴上的齿鼓，25.5 秒看画格接上街道，34 秒看车座下的手。下期不必照搬这种画法。按题材选需要的工具。

[六支参考片逐段拆解和三期试片诊断](references/six-films.md) · [纯知识候选](knowledge.json)

| 无声试拍 | 重点看片段 | 制作记录 |
| --- | --- | --- |
| [生活篇 · 同一只白框，两种选择](studies/choice/qa/motion-0-642.mp4) | 约 6 秒前后，为什么第二次做同一个动作反而挑了闭眼的那帧？ | [003 的剪辑试验](studies/choice/story.md) |
| [纯知识 · 轮子在滚，金点怎么走？](studies/orbit/qa/motion-0-1200.mp4) | 约 8 秒看两根箭头，约 13 秒看金点换位，再猜一次轨迹 | [原创分镜与推导](studies/orbit/story.md) |

[看第一支《两只节拍器，怎么越摆越合拍？》](episodes/001-pulse/output/001-pulse.mp4) · [封面](episodes/001-pulse/output/cover.png) · [样片大纲](episodes/001-pulse/story.md) · [选题库](ideas.json) · [两条参考片拆解](references/films.md) · [导演手册](skills/video-v5-production/SKILL.md)

## 每期的画面和转场

开工先看 [动画最低标准与审看流程](references/animation-quality.md)。每期自由决定画法和长度。生活篇（`mode: "story"`，兼容无 mode 的旧片）让观众看懂现象后，通过位置、方向、动作或声音直接接到生活。去掉固定字卡，不预留空白。

纯知识篇（`mode: "knowledge"`）不填 turn，画面、音效和歌曲都走原时间。让人看清一个平时忽略的运动、结构或规则。选题时先确认能现场验证，结尾只改一项再试。用 shots 标出至少四个不同画面，覆盖异常、机制、对照与复验。

生活篇在 `film.json` 用 `turn` 标记转折审看点，不插帧、不暂停。画面、字幕、音效、封面和抽看点全部使用成片时间。字幕可跨过 turn。54 秒的内容在 30 fps 下始终是 1620 帧。旧版带字卡的 MP4 保留原貌，新渲染按当前规则制作。

## 音乐和声音

[进入音乐库](music/README.md) · [自动轮换文件夹](music/轮换) · [仅指定文件夹](music/仅指定)

每期一首，DJ 版按期轮换，抒情版仅在用户主动要求时使用。新歌放进对应文件夹即可。歌曲不够长会循环，接缝交叉淡入淡出 1.5 秒。由代码建模和动画。Codex 按[声音工作流](references/sound.md)用 OpenAI Sound 做本期拟音与环境，仍默认无口播。歌曲保持自己的音量起伏。音效无权压低音乐。试听选好素材后，做草片和重混都可离线进行。直接说“做下一期”即可沿用。想让某个声音格外突出，可以点名那个动作。

```powershell
./v5.ps1 takes 004-frame
./v5.ps1 check 004-frame
./v5.ps1 sound 004-frame --draft
```

`takes` 从本期 WAV 找出声音突变位置，`check` 会复算每个落点，`sound` 只输出混音。已有画面时可用 `remix` 替换声轨再用 `qa` 核对成片。详见[本期声音剪辑表](episodes/004-frame/sound.json)。

## 直接对制作 AI 说

在 video-v5 下另开对话即可。给任意一半，制作 AI 会补齐另一半。想先看构思时，加一句“先只给大纲”。

> 前半段讲为什么有的路看着近，走起来却更远。后面的故事你来想。

> 后半段想讲爸爸不太会说爱，却会默默多承担一点。前面讲什么由你选。

> 前面讲两个人抬重物怎么分担重量，后面讲爸爸不说出口的爱。

> 做下一期，先让我看到东西真的动起来。后半段不要再讲亲情。

> 做一期纯知识动画。找个平时看不见的机械细节，最后把装置装回去，跑给我看。

> 这次只演示万向节为什么转得忽快忽慢，不接人生道理。

> 用梯度下降做一条。先讲为什么只看脚下会错过最低点。后面的故事你来选，别上价值。

> 这期只出三个大纲，每个写清开头反常在哪，结尾一个具体动作。我选完再做。

## 本机制作

在本目录打开 PowerShell。辅助入口 `v5.ps1` 调用共享 Python，项目不需要启动服务器。当前机器已经装好所需依赖。执行脚本受限时可用 `powershell -ExecutionPolicy Bypass -File ./v5.ps1 ideas`。使用其他机器时，Python 3.12 下运行 `./v5.ps1 install`，另备 FFmpeg、FFprobe、Noto Sans SC 和 Noto Serif SC 可变字体。样片三维渲染需要 OpenGL 3.3 和四倍多重采样。可通过 V5_PYTHON、V5_FFMPEG、V5_FFPROBE、V5_SERIF、V5_SANS 指定本机路径。

```powershell
./v5.ps1 library
./v5.ps1 ideas
./v5.ps1 new
# 或指定题目，任选其中一种建期
./v5.ps1 new 002-valley --idea "梯度下降为什么会停在半山腰"
./v5.ps1 new --front "梯度下降"
./v5.ps1 new --back "父亲不善表达的爱"
./v5.ps1 new --front "两个人抬一桶水" --back "父亲不善表达的爱"
./v5.ps1 ideas --knowledge
./v5.ps1 new --knowledge --idea chain
./v5.ps1 new --knowledge --front "一个容易被忽略的光学现象"
```

新建生成独立的 story.md、film.json、scene.py、effects.py、sound/、sound.json、sound-prompts.json、music.json 和 qa/review.md。制作 AI 要写本期的故事、画面和声音。未写完会指出缺失内容。不会把占位动画渲染成成片。已有期号不会被覆盖。无题默认取首个未使用的方向，制作 AI 可以先比较后用 `--idea stair` 等指定方向。题库在 [ideas.json](ideas.json)，只是候选，使用前核验。

下面以已完成的第一期示范。正式 render 会重新生成该期输出。想试改请先用 --draft。

```powershell
./v5.ps1 check 001-pulse
./v5.ps1 sheet 001-pulse --draft
./v5.ps1 still 001-pulse --at 54.5
./v5.ps1 cover 001-pulse
./v5.ps1 render 001-pulse --draft
./v5.ps1 qa 001-pulse --draft
./v5.ps1 render 001-pulse
./v5.ps1 qa 001-pulse
./v5.ps1 test
```

## 先试拍，再写字

用 `motion` 单独渲染连续动作。默认截四秒，无声，不选歌，不改正式输出。起点 `--at` 和长度 `--span` 都按成片秒数，超过片尾会自动收住。输出在 qa 下，文件名中的两个数字是起帧和不包含的末帧。`--clean` 隐藏共享字幕，保留场内读数。`--study` 读取 studies 下的视觉试验，独立于正式期号。仅这类试验可以用 qa 检查覆盖完整时间线的无声试拍，正式期号仍要求音轨。

```powershell
./v5.ps1 motion orbit --study --draft --clean --at 7 --span 4
./v5.ps1 sheet orbit --study
./v5.ps1 motion orbit --study --span 20
./v5.ps1 qa orbit --study
./v5.ps1 motion choice --study --span 21.4
./v5.ps1 qa choice --study
```

把指向与解释分开排。默认单轨，想让短提示留在上方时才加 `lane: "focus"`，下方用默认 main。两轨交叠时各限一行，按 startMs 排序。可用 `sans: true` 切换黑体。`evidenceMs` 可选，填画面能证明结论的原片毫秒数。程序检查最后一行是否抢答，也会提示第二行或两处合读太快。没有必要补充的内容可以完全留白，cues 用空数组。

```json
[
  {"lane":"focus","startMs":0,"endMs":3200,"text":"盯住*左边的刻度*","size":68},
  {"startMs":1300,"endMs":3450,"text":"第二次，多走了*两格*","evidenceMs":1150,"sans":true}
]
```

运行 qa 后打开 `qa/compare.jpg`。第一排看前三秒，第二排看转折两侧能否接上，纯知识模式则看从 shots 均匀选出的四帧。接着按 evidenceMs 对照证据与出字，最后一排收尾。生活篇另看 `qa/seam.jpg`，它把转折前后各四帧按播放顺序排在一起。草稿文件加 `draft-` 前缀。联系表只能帮助定位，仍需看连续动作。

## 同一期做不同画风

在同一期的 `editions/期号-版本名` 放新版的制作文件，`film.json` 的 id 与该目录名一致。保留同一期的选曲，在新版 `music.json` 写本版本的 episode 和原期号 inheritedFrom，沿用原曲、哈希和轮换序号。版本的 output 和 qa 各自独立。原版照常用期号，不加版本参数。

```powershell
./v5.ps1 check 002-glass --edition anime
./v5.ps1 render 002-glass --edition anime --draft
./v5.ps1 qa 002-glass --edition anime --draft
./v5.ps1 render 002-glass --edition anime
./v5.ps1 qa 002-glass --edition anime
```

写实演示接二维故事时，可以保留一处相同的细节，如同一场雪、同一个杯口，把视线从物理变化带到人物动作上。动作、物件变化、音效共用一份时间表。表情、手指和背景各自运动，按本期题材选择表现方式。

`studio.canvas.CanvasScene(cjs路径, size, events)` 可在 `scene.py` 按时间段与三维镜头切换。调用 `.frame(t)` 取得 PIL RGB 图像。脚本导出 `(ctx, t, events, width, height) => {...}`，在任一时间点独立绘图。时间按成片秒数计算。用到此功能时需要 Node 和本地 Canvas 依赖。在新机器上可从项目目录运行 `npm.cmd install --prefix ../tools/video-v5-illustration --no-fund --no-audit @napi-rs/canvas@0.1.80`。

## 给写代码的人

- `film.json` 保存本期 id、title、duration 秒、width、height、fps、turn、cover 和 shots 秒数。新建默认 1080×1440、48 fps，旧片保持各自帧率。cues 是上屏节拍，startMs 和 endMs 用毫秒，text 里换行用 \n，*星号*标一次重音。y 是中心高度，size 是字号，delay 是第二行延后毫秒。标题、正文与剧情都可以暂时留白。共享字幕检查按 3:4、1080 设计。
- `scene.py` 提供 `Film(plan,size).frame(t)`。传入秒数，返回指定尺寸的 PIL RGB 图像。可选用 `studio.motion.Path` 对多通道镜头参数插值。可在 film.json 设置独立的 `coverText`，例如 `{"text":"哪颗珠子在*绕圈*？","size":90,"y":155}`，省略则截取原字幕。要支持直接跳到任意一帧，随机数固定种子，几何和物理轨迹先算好再按 t 取样。可选择纯二维、三维、逐帧合成或接其他渲染器。角色、机位、普通镜头衔接和结局都由本期设计。studio/timeline.py 管理连续时间线。
- `effects.py` 提供 `effects(plan,path)` 写立体声底轨，默认留空。`studio/foley.py` 根据本期 sound.json 把素材裁切、变速、定位并叠加到此轨。关键事件与动画共享时钟。studio/soundtrack.py 负责从库里选歌、循环和混音。画面时间线与当前配置一致时可运行 `./v5.ps1 remix 期号`，随后运行 qa。带旧字卡的文件时长不同，需先用 render --draft 预览。remix 无法删除既有视频帧。
- `studio/precision.py` 的 `plate` 支持带通孔、圆弧切口和倒角的轮廓。`ProductStage` 提供金属反射和接触阴影。参见[四槽轮与锁盘](episodes/004-frame/drive.py)的几何验证。
- `studio/mesh.py` 支持四边形、倒角盒、杆件、旋转体和任意网格。坐标 Y 向上，Z 朝镜头。engine.Stage 负责 GPU 画面，材质 k 取 0 哑光、1 金属、2 木纹、3 烤漆、4 发光、5 手机屏幕、6 布、7 地面、8 纯色或 9 脉冲金属。也可以不引用这些模块。
- 输出进本期 output，草稿和解码回执在 qa。命令 check 核对字幕时序、字号、宽度、转折边界和模式对应的抽看点。生活篇前段至少三个不同抽看点，后段至少一个。sheet 用于构图，qa 读取实际 MP4、校验音画时长、抽取生活篇接缝连续帧、测量响度并提取实际联系表。还须人工或制作 AI 实看。模型和动画由程序生成，拟音来源见各期记录，歌曲由用户提供，系统字体按本机路径读取。

项目与其他 video 系列并列。OpenGL 依赖在 ../tools/video-v5-runtime。默认复用本机已有的 NumPy 和 Pillow，没有改动 v3 或其他系列的配音路由。
