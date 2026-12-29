"""V5 本地短样工作台。只写新目录，不安装、不发布、不读凭据。"""
import sys,os,json,argparse,subprocess as sp,time,shutil,re,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
from media import environment,load,output,digest,safe,describe
from intake import intake
from recipes import recipes,choose
def check(font=None):
    report=environment()
    report['requires']={x:importlib.util.find_spec(x) is not None for x in ['cv2','numpy','PIL','scipy','requests','bs4']}
    try:
        from finish import fontset
        report['fonts']=fontset(font)
    except Exception as e:report['font_error']=str(e)
    report['ready']=report['tools']['preview'] and all(report['requires'].values()) and 'fonts' in report
    return report
def save(d,n,obj):output(obj,d/(n+'.json'))
def stop(d,reason):
    save(d,'hold',dict(action=reason));print('暂停出片：'+reason)
    return False
def local(path,d):
    if path is None:return []
    asset=load(path);items=[];root=path.parent
    for entry in asset['items']:
        f=safe(root,entry['file'])
        if entry.get('private') is not False or not entry.get('basis','').strip() or entry.get('permission') not in ('internal','public') or not entry.get('use','').strip():
            raise ValueError('缺少本用途授权或隐私未排除')
        role=entry['role'];kind=describe(f)
        if role not in ('stock','action','photo','screen','music','voice','effect') or kind['sha256']!=entry['sha256'] or kind['status']!='probed':raise ValueError('原件、用途或指纹无效')
        if kind['kind'] not in ({'audio'} if role in ('music','voice','effect') else {'video'} if role in ('screen','action') else {'photo','video'}):
            raise ValueError('媒体类型与用途不符')
        dest=d/('source'+str(len(items))+f.suffix.lower())
        shutil.copyfile(f,dest)
        items.append({**entry,'file':dest.name})
    return items
def report(d,clip,qa,recipe,info,seconds):
    import html
    text=html.escape
    s='<meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>带声试映</title><style>body{max-width:940px;margin:4vh auto;background:#111817;color:#f1f2ed;font:16px/1.65 system-ui;padding:12px}video,img{width:100%;max-height:70vh;object-fit:contain}a,b{color:#efbe88}summary{cursor:pointer}</style>'
    s+='<b>DIRECTOR　/　05　　内部试样</b><h1>'+text(recipe['name'])+' · '+text(info['label'])+'</h1><video src="'+clip.name+'" controls playsinline></video>'
    s+='<p>'+text(info['boundary'])+'。公开库存片段和演示数据不证明客户现场、履约或效果。</p><p>12 秒　·　24 fps　·　立体声　·　总执行 '+str(round(seconds,1))+' 秒。无代购。已有素材、人工及设备不计入新增采购。</p>'
    s+='<p>自动检测　'+('通过' if qa['technical'] else '未通过')+'　/　暗帧 '+str(qa['dark_frames'])+'　/　最长近静止 '+str(qa['static_run'])+' 帧。仍需实听、核版权、原件、事实及字幕。</p>'
    s+='<img src="'+clip.stem+'.jpg"><p><a href="timeline.json">镜头安排</a> · <a href="sources.json">本单来源</a> · <a href="spots.json">拟音时间表</a> · <a href="qa.json">检查结果</a></p>'
    (d/'index.html').write_text(s,'utf8')
def run(a):
    tic=time.perf_counter()
    d=a.out.resolve()
    d.mkdir(parents=True,exist_ok=False);media=d/'media';media.mkdir()
    text=a.input.read_text('utf-8-sig').strip()
    reading=load(a.reading) if a.reading else None
    order=intake(text,reading);save(d,'order',order)
    cfg=load(a.design) if a.design else {}
    recipe,topics=choose(text,a.topic or cfg.get('topic'))
    save(d,'topics',topics)
    if order['service'] in ('plan','raw') or order['auto']['service'] in ('raw','plan'):
        return stop(d,'仅交约定的原件、策划或文案，不扩做。'+order['question'])
    if re.search(r'修改尺寸|视频改尺寸|视频裁剪|调整分辨率|改画幅',text):
        return stop(d,'需现有原文件及目标规格，不能替换成新片。')
    if re.search(r'禁止外传|不联网|不许联网|禁止联网|仅限本地|只用本地|不得联网|不上传|不能外传',text) and a.online:
        return stop(d,'本单限制外部处理，去掉 --online，核准本地原件后再做。')
    if not a.concept and a.online and not a.assets and not a.demo:return stop(d,'公开取材只用于概念验证，请先核委托用途。')
    if order['onsite'] and not a.concept and not a.assets:return stop(d,'本单需要现场配合，先提供实拍或仅委托概念验证。')
    if order['service'] in ('three','ai') and not a.concept:return stop(d,'指定制作方式需对应工具和授权；内部概念片不替代指定媒介。')
    if not recipe and not a.assets:return stop(d,'缺少主体。'+order['question'])
    if recipe is None:recipe=dict(name='素材试剪',look='silk',en='STUDIO',copy=['素材试剪','细节','过程','待核样片'],cats=[],terms=[])
    if recipe['look']=='screen' and not (a.assets or a.demo):return stop(d,'请提供脱敏操作视频。内置例子须显式指定 --demo。')
    if a.assets and recipe.get('look')=='screen' and not a.demo and a.vertical:
        return stop(d,'录屏应先确认竖版的界面裁切，不能随意切掉原界面。')
    if a.demo and (a.assets or recipe['look']!='screen'):raise ValueError('内置软件演示不和客户原件混用')
    for key in ('look','copy','en'):
        if key in cfg:recipe[key]=cfg[key]
    if (recipe['look'] not in ('air','silk','amber','steel','screen') or not isinstance(recipe['copy'],list) or
        len(recipe['copy'])!=4 or not all(type(x)==str and 1<=len(x)<=11 and x.isprintable() for x in recipe['copy']) or
        not re.fullmatch(r'[A-Za-z0-9 /.-]{1,24}',recipe['en'])):raise ValueError('设计数据不合规，请查运行说明')
    if shutil.disk_usage(d).free<390000000:return stop(d,'输出磁盘空间不足，请换一个新目录。')
    env=check(a.font);save(d,'environment',env)
    if not env['ready']:return stop(d,'请查看 environment.json，缺少执行条件。')
    from finish import scan_clip,plan,finish,inspect
    from soundtrack import mix
    local_items=local(a.assets,media)
    visuals=[i for i in local_items if i['role'] not in ('music','voice','effect')]
    imported=[dict(x,path=safe(media,x['file'])) for x in local_items if x not in visuals]
    if a.demo:
        if not env['tools']['playwright'] or not a.browser:return stop(d,'内置演示需要 Playwright 和 --browser 指定的已安装 Chrome 或 Chromium。')
        sp.run([sys.executable,'-I','-B','-X','utf8',str(HERE/'capture_demo.py'),str(Path(a.browser).resolve())],cwd=d,check=True,timeout=50)
        recipe['demo']=True
    if not visuals and not a.demo and recipe['look']=='screen':return stop(d,'缺授权录屏。')
    if a.online:
        from stock import gather
        fetched=gather(media,recipe,not visuals and not a.demo)
        visuals.extend([x for x in fetched if x['role']=='stock'])
    else:save(d,'sources',dict(assets=[],note='未联网'))
    save(d,'provided',local_items)
    if not a.demo and recipe['look']=='screen':
        if not any(z['role']=='screen' for z in visuals):return stop(d,'需要实录演示，不能用库存素材替代软件。')
        recipe['screen_source']=True
    clips=[];dropped=[]
    if a.demo:
        edits=[dict(file='demo',at=0,frames=288)]
    else:
        for z in visuals:
            f=safe(media,z['file'])
            if digest(f)!=z['sha256']:raise ValueError('文件已变')
            c=scan_clip(f,z['role']=='photo' or f.suffix.lower() in ('.png','.jpg','.jpeg','.webp'))
            if not c or any(sum(a!=b for a,b in zip(c['fp'],k['fp']))<4 for k in clips):dropped.append(f.name)
            else:clips.append(c)
        save(d,'selection',dict(clips=clips,rejected=dropped))
        if not clips or (not any(x['role'] in ('screen','action','photo','stock') for x in local_items) and len(clips)<2):return stop(d,'可用的不同镜头不够，请核 sources.json 并补充本单素材。')
        if recipe.get('screen_source'):
            c=next((c for c in clips if any(x['file']==c['file'] and x['role']=='screen' for x in visuals)),None)
            if not c or c['total']/c['fps']<12:return stop(d,'操作示范需至少 12 秒连贯的授权原片。')
            edits=[dict(**c,start=0,frames=288,at=0,cut='real')]
        else:edits=plan(clips,recipe['look'])
    if recipe['name']=='商务住宿' and not recipe.get('demo') and not local_items and len(clips)>=2:
        refs={x['file']:x['page'] for x in visuals}
        def meeting(c):return bool(re.search('meeting|conference|discuss|business',refs[c['file']]))
        people=[c for c in clips if meeting(c)]
        rooms=[c for c in clips if not meeting(c)]
        if people and rooms:
            sequence=[people[0],people[-1],rooms[0],people[0],rooms[-1]]
            for j,c in enumerate(sequence):
                e=edits[j];e.update(c);e['start']=max(0,min(c['total']-round(e['frames']*c['fps']/24)-1,int(c['total']*(.08 if j<3 else .6))))
    if 'shots' in cfg:
        if recipe.get('demo') or recipe.get('screen_source'):raise ValueError('软件证据不能套用自动镜头顺序')
        edits=[];at=0
        for s in cfg['shots']:
            c=next(x for x in clips if x['file']==s['file']);n=s['frames'];start=round(s.get('start',0)*c['fps'])
            if type(n)!=int or n<8 or start<0 or (not c['photo'] and start+n*c['fps']/24>c['total']):raise ValueError('镜头起止无效')
            edits.append(dict(**c,start=start,frames=n,at=at,cut=s.get('cut','push')));at+=n
        if at!=288:raise ValueError('时间线需 288 帧')
    if recipe.get('demo') or recipe.get('screen_source'):size=(1280,720)
    else:size=(720,1280) if a.vertical or re.search('竖[屏版]|9[:：]16',text) else (1280,720)
    save(d,'timeline',dict(theme=recipe,size=size,fps=24,shots=edits,source_audio='muted',use='内部概念短样，未代替约定的媒介或正式交付。'))
    mix(d,recipe,edits,imported,marks=load(a.cues) if a.cues else cfg.get("sound"))
    first=finish(d,recipe,edits,size,env['fonts']);qa=inspect(first,size);chosen=first
    if (not qa['technical'] or qa['dark_frames']>58) and not recipe.get('demo'):
        save(d,'before',qa)
        # 画面回退沿用已核声音，防止两个候选的音轨记录错位。
        candidate=finish(d,recipe,edits,size,env['fonts'],True);other=inspect(candidate,size)
        save(d,'second',other)
        if other['technical'] and (not qa['technical'] or other['dark_frames']<qa['dark_frames']):qa=other;chosen=candidate
    qa.update(seconds_elapsed=round(time.perf_counter()-tic,2),file=chosen.name,sha256=digest(chosen),needs_review=True)
    save(d,'qa',qa);report(d,chosen,qa,recipe,order,qa['seconds_elapsed']);print(json.dumps(qa,ensure_ascii=False))
    return qa['technical']
def main():
    p=argparse.ArgumentParser(description=__doc__);spc=p.add_subparsers(dest='action',required=True)
    ch=spc.add_parser('check');ch.add_argument('--font')
    spc.add_parser('list')
    sub=spc.add_parser('run')
    for a in ('input','out'):sub.add_argument(a,type=Path)
    for a in ('assets','reading','design','cues'):sub.add_argument('--'+a,type=Path)
    for a in ('topic','browser','font'):sub.add_argument('--'+a)
    for a in ('online','concept','vertical','demo'):sub.add_argument('--'+a,action='store_true')
    a=p.parse_args()
    if a.action=='check':output(check(a.font));return
    if a.action=='list':print(' / '.join(recipes()));return
    try:
        if not run(a):sys.exit(3)
    except (OSError,ValueError,RuntimeError,KeyError,ImportError,sp.SubprocessError,StopIteration) as e:p.error(str(e) or '输入素材或格式不匹配')
if __name__=='__main__':
    if sys.argv[1:2] in (['new'],['proof'],['render'],['rescore']):
        import runpy
        runpy.run_path(str(HERE/'film.py'),run_name='__main__')
    else:main()
