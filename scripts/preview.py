"""本地内部试剪。只处理已核索引内的原件、简单图层和可选已混音轨。"""
import argparse
import math
from pathlib import Path
import subprocess as sp
import shutil
import sys
from media import digest, environment, load, probe, safe
from director import plan, valid_assets

def require(cond,msg):
    if not cond:raise ValueError(msg)

def bound(v):
    return max(0,min(1,v))

# 先固定参照，再进入细节，进出场采用平滑的三次缓动。
def smooth(v):
    x=bound(v)
    return x*x*(3-2*x)

def checked_files(root,brief,index,edit):
    require(brief.get('scope') in ('sample','film'),'调研或策划委托不出片')
    require(brief.get('usage','internal')=='internal','工具仅交内部预览')
    require(not brief.get('jobs') or all(isinstance(j,dict) for j in brief['jobs']),'无效镜头需求')
    result=plan(brief,index,environment()['tools'])
    require(all(s['stage']=='按原有确认流程试样' for s in result['shots']),'存在阻塞、缺少工具或尚待验证的关键镜头')
    allow,_=valid_assets(index,brief.get('assets',[]),'internal')
    needed=set()
    for row in edit['shots']:
        item=row.get('source')
        if item:needed.add(item)
        require(item or row.get('layers'),'镜头缺可见内容')
        for layer in row.get('layers',[]):
            require(0<=layer.get('in',0)<layer.get('out',row['frames'])<=row['frames'],'图层起止越界')
            if layer.get('image'):needed.add(layer['image'])
    if edit.get('audio'):needed.add(edit['audio'])
    available=set().union(*(set(s['files']) for s in result['shots']))
    for k in available:
        if allow[k]['role'] in ('fact','model'):
            require(allow[k]['sha256']==digest(safe(root,k)),'证据文件已变，重新核对 '+k)
    paths={}
    for k in needed:
        require(k in allow and k in available,'镜头使用了未核文件 '+str(k))
        require((allow[k]['role']=='sound')==(k==edit.get('audio')),'声音用途错误')
        p=safe(root,k)
        require(allow[k]['sha256']==digest(p),'原件已变，重新核对 '+k)
        require(allow[k]['role'] in ('action','screen','result','photo','stock','graphic','sound'),'文档不能直接当画面')
        if k==edit.get('audio'):require(allow[k]['role']=='sound','配乐须独立核对')
        paths[k]=p
    for s in result['shots']:
        if s['method']=='proof':
            raise ValueError('证明类比较请用正式同条件剪辑流程，简易预览器不替代原片和记录核对')
        if s['method']=='three':
            raise ValueError('三维只给局部建议，须用本机已核三维流程交付')
        used=set(s['files']) & needed
        roles={allow[k]['role'] for k in used}
        must={'edit':{'action'},'record':{'screen'},'proof':{'action','screen','result'},'mix':{'stock'},'mood':{'stock'},'plates':{'photo'},'still':{'photo'},'signup':{'result','screen','action','photo'},'offer':{'photo','result','action'}}
        require(s['method'] not in must or must[s['method']] & roles,'缺少本段方法要求的关键原件 '+s['method'])
    return paths,allow

def render(root,brief,index,edit,out,font):
    require(not out.exists() and out.suffix.lower()=='.mp4','输出必须是新 MP4')
    require(not out.resolve().is_relative_to(root.resolve()),'输出须在原件目录之外')
    paths,allow=checked_files(root,brief,index,edit)
    from PIL import Image,ImageDraw,ImageFont,ImageOps
    w,h=edit.get('size',[720,1280]);fps=edit.get('fps',25)
    require(all(type(v)==int and v>0 and v<=3840 and v%2==0 for v in (w,h)) and type(fps)==int and 1<=fps<=60,'尺寸或帧率不支持')
    rows=edit['shots']
    require(rows and all(type(r['frames'])==int and r['frames']>0 for r in rows),'镜头帧数无效')
    count=sum(r['frames'] for r in rows)
    require(count<=fps*180,'试剪最多 180 秒')
    audio=edit.get('audio')
    if audio:require(float(probe(paths[audio])['format']['duration'])+0.04>=count/fps,'混音轨过短')
    ff=['ffmpeg','-nostdin','-loglevel','error','-threads','3']
    cmd=ff+['-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0']
    if audio:cmd+=['-protocol_whitelist','file,pipe','-i',str(paths[audio]),'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','192k']
    else:cmd+=['-an']
    cmd+=['-c:v','libx264','-crf','16','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-t',str(count/fps),'-movflags','+faststart']
    fonts={}
    def draw_layer(a):
        im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
        xy=tuple(a.get('xy',[0,0]));fill=a.get('color','#ffffff')
        if 'image' in a:
            require(allow[a['image']]['kind']=='photo','图层只支持图片')
            with Image.open(paths[a['image']]) as src:
                v=ImageOps.exif_transpose(src).convert('RGBA')
                if 'size' in a:v=ImageOps.contain(v,tuple(a['size']),Image.Resampling.LANCZOS)
                im.alpha_composite(v,dest=xy)
        elif 'text' in a:
            size=a.get('size',38)
            if size not in fonts:fonts[size]=ImageFont.truetype(str(font),size)
            align=a.get('anchor','lm')
            box=d.textbbox(xy,a['text'],font=fonts[size],anchor=align)
            require(box[0]>=0 and box[1]>=0 and box[2]<=w and box[3]<=h,'文字越界 '+a['text'])
            d.text(xy,a['text'],font=fonts[size],fill=fill,anchor=align,stroke_width=a.get('bold',0),stroke_fill=fill)
        elif 'rect' in a:
            d.rounded_rectangle(a['rect'],radius=a.get('radius',0),fill=fill,outline=a.get('stroke'),width=a.get('width',2))
        elif 'line' in a:
            d.line([tuple(x) for x in a['line']],fill=fill,width=a.get('width',3),joint='curve')
        elif 'ellipse' in a:
            d.ellipse(a['ellipse'],fill=fill,outline=a.get('stroke'),width=a.get('width',2))
        else:raise ValueError('不支持的图层')
        bounds=im.getbbox()
        require(bounds,'图层不可见')
        return a,im.crop(bounds),bounds
    import tempfile
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target=Path(tmp)/'internal.mp4'
        with sp.Popen(cmd+[str(target)],stdin=sp.PIPE) as enc:
            for row in rows:
                n=row['frames'];key=row.get('source');dec=None
                base=Image.new('RGB',(w,h),row.get('color','#0f1318'))
                layers=[draw_layer(a) for a in row.get('layers',[])]
                if key:
                    if allow[key]['kind']=='video':
                        start=float(row.get('start',0))
                        require(math.isfinite(start) and start>=0,'源入点不正确')
                        fill=row.get('fit','contain')=='cover'
                        vf=f'fps={fps},scale={w}:{h}:force_original_aspect_ratio='+('increase' if fill else 'decrease')
                        vf+=(f',crop={w}:{h}' if fill else f',pad={w}:{h}:(ow-iw)/2:(oh-ih)/2')+',setsar=1'
                        dec=sp.Popen(ff+['-protocol_whitelist','file,pipe','-ss',str(start),'-i',str(paths[key]),'-an','-vf',vf,'-frames:v',str(n),'-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
                    else:
                        require(allow[key]['kind']=='photo','画面必须是图片或视频')
                        with Image.open(paths[key]) as raw:
                            v=ImageOps.exif_transpose(raw).convert('RGB')
                            if row.get('fit')=='cover':base=ImageOps.fit(v,(w,h))
                            else:
                                v=ImageOps.contain(v,(w,h));base.paste(v,((w-v.width)//2,(h-v.height)//2))
                try:
                    for i in range(n):
                        if dec:
                            data=dec.stdout.read(w*h*3)
                            require(len(data)==w*h*3,'源视频不足或无法解码 '+str(key))
                            canvas=Image.frombytes('RGB',(w,h),data)
                        else:canvas=base.copy()
                        for a,img,b in layers:
                            first=a.get('in',0);end=a.get('out',n)
                            if i<first or i>=end:continue
                            u=smooth((i-first)/max(1,a.get('ease',7)))
                            k=u if 'in' in a and not a.get('solid') else 1
                            if 'out' in a:k*=smooth((end-i)/max(1,a.get('exit',5)))
                            dx,dy=a.get('offset',[0,0])
                            x,y=round(b[0]+dx*(1-u)),round(b[1]+dy*(1-u))
                            alpha=img.getchannel('A')
                            if k<1:alpha=alpha.point(lambda v:round(v*k))
                            canvas.paste(img,(x,y),alpha)
                        enc.stdin.write(canvas.tobytes())
                finally:
                    if dec:
                        dec.stdout.close()
                        if dec.poll() is None and sys.exc_info()[0]:dec.terminate()
                        dec.wait()
            enc.stdin.close()
            require(enc.wait()==0,'编码失败')
        info=probe(target)
        require(abs(float(info['format']['duration'])-count/fps)<.07,'时长不符合镜头表')
        with out.open('xb') as outstream,target.open('rb') as f:shutil.copyfileobj(f,outstream)
    print(out,count,fps,'mixed' if audio else 'silent')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['folder','brief','inventory','edit','out']:p.add_argument(k,type=Path)
    p.add_argument('--font',type=Path,required=True)
    a=p.parse_args()
    try:render(a.folder,load(a.brief),load(a.inventory),load(a.edit),a.out,a.font)
    except (OSError,KeyError,ValueError,ImportError,sp.SubprocessError) as e:p.error(str(e))
