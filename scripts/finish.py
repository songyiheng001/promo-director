"""镜头可用性、自适应取景、剪辑、调色、包装和逐帧验收。"""
from pathlib import Path
import cv2,numpy as np,subprocess as sp,json,math,os,shutil,re
import layers as g
from PIL import Image, ImageDraw,ImageOps, ImageFont
cv2.setNumThreads(2)
def video_file(path):
    # Windows 部分构建对中文绝对路径处理不一致。原件已复制到本单目录，用本地短名打开。
    p=Path(path).resolve();cwd=Path.cwd()
    try:
        os.chdir(p.parent)
        return cv2.VideoCapture(p.name,cv2.CAP_FFMPEG)
    finally:os.chdir(cwd)
def fontset(custom=None):
    choices=[Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts',Path('/usr/share/fonts/opentype/noto'),Path('/System/Library/Fonts'),Path('/usr/share/fonts/truetype/dejavu')]
    def find(names):
        for r in choices:
            for n in names:
                if (r/n).is_file():return str(r/n)
    reg=custom or find(['Noto Sans SC Medium (TrueType).otf','msyh.ttc','PingFang.ttc','NotoSansCJK-Regular.ttc','simhei.ttf'])
    if not reg:raise ValueError('找不到中文字库，请指定 --font')
    bold=custom or find(['Noto Sans SC Bold (TrueType).otf','msyhbd.ttc','NotoSansCJK-Bold.ttc']) or reg
    serif=custom or find(['simsun.ttc','Songti.ttc','NotoSerifCJK-Bold.ttc']) or bold
    latin=find(['arialbd.ttf','DejaVuSans-Bold.ttf','Helvetica.ttc']) or bold
    if bytes(ImageFont.truetype(str(reg),33).getmask('中'))==bytes(ImageFont.truetype(str(reg),33).getmask('文')):raise ValueError('中文字体缺字')
    return [str(reg),str(bold),str(serif),str(latin)]
def read_image(path):
    with Image.open(path) as im:return cv2.cvtColor(np.asarray(ImageOps.exif_transpose(im).convert('RGB')),cv2.COLOR_RGB2BGR)
def scan_clip(f,photo=False):
    if photo:
        im=read_image(f);source=[(0,im)];fps=24;total=360
    else:
        v=video_file(f);fps=v.get(5);total=int(v.get(7));source=[]
        if not 1<=fps<=240 or total<max(6,fps*1.2):v.release();return None
        for p in (.12,.30,.5,.68,.84):
            k=int(total*p);v.set(1,k);ok,im=v.read()
            if ok:source.append((k,im))
        v.release()
    scores=[]
    for k,im in source:
        if min(im.shape[:2])<300:continue
        gray=cv2.resize(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(128,72),interpolation=cv2.INTER_AREA)
        if gray.std()<7 or gray.mean()<11 or gray.mean()>246:continue
        sharp=cv2.Laplacian(gray,cv2.CV_32F).var()
        sig=cv2.resize(gray,(9,8));sig=(sig[:,1:]>sig[:,:-1]).astype(int)
        score=math.log(10+sharp)+min(gray.std(),52)/32-abs(gray.mean()-120)/145
        scores.append((score,k,im.shape[1],im.shape[0],''.join(map(str,sig.flatten()))))
    if not scores:return None
    score,k,w,h,sig=max(scores)
    return dict(file=f.name,quality=round(score,3),peak=k,w=w,h=h,fp=sig,fps=fps,total=total,photo=photo)
def plan(clips,look):
    if not clips:raise ValueError('没有核过的可用画面')
    lengths={'steel':[40,32,36,54,52,74],'amber':[39,29,38,48,65,69],'air':[59,52,52,55,70],'silk':[55,49,54,55,75]}[look]
    out=[];at=0
    for j,n in enumerate(lengths):
        k=j%len(clips)
        if len(clips)==4:
            k=([0,1,2,0,1,3] if len(lengths)==6 else [0,1,2,0,3])[j]
        c=clips[k]
        dur=n/24
        peak=c['peak'] if j<len(clips) else (.78 if c['peak']<c['total']*.5 else .22)*c['total']
        start=int(max(0,min(peak-dur*c['fps']/2,c['total']-dur*c['fps']-2)))
        out.append(dict(**c,start=start,at=at,frames=n,cut='push' if j%2==0 else 'pull'))
        at+=n
    return out
def fit(im,w,h,zoom,anchor=.5,focus=.5):
    ih,iw=im.shape[:2];z=max(w/iw,h/ih)*zoom
    return cv2.warpAffine(im,np.float32([[z,0,(w-iw*z)*anchor],[0,z,(h-ih*z)*focus]]),(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def frames(f,c):
    n=c['frames']
    if c['photo']:
        frame=read_image(f)
        for j in range(n):yield frame
        return
    v=video_file(f);start=c['start'];v.set(1,start)
    cur=-1;step=min(c['fps']/24,(c['total']-start-2)/n)
    try:
        for j in range(n):
            wanted=int(j*step)
            while cur<wanted:
                ok,frame=v.read()
                if not ok:raise ValueError('素材解码长度不足 '+f.name)
                cur+=1
            yield frame
    finally:v.release()

def titles(raw,r,n,w,h,soft=False):
    im=Image.new('RGBA',(w,h));g.dr=ImageDraw.Draw(im)
    tall=h>w;style=r['look'];copy=r['copy'];ink='FFF7E8'
    accent=dict(steel='CAFA66',air='F6E8BB',amber='FFCD93',silk='FFDACE')[style]
    face='zh' if style in ('steel','amber') else 'ser'
    pad=round(w*.065);top=round(h*.08);bot=round(h*(.81 if tall else .79))
    k=g.fade(n,-4,294,10,9)
    g.label('概念样片',w-pad,top,17,'cn',ink,k,'rm',2,1)
    if style=='air':
        g.mountainicon(pad+17,top,18,k);offset=54
    else:
        offset=31
        if style=='steel':
            for j in (0,9):g.ln([(pad+j,top+10),(pad+8+j,top-9)],accent,k,4)
        else:g.circ(pad+9,top,8,accent,k)
    g.label(r['en'],pad+offset,top,17,'en',ink,k,'lm',2,1)
    j=next(j for j,t in enumerate([68,132,215,288]) if n<t)
    a,b=[-3,68,132,215][j],[68,132,215,289][j]
    mid=j==3 or (j==0 and style in ('silk','amber'))
    y=h*.52 if mid else bot-(40 if j==0 else 0)
    line=copy[j];size=min(84 if j in (0,3) else 56,int((w-2*pad)/(len(line)*1.14)))
    alpha=g.fade(n,a,b,9,6)
    if style in ('steel','amber') and not mid:
        g.label('0'+str(j+1)+'   /   04',pad,y-size*.88-18,19,'en',accent,alpha,'lm',2,1)
    if style=='silk' and mid:
        g.dr.arc((w*.5-21,y-size-50,w*.5+21,y-size-8),0,int(g.ease((n-a)/18)*330),fill=g.col(accent,alpha),width=2)
    if mid:
        pos=w/2
        g.ln([(pos-47,y+size*.87),(pos-47+94*g.ease((n-a)/18),y+size*.87)],accent,alpha,2)
    else:pos=pad+size*.5
    if soft:size=int(size*.89)
    g.hero(line,pos,y,size,face,n,a,b,ink,max(1,int(size*.07)),mid)
    if j==3:g.label(r['en'],w*.5,y+size+33,18,'en',accent,alpha,'mm',4,1)
    return im
def finish(dest,r,edits,size,fonts,soft=False):
    g.init_fonts(*fonts);w,h=size;look=r['look']
    if look=='screen' and r.get('demo'):
        g.states=[cv2.cvtColor(read_image(dest/('state%d.png'%i)),cv2.COLOR_BGR2RGB) for i in range(3)]
        g.bluebg=np.clip(np.array([34,70,226])+np.sin(4*g.X+5*g.Y)[:,:,None]*np.array([5,10,13]),0,255).astype('uint8')
        g.softbg=(np.array([239,244,255])-g.vign[:,:,None]*np.array([130,95,44])).astype('uint8')
    dst=dest/('repair.mp4' if soft else 'sample.mp4')
    cmd=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-framerate','24','-i','-','-i',str(dest/'mix.wav'),'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','3','-crf','16','-preset','veryfast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)]
    y,x=np.mgrid[:h,:w].astype('float32');x/=w;y/=h
    # 控制文字落点的局部对比，按镜头亮度适配阴影。
    side=(.13*((x-.5)**2+(y-.5)**2)+.36*(1-y)**6+.33*y**4+.24*(1-x)**3).astype('float32')
    curve={'air':[[9,67,134,205,251],[16,80,142,204,246],[17,75,136,196,239]],'amber':[[9,78,150,215,255],[6,60,123,193,244],[8,48,98,160,234]],'steel':[[4,49,121,199,253],[11,64,134,207,249],[21,78,143,209,245]],'silk':[[16,87,151,217,255],[10,74,135,196,250],[15,68,129,195,242]]}
    lut=np.array([np.interp(range(256),[0,64,128,192,255],c) for c in curve.get(look,curve['steel'])],np.uint8).T.reshape(1,256,3)
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        last=None
        try:
            for j,c in enumerate(edits):
                seq=range(c['frames']) if r.get('demo') else frames(dest/'media'/c['file'],c)
                for i,frame in enumerate(seq):
                    n=c['at']+i
                    if r.get('demo'):
                        overlay=Image.new('RGBA',(1280,720));g.dr=ImageDraw.Draw(overlay)
                        a=g.flow(None,n);fg=Image.fromarray(a);fg.paste(overlay,(0,0),overlay)
                    else:
                        z=g.sm(i/max(1,c['frames']-1))
                        if c['cut']=='pull':z=1-z
                        if r.get('screen_source'):
                            ratio=min(w/frame.shape[1],h/frame.shape[0])*.93
                            ff=cv2.resize(frame,None,fx=ratio,fy=ratio);fh,fw=ff.shape[:2]
                            a=np.full((h,w,3),(18,34,60),dtype='uint8')
                            a[(h-fh)//2:(h-fh)//2+fh,(w-fw)//2:(w-fw)//2+fw]=cv2.cvtColor(ff,cv2.COLOR_BGR2RGB)
                            overlay=Image.new('RGBA',(w,h));g.dr=ImageDraw.Draw(overlay)
                            g.label('演示片段',w-44,19,15,'cn','FFFFFF',.9,'rm')
                        else:
                            f=fit(frame,w,h,1+(.085 if c['photo'] else .034)*z,.46+.08*z)
                            a=cv2.LUT(cv2.cvtColor(f,cv2.COLOR_BGR2RGB),lut)
                            if i==0:
                                gain=float(np.clip(121/(a[::20,::20].mean()+1),.9,1.34))
                                if soft:gain=min(1.54,gain+.18)
                                mask=(gain*(1-side-.20*np.exp(-((y-.75)/.18)**2)*(1-x)**2))[:,:,None]
                            dark=(.76 if n>=215 or (n<68 and look in ('silk','amber')) else .96)
                            a=cv2.convertScaleAbs(a,alpha=dark) if look=='steel' else a
                            a=np.minimum(a*mask*dark,255).astype('uint8')
                            if last is not None and i<6 and look in ('silk','air'):a=cv2.addWeighted(last,1-g.sm((i+1)/6),a,g.sm((i+1)/6),0)
                            if i==c['frames']-1:last=a.copy()
                            overlay=titles(a,r,n,w,h,soft)
                        fg=Image.fromarray(a);fg.paste(overlay,(0,0),overlay)
                    enc.stdin.write(fg.tobytes())
        finally:enc.stdin.close()
        if enc.wait()!=0:raise ValueError('视频编码失败')
    return dst
def inspect(path,size,count=288):
    v=video_file(path);check=[];thumb=[];dim=0;prev=None;freeze=0;longest=0
    while True:
        ok,frame=v.read()
        if not ok:break
        n=len(check);small=cv2.resize(frame,(100,64));lum=small.mean()
        if lum<17:dim+=1
        if prev is not None and cv2.absdiff(prev,small).mean()<.25:freeze+=1
        else:freeze=0
        longest=max(longest,freeze);prev=small;check.append(lum)
        if n in [round(count*i/288) for i in (31,82,113,156,195,257)]:
            tw,th=(320,180) if size[0]>size[1] else (162,288)
            thumb.append(cv2.resize(frame,(tw,th),interpolation=cv2.INTER_AREA))
    v.release()
    if len(thumb)==6:(path.parent/(path.stem+'.jpg')).write_bytes(cv2.imencode('.jpg',np.vstack([np.hstack(thumb[:3]),np.hstack(thumb[3:])]))[1].tobytes())
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    video,audio=streams
    pcm=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a','-ac','2','-ar','48000','-f','f32le','-']),dtype='<f4')
    rms=round(float(10*np.log10(1e-12+np.mean(pcm**2))),2)
    peak=round(float(20*np.log10(1e-12+abs(pcm).max())),2)
    tech=len(check)==count and abs(len(pcm)/96000-count/24)<.05 and video['r_frame_rate']=='24/1' and (video['width'],video['height'])==tuple(size) and audio['channels']==2 and -38<rms<-9 and peak<0
    return dict(technical=tech,frames=len(check),seconds=round(len(pcm)/96000,3),rms_db=rms,peak_db=peak,dark_frames=dim,static_run=longest,review='必须实看听，核对地域、主体、切点、品牌、声音、授权和实际主张')
