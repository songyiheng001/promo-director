"""从已授权的素材生成片头、片尾、角标索引，按已有样式对照成片。"""
from pathlib import Path
import re
import cv2 as cv
import numpy as np
from media import safe,load,output,KINDS


def samples(path):
    if KINDS.get(path.suffix.lower())=='photo':
        yield 0,cv.imdecode(np.fromfile(path,np.uint8),cv.IMREAD_COLOR)
        return
    v=cv.VideoCapture(str(path))
    try:
        n=int(v.get(7))
        fps=v.get(5) or 24
        for idx in sorted(set(min(max(round(t*fps),0),n-1) for t in (.18,n/fps*.5,n/fps-1.25,n/fps-.55))):
            if idx<0:
                continue
            v.set(1,idx)
            ok,img=v.read()
            if ok:
                yield round(idx/fps,3),img
    finally:
        v.release()


def candidate(im):
    # 仅标出反差较高、留白多的图形，不推断品牌或授权。
    g=cv.resize(im,(192,144),interpolation=cv.INTER_AREA)
    value=g.max(axis=2)
    for mask in (value>94,value<145):
        y,x=np.where(mask)
        if not .003<mask.mean()<.21:
            continue
        if 0.12<x.mean()/192<.88 and .12<y.mean()/144<.88 and mask[30:110,34:158].mean()>.012:
            return True
    return False


def catalog(inputs,dest):
    dest.mkdir(exist_ok=True,parents=True)
    records=[]
    tiles=[]
    page=0
    def flush():
        nonlocal page
        if not tiles:
            return
        tiles.extend([np.zeros_like(tiles[0])]*((-len(tiles))%4))
        grid=np.vstack([np.hstack(tiles[k:k+4]) for k in range(0,len(tiles),4)])
        page+=1
        (dest/f'brands-{page}.jpg').write_bytes(cv.imencode('.jpg',grid,[1,92])[1].tobytes())
        tiles.clear()
    for key,path in inputs:
        if KINDS.get(path.suffix.lower()) not in ('photo','video'):
            if path.suffix.lower() in ('.svg','.ai','.pdf','.psd','.eps','.otf','.ttf'):
                records.append(dict(source=key,status='查原始设计文件'))
            continue
        i=len(records)
        for t,x in samples(path):
            if x is None:
                continue
            h,w=x.shape[:2]
            z=min(274/w,175/h)
            tile=np.zeros((203,278,3),np.uint8)
            img=cv.resize(x,(max(1,int(w*z)),max(1,int(h*z))),interpolation=cv.INTER_AREA)
            l=(278-img.shape[1])//2
            tile[:img.shape[0],l:l+img.shape[1]]=img
            hint=bool(re.search('logo|brand|标志|标识|商标|片尾|字标',path.stem,re.I)) or candidate(x)
            cv.putText(tile,f'{len(records)+1}  {t:.2f}s'+('  *' if hint else ''),(5,195),0,.54,(130,245,188) if hint else (185,185,185),1,cv.LINE_AA)
            tiles.append(tile)
            records.append(dict(source=key,at=t,size=[w,h],candidate=hint))
            if len(tiles)==24:
                flush()
        if i==len(records):
            records.append(dict(source=key,status='解码不足，查原件'))
    flush()
    output(records,dest/'brand-index.json')
    return records


def reference(root,items):
    record=root/'brand.json'
    if not record.exists():
        return {'mode':'unknown'},None
    note=load(safe(root,'brand.json'))
    if note.get('mode') not in ('use','native','none','omit') or not note.get('evidence'):
        raise ValueError('品牌处理依据不完整')
    if note['mode']!='use':
        return note,None
    entry=next((x for x in items if x.get('id',x['file'])==note.get('source')),None)
    if not entry or entry['role']!='photo':
        raise ValueError('品牌参考须为本单已核实的图片或原片提取帧')
    file=safe(root,entry['file'])
    image=cv.imdecode(np.fromfile(file,np.uint8),cv.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError('无法读取标志原图')
    if image.ndim==3:
        image=image[:,:,3] if image.shape[2]==4 and np.ptp(image[:,:,3])>40 else image[:,:,:3].max(axis=2)
    h,w=image.shape
    x,y,W,H=note.get('crop',[0,0,w,h])
    if min(x,y)<0 or min(W,H)<6 or x+W>w or y+H>h:
        raise ValueError('标志参考选区越界')
    return note,image[y:y+H,x:x+W]


def locate(gray,ref):
    """同一形状不同大小的近似匹配。回报位置，不改画面。"""
    best=(0,None)
    H,W=gray.shape
    for f in (.075,.105,.15,.22,.32,.4,.45,.5,.55,.6,.65,.72,.8):
        w=round(W*f)
        h=round(w*ref.shape[0]/ref.shape[1])
        if h<5 or h>H or w<6:
            continue
        pattern=cv.resize(ref,(w,h),interpolation=cv.INTER_AREA)
        if pattern.std()<8:
            continue
        m=cv.matchTemplate(gray,pattern,cv.TM_CCOEFF_NORMED)
        low,high,p,q=cv.minMaxLoc(m)
        score=max(-low,high)
        if score>best[0]:
            x,y=p if -low>high else q
            if gray[y:y+h,x:x+w].std()>12:
                best=(score,[x,y,w,h])
    return best


def placement(found,n,mode,windows):
    alerts=[]
    if mode=='use' and (not found or any(not any(a<=t<=b for t,_,_ in found) for a,b in windows)):
        alerts.append('未匹配到指定原标，核对样式或取样')
    if found and len(found)>n*.42:
        alerts.append('标志长时间覆盖，请复核角标或常驻要求')
    if found and windows and any(not any(a-.15<=t<=b+.15 for a,b in windows) for t,_,_ in found):
        alerts.append('标志出现时段超出设计')
    if any(w>.58*192 for t,(x,y,w,h),score in found):
        alerts.append('大标占宽超过58%，核对遮挡与留白')
    return alerts

