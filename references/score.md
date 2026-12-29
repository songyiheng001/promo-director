# 先听音乐再安排镜头

新项目先定交付目的、必须说完的内容和片长范围。时长由任务决定。保留客户指定时长和已确认语音。不能为了适配音乐砍掉关键信息、拉慢语音或重复镜头。先检查素材能不能撑住所需时间。最终 MP4 仍走 film.py。

1. 读 music.md，核验本地音轨和用途。把已核准的素材写入项目 assets.json。已有音乐默认保留，重选需明确允许。若原声是一条含配乐的总混，先要独立轨。选曲从商家原话、受众、情绪和剪辑意图出发。质感以试听判断，不能只看分数。
2. 在 film.py new 建立的项目中准备 outline.json。duration 是目标秒数，bounds 是可接受上下限，固定长度省略 bounds。按 24 帧对齐，支持 4 至 300 秒。时间下限必须能容纳所有录音。cuts 为预想切镜秒点，不能写 0，不能超出目标。写下目标和视觉母题。示例为可在 28 至 32 秒浮动的现场片。

~~~json
{"duration":30,"bounds":[28,32],"goal":"舞池从开灯到热场","motif":"举手接纸花","cuts":[2,4,6,8,10,12,14,16,18,20,22,24,26]}
~~~

~~~sh
python -I -B scripts/score.py job --library library/index.json --tracks
python -I -B scripts/film.py proof job proof1 --concept --tracks --library library/index.json --browser "/path/to/chrome"
python -I -B scripts/film.py render job take1 --concept --tracks --library library/index.json --browser "/path/to/chrome"
~~~

3. 三步的曲库、--music 和 --replace-music 决定需一致。先读 score.json 的 state、alerts 和 selected。选中时以 selected.duration 为脚本长度。offset 是原音乐入点，sections 是成片相对时间和能量区间，moves 是建议调整，natural_end 标出是否接近原曲真实结尾。试听入点、能量变化和收尾再写 film.js。保留、无曲或禁配时按委托安排长度。规划输入和素材清单需要保持一致，变化就新建项目副本重做规划。
4. 用高能量处揭示动作、反转或舞台，较稀疏处给说明、人声和落款。可移动的镜头在 shots 对应项写 elastic 为 true，at 保持原 cuts 秒点。紧邻两段实拍时，用 preRoll 标出前镜末尾可延展的秒数，用 postRoll 标出后镜可加长的秒数。程序仅在余量足够时移切，幅度约 0.18 秒，并避开已标记的动作音。对口型、字幕、旁白和证明动作保持锁定，默认不动。绘制使用实时镜号 i、镜内时间 u 和 k，避免在 draw 内另写一套绝对切点。输出 plan.json 内 musicCuts 记录实际移切。rescore 只重混现有锁画视频，不改变长度和画面。
5. 能量、节拍与边界只是波形估算。算法不认识完整主歌副歌，不保证切在乐句终止。额外试听曲头曲尾和段落过渡。检查品牌、音色、录音清晰度、旧日期、授权、字幕与音乐的关系。长片需留足内存，先用 proof 看听，小段试剪后再扩展。

## 公开目录与本地曲库

scripts/catalog.py 接受三个现成元数据文件并输出 index.json 和 stats.json。将 [AudioScape](https://github.com/Joejibobo/audioscape-music/blob/main/catalog.json)、[BriefRoute](https://github.com/Gedion-hub/briefroute-free-audio/blob/main/catalog.json)、[VisionAI](https://github.com/Andrew231716/visionai-music/blob/main/metadata/tracks.csv) 的目录分别保存为 audio.json、brief.json、vision.csv 后执行 python -I -B scripts/catalog.py metadata result。只用于查找线索，不自动获取音乐。排除上游明确排除条目，按相同文件指纹合并，许可不一致标 REVIEW。不同编码可能仍有同一首。不能把目录直接传入 --library。按 music.md 复核录音、词曲、许可、署名、用途和本地文件指纹。未经核准不导入，禁止将平台可用误写成可随包分发。
