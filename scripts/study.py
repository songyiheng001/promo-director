"""实片切点、构图及声能采样。只存分析依据，不提取音乐。"""
import sys,subprocess as sp,json,itertools
from pathlib import Path
import cv2,numpy as np
from finish import video_file
from media import output,digest
def features(path,folder=None):
    v=video_file(path);fps=v.get(5)
    if fps<1:raise ValueError('不可读视频')
    step=max(1,round(fps/6));samples=[];thumbs=[];n=0
    try:
        while n<fps*600:
            ok,x=v.read()
            if not ok:break
            if n%step==0:
                pic=cv2.resize(x,(96,54),interpolation=cv2.INTER_AREA)
                samples.append(pic)
                if folder is not None:thumbs.append(cv2.resize(x,(212,120)))
            n+=1
    finally:v.release()
    if len(samples)<3:raise ValueError('参考片过短')
    ar=np.array(samples);t=step/fps
    luma=np.array([cv2.cvtColor(a,cv2.COLOR_BGR2GRAY) for a in ar])
    changes=np.mean(np.abs(np.diff(ar.astype('float32'),axis=0)),axis=(1,2,3))
    cuts=[round((k+1)*t,3) for k in np.where(changes>max(25,np.median(changes)*4))[0]]
    edges=[float((cv2.Canny(x,65,148)>0).mean()) for x in luma]
    still=max((len(list(g)) for x,g in itertools.groupby(changes<.75) if x),default=0)*t
    indices=np.linspace(0,len(ar)-1,12).round().astype(int)
    flat=np.array([cv2.resize(luma[i],(9,8),interpolation=cv2.INTER_AREA) for i in indices])
    signature=['%016x'%int.from_bytes(np.packbits(a[:,1:]>a[:,:-1]).tobytes(),'big') for a in flat]
    sound=sp.run(['ffmpeg','-nostdin','-loglevel','error','-i',str(path),'-vn','-t','600','-ar','12000','-ac','1','-f','f32le','-'],capture_output=True)
    a=np.frombuffer(sound.stdout,dtype='<f4');levels=[]
    if len(a)>=1200:
        levels=10*np.log10(np.mean(a[:len(a)//1200*1200].reshape(-1,1200)**2,1)+1e-10)
    if folder is not None:
        cards=[]
        for i in indices:
            im=thumbs[i].copy();cv2.putText(im,'%.2fs'%(i*t),(6,18),0,.45,(0,0,0),3);cv2.putText(im,'%.2fs'%(i*t),(6,18),0,.45,(255,255,255),1);cards.append(im)
        (folder/'frames.jpg').write_bytes(cv2.imencode('.jpg',np.vstack([np.hstack(cards[i:i+4]) for i in (0,4,8)]))[1].tobytes())
    return dict(seconds=round(n/fps,3),cuts=cuts[:120],longest_hold=round(still,2),edges=round(float(np.mean(edges)),4),luma=round(float(np.mean(luma)),2),color=np.mean(ar,axis=(0,1,2))[::-1].round().astype(int).tolist(),fingerprints=signature,audio_db_100ms=[round(float(y),1) for y in levels])
def signature(plan,metrics):
    return dict(cuts=[round(x['at']/plan['duration'],3) for x in plan['shots'][1:]],camera=[x['camera'] for x in plan['shots']],motif=plan['motif'],fx=[e[1] for e in plan['events']],**{k:metrics[k] for k in ('color','fingerprints','audio_db_100ms')})
def compare(a,b):
    ca,cb=a['cuts'],b['cuts'];out=[]
    if ca and len(ca)==len(cb) and max(abs(x-y) for x,y in zip(ca,cb))<.025:out.append('切点雷同')
    if a['motif']==b['motif']:out.append('母题相同')
    if a['camera']==b['camera']:out.append('运镜顺序相同')
    if a['fx'] and a['fx']==b['fx']:out.append('声音序列相同')
    dist=[(int(x,16)^int(y,16)).bit_count() for x,y in zip(a['fingerprints'],b['fingerprints'])]
    if dist and np.mean(dist)<9:out.append('画面构图接近')
    h,j=a['audio_db_100ms'],b['audio_db_100ms']
    if len(h)==len(j) and h and min(np.std(h),np.std(j))>.1 and np.corrcoef(h,j)[0,1]>.93:out.append('声音强弱节奏接近')
    return out
if __name__=='__main__':
    f=Path(sys.argv[1]);folder=Path(sys.argv[2]);folder.mkdir(exist_ok=False)
    output({**features(f,folder),'sha256':digest(f)},folder/'metrics.json')

