"""V6.1 · 只分析传入且许可明确的本地曲库。时间单位秒。"""
from pathlib import Path
import re,subprocess as sp
import numpy as np
from structure import phrase
from media import load,output,digest,safe

def default_library(root,explicit,tracks):
    if explicit is not None:return explicit
    if (root/'music.json').is_file():return safe(root,'music.json')
    if tracks:
        folder=Path(__file__).resolve().parent.parent/'assets'/'cc0'
        if (folder/'library.json').is_file():return safe(folder,'library.json')
    return None

def profile(brief,p,voice):
    text=brief+' '+p.get('goal','')+' '+p.get('motif','')
    hits=len(p.get('marks',{}))/p['duration']
    cuts=(len(p['shots'])-1)/p['duration']
    if re.search('炸场|派对|舞池|夜店|蹦迪|演出|鼓点|夜场|狂欢|卡点|club',text,re.I) or (not voice and max(hits,cuts)>1):
        style='动感';bpm=round(114+min(1,max(hits,cuts))*12);ratio=-14;tags={'dance','bass','drive'}
    elif re.search('示意|灯槽|检测|工艺|结构|精密|操作|步骤|演示|技术|拆解|教程|软件|参数|流程|实验',text):
        style='清晰';bpm=round(104+min(1,cuts)*12);ratio=-16;tags={'minimal','clean','smooth','electronic'}
    elif re.search('到店|门店|团购|双人|套餐|早餐|聚餐|餐厅|火锅|美食|咖啡|打卡|尝鲜|小吃',text):
        style='亲切';bpm=round(96+min(1,cuts)*12);ratio=-12;tags={'warm','playful','light','groove'}
    elif re.search('静谧|安静|舒缓|温柔|慢节奏|疗愈|静心',text):
        style='舒缓';bpm=80;ratio=-18;tags={'soft','smooth','warm','minimal'}
    else:
        style='叙述';bpm=round(88+min(cuts,1)*24);ratio=-16;tags={'light','clean','smooth'}
    anchors=[float(s['at']) for s in p['shots'][1:]]
    if style=='动感':
        anchors+=list(map(float,p.get('marks',{}).values()))
    if re.search('克制|简约|极简|质感|留白',text):tags.update(['minimal','clean'])
    if re.search('复古|胶片|老街|怀旧',text):tags.update(['retro','warm'])
    if re.search('电影感|史诗|大气|大片',text):tags.update(['cinematic','orchestral'])
    if re.search('轻快|活泼|轻松',text):tags.update(['light','playful'])
    return dict(style=style,bpm=bpm,ratio_db=ratio if voice else None,voice=voice,
                tags=sorted(tags),cuts_per_sec=round(cuts,3),anchors=sorted(set(anchors)),
                details=[x for x in ['琵琶','古筝','二胡','钢琴','吉他'] if x in brief])

def rank(library,prof,seconds,bounds=None,track_id=None):
    choices=[];excluded=[]
    for item in load(library)['items']:
        if not isinstance(item,dict):raise ValueError('曲库条目应为对象')
        if track_id and item.get('id')!=track_id:continue
        name=str(item.get('title','')).strip()
        try:
            if not name or item.get('private') is not False or item.get('permission') not in ('internal','public') or not all(str(item.get(k) or '').strip() for k in ('use','basis')):
                raise ValueError('缺少许可、用途或隐私核对')
            if item.get('instrumental') is not True:raise ValueError('非纯音乐或未确认')
            f=safe(library.parent,item['file'])
            if f.suffix.lower() not in {'.mp3','.wav','.flac','.m4a','.ogg','.aac'}:raise ValueError('音频类型无效')
            if digest(f)!=item.get('sha256'):raise ValueError('指纹变化')
            bpm=float(item['bpm'])
            if not 35<=bpm<=240:raise ValueError('BPM 异常')
            if not isinstance(item['tags'],list) or not all(isinstance(t,str) for t in item['tags']):raise ValueError('风格标签格式错误')
            tags=set(item['tags'])
            matched=sorted(tags.intersection(prof['tags']))
            stats=phrase(f,seconds,prof['anchors'],bpm,bounds)
            missing=[i for i in prof['details'] if i not in tags]
            beat=max(0,1-abs(prof['bpm']-bpm)/48)
            bass=stats['bass_share']
            fit=min(1,bass/.18) if prof['style']=='动感' else 1-min(1,bass*2)
            points=40*min(1,len(matched)/max(3,len(prof["tags"])-1))+15*beat+32*stats['phrase_score']+8*fit+5*stats['natural_end']-25*len(missing)
            choices.append(dict(title=name,id=item.get('id'),artist=item.get('artist'),source=item.get('source'),license=item.get('license'),score=round(points,2),matched=matched,bpm=bpm,missing=missing,
                     sha256=item['sha256'],file=item['file'],basis=item['basis'],use=item['use'],**stats))
        except (ValueError,KeyError,TypeError,OSError,sp.CalledProcessError) as err:
            excluded.append(dict(title=name,reason=str(err)[:100]))
    return sorted(choices,key=lambda x:(len(x['missing']),-x['score'],x['sha256'])),excluded

def decide(brief,p,audio,library=None,mode='auto',allow=False,replace=False,track_id=None):
    voice=any(x['role']=='voice' for x in audio)
    prof=profile(brief,p,voice)
    report=dict(profile=prof,mode=mode,alerts=[])
    locked=any(x['role']=='music' for x in audio)
    banned=re.search(r'(?:不要|不用|不加|不需要|无|禁用|去掉|取消|关闭|禁止|不放|避免|不搭配|不添加|不配|别加|不允许)(?:加|有|任何|使用|背景|\s)*(?:配乐|音乐|bgm)|只(?:做|要|留|保留|用)(?:现场声|原声|音效|拟音|人声)|清唱|no music',brief,re.I)
    keep=re.search(r'(?:原曲不变|(?:保留|沿用|锁定|不换|别换|不改|不要换|不要改)(?:原有|原来|旧版|原版|原|的|背景|\s)*(?:配乐|音乐|bgm|原曲|曲))',brief,re.I)
    must=mode=='required' or re.search('必须(?:有|用|加|使用|保留)?.{0,5}(?:配乐|音乐|bgm|琵琶|钢琴|古筝|吉他|二胡)',brief,re.I)
    if re.search(r'不要换|不用换|不要改|不替换',brief) and locked: keep=True
    if banned or mode=='off':
        if must or keep:raise ValueError('配乐诉求冲突，请核对原话')
        if locked and not replace:raise ValueError('已有音乐，要移除请明确 --replace-music')
        return dict(report,state='off',reason='原话或委托明确不配乐'),None
    if locked and (not replace or keep):
        return dict(report,state='locked',reason='保留项目已指定音乐，禁止叠加'),None
    if keep:raise ValueError('要求保留原曲，但没有对应音轨')
    if library and not allow:raise ValueError('曲库需要 --tracks 确认授权')
    rows,blocked=rank(library,prof,p['duration'],p.get('bounds'),track_id) if library else ([],[])
    report.update(ranking=rows,excluded=blocked)
    if track_id and len(rows)!=1:raise ValueError('指定曲目缺失、同名或未通过授权与时长检查')
    if not rows:
        if must or locked:raise ValueError('无合规可用配乐，不能交付或替换')
        report['alerts'].append('配乐缺口：无可用授权曲目，当前为无配乐预览')
        return dict(report,state='missing'),None
    pick=rows[0]
    if pick['missing']:
        report['alerts'].append('曲库缺少指定音色 '+'、'.join(pick['missing'])+'，此版仅为节奏备选')
        if must:raise ValueError('缺少指定乐器，不能交付要求版')
    if pick['score']<35:report['alerts'].append('风格匹配较弱，建议补充候选')
    report.update(selection='manual' if track_id else 'auto',state='selected',selected=pick,reason='按风格、速度、段落边界、实测重音和低频占比综合排序')
    return report,dict(path=safe(library.parent,pick['file']),file=pick['file'],role='music',
                       auto_score=True,offset=pick['offset'],ratio=prof['ratio_db'],sha256=pick['sha256'],fade=pick['fade'])

def encode_check(file,reference):
    # 校验最终 AAC 的音乐分量，排除错封旧声轨或静音的情况。
    from mixer import decode,rms
    mix,layer=reference
    dec=decode(file,len(mix)/48000)
    if len(dec)!=len(mix) or rms(layer)<1e-5:raise ValueError('配乐长度或电平无效')
    gain=float(np.sum((dec-(mix-layer))*layer)/np.sum(layer*layer))
    if not .7<gain<1.3 or rms(dec-mix)>max(.003,rms(mix)*.22):raise ValueError('封装后配乐丢失或总混不符')
    return round(gain,4)

