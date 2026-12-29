# V6.3 本机自动配乐

需要音乐引导剪辑时先看[规划](score.md)。下列命令也支持没有规划文件、只按既定片长配乐的原项目。

## 谁做什么

助手先看委托能否加音乐，核对原件、出处、使用范围和歌词，听候选后一次性写曲库清单。没有获准的独立曲目就报缺口，不抓取歌曲或把混有对白的旧片当纯配乐。清单只传本次项目均可用的曲目，按使用范围分库。授权、曲风、乐器与 BPM 属于输入，脚本不会鉴定版权、自动识别歌词或乐器。不要根据目标客户为某首曲子添加偏好或改标签。开源版不附录音。详见[外部曲库](local-library.md)。

film.py 在 proof、render、rescore 都执行同一逻辑。依据需求、镜头任务、剪点密度和实际语音轨，推断配乐方向、参考速度和对白相对电平。读取本地波形前 420 秒，以 10 毫秒步长查找覆盖完整片长的区间。对比音色标签、速度、低频占比及实际瞬态与镜头切点的接近程度，动感场景另纳入 marks。优先满足明确乐器。曲名、路径和输入排序不参加评分。重音代表波形变化，不保证是每一拍。算法只选曲和入点，不移动镜头、不变速。混音在语音、拟音位置压低配乐，开头和结尾淡入淡出。无旁白时按主声处理。

## 曲库

见[外部曲库](local-library.md)。授权曲库可以放在项目的 music.json 或用 --library 显式指定独立目录下的清单。下面为结构示例，替换全部样例字段后使用。用户不必填写，助手核实后生成。使用 pathlib 和 hashlib.sha256 计算实际文件指纹。文件相对清单所在目录，禁止绝对路径和父目录跳转。

~~~json
{"items":[{"file":"track01.wav","title":"本地曲目名","bpm":110,"tags":["clean","smooth","electronic"],"instrumental":true,"private":false,"permission":"internal","basis":"具体来源与已核实的授权依据","use":"本次内部试映","sha256":"实际文件的完整 SHA256"}]}
~~~

可用标签有 warm、playful、light、groove、clean、smooth、electronic、minimal、dance、bass、drive、soft。可以补充实际听到的琵琶、古筝、吉他、钢琴、二胡。标签反映听感，不能用客户名或样片名定向选曲。只接受 internal 或 public 及完整凭据；无授权、指纹变化、非纯音乐、太短、静音或损坏的候选会排除。只授权一种项目用途的曲目不放入通用库。

## 运行

~~~sh
python -I -B scripts/film.py proof job proof1 --concept --browser "/path/to/chrome" --library library/index.json --tracks
python -I -B scripts/film.py render job take1 --concept --browser "/path/to/chrome" --library library/index.json --tracks --music required
python -I -B scripts/film.py rescore job take2 --base take1 --concept --tracks --library library/index.json --replace-music
~~~

- 已指定的独立音乐保存在 assets.json，默认保留，不叠曲。明确授权重选才使用 --replace-music，要求保留原曲时仍保留。原话与参数冲突时回看原文。只改拟音且项目已有音乐时不主动重选。不得把现场声与 BGM 混称。
- --music auto 是默认值。核对 --tracks 后，无可用曲目输出 missing 警告和无配乐预览。曲库没有指定乐器时自动版只供节奏试听，硬性要求用 --music required，缺曲、缺指定乐器均停止。--music off 禁用自动配乐，明确需要移除既有曲时还需 --replace-music。自动判断使用有限的语义规则，复杂否定与指定曲目由助手核对。
- rescore 只接 V6 的原输出和对应项目，要求原目录的 sample.mp4、qa.json、plan.json、provided.json 与可核查的项目原件。校验原视频、请求、代码、素材与混音权限，重建声音并核对视频流不变。缺少分轨的外来成片不得直接叠曲。旧版 studio.py 和 resound.py 流程不变。
- 先看 music.json 的排序、选段、落点、排除原因和缺口，再听 mix.wav 与成片。qa.json 的 music_projection 在有音乐时核验编码后音乐是否仍在，接近 1 表示与预混一致，不是听感分。--compare 还会提示前片曲目重复。遇到人声被盖、开头弱、文案和情绪相反或漏轨，先查素材与参数，修后另开目录。未取得公开使用授权只交内部预览。

