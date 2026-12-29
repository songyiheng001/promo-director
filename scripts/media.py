"""V5 离线素材盘点。只检查用户指定的目录，不联网、不安装、不推定授权。"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

EXT = {
    'video': 'mp4 webm m4v mov mkv avi mts mxf',
    'photo': 'png jpg jpeg webp bmp avif heic tiff tif',
    'audio': 'wav m4a mp3 flac aac ogg opus',
    'document': 'pdf xlsx xls csv txt docx md json pptx svg',
}
KINDS = {'.' + ext: key for key, exts in EXT.items() for ext in exts.split()}

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def output(data, path=None):
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    if path:
        with Path(path).open('x', encoding='utf-8') as f:
            f.write(text + '\n')
    else:
        print(text)

def which(name):
    return shutil.which(name)

def environment():
    tools = {}
    for name in ('ffmpeg','ffprobe','node','blender','remotion','chromium','google-chrome'):
        tools[name] = bool(which(name))
    for name in ('PIL','cv2','numpy','playwright'):
        tools[name] = importlib.util.find_spec(name) is not None
    tools['remotion_project'] = (Path.cwd()/'node_modules/remotion/package.json').is_file()
    tools['preview'] = False
    if tools['ffmpeg'] and tools['ffprobe'] and tools['PIL']:
        try:
            from PIL import ImageFont
            r = subprocess.run(['ffmpeg','-hide_banner','-encoders'],capture_output=True,timeout=10)
            p = subprocess.run(['ffprobe','-version'],capture_output=True,timeout=8)
            tools['preview'] = r.returncode==p.returncode==0 and b'libx264' in r.stdout
        except (ImportError, OSError, subprocess.TimeoutExpired):
            pass
    return {'python':sys.version.split()[0], 'tools':tools,
            'note':'只报告当前进程能发现的入口和编码器。字体、实际解码、图形设备、操作权限、预算另核。未发现不等于未安装。'}

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):
            h.update(block)
    return h.hexdigest()

def safe(root, name):
    p = Path(name)
    if p.is_absolute() or p.drive or '..' in p.parts or not p.parts or ':' in name:
        raise ValueError('只接受素材根目录内的相对路径')
    root = Path(root).resolve(strict=True)
    src = root / p
    if src.is_symlink() or not src.resolve(strict=True).is_relative_to(root) or not src.is_file():
        raise ValueError('路径越界或文件无效')
    return src

def probe(p):
    # 禁用网络及播放列表。文件路径以独立参数传给 ffprobe。
    args=['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist',
          'mov,matroska,webm,avi,mpegts,mxf,mp3,wav,flac,ogg,aac,image2,jpeg_pipe,png_pipe,webp_pipe,bmp_pipe,tiff_pipe,mp4,m4a,3gp,3g2,mj2',
          '-show_entries','format=duration:stream=codec_type,width,height,duration,codec_name','-of','json',str(p)]
    r=subprocess.run(args,capture_output=True,timeout=24)
    if r.returncode:
        raise ValueError('探测失败')
    return json.loads(r.stdout)

def describe(p):
    kind=KINDS.get(p.suffix.lower(),'other')
    info={'kind':kind,'bytes':p.stat().st_size,'sha256':digest(p),'status':'unverified'}
    if not info['bytes']:
        info['status']='invalid'
    elif kind in ('document','other'):
        info['status']='read_separately'
    elif kind=='photo' and importlib.util.find_spec('PIL'):
        try:
            from PIL import Image
            with Image.open(p) as im:
                info.update(width=im.width,height=im.height)
                im.verify()
            info['status']='probed'
        except Exception:
            info['status']='unreadable'
    elif which('ffprobe'):
        try:
            obj=probe(p)
            streams=obj['streams']
            video=next((s for s in streams if s['codec_type']=='video'),{})
            audio=any(s['codec_type']=='audio' for s in streams)
            duration=float(obj.get('format',{}).get('duration') or video.get('duration') or 0)
            info.update(seconds=round(duration,4),audio=audio,width=video.get('width'),height=video.get('height'))
            if (kind=='audio' and audio) or (kind!='audio' and video):
                info['status']='probed'
            else:
                info['status']='unreadable'
        except (ValueError,KeyError,subprocess.TimeoutExpired,OSError):
            info['status']='unreadable'
    return info

def scan(root):
    root=Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('请指定本单素材目录')
    items=[];seen={}
    for p in sorted(root.rglob('*')):
        if p.suffix.lower() not in KINDS or not p.is_file():
            continue
        rel=p.relative_to(root).as_posix()
        try:
            info=describe(safe(root,rel))
            h=info['sha256']
            if h in seen:
                info['duplicate_of']=seen[h]
            else:
                seen[h]=rel
        except (OSError,ValueError):
            info={'status':'unavailable'}
        items.append({'file':rel,**info,'permission':'unknown','can_prove':[]})
    return {'items':items,'note':'无结果不表示无素材。逐件补使用范围和证明内容。probed 仅代表技术探测，不代表完整观看或授权。'}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',nargs='?',type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    try:
        if a.folder and a.out and a.out.resolve().is_relative_to(a.folder.resolve()):
            raise ValueError('索引必须写在原件目录之外')
        output(scan(a.folder) if a.folder else environment(),a.out)
    except (OSError,ValueError) as e:
        ap.error(str(e))
