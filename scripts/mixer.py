"""48k 立体声。独立空间、物件、音乐和旁白，左右声道联动限幅。"""
from pathlib import Path
import json,hashlib,subprocess as sp
import numpy as np
from scipy import signal as sg,ndimage as nd
from scipy.io import wavfile
from foley import SR,bed,sound,axis,window

def decode(path,seconds,offset=0):
    raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe','-i',str(path),'-ss',str(offset),'-vn','-t',str(seconds),'-ar',str(SR),'-ac','2','-f','f32le','-'])
    return np.frombuffer(raw,'<f4').reshape(-1,2).astype(float)
def rms(x):return max(1e-10,np.mean(x*x)**.5)
def amp(db):return 10**(db/20)
def mixdown(dest,plan,seconds,audio,seed):
    rng=np.random.default_rng(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8],'little'))
    amb,fx,voice,music=np.zeros((4,round(SR*seconds),2))
    manifest=[]
    for a,b,k,g in plan['beds']:
        l=max(0,a/24-.14);r=min(seconds,b/24+.14)
        x=bed(rng,k,r-l);pos=round(l*SR)
        y=x*(amp(g)/rms(x))*np.sqrt(window(axis(r-l),r-l,.28 if a else .1,.28 if b/24<seconds else .52))[:,None]
        amb[pos:pos+len(y)]+=y
        manifest.append([k,a/24,g,'space',b/24])
    align=[]
    for j,(f,k,g,d,p) in enumerate(sorted(plan.get('events',[]))):
        x=sound(rng,k,d)
        y=x[:,None]*np.sqrt([1-p,1+p])*amp(g)
        anchor=round(SR*f/24);lead=0
        if plan.get('align')=='peak' and k not in ('bird','silk','pen','lettuce','brush','motor','leaves','pour','fizz'):
            # 5ms 窗的最强重音对准接触。保留近端启动和片头边界。
            chunks=x[:len(x)//240*240].reshape(-1,240)
            if len(chunks):lead=min(anchor,int(np.argmax((chunks**2).mean(1)))*240)
        pos=anchor-lead;take=min(len(y),len(fx)-pos)
        align.append(dict(event=k,target=f,start_sample=pos,lead_ms=round(lead*1000/SR,2)))
        fx[pos:pos+take]+=y[:take]
        manifest.append([k,f/24,g,'foley',d,p])
    # 短早反射只加在物件层，旁白与客户录音不加房间尾音。
    for side in [0,1]:
        t=axis(.32)
        ir=rng.normal(size=len(t))*np.exp(-t/.056)*(t>.014)
        ir*=.126/np.linalg.norm(ir)
        fx[:,side]+=sg.fftconvolve(fx[:,side],ir)[:len(fx)]
    auto=None
    has_music=False
    for cue in audio:
        role=cue['role']
        if role not in ('voice','music','effect'):continue
        has_music=has_music or role=='music'
        start=float(cue.get('seconds',0))
        if not 0<=start<seconds:raise ValueError('外部音频起点越界')
        x=decode(cue['path'],seconds-start,cue.get('offset',0) if cue.get('auto_score') else 0)
        if cue.get('auto_score'):
            auto=cue
            if len(x)<len(voice)-480:raise ValueError('配乐截取长度不足')
        if not len(x) or not np.all(np.isfinite(x)) or rms(x)<1e-7:raise ValueError('音频为空或异常')
        bus,g={'voice':(voice,-18),'music':(music,-26),'effect':(fx,-27)}[role]
        at=round(start*SR);x=x[:len(bus)-at]
        bus[at:at+len(x)]+=x*min(amp(g)/rms(x),.74/abs(x).max())*window(axis(len(x)/SR),len(x)/SR,.002,.015)[:,None]
        manifest.append([role,start,g,str(cue['file'])])
    envelope=nd.maximum_filter1d(np.max(abs(voice),axis=1),size=11400)
    speech=nd.uniform_filter1d(np.clip((envelope-.004)*26,0,1),size=4600)[:,None]
    if auto:
        # 按实际对白电平设置相对响度，留出呼吸间隙，避免旧版两次压低。
        if auto['ratio'] is not None:
            music*=1-.39*speech
        music*=window(axis(seconds),seconds,.045,auto.get("fade",.42))[:,None]
    if plan.get('duck_music'):
        act=nd.maximum_filter1d(np.max(abs(fx),axis=1),size=14900)
        music*=1-.37*nd.uniform_filter1d(np.clip(act*6,0,1),size=6200)[:,None]
    if auto:
        target=rms(voice)*amp(auto['ratio']) if auto['ratio'] is not None else amp(-19)
        music*=min(target/rms(music),.76/max(.000001,abs(music).max()))
        if rms(music)<target*.49:raise ValueError('音乐动态过大，无法达到预期电平')
        manifest[-1][2]=round(float(20*np.log10(rms(music))),2)
    if not auto:music*=1-.76*speech
    y=voice+amb*(1-.46*speech)+fx*(1-.59*speech)+music
    y=sg.sosfilt(sg.butter(2,38,'highpass',fs=SR,output='sos'),y,axis=0)
    if has_music:
        layer=sg.sosfilt(sg.butter(2,38,'highpass',fs=SR,output='sos'),music,axis=0)
    fade=window(axis(seconds),seconds,.023,.175)[:,None]
    y*=fade
    # 限制稀疏事件导致的整体增益，防止把留白放大成噪声。
    gain=min(amp(11),amp(-23)/rms(y))
    y*=gain
    env=nd.maximum_filter1d(np.max(abs(y),axis=1),size=3800)
    lim=nd.uniform_filter1d(np.minimum(1,.77/np.maximum(1e-8,env)),size=2600)
    y*=lim[:,None]
    if not np.isfinite(y).all() or not 0<abs(y).max()<.82:raise ValueError('混音无效')
    if has_music:
        layer*=fade*gain*lim[:,None]
        if rms(layer)<amp(-53):raise ValueError('混音后配乐不可用')
    wavfile.write(str(dest/'mix.wav'),SR,np.rint(y*32767).astype('int16'))
    (dest/'sound.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1),'utf8')
    if plan.get('align'):(dest/'sync.json').write_text(json.dumps(align,indent=1),'utf8')
    (dest/'spots.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1),'utf8')
    if has_music:return y,layer

