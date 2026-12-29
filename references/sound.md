# 物件拟音和换声

先看静音原片，记下可见物件、接触帧、距离和前后空间。用同一个空间底声接住相邻镜头。画面本身不发声或没有足够依据时保留安静。家电、环境、人物身份、产品声学性能不能靠合成音证明。动作声单独负责接触，优先使用已经授权的真实录音。只做试听时，不新增解说、配乐或线上音效调用。

V6 项目需要选曲或更换 BGM 时读[自动选曲](music.md)，沿用 film.py。下文只适用于旧工作台。

## 使用

新短样走 [studio.py](studio.md)。素材清单的画面项可选填 action，例如“翻页”“衣料”“拌菜”“刀切番茄”。关键词和公开素材说明决定候选物件，低分辨率帧差在镜头内部挑运动点。未识别内容只做空间底声，静态图不贴动作。运动峰可能来自推镜或字幕，不能替代实看。内置软件示例可按自身界面点击帧设计，外部软件必须另核操作。

已有 V5 工作台标准输出目录需有原片、qa、order、timeline、sources、provided 等 JSON，24 fps 共 288 帧。只重配声音时运行下例。旧 MP4 整轨静音，复用有授权清单和文件指纹的独立旁白、配乐及外部音效。没有分轨的客户混合录音不得照此处理。--assets 可用新清单逐类替换原来的独立音轨，不能当成授权。目标目录须为新目录，原视频流复制后校验指纹。

~~~sh
python -I -B -X utf8 scripts/resound.py previous audition
python -I -B -X utf8 scripts/resound.py previous revised --cues reviewed.json
~~~

## 逐镜调整

看 spots.json，实听后把需要的空间与动作写入 --cues 指定的 JSON。该选项也适用于 studio.py run。也可用 --design 文件的 sound 字段。覆盖整张声音表，避免照旧重复叠声。以实际接触帧为准，从零编号。示意表如下。

~~~json
{"beds":[[0,130,"office",-43],[130,288,"suite",-51]],"events":[[39,"paper",-19,0.54,-0.17],[83,"pen",-24,0.33,0.21]]}
~~~

- beds 每行依次为起始帧、结束帧（不含）、空间名、混音前相对均方根电平 dBFS。相邻区间自动交叠，支持 room、office、suite、studio、car、street、kitchen、digital、outside、machine、coast。
- events 每行依次为动作帧、物件、混音前增益 dB、时长秒、立体声位置（负左正右）。支持 silk、brush、shutter、heel、clasp、paper、pen、key、glass、fork、bowl、lettuce、slice、chop、mouse、tag、scan、confirm、bird。紧密连击仅用于画面确实多次接触的情况。同种物件每次重新激发，保留材质差异。
- 外部音轨依照 studio.md 处理。旁白开始前压低其他声层。实际导出同时检查 mix.wav、sound.json、spots.json 与 qa.json，技术通过后需要看听。先盲听能否分辨空间和物件，再看动作是否提前或滞后。与其他样片并排听，排查总在相同秒数出现的音效。没看清的动作宁可不加。

