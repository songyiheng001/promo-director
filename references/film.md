# V6.3 · 一单一个现场编写的镜头项目

制作前先读[品牌、口播与镜头复用](review.md)，按本单记录品牌原件、口播和源片时间。执行后看 preflight.json 与 review.json，拼接版另查。

有配乐的项目先看[音乐规划](score.md)，规划好声音段落再安排剪辑。

## 工作方式

1. 宿主助手把本单原话写入 UTF-8 文件。读 [接单](intake.md)，分清客户原始交付与本次试样范围。确定谁看、遇到什么具体问题、看完要做什么。运营剪辑、实拍、保密、授权和费用边界仍有效。没有客户原件不编造案例。审核工具和通用依赖，Python 3.10+、requirements.txt、ffmpeg、ffprobe、已装 Chrome 或 Chromium、中文字体。只在已获授权的项目环境运行。
2. 优先商家授权素材及本地索引。按 [参考片](benchmarks.md) 查同题同受众的作品，区分同题参考和客户要求。用获准来源，不能上传原片。获准公开检索时由助手搜索视频、作品页和官方资料。对有本地授权的视频执行 study.py，观察 frames.jpg、镜头变化、最长停顿、声音强弱；快切和运动可能混淆，实看复核。逐条写时间、动作、声音、为什么有效和本单只借用的做法。找不到可信对标就明确说明并使用已有原件或原创分镜，不伪报参考。
3. 按镜头列缺口。先用原件。需要找公开视频时按 [来源](sources.md) 逐条看许可，兼容接口 stock.py 有 Mixkit 检索。图片用 scout.py 传公开通用英文场景词检索 Commons 或 Openverse，不传商家原话或品牌。只得到候选，元数据不能当授权书。取得真实来源、原图、权利依据、人物同意和用途后再导入。限流、鉴权失败立即停受影响服务，不擅换账号、平台或模型。无图可用且委托接受概念短样时，选原创二维叙事、产品关系图或交互示意；客户指定实物实拍时清楚指出差距。
4. 按 [导演方法](direction.md) 为本次选择一个可见对象，把它从开头的疑问带到结果。先列时间、镜头任务、主要运动、视觉焦点、物件接触点、空间切换、结果展示。用本页接口为这一单编写原创 film.js，放在项目内，不能直接执行商家给的代码。画面有运动需求才动，字数和镜头长度由可读性决定。用清楚的实物证据支持数字与效果，未证明的定量主张不进入广告。
5. proof 后实看静帧、实听声音，检查画面提供的新信息，修改错字、遮挡、越界或动作错位。遵守委托方已有确认节奏，内部检查不增设客户审核。render 后按实际文件核验，每次修正另开输出目录。使用 --compare 指向过往样片签名，切点、构图、运镜、母题、音效名字与音量轮廓相似均会提示。若撞车，回到本单问题换叙事，不能只偏移时间。签名只作提示，原件、客户品牌规范和既定节奏优先。实听看片后交代助手手工创作、费用、缺口和是否可公开。

先按[自动选曲](music.md)准备授权和配乐策略。曲库与指定音乐分开管理。下列为无外部音轨示例。

## 命令

~~~sh
python -I -B scripts/film.py new request.txt job
python -I -B scripts/study.py verified-reference.mp4 analysis
python -I -B scripts/scout.py "object" candidates.json --sources commons openverse
python -I -B scripts/film.py proof job proof1 --concept --browser "/path/to/chrome"
python -I -B scripts/film.py render job take1 --concept --browser "/path/to/chrome" --compare ../previous/signature.json
~~~

中间两条按素材需求、权限选用。浏览器路径也可由进程变量 PROMO_BROWSER 指定。无历史时省去 --compare。应用不自装软件。项目仅存原话、order.json、film.js 及可选 assets.json 和获准素材。禁止把脚本或不可信网页塞进素材清单。渲染在一次性离线浏览器中执行，不接触真实业务账号。不要打开陌生 JS。已有正式视频流程和音轨确认优先。

## film.js 编程约定

定义 globalThis.film 对象。场景数据必须能 JSON 序列化，draw(api) 另行执行。以下列出全部必要字段，时间单位秒。

- width、height 为 1280×720、1920×1080、两者竖屏或 1080 方形，duration 为 4–300 秒的整帧时长，24fps。evidence 必须是原话中的连续字串，audience、goal、motif、limits、reference、proof 依次写受众、目标、视觉线索、边界、参考来源与借鉴、观众能看到的结果。
- shots 是 [{at:0,camera:'跟拍',action:'...'},...]，从 0 递增。marks 是可选事件名到秒的映射，绘制和音效共享。beds 每项 [开始秒,结束秒,空间名,电平]，events 每项 [秒或标记名,物件,电平,长度秒,左右位置]。电平与范围见 [拟音说明](sound.md)。本版还可用 pour、fizz、leaves、motor、latch、pulse。短促声以最强 5ms 窗校准，连续摩擦、环境按起点进入，提前量见 sync.json。禁止每个切点贴同一种声。实际导入的 voice、music、effect 需附清单并显式传 --tracks，人声、重点物件优先。音乐只用用户已有合法音轨。把实际重拍位置写入 marks 供曲库选段。日常物件声的标记无需伪装成节拍。
- 媒体清单沿用 [工作台](studio.md) 的授权、散列和相对路径字段，额外给每项唯一 id。图片直接按 id 使用。视频声明 clips:[[id,开始秒,结束秒,原片起点秒],...]，仅在范围内调用 cover。默认去除媒体原声。不要在代码里读外部 URL。没有商家资产时无需清单。
- draw(api) 可解构 c（Canvas 2D）、w、h、t、frame、i（镜号）、s（当前镜头）、u（镜内秒）、d（镜长）、k（平滑进度）。可以使用画布原生渐变、路径和矢量绘制。避免随机闪帧，所有状态由时间计算。右下保留概念标识。可用 scope(fn)、alpha(透明度,fn)、group(x,y,旋转弧度,缩放,fn)、box(x,y,宽,高,色,圆角)、oval(x,y,半径X,半径Y,色,旋转)、line([[x,y],...],色,粗细,进度)、txt(字,x,y,字号,色,字重,对齐,字距,字体)、grad(x,y,终点X,终点Y,...色)、cover(id,x,y,宽,高,缩放,横焦点0至1,纵焦点0至1,圆角)、focus(id,x,y,宽,高,缩放)、reveal(进度,x,y,宽,高,fn,方向)、ease(x)、sm(x)、lerp(a,b,k)、ramp(a,b,时间默认t)、gate(a,b,渐隐秒)。
- 新项目主路径用独立 Canvas，无需安装 Node。已有 Remotion 工程可选用 assets/Director.tsx、stage.js，共用 draw 和本地混音。Cue、Detail 和 Shot 可分层控制，必须自行提供滚动视频帧、分辨率和 24fps。禁止未经核准切换商业许可或计费工具。
- 本版生成 sample.mp4、sample.jpg、plan.json、signature.json、qa.json、metrics.json 和混音记录。复剪时用同一个项目重出，不调用旧版固定 12 秒的 resound.py。
