"""同片复用检查。时间用秒，所有报告都是编辑线索。"""
import re
from collections import defaultdict
import numpy as np
from scipy.signal import fftconvolve


def wording(cues):
    """只检查剪点附近的复述，保留分句中间正常的相同指代。"""
    hits = []
    last = None
    for a,b,s in cues:
        if not (0 <= a < b and (last is None or a >= last[0])):
            raise ValueError('口播时间或顺序无效')
        text = re.sub(r'[^\w]', '', s).casefold()
        if not text:
            continue
        m = re.search(r'(.{2,12}?)\1+', text)
        if m:
            hits.append(dict(at=a, word=m[1], context=s))
        if last and a-last[1] <= 1.2:
            l = re.sub('[呢啊呀哦啦吧的]+$', '', last[2])
            for n in range(min(12, len(l), len(text)),1,-1):
                word = l[-n:]
                if word in text[:n+3]:
                    hits.append(dict(at=a, word=word, context=last[3]+' / '+s))
                    break
        last = a,b,text,s
    return hits


def sources(clips, items):
    spans = defaultdict(list)
    issues = []
    keys = {x.get('id',x['file']):x for x in items}
    for k,a,b,z in clips:
        info = keys.get(k,{})
        key = info.get('origin') or info.get('sha256') or k
        start = z + float(info.get('source_start',0))
        for t,old,end in spans[key]:
            overlap = min(end,start+b-a)-max(old,start)
            if overlap >= .28:
                issues.append(dict(source=k, at=[t,a], overlap=round(overlap,3)))
        spans[key].append((a,start,start+b-a))
    returns = []
    for key,rows in spans.items():
        if len(rows)<3:
            continue
        ids = [x[0] for x in rows]
        # 一次连续采访中的跳切与隔镜回切分开。
        if any(ids[0]<x[1]<ids[-1] and x[1] not in ids for x in clips):
            returns.append(dict(source=next(x[0] for x in clips if x[1]==ids[0]),at=ids))
    return dict(unique=len(spans), cuts=len(clips), overlap=issues, returns=returns)


def repeated_audio(x, sr=4000):
    """对短窗口做归一互相关，再验证延迟保持稳定。跳过低能量和单音。"""
    x=np.asarray(x,dtype=np.float64)
    n=sr//2
    if len(x)<n*4:
        return []
    x=np.diff(x,prepend=x[0]*1.)
    energy=np.r_[0.,np.cumsum(x*x)]
    norm=np.sqrt(np.maximum(energy[n:]-energy[:-n],1e-12))
    pairs=defaultdict(list)
    for t in range(0,len(x)-n*3,n):
        if norm[t]<.002*np.sqrt(n):
            continue
        a=t+n*2
        y=x[a:min(len(x),a+sr*60)]
        corr=fftconvolve(y,x[t:t+n][::-1],'valid')/norm[t]
        corr/=norm[a:a+len(corr)]
        j=int(np.argmax(corr))
        if corr[j]>.73:
            pairs[round((j+n*2)/sr,3)].append((t/sr,float(corr[j])))
    out=[]
    for lag,points in pairs.items():
        for group in np.split(np.array(points),np.where(np.diff([a for a,b in points])>1.01)[0]+1):
            if len(group)>=3 and lag>=1.5:
                t=float(group[0,0])
                out.append(dict(at=[t,round(t+lag,3)],seconds=round(float(group[-1,0])-t+.5,2),
                                correlation=round(float(group[:,1].mean()),3)))
    return out


def repeated_frames(frames, fps=4):
    """跨文件检查运动段落，不把静止画面或整屏淡出算作重播。"""
    if len(frames)<8:
        return []
    x=np.asarray(frames,dtype=np.float32).reshape(len(frames),-1)
    contrast=x.std(axis=1)
    x-=x.mean(axis=1,keepdims=True)
    x/=np.maximum(np.linalg.norm(x,axis=1,keepdims=True),.001)
    motion=np.r_[0,1-(x[1:]*x[:-1]).sum(axis=1)]
    output=[]
    for i in range(0,len(x),fps*60):
        block=x[i:i+fps*120]
        sim=block@block.T
        for dt in range(fps,min(len(block)-3,fps*60+1)):
            scores=sim.diagonal(dt)
            ok=(scores>.92)&(contrast[i:i+len(scores)]>8)
            for a,b in np.diff(np.r_[0,ok,0]).nonzero()[0].reshape(-1,2):
                if b-a<fps or a>=60*fps or np.sum(motion[i+a+1:i+b]>.04)<2:
                    continue
                output.append(dict(at=[(i+int(a))/fps,(i+int(a)+dt)/fps],seconds=(int(b)-int(a))/fps))
    return output

def screen_words(rows):
    # 排除常驻标和计数器。仅比较同一行附近新出现的文字。
    lines={}
    for frame,y,text in rows:
        if len(text.strip())<2 or not re.search(r'[\u4e00-\u9fffA-Za-z]',text):
            continue
        key=(round(y/32),text.strip())
        groups=lines.setdefault(key,[])
        if groups and frame-groups[-1][1]<=2:
            groups[-1][1]=frame
        else:
            groups.append([frame,frame])
    tracks=defaultdict(list)
    for (row,text),spans in lines.items():
        for first,last in spans:
            if last-first>=3:
                tracks[row].append((first/24,(last+1)/24,text))
    return [hit for cues in tracks.values() for hit in wording(sorted(cues))]

