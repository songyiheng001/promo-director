"""本地配乐规划。用波形变化估计音乐段落，不作小节或语义的精确识别。"""
import numpy as np,subprocess as sp
from scipy.ndimage import maximum_filter1d,uniform_filter1d

def phrase(path,seconds,anchors,bpm,bounds=None):
    raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe',
        '-i',str(path),'-t','420','-vn','-ar','8000','-ac','1','-f','f32le','-'])
    x=np.frombuffer(raw,'<f4')
    lo,hi=bounds or (seconds,seconds)
    if not 4<=lo<=seconds<=hi<=300:raise ValueError('片长范围无效')
    if len(x)<round(lo*8000):raise ValueError('短于所需片长')
    if not np.isfinite(x).all() or np.std(x)<1e-5:raise ValueError('静音或损坏')
    # 分块计算频谱，长曲的内存占用不随总时长线性堆叠频谱矩阵。
    frames=np.lib.stride_tricks.sliding_window_view(x,320)[::80]
    bands=[];att=[];prev=None
    for j in range(0,len(frames),1200):
        f=abs(np.fft.rfft(frames[j:j+1200]*np.hanning(320)))**.6
        atk=np.diff(f,axis=0,prepend=prev if prev is not None else f[:1])
        att.extend(np.maximum(0,atk).sum(axis=1))
        bands.extend(np.stack([f[:,a:b].sum(axis=1) for a,b in [(1,7),(7,24),(24,80),(80,161)]],axis=1))
        prev=f[-1:]
    a=np.pad(np.array(att),(2,6)); spec=np.pad(np.array(bands),((2,6),(0,0)))
    flux=np.clip((a-np.median(a))/(np.percentile(a,98)+1e-8),0,1)
    peaks=maximum_filter1d(flux,9)
    total=len(x)//80
    en=np.mean(x[:total*80].reshape(-1,80)**2,axis=1,dtype='float64')
    en=np.sqrt(en/(np.mean(en)+1e-10))
    # 以谱色和响度的前后差异定位段落边界，首尾另作自然起收点。
    beat=6000/bpm
    width=round(beat*1.6)
    avg=uniform_filter1d(spec,width,axis=0)
    change=np.linalg.norm(np.roll(avg,width//2,axis=0)-np.roll(avg,-width//2,axis=0),axis=1)
    change[:width//2]=0;change[-width//2:]=0
    change=np.clip(change/(np.percentile(change,96)+1e-7),0,1)
    local=uniform_filter1d(en,30)
    tail=np.r_[local,local[-1]]
    # 用 BPM 构造候选长度，并保留用户目标时长与自然曲尾。
    lengths=set([round(seconds*24),round(lo*24),min(int(len(x)*24/8000),round(hi*24))])
    if hi>lo:
        lengths.update(round(i*beat*4*.24) for i in range(1,220) if lo<=i*beat*.04<=hi)
    active=np.cumsum(np.r_[0,en>.05]); best=None
    for frames_n in sorted(lengths):
        dur=frames_n/24
        if dur<lo-1e-7 or dur>hi+1e-7:continue
        n=round(dur*100)
        count=(len(x)-round(dur*8000))//80+1
        if count<1:continue
        start=np.arange(count)
        end=start+n
        valid=(active[end]-active[start])>=.89*n
        if not valid.any():continue
        pts=[round(t*100) for t in anchors if 0<t<dur-.08]
        timing=sum((peaks[start+t] for t in pts),np.zeros(count))/max(1,len(pts))
        # 结尾优先自然曲尾，其次低能量间隙或新段开始前。避免截在强音上。
        fin=.38*np.clip(1-tail[end]/1.3,0,1)+.32*change[end]+.3*(1-peaks[end])
        begin=.5*maximum_filter1d(flux,17)[start]+.5*change[start]
        # 首尾接近文件边界不一定有收束。避开带长静音的尾巴和无淡出的循环接点。
        look=min(155,n//3)
        sustain=np.r_[0.,np.cumsum(np.minimum(en,1.))]
        last=(sustain[end-22]-sustain[end-look])/(look-22)
        first=(sustain[start+look]-sustain[start])/look
        edge=end>=total-6
        fin[edge]=np.where(tail[end[edge]]<.22,1.32,.81)
        fin-=1.6*np.clip((.34-last)/.34,0,1)
        begin[start==0]=1.18
        begin-=np.clip((.32-first)/.32,0,1)
        fit=1-abs(dur-seconds)/max(.25,hi-lo)
        period=dur*bpm/240
        grid=1-2*abs(period-round(period))
        score=.25*timing+.31*fin+.19*begin+.12*fit+.13*grid
        ix=int(np.argmax(np.where(valid,score,-1)))
        row=(score[ix],ix,n,dur,round(float(fin[ix]),3),float(timing[ix]),pts)
        if best is None or row[0]>best[0]:best=row
    if best is None:raise ValueError('连续有效音乐不足')
    score,start,n,dur,close,sync,pts=best
    body=spec[start:start+n]
    low=float(body[:,0].sum()/max(1e-8,body.sum()))
    power=np.array([np.mean(en[start+t:start+min(n,t+50)]) for t in range(0,n,50)])
    # 分成最多四段，按实测相对能量命名，不把短窗口误报为完整的主歌、副歌。
    curve=uniform_filter1d(en[start:start+n],max(1,round(beat)))
    borders=[0,n]
    if n>=800:
        for j in range(1,4):
            pos=round(n*j/4); reach=min(n//12,150)
            area=change[start+pos-reach:start+pos+reach]+.25*peaks[start+pos-reach:start+pos+reach]
            borders.append(int(pos-reach+area.argmax()))
    borders.sort()
    parts=[]
    for l,r in zip(borders,borders[1:]):
        z=float(np.mean(curve[l:r])/max(1e-5,np.mean(curve)))
        parts.append(dict(at=l/100,end=r/100,energy=round(z,2),role='抬升' if z>1.08 else '留白' if z<.9 else '平稳'))
    # 建议切点保留原叙事顺序；真正执行需声明可移动镜头。
    changes=[]
    for t in anchors:
        if not 0<t<dur-.1:continue
        l=max(0,round((t-.18)*100));r=min(n,round((t+.18)*100))
        j=int(l+np.argmax(flux[start+l:start+r]-.28*abs(np.arange(l,r)-100*t)/18))
        if flux[start+j]>.28:changes.append([t,round(j*.24)/24])
    at_end=start+n>=total-6
    return dict(offset=start/100,duration=dur,alignment=round(sync,4),phrase_score=round(float(score),4),
                attacks=int(sum(peaks[start+t]>.34 for t in pts)),anchors=len(pts),bass_share=round(low,4),
                natural_end=bool(at_end),end_match=close,sections=parts,moves=changes,
                energy_500ms=np.round(power,2).tolist(),fade=.18 if at_end and tail[start+n]<.10 else round(min(1.25,beat/100*1.72),3))

