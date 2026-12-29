"""离线回归。虚构标注测试分支，不使用客户原件，也不验证实际渲染。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from director import plan

def main():
    kinds={'stock':'video','action':'video','fact':'document','model':'document','photo':'photo','screen':'video','result':'photo'}
    idx={'items':[dict(file=k,kind=v,status='probed',sha256='fixture') for k,v in kinds.items()]}
    count=0
    def check(q,roles,expected,limits=None,*,env=True,stage='',asset=None,**extra):
        nonlocal count
        a=[dict(file=k,role=k,sha256='fixture',private=False,permission='internal',basis='虚拟',use='测试') for k in roles.split()]
        if asset:a[0].update(asset)
        b=dict(request=q,scope='sample',limits=limits or {},assets=a)
        b.update(extra)
        r=plan(b,idx,dict(preview=env))['shots']
        got=' '.join(x['method'] for x in r)
        if got!=expected or (stage and stage not in r[0]['stage']):
            raise AssertionError((q,expected,got,r))
        count+=1
    check('怎么选样','fact stock','mix')
    check('怎么选样','fact action','edit')
    check('怎么选样','fact stock','graphic',dict(failed=['mix']))
    check('证明无暗区','fact stock','missing')
    check('证明无暗区','fact action','missing')
    check('证明无暗区','fact action','proof',dict(matched=True))
    check('套餐','photo fact','offer')
    check('套餐','photo','missing')
    check('套餐','photo fact','missing',usage='public')
    check('套餐','photo fact','fact',asset=dict(sha256='changed'))
    check('套餐','photo fact','private',asset=dict(private=True))
    check('课程报名','photo fact','signup')
    check('软件操作','screen','record')
    check('软件操作','photo','capture',dict(test_access=True))
    check('软件操作含客户姓名','screen','private')
    check('录屏链接失效','screen','pending')
    check('品牌片','photo','still')
    gen=dict(generation_allowed=True,provider_ready=True,identity_locked=True)
    check('品牌片','photo','generate',gen)
    check('品牌片不生成','photo','still',gen)
    check('品牌片不上传','photo','still',gen)
    check('对比外观','photo','plates')
    check('对比两款坐宽','photo','missing')
    check('对比两款坐宽','photo fact','plates')
    check('装配过程','model','section')
    ready=dict(tool_3d=True,resources_3d=True,occluded=True)
    check('装配过程','model','test3d',ready)
    check('装配过程','model','three',dict(ready,sample_passed=True))
    check('不做 3D，装配过程','model','section',ready)
    check('装配过程','model','section',dict(ready,failed=['test3d']))
    check('装配过程','model','missing',dict(ready,failed=['three','section']))
    check('装配过程','model','section',ready,env=False,stage='仅方案')
    check('只要实拍只用二维套餐','fact','clarify')
    check('品牌片','photo','still',scope='plan',stage='仅交')
    check('宣传片','','clarify')
    check('不要三维','model stock fact','section mix missing',ready,jobs=[
        dict(request='装配过程',files=['model'],limits=dict(no_3d=False)),
        dict(request='选样',files=['fact','stock']),dict(request='证明无暗区',files=['stock'])])
    check('推广','photo','pending',jobs=[dict(request='品牌片',files=['photo'],required=['fact'])])
    from intake import intake
    from director import detect
    for q,expected,local in [
        ('只需要拍摄，不用剪辑','raw',True),
        ('我们负责拍摄现场，已有素材只需要剪辑','post',False),
        ('只要脚本，交付后我们自己拍','plan',False),
        ('做软件操作录屏，要求当面沟通','screen',True),
        ('不需要上门，已有素材剪片','post',False),
        ('请到工厂拍摄制作短视频','field',True),
        ('制作三维动画，先出样片','three',False),
        ('AI产品的宣传片，不需要建模','film',False),
        ('用AI制作海外视频','ai',False),
        ('只要二维动画','motion',False),
        ('聊聊合作','unknown',False)]:
        row=intake(q)
        if (row['service'],row['onsite'])!=(expected,local):raise AssertionError((q,row))
        count+=1
    for q,bad in [('打样室','guide'),('保证团队规模','performance'),('样片达标','performance'),('分屏对比','compare')]:
        if bad in detect(q)[1]:raise AssertionError(q)
        count+=1
    q='甲方只需要脚本'
    read=dict(service='plan',purpose='测试',deliverable='脚本',why='范围',onsite=False,next='先盘资料',question='无',evidence=['只需要脚本'])
    if intake(q,read)['source']!='assistant':raise AssertionError(q)
    count+=1
    try:intake(q,dict(read,evidence=['上门拍摄']))
    except ValueError:count+=1
    else:raise AssertionError('不应接受未出现的原话')
    from recipes import choose
    for text,expected in [('剪辑咖啡短片','咖啡'),('精通后期软件，剪酒店宣传','住宿'),('拍摄设备在现场，做民宿广告','住宿'),('内容还没定',None)]:
        pick=choose(text)[0]
        if (pick and pick['name'])!=expected:raise AssertionError(text)
        count+=1
    for q,g in [('我需要广告文案','plan'),('视频修改尺寸','post'),('AI动画视频制作','ai')]:
        if intake(q)['service']!=g:raise AssertionError(q)
        count+=1
    for q,topic in [('凉菜店做短视频','冷餐'),('会议酒店宣传片','商务住宿'),('穿搭美学与女性成长','服装')]:
        if choose(q)[0]['name']!=topic:raise AssertionError(q)
        count+=1
    from stock import redirect_category,exclude
    base='https://mixkit.co/free-stock-video/'
    for dst in ['https://example.org/','//other.invalid/free-stock-video/car/','/account/', '/free-stock-video/tea/?test=true']:
        try:redirect_category(base+'tea/',dst)
        except ValueError:count+=1
        else:raise AssertionError(dst)
    assert redirect_category(base+'vehicles/','/free-stock-video/car/')==base+'car/'
    assert exclude({'model','smoking'}) and not exclude({'fashion','model'})
    assert 'wind-turbine' not in choose('太阳能电站')[0]['cats']
    count+=3
    print(count,'checks passed')

if __name__=='__main__':main()

