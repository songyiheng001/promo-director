"""以需求和时长范围先做本地音乐方案，再写画面。"""
import sys,json,argparse,math,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from media import load,safe,digest,output
from music import decide,default_library

def draft(root,library,mode,tracks,replace):
    library=default_library(root,library,tracks)
    if not library:raise ValueError('缺少已核准曲库，核对用途后指定 --tracks')
    data=load(safe(root,'outline.json'))
    duration=data['duration']
    lo,hi=data.get('bounds',[duration,duration])
    if not 4<=lo<=duration<=hi<=300 or any(abs(t*24-round(t*24))>1e-6 for t in (lo,duration,hi)):
        raise ValueError('时长需要在 4 到 300 秒内，按 24 帧对齐')
    if not tracks:raise ValueError('须先核对曲库使用权限 --tracks')
    req=safe(root,'request.txt')
    audio=load(safe(root,'assets.json'))['items'] if (root/'assets.json').exists() else []
    for x in audio:
        if x.get('role')=='voice':
            import subprocess as sp
            f=safe(root,x['file'])
            if x.get('private') is not False or x.get('permission') not in ('internal','public') or not x.get('basis') or not x.get('use') or digest(f)!=x.get('sha256'):raise ValueError('需核对人声用途或指纹')
            d=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(f)]))
            if not math.isfinite(d) or d+float(x.get('seconds',0))>lo+.015:raise ValueError('时长下限会截断人声，请加长')
    cuts=data.get('cuts',[])
    if sorted(set(cuts))!=cuts or any(not 0<t<duration for t in cuts):raise ValueError('镜头顺序异常')
    plan=dict(duration=duration,bounds=[lo,hi],shots=[dict(at=x) for x in [0]+cuts],goal=data.get('goal',''),motif=data.get('motif',''))
    report,choice=decide(req.read_text('utf-8-sig'),plan,audio,library,mode,tracks,replace)
    report.update(request=digest(req),outline=digest(safe(root,'outline.json')),library=digest(library),
        assets=digest(safe(root,'assets.json')) if (root/'assets.json').exists() else None,replace=replace)
    return report,choice

def match(root,library,p,audio,mode,tracks,replace):
    if not library:raise ValueError('音乐方案缺少对应曲库')
    old=load(safe(root,'score.json'))
    report,choice=draft(root,library,mode,tracks,replace)
    if report!=old:raise ValueError('音乐方案或输入已变，需在新项目重新规划')
    if choice and abs(report['selected']['duration']-p['duration'])>1e-6:raise ValueError('脚本时长与音乐方案不符')
    if bool(any(x['role']=='voice' for x in audio))!=report['profile']['voice']:raise ValueError('人声轨不一致')
    return report,choice

def conform(original,report):
    p=copy.deepcopy(original)
    pick=report.get('selected')
    if not pick:return p
    if abs(p['duration']-pick['duration'])>1e-6:raise ValueError('脚本与配乐长度不符')
    moves=dict(pick['moves'])
    history=[]
    for i,shot in enumerate(p['shots']):
        t=shot['at']
        if not i or t not in moves or not shot.get('elastic'):continue
        n=moves[t]
        after=p['shots'][i+1]['at'] if i+1<len(p['shots']) else p['duration']
        if abs(n-t)<.01 or abs(t-n)>.19 or n-p['shots'][i-1]['at']<.24 or after-n<.24:continue
        if any(abs(float(x)-t)<.2 for x in p.get('marks',{}).values()):continue
        if any(type(e[0]) in (int,float) and abs(e[0]-t)<.2 for e in p.get('events',[])):continue
        clips=p.get('clips',[])
        if any(c[1]<t<c[2] or c[1]==t or c[2]==t for c in clips):
            left=[c for c in clips if c[2]==t]
            right=[c for c in clips if c[1]==t]
            if len(left)!=1 or len(right)!=1 or not all(c[1]>=t or c[2]<=t for c in clips):continue
            if n>t and shot.get('preRoll',0)<n-t:continue
            if n<t and shot.get('postRoll',0)<t-n:continue
            left[0][2]=right[0][1]=n
        shot['at']=n;history.append([t,n])
    p['musicCuts']=history
    return p

if __name__=='__main__':
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument('job',type=Path);c.add_argument('--library',type=Path)
    c.add_argument('--tracks',action='store_true');c.add_argument('--replace-music',action='store_true')
    c.add_argument('--music',choices=['auto','required','off'],default='auto')
    a=c.parse_args()
    r,_=draft(a.job,a.library,a.music,a.tracks,a.replace_music)
    output(r,a.job/'score.json')
    pick=r.get('selected',{})
    print(r['state'],pick.get('title'),pick.get('offset'),pick.get('duration'),r['alerts'])

