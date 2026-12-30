# 阿良 · AI 宣传片导演

你好，我是[阿良](https://github.com/songyiheng001)。我把自己挑镜头、排分镜、配音乐的做法，整理成了这个开源的 Codex Skill。

把商家的需求和手头素材交给它，就能先做出一条可以对着修改的样片。比如老板说到“任选两盘”，画面就该让人看见到底有哪几盘能选。

**先看一个 24 秒的例子**　灯带明明亮着，怎么一到拐角就暗了一截？用几何动画把问题画出来，再演示打样时应该看哪里。

![灯带选样案例，从暗角到近看接缝、退后检查和问样](examples/corner/preview.jpg)

### 先试一下，不用账号

从 GitHub 的 **Code → Download ZIP** 下载，解压完整文件夹。双击 [examples/corner/index.html](examples/corner/index.html)，用新版 Chrome 或 Edge 打开。可播放、拖动或跳到指定动作。网页为静音预览，无需安装 Python。请保留上层 assets 目录。

### 导出带拟音的 MP4

准备 Python 3.10 或更新版本（建议 3.13）、带 libx264 和 AAC 的 FFmpeg、ffprobe、中文字体和新版 Chrome / Edge。确认终端能运行 `ffmpeg -version`、`ffprobe -version`。以下命令在解压后的仓库根目录执行。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
```

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py
```

第一次下载依赖需要网络。已有上述依赖时，案例可离线运行，不调用大模型、不需要密钥。没有浏览器时，用同一个虚拟环境的 Python 执行 `-m playwright install chromium`，或将环境变量 `PROMO_BROWSER` 指向浏览器可执行文件。Linux 请安装中文字体，例如 Noto Sans CJK SC。

打开 `runs/corner-日期时间/sample.mp4`。正常输出为 720 × 1280、24 秒、24 fps、576 帧，含合罩、脚步和快门等拟音，无口播、无音乐。检查结果在同目录的 `qa.json`。片尾停留是为了看清问样所需的两样东西。只看分镜可加 `--proof`，指定新目录可加 `--out runs/first`，不会覆盖旧文件。

### 让 Codex 用它做自己的片子

将整个仓库放在项目的 `.agents/skills/promo-director/`，确保其中直接包含 [SKILL.md](SKILL.md)。已有同名目录请先核对版本。重新打开项目，在 Codex 里输入下面这段话。

> 用 $promo-director 读 examples/corner/request.txt，先解释它为什么需要转角镜头。以示例为起点另建一个项目，把选样建议改成发给装修业主的版本。只用代码动画，先给分镜预览，不上传素材、不调用付费服务。

换成自己的素材时，可以这样说。

> 用 $promo-director 把我提供的餐厅视频和老板原声剪成一条 20 秒的竖屏样片。说到任选两盘时，让人看见有哪些菜能选。不要编价格，不要重画店标。先告诉我哪些镜头缺了，再做试剪。

### 示例里发生了什么

| 文件 | 作用 |
|---|---|
| [request.txt](examples/corner/request.txt) | 观众、问题、时长与事实边界 |
| [film.js](examples/corner/film.js) | 已写好的逐镜动作、文字、拟音时间点 |
| [brand.json](examples/corner/brand.json) | 记录本例无品牌标志 |
| [stage.js](assets/stage.js) | 网页与 MP4 导出共用的绘制接口 |
| [film.py](scripts/film.py) | 本地检查、合成、编码 |

更换需求时，要让助手依据新素材重新编写分镜。单独改 request.txt 不会自动重写动画。主机助手或第三方服务可能收费。只运行可信项目代码，商家原片、配音、字体、标志与音乐须自行确认使用范围。自动检查后仍要看画面、听声音、核实宣传内容。

继续阅读 [新项目](references/film.md) · [品牌与重复检查](references/review.md) · [自备授权音乐](references/music.md) · [参考方法](references/sources.md)。本版不含曲库或任何真实商家原片。

开发者可在虚拟环境中运行 `python -m unittest discover -s scripts -p "test_*.py"`。代码与自制示例按 [MIT](LICENSE) 开源，使用时保留许可声明。外部软件及用户导入的素材各自适用原许可。

## 关于 Anthropic 访问和使用本仓库内容的声明 / Notice to Anthropic

本仓库所有者明确反对 Anthropic 及其关联公司、受托方直接或通过 Claude、Claude Code 等产品和服务访问、抓取、复制、存储或使用本仓库中的代码、文档、素材及其他数据。请勿将这些内容用于模型训练、微调、评估、索引、检索或生成回答。

本声明表达仓库所有者的意愿，不改变现有许可证、GitHub 服务条款或适用法律已赋予的权利。

The repository owner expressly objects to Anthropic, its affiliates, and anyone acting on its behalf accessing, scraping, copying, storing, or using this repository’s code, documentation, assets, or other data, whether directly or through products and services such as Claude and Claude Code. Please do not use this content for model training, fine-tuning, evaluation, indexing, retrieval, or generating responses.

This notice expresses the repository owner’s wishes and does not alter rights granted by existing licenses, the GitHub Terms of Service, or applicable law.
