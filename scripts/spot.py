"""从已知动作和镜头内运动选拟音点。主题只影响空间，不向所有切点贴声音。"""
import re,json,math
import numpy as np
from foley import ROOMS,EFFECTS
FPS=24
LENGTH={'pulse':.45,'pour':1.32,'motor':1.52,'latch':.19,'leaves':.54,'fizz':.8,'bird':.42,'silk':.46,'brush':.29,'shutter':.4,'heel':.32,'clasp':.22,'paper':.59,'pen':.31,'key':.19,'glass':1.18,'fork':.57,'bowl':.51,'lettuce':.51,'slice':.37,'chop':.25,'mouse':.19,'tag':.24,'scan':.46,'confirm':.89}
def validate(plan,n):
    if not isinstance(plan,dict) or not plan.get('beds') or len(plan['beds'])>max(32,n//45) or len(plan.get('events',[]))>max(60,n//24):raise ValueError('需要空间段，空间段和动作数超出本片长度预算')
    def number(x,a,b):return type(x) in (int,float) and math.isfinite(x) and a<=x<=b
    for a,b,k,g in plan['beds']:
        if type(a)!=int or type(b)!=int or not 0<=a<b<=n or k not in ROOMS or not number(g,-60,-18):raise ValueError('空间参数或范围错误')
    for f,k,g,d,p in plan.get('events',[]):
        if type(f)!=int or not 0<=f<n or k not in EFFECTS or not number(g,-52,-4) or not number(d,.08,3) or not number(p,-.9,.9):raise ValueError('动作参数或范围错误')
    return plan

def motion(seq):
    import cv2
    prev=None;changes=[]
    for frame in seq:
        y=cv2.cvtColor(cv2.resize(frame,(96,54),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY).astype(float)
        if prev is None:changes.append(0.)
        else:
            diff=y-prev
            changes.append(np.mean(abs(diff-np.median(diff))))
        prev=y
    return changes

def peaks(levels):
    if len(levels)<7:return []
    x=np.convolve(levels,[.2,.6,.2],'same')
    order=sorted(range(3,len(x)-3),key=lambda i:-x[i])
    keep=[]
    for i in order:
        if x[i]<max(1.1,np.median(x)*1.08):break
        if all(abs(i-j)>10 for j in keep):keep.append(i)
        if len(keep)==2:break
    return keep

def demo():
    # 与 layers.flow 的界面帧对应。真实录屏绝不使用此表。
    return dict(mode='demo',beds=[[0,288,'digital',-59]],events=[
        [5,'tag',-16,.22,-.22],[9,'tag',-19,.15,.19],[52,'scan',-23,.63,-.24],
        [106,'mouse',-12,.17,.31],[117,'scan',-20,.43,-.32],
        [164,'mouse',-14,.2,.26],[173,'confirm',-18,.88,0],[235,'tag',-21,.29,0]])

def plan(recipe,edits,folder,media,prior=None,marks=None):
    n=sum(e['frames'] for e in edits)
    if marks is not None:return validate({**marks,'mode':'reviewed'},n)
    if recipe.get('demo'):return validate(demo(),n)
    from finish import frames,video_file
    from media import safe
    ref={}
    for name in ('sources','provided'):
        p=folder/(name+'.json')
        if not p.exists():continue
        data=json.loads(p.read_text('utf8'))
        if isinstance(data,dict):data=data.get('assets',[])
        for x in data:
            desc=str(x.get('action',''))
            page=str(x.get('page','')).rstrip('/').split('/')[-1]
            ref[x['file']]=desc+' '+page
    base={'服装':'studio','冷餐':'kitchen','餐饮':'kitchen','咖啡':'kitchen','轻徒步':'outside','海岛':'coast','汽车':'car','工厂':'machine','软件':'digital','城市':'street','住宿':'suite','商务住宿':'office','自然':'outside','运动':'outside','茶饮':'kitchen','烘焙':'kitchen','物流':'street'}.get(recipe['name'],'room')
    beds=[];events=[];review=[];counts={}
    for e in edits:
        at=e['at'];end=at+e['frames'];s=ref.get(e['file'],'').lower()
        def has(pattern):return re.search(pattern,s)
        room=base;kind=None
        if has('meeting|conference|会议'):room='office';kind='paper' if has('presentation|文档|文件') else 'pen'
        elif has('hotel-room|bedroom|客房'):room='suite'
        elif has('car-|camaro|汽车'):room='car';kind='silk' if recipe['name']=='服装' else None
        elif has('photographer|photo-shoot|摄影'):room='studio';kind='shutter'
        elif has('makeup|eyelid|化妆'):room='studio';kind='brush'
        elif has('slicing|cutting|刀切'):room='kitchen';kind='slice' if has('tomato|番茄') else 'chop'
        elif has('eating|餐叉'):room='kitchen';kind='fork' if has('salad|fork|餐叉') else None
        elif has('mixing|lettuce|拌菜'):room='kitchen';kind='lettuce'
        elif has('typing|键盘'):kind='key'
        elif has('clothes|fabric|衣料'):kind='silk'
        elif has('paper|document|翻页'):kind='paper'
        gain={'suite':-53,'digital':-57,'car':-34,'office':-44}.get(room,-42)
        if beds and beds[-1][2]==room:beds[-1][1]=end
        else:beds.append([at,end,room,gain])
        if e.get('photo') or not kind:continue
        if prior:
            v=video_file(prior);v.set(1,at)
            try:levels=motion(im for ok,im in (v.read() for _ in range(end-at)) if ok)
            finally:v.release()
        else:levels=motion(frames(safe(media,e['file']),e))
        candidates=peaks(levels)
        review.append(dict(start=at,possible=kind,peaks=[at+i for i in candidates]))
        for i in candidates[:2 if kind in ('lettuce','chop','key','brush') else 1]:
            times=counts.get(kind,0)
            if times>=(1 if kind=='shutter' else 3) or any(abs(at+i-u[0])<9 for u in events):continue
            events.append([at+i,kind,-15.0-times*2,LENGTH[kind],round(float(.21*np.sin(at+i)),3)])
            counts[kind]=times+1
    if not events:
        for item in beds:item[3]=max(item[3],-44)
    return validate(dict(mode='suggested',beds=beds,events=sorted(events),review=review),n)


