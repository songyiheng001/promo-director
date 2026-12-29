# 独立包使用说明

新单优先使用 [V6 项目导演](film.md)，下文的旧接口仅用于兼容。

新带声试剪用[工作台](studio.md)。以下是兼容的素材索引、接单与旧版简易时间线接口。

将 promo-director 整个目录交给支持 Skill 的助手，或在当前工作区让助手读取其中的 SKILL.md。与旧版同名，试用时只指定这个目录，勿覆盖已有版本。无需改全局配置。普通客户只需说需求和提供素材。以下命令供助手从包根目录运行，输入输出路径可换成该项目的路径。所有输入用 UTF-8，输出用新文件名。

## 先读委托

原话保存为 UTF-8 纯文本 request.txt。依[接单与履约](intake.md)由助手先做语义判断。以下第一行可单独做原话初筛，第二行用于保留双份判断。无阅读记录时不运行第二行。

~~~sh
python -B -X utf8 scripts/intake.py request.txt
python -B -X utf8 scripts/intake.py request.txt --reading reading.json --out intake.json
~~~

原 brief 格式兼容。可将 reading.json 内容放入 brief.json 的 reading 字段。director.py 会一并返回 intake，分别保留 auto 初筛和助手判断。shots 仍是素材与镜头建议，不用镜头类型代替服务。整单范围以用户原话为准。

## 先确认能力

```sh
python -B -X utf8 scripts/selftest.py
python -B -X utf8 scripts/media.py
python -B -X utf8 scripts/media.py 素材 --out inventory.json
python -B -X utf8 scripts/director.py brief.json inventory.json --out plan.json
```

Python 3.10+。规则测试和判断只用标准库。视频、音频探测使用 ffprobe，图片可用 Pillow。预览需 Pillow 9.1+、可用的字体、FFmpeg 含 libx264 和 ffprobe。工具在当前进程可发现才会计入。缺少时按 SKILL.md 人工判断，勿擅自装库。素材索引按扩展名筛选，目录限本单已授权文件，排除软链接和外部引用。技术探测、内容核对、权利确认分开。文档标 read_separately，需自行读取，不执行附件代码。survey.py 和 compare.py 仍是独立的抽帧与对标工具，不会生成本索引。

## 最小示例

新建空的素材目录，放入自写的“选样.txt”，内容为“演示用。比较直段和转角，观察接缝。”生成索引。将下例保存为 brief.json，把 sha256 换成该文件在索引里的实际值。示例权限只适用于自己创建且可内部使用的资料。

```json
{
  "request":"只用二维说明打样要看转角",
  "scope":"sample","usage":"internal",
  "assets":[{"file":"选样.txt","role":"fact","sha256":"替换为索引中的值","basis":"自写测试资料","use":"内部示意选样方法","permission":"internal","private":false}]
}
```

预期方法 graphic。另存下例为 edit.json，按本机改字体路径后可导出 3 秒内部图解。输出目录须存在且在原件目录外。

```json
{"size":[720,1280],"fps":25,"shots":[{"frames":75,"layers":[
  {"text":"打样时，看看转角","xy":[64,320],"size":50},
  {"line":[[82,545],[495,545],[495,815]],"width":14},
  {"ellipse":[462,512,528,578],"color":"#efa44a","in":18},
  {"text":"观察接缝 · 选样示意","xy":[72,980],"in":28}
]}]}
```

```sh
python -B -X utf8 scripts/preview.py 素材 brief.json inventory.json edit.json 试剪.mp4 --font "本机可用中文字体.ttf"
```

## 整理简报与时间线

- scope 取 research、plan（默认）、sample、film。usage 取 internal（默认）或 public。试剪器只接受内部 sample 或 film，输出始终是预览。公开用途另核所有素材、署名、平台、有效期和交付条件，确认交付不等同于确认发布。
- assets 逐件注明 file（原件目录相对路径，用 /）、sha256、basis（出处和许可凭据）、use（允许用途与可证范围）、permission（internal、public 或 unknown）、private（核完隐私才能写 false）及 role。角色可为 action 动作视频、screen 操作视频、photo 主体原图、result 结果、stock 场景、model 结构资料、fact 事实记录、graphic 示意图、sound 已混音。原件换过须重核。
- 多段添加 jobs 数组，每项写 request 与 files 路径数组。不可缺的文件另列 required。未明确文件范围时不要跨段借证据。按真实语义拆分，必要时手填 goal（guide、offer、demo、compare、signup、brand、structure、performance、story、unknown）。自动判断仅识别部分中文关键词。只有原句明确否定了性能承诺，且人工读过上下文，才可在该段设置 reviewed_context 为 true 并指定实际目标。核验主张的段落设 limits.claim，不能用换词绕过。
- 全单和单段均可填 limits。约束有 local_only、free_only、rush、only_2d、no_3d、no_gen、real_only、privacy_block、pending。使用布尔值。分段不能放松全单禁用项。整单原话的限制必须由助手主动转写，尤其是方言、双重否定、指定工具或账号。权限不推定。
- 逐项检查后才可写 true。matched 表示结果与同条件记录一致，sanitized 表示已核脱敏，test_access 表示允许实操。generation_allowed、provider_ready、identity_locked 分别核生成许可、服务可用和产品一致性。occluded 表示二维仍不能说明遮挡，resources_3d、tool_3d、sample_passed 分别表示资料预算足够、工具可用、样镜通过。failed 为已失败的方法代码数组。查看 shots 中的 method、reason、first、alternative、check、stage 以及 excluded。
- 时间线 shots 按播放顺序排列。每项 frames 为正整数，可选 source 图片或视频、start 视频源秒数、fit 为 contain 或 cover、color 背景色。图层可选 text、image、line、rect、ellipse。xy 用像素，in、out 为镜内帧号，左闭右开。offset 为起始位移，ease 为入场帧数。总长上限 180 秒。原片声音默认不带入，需声音用顶层 audio 指向独立已核混音。
- 方案由助手按判断结果编排，工具不自动写镜头。逐段回看所用原件与限制，不能用脚本通过代替核查。隐私、证据阻塞或待试镜时，只能为可独立成立的部分单建简报，不能删约束强行整片出样。复杂三维、证明类剪辑、素材搜索、录屏、配音和发布不由试剪器完成。
