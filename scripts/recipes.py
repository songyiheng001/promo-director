"""按题材选择候选行为与镜头语法。标题为内部示意，可用经核脚本覆盖。"""
import re
# 候选词只用于找有明确许可的环境/过程素材，不能用来证明商家情况。
LINES="""冷餐|凉菜,冷餐,冷盘,沙拉,沙拉店,轻食,蔬菜|salad,vegetables|salad tomato preparing vegetable kitchen fresh plate ingredients mixing cutting food|amber|一口清爽/看见新鲜/拌在一起/今天，换个口味|FRESH CUT
商务住宿|会议酒店,商务酒店,会务酒店,会议中心,国际交流中心|business-meeting,hotel|room meeting conference discussion table lobby business hotel bed window coffee|silk|两场会议之间/为交谈留出空间/忙里有闲/会后，好好休息|BETWEEN MEETINGS
咖啡|咖啡,拿铁,意式浓缩,咖啡豆|coffee|beans grind barista tamping espresso machine pouring cup|amber|一杯之前/香气渐浓/慢一点/刚好一杯|BEAN TO CUP
轻徒步|徒步,登山,露营,山野,旅行,户外,文旅,旅游,风景,景区|hiking,mountains,forest|hiker hiking walking pine mountains aerial sunset trail|air|把周末留给山里/顺着风走/把脚步放慢/下次，一起出发|INTO THE WILD
海岛|海岛,海滩,沙滩,海边,海景,海洋,潜水|beach,ocean|beach ocean blue waves aerial sand sunrise shore|air|跟海风出发/走近浪花/把时间放慢/去有海的地方|THE COAST
住宿|民宿,酒店,客栈,度假村,旅馆,住宿,宾馆|hotel,bedroom|hotel luxury lobby room window bed breakfast pool|air|推门，住进假期/推开日常/放慢脚步/留一晚给自己|A NIGHT AWAY
餐饮|餐饮,餐厅,美食,饭店,后厨,餐馆,做菜,厨师,厨房,西餐,菜品,中餐|cooking,restaurant|chef cooking pan kitchen serving food restaurant dish|amber|趁热上桌/细看这一道/一口接一口/今晚，吃点好的|AT THE TABLE
烘焙|烘焙,面包,蛋糕,甜品,糕点,甜点,烘培,西点|bakery,bread,cake|dough baker flour kneading chef baking cake bread oven|amber|香气出炉/揉进面团/交给时间/今天，尝块新鲜|BAKED TODAY
茶饮|茶叶,茶饮,奶茶,泡茶,茶文化,茶馆,茶道|tea|tea leaves teapot pouring cup green|amber|一杯茶的时间/水落叶醒/慢慢舒展/坐下，喝杯茶|STEEP
酒饮|啤酒,酒吧,红酒,葡萄酒,鸡尾酒,精酿|beer,wine|glass pouring bar drink closeup bottle|amber|倒进这一刻/杯里的光/慢慢品/举杯见面|AFTER HOURS
工厂|工厂,工业,机床,机械,制造,加工,金属,车间,设备,自动化,焊接,生产线,五金,机器人|factory,welding,industry|machinery industrial metal factory robotic machine production welding sparks worker|steel|走进制造现场/看设备运转/把细节放大/从工序看制造|IN THE MAKING
建筑|建筑,建材,楼盘,房地产,工程,施工,置业,地产|construction,architecture|building architecture city crane construction site aerial|steel|一座城的轮廓/从地面开始/向上生长/走近建筑现场|BUILT FORM
能源|新能源,能源,储能,光伏,太阳能,电力,风电|solar-energy,solar-panels,wind-turbine|solar energy sun panels power wind turbine farm aerial|steel|看见能量/从自然出发/在大地铺开/走近清洁能源|POWER IN MOTION
汽车|汽车,车行,轿车,跑车,车展,赛车,改装,汽配|cars,car|car road vehicle wheel headlight driving mountain speed|steel|上路的理由/线条与光影/弯道之间/下一程，出发|ON THE ROAD
服装|服装,潮牌,女装,男装,服饰,时尚,穿搭,衣服,时装,品牌服,模特|fashion,clothes|clothes fashion clothing fabric outfit model stylish city|silk|穿出自己的节奏/看线条/看它动起来/换一种出场|IN MOTION
美妆|美妆,护肤,化妆,精华液,面膜,口红,彩妆,美容,美甲,香水|cosmetics,makeup,beauty|skincare cosmetic cream makeup applying mirror face bottle dropper|silk|靠近一点/看见细节/光影之间/留一点时间给自己|UP CLOSE
家居|家居,家具,沙发,办公椅,家装,装修,装饰,全屋,设计师,室内,床垫,橱柜,灯具,灯带|interior-design,living-room,furniture|room light furniture living interior design modern sofa home|silk|把日子住进去/从一束光开始/看见生活的尺度/回家，慢慢看|AT HOME
运动|健身,运动,训练,跑步,跑团,体育,球馆,瑜伽,马拉松|fitness,gym,running|workout fitness training athlete gym exercise running sport|steel|现在，动起来/找准节奏/再来一次/下一组，开始|ONE MORE
城市|城市,商业综合体,写字楼,商务,招商,园区,集团,企业形象|city,office|skyline office building architecture city aerial business|steel|从城市出发/走进日常/在这里相遇/下一站，一起走|CITY STORIES
软件|软件,录屏,后台,去重,操作演示,小程序,订单,插件|software|screen|screen|同一笔订单/别算两遍/按订单号去重/每笔只算一次|ORDER CHECK
物流|物流,仓储,仓库,快递,运输,货运,配送|warehouse,truck|warehouse containers transport truck shipping packages|steel|从这里出发/分拣与装载/驶上公路/抵达下一站|IN TRANSIT
宠物|宠物,狗粮,猫粮,狗狗,萌宠,猫咪|dog,cat|dog cat pet playing puppy garden|air|一起去玩/跑近一点/再靠近一点/多陪它一会儿|GOOD COMPANY
自然|农业,农场,农产品,乡村,田园,粮食,农田,农作物|farm,agriculture|farm agriculture harvest crop countryside field hands|air|土地的颜色/从清晨开始/走进田间/看见收获|FROM THE FIELD"""
def recipes():
    items={}
    for line in LINES.splitlines():
        name,words,cats,terms,look,copy,en=line.split('|')
        items[name]=dict(name=name,words=words.split(','),cats=cats.split(','),terms=terms.split(),look=look,copy=copy.split('/'),en=en)
    return items

def choose(text,forced=None):
    rows=recipes()
    scores={}
    for n,r in rows.items():
        weights=[]
        for word in r['words']:
            for m in re.finditer(re.escape(word),text):
                if re.search('(?:后期|剪辑|熟悉|会议|使用|办公|精通)$',text[max(0,m.start()-3):m.start()]) and word=='软件':continue
                if word=='设备' and re.search('拍摄|影像|专业|手机|摄影|航拍',text[max(0,m.start()-6):m.start()]):continue
                weights.append((len(word)+1)/(1+m.start()/150))
        if weights:scores[n]=round(sum(weights[:5]),3)
    if forced and forced not in rows:raise ValueError('未知题材，使用 list 查询')
    name=forced or (max(scores,key=scores.get) if scores else None)
    selected=rows.get(name)
    if selected and re.search('成长|自信|悦己|独立女性|自我表达',text) and selected['look']=='silk':
        selected['copy']=['以前，想穿得像她','试过许多风格','慢慢找到自己','现在，穿得像我']
        selected['en']='IN MY OWN WAY'
    if selected and selected['name']=='能源' and re.search('光伏|太阳能',text) and not re.search('风力|风电',text):
        selected['cats']=['solar-energy','solar-panels','solar']
        selected['terms']=['solar','panels','sun','photovoltaic','power']
    return selected,scores
