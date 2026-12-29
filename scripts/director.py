"""离线接单辅助。助手按原话和原件整理输入。规则给出建议，不代签、不生成、不上传。"""
import argparse
from pathlib import Path
import re
from intake import intake
from media import environment, load, output

GOALS = {
 'guide':['选样','打样','避坑','怎么看','怎么看出','怎么选','如何选','问样'],
 'demo':['操作演示','软件','录屏','导出表格','一键','网页','插件'],
 'performance':['证明','实测','对比测试','无暗区','没有暗区','完全没','零暗区','保证','达标','提升率','合格率'],
 'offer':['套餐','到店','双人','任选','优惠','菜单','折扣'],
 'signup':['报名','课程','招生','试听课','体验课','公开课'],
 'structure':['遮挡','内部结构','剖面','装配过程','卡扣','拆装'],
 'compare':['尺寸','宽度','哪款','区别','对照','对比','坐宽','外观'],
 'brand':['氛围','形象片','品牌','情绪','意境','高级感']}
PRIORITY=('performance','demo','offer','signup','guide','structure','compare','brand')
ROLES={'action','photo','screen','stock','model','fact','result','graphic','sound'}
METHODS={
 'clarify':('先明确目的','问观众看完最需要做哪一件事，先整理现有事实。'),
 'missing':('补关键证据','指出缺哪一份原件。证据不足时只做可核实部分，改卖点须获同意。'),
 'pending':('关键原件待核','恢复原件或核清用途，继续不依赖它的段落。'),
 'private':('先处理隐私','本地脱敏或用演示数据重新录制。复查图像和声音，不外传。'),
 'proof':('实拍与记录对照','先看动作和结果，展示对应型号、条件和记录。只说可核实的范围。'),
 'record':('真实录屏与局部标注','保留真实输入、点击和输出。结果停稳，不虚构速度。'),
 'capture':('本地演示后补录','先在获准的演示环境完成操作，再剪输入、动作和输出。'),
 'edit':('原片精剪','先给可见结果，再剪动作和条件。已有清晰动作就撤掉多余动效。'),
 'mix':('素材混剪与二维示意','先交代使用场景，缺少的局部用位置线、对照或图解，回到整体。'),
 'still':('原图与轻动效','保留实物轮廓和文字，突出一个差异，给结果和行动留时间。'),
 'plates':('同角度原图对照','统一基准后标出差别。图片角度不同就并排标实值，不伪造比例。'),
 'graphic':('简洁二维图解','固定共同参照，只动造成差异的部分。信息足够时省去三维。'),
 'offer':('实物画面与条件说明','把价格、可选项和限制一同讲清，避免把展示物都当成套餐内容。'),
 'signup':('作品演示与报名动作','先展示一项真实练习或结果，再给可核的时间和入口。'),
 'fact':('已核事实与图文','只呈现已确认的范围、选项和操作入口。不要生成顾客或现场。'),
 'mood':('授权场景混剪','用一致的空间、色彩或动作贯穿，回到真实产品。不能冒充客户现场。'),
 'generate':('原件与获准生成场景','只补背景或氛围。先审静帧，核外形、包装字和光向。'),
 'section':('图纸与分步剖面','先用已核视图解释位置。仍然看不懂就要求补拍，不输出误导性安装说明。'),
 'three':('局部三维剖切','只处理二维无法讲清的遮挡。用已核结构分层复位，再回原视角。'),
 'test3d':('仅试一镜三维','先出能验证结构关系的局部短样，未通过不批量扩做。'),
 'story':('情境插画或分格','表现误解与选择，真实答案仍需证据。标明情境示意。'),
}
def restrictions(text):
    t=text.lower().replace(' ','')
    phrases={
      'only_2d':('只用二维','只做二维','只用2d'),
      'no_3d':tuple(n+x for n in ('不做','别做','不用','不要','禁止','不要用') for x in ('3d','三维','blender')),
      'free_only':('零预算','不花钱','不付费'),
      'local_only':('不能外传','不上传','只在本地','只用本地'),
      'real_only':('只要实拍','只用实拍','只能实拍'),
      'rush':('今天交','今天要'),
      'no_gen':('不生成','不要生成','禁止生成','不用ai','不许生成','不做生成','不要ai')}
    return {k:True for k,words in phrases.items() if any(x in t for x in words)}

def detect(s):
    # 以下是镜头目标的线索，合同交付与制片术语不能充当卖点。
    s=re.sub(r'视频修改尺寸|修改视频尺寸|打样(?:间|室|车间)|分屏对比|(?:样片|交付|验收|初稿|成片)(?:质量|效果)?达标|保证(?:服务|团队|履约|工期|交付|金|人员|到场)|(?:业绩|身份|资质|相关|案例)证明|(?:后期|剪辑|绘图|专业)软件',' ',s)
    matches=[k for k in PRIORITY if any(w in s for w in GOALS[k])]
    return (matches or ['unknown'])[0],matches

def valid_assets(index, assets, scope):
    items={i['file']:i for i in index.get('items',[])}
    allow={};rejected={}
    compatible={'action':{'video'},'photo':{'photo'},'screen':{'video'},'model':{'document','photo'},'stock':{'video','photo'},'result':{'video','photo'},'fact':{'document','video','photo'},'graphic':{'photo','video'},'sound':{'audio'}}
    for a in assets:
        key=a['file']
        if key in allow or key in rejected:raise ValueError('重复登记 '+key)
        m=items.get(key,{})
        reason=''
        if a.get('role') not in ROLES:reason='未识别用途'
        elif a.get('private') is not False:reason='隐私未排除'
        elif scope not in ('internal','public') or not (a.get('permission')=='public' or (scope=='internal' and a.get('permission')=='internal')):reason='用途未核或不匹配'
        elif not all(isinstance(a.get(k),str) and a[k].strip() for k in ('basis','use')):reason='缺许可来源或用途'
        elif m.get('status') not in ('probed','read_separately'):reason='未找到或无法核实文件'
        elif not m.get('sha256') or a.get('sha256')!=m['sha256']:reason='文件已变或未绑定'
        elif m.get('kind') not in compatible[a['role']]:reason='格式与用途不符'
        if reason:rejected[key]=reason
        else:allow[key]={**a,'kind':m['kind']}
    return allow,rejected

def select(job,common,assets,can_render):
    text=job['request'].strip()
    guess,matches=detect(text)
    g=job.get('goal',guess)
    if not text:raise ValueError('空需求')
    if g not in (*GOALS,'story','unknown'):raise ValueError('未知目标 '+g)
    opt={**common,**job.get('limits',{}),**restrictions(text)}
    # 每段可以收紧约束，不能放宽本单禁用项。
    for key in ('privacy_block','pending','only_2d','no_3d','real_only','local_only','free_only','rush','claim','no_gen'):
        if common.get(key):opt[key]=True
    for key in ('generation_allowed','provider_ready','tool_3d','resources_3d','test_access'):
        if common.get(key) is False:opt[key]=False
    roles={a['role'] for a in assets}
    has=lambda *keys: bool(roles.intersection(keys))
    simple=opt.get('local_only') or opt.get('rush') or opt.get('free_only') or any(w in text for w in ('零预算','不能外传','不上传','只在本地','不花钱','不付费','今天交'))
    two=opt.get('only_2d') or '只用二维' in text
    real=opt.get('real_only') or '只要实拍' in text
    bad=set(opt.get('failed',[])) | set(common.get('failed',[]))
    can_gen=all(opt.get(k) is True for k in ['generation_allowed','provider_ready','identity_locked']) and not opt.get('no_gen') and not simple and not two and 'generate' not in bad
    m='clarify';reason='目标不明确';alt='先交资料盘点';check='能用一句话说清谁看、看什么、做什么。'
    if opt.get('privacy_block') or (any(w in text for w in ('含客户','客户姓名','手机号','隐私')) and opt.get('sanitized') is not True):
        m,reason='private','存在未处理的敏感信息'
    elif opt.get('pending') or '链接失效' in text:
        m,reason='pending','暂时不可读不能当成无素材'
    elif g=='unknown' and not opt.get('claim'):pass
    elif real and two:
        reason='纯实拍与纯二维冲突，先确定必须保留哪项'
    elif g=='performance' or opt.get('claim') or ('performance' in matches and job.get('reviewed_context') is not True):
        m='proof' if has('action','screen','result') and has('fact') and opt.get('matched') is True and not two else 'missing'
        reason='性能承诺需结果与同对象、同条件记录相符。通用素材、图纸和动画均不能证明。'
        alt='若客户同意，改讲怎么验证，不在原承诺下替换证据。'
        check='能将镜头与记录对应，结论不过度外推。'
    elif real and not has('action','result','photo','screen'):
        m,reason='missing','客户限定实拍，必须补本单真实素材。'
    elif g=='demo':
        m='record' if has('screen') and not two else ('capture' if opt.get('test_access') is True and not two else 'missing')
        reason='功能需要可核的真实操作过程。'
        alt='不能操作时只交补录清单，展示已核界面需另明确范围。'
        check='看清输入、动作、反馈，不用剪辑假造处理速度。'
    elif g in ('offer','signup'):
        m='missing' if not has('fact') else ('fact' if two or not has('action','photo','result','screen') else ('edit' if g=='offer' and has('action') else g))
        reason='现场、活动和报名条件分开核实。'
        alt='只有菜单或课表就做条件说明，入口不可用则不引导成交。'
        check='能复述可选范围或讲清本节能完成什么、怎么参与。'
    elif g=='guide':
        reason='观众要学会观察方法，装配词本身不要求立体建模。'
        m='missing' if not has('fact','action') else ('graphic' if two else 'edit' if has('action') else 'still' if has('photo') else 'mix' if has('stock') and 'mix' not in bad and not real else 'graphic')
        alt='撤掉不可信或不相关的环境，保留必要对照和局部标注。'
        check='关声音看一次，能指出差异位置与查看动作。'
    elif g=='structure':
        reason='只有遮挡确实影响理解、图纸可信且资源足够时才进入三维试镜。'
        m='edit' if has('action') and not two and not opt.get('occluded') else 'section' if has('model') else 'missing'
        if opt.get('occluded') and has('model') and ('three' in bad or 'test3d' in bad):
            reason='三维试镜失败，退回已核图纸，确认遮挡关系能否讲清。'
        if m=='section' and not (real or two or simple or opt.get('no_3d') or 'three' in bad or 'test3d' in bad or any(w in text for w in ('不要三维','不做三维','不用3D','不要3D','不用三维'))) and all(opt.get(k) is True for k in ('occluded','resources_3d','tool_3d')) and can_render:
            m='three' if opt.get('sample_passed') is True else 'test3d'
        alt='剖面仍误导则补多角度实拍或停在示意方案。'
        check='方向、遮挡、比例与原件一致，手机上看得到接合点。'
    elif g=='compare':
        m='plates' if has('photo') and not two else 'edit' if has('action') and not two else 'graphic' if has('fact') else 'missing'
        reason='外观靠原图。数值和优劣需要单独出处。'
        if not has('fact') and any(w in text for w in ('尺寸','坐宽','宽度','毫米','厘米','多少','cm','mm')):
            m='missing'
            reason='需要对应型号的尺寸依据。仅有图片不能标出或推算数值。'
        alt='角度不同就标实值，不能用照片宽度推尺寸。'
        check='差异能被正确复述，不新增原件没有的功能。'
    elif g=='brand':
        m='edit' if has('action') and not two else 'mood' if has('stock') and not (two or real or 'mood' in bad) else 'generate' if can_gen and has('photo') and not real else 'still' if has('photo') and not two else 'graphic' if has('fact') and not real else 'missing'
        reason='优先保持产品身份，氛围服从已授权的原件和预算。'
        alt='包装字、瓶形或材质失真就撤回原图。'
        check='抽开头、中间、结尾对照原图，外观与文字无漂移。'
    elif g=='story':
        m='story' if has('fact') and not real else 'missing'
        reason='人物冲突可示意，真实评价和承诺不可编造。'
    if m in bad and m not in ('missing','private','pending','clarify'):
        if m in ('three','test3d'):m='section'
        elif m=='generate':m='still'
        elif m=='mix':m='graphic'
        else:m='missing'
        reason+=' 该方法试镜未通过，不沿用失败方案。'
    if opt.get('occluded') and m=='section' and 'section' in bad:m='missing'
    if m in bad or real and m in ('section','graphic','fact','story'):
        m='missing';reason+=' 备选不满足现有条件，先补证据或重新确认方向。'
    if m in ('missing','private','pending','clarify'):stage='先解决缺口'
    elif common.get('scope') in ('plan','research'):stage='仅交委托范围内的方案或调研'
    elif not can_render:stage='仅方案，缺少本地出样条件'
    elif m in ('test3d','generate','capture'):stage='先取得所需原件或通过关键样镜'
    else:stage='按原有确认流程试样'
    return dict(goal=g,signals=matches,method=m,title=METHODS[m][0],reason=reason,first=METHODS[m][1],alternative=alt,check=check,stage=stage,files=[a['file'] for a in assets])

def plan(brief,index,tools):
    original=brief.get('request') or '\n'.join(j['request'] for j in brief.get('jobs',[]))
    order=intake(original,brief.get('reading'))
    scope=brief.get('scope','plan')
    if scope not in ('plan','research','sample','film'):raise ValueError('无效委托范围')
    common={**brief.get('limits',{}),'scope':scope}
    allow,reject=valid_assets(index,brief.get('assets',[]),brief.get('usage','internal'))
    out=[]
    if len(brief.get('jobs',[]))>1 and any('files' not in j for j in brief['jobs']):raise ValueError('分段时须指定各段可用 files')
    for j in brief.get('jobs') or [{'request':brief['request']}]:
        keys=j.get('files',[a['file'] for a in brief.get('assets',[])])
        selected=[allow[k] for k in keys if k in allow]
        scoped=dict(common)
        if any(k in reject and reject[k]=='隐私未排除' for k in keys):
            scoped['privacy_block']=True
        if j.get('required') and any(k not in keys or k not in allow for k in j['required']):
            scoped['pending']=True
        if brief.get('jobs'):
            original=brief.get('request','')
            scoped.update(restrictions(original))
        line=select(j,scoped,selected,tools.get('preview') is True)
        if line['method'] not in ('private','pending'):
            service=order['service']
            if service in ('raw','plan') or order['auto']['service'] in ('raw','plan'):
                line.update(stage='止于约定范围',first=order['first'],reason=order['label'])
            elif service=='three' and not brief.get('jobs'):
                line.update(stage='先核指定三维的原件和试镜条件',first=order['first'],reason=order['label'])
            elif order['onsite'] and not brief.get('jobs') and not selected:
                line.update(stage=order['boundary'],first=order['first'],reason=order['label'])
        line['excluded']=[k for k in keys if k not in allow]
        out.append(line)
    return dict(intake=order,scope=scope,request=brief.get('request',''),shots=out,excluded=reject,
                note='仅依据已标注信息作建议。核对原件、权限和交付阶段后才能执行。')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('brief',type=Path);parser.add_argument('inventory',type=Path);parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    try:output(plan(load(args.brief),load(args.inventory),environment()['tools']),args.out)
    except (ValueError,KeyError,TypeError,OSError) as e:parser.error(str(e))
