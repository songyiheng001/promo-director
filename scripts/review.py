"""V6.3 离线检查。scan 只盘点指定原件，check 也支持外部剪辑和快听版。"""
import argparse
from pathlib import Path
import subprocess as sp
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cv2 as cv
import numpy as np
from media import safe,load,output,digest
from branding import catalog,reference,locate,placement
from continuity import sources,wording,screen_words,repeated_audio,repeated_frames


def audio(file):
    args=['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe','-i',str(file),
          '-map','0:a:0','-vn','-ar','4000','-ac','1','-f','f32le','-']
    return repeated_audio(np.frombuffer(sp.check_output(args),dtype='<f4'))


def inputs(root):
    return load(safe(root,'assets.json'))['items'] if (root/'assets.json').exists() else []


def pre(root,d,p):
    entries=inputs(root)
    mode,ref=reference(root,entries)
    notes=[]
    clips=sources(p.get('clips',[]),entries)
    voice=[x['sha256'] for x in entries if x['role']=='voice']
    speech=load(safe(root,'speech.json')) if (root/'speech.json').exists() else {}
    cues=speech.get('cues',p.get('speech',[]))
    if voice and not cues:
        notes.append('有人声但缺时间稿，不能判定语句是否重复')
    if voice and (speech.get('voice_sha256')!=voice):
        notes.append('人声与时间稿未绑定或版本不同')
    if any(b>p['duration']+.05 for a,b,s in cues):
        raise ValueError('时间稿超出样片时长')
    words=wording(cues)
    if words:
        notes.append('相邻口播可能重复')
    if clips['overlap']:
        notes.append('时间线复用相同源区间')
    if clips['returns']:
        notes.append('多次切回同一来源，核对人物和机位')
    if mode['mode']=='unknown':
        notes.append('缺品牌处理记录，核对原件，勿以排字充当原标')
    if mode['mode']=='use':
        windows=mode.get('windows',[])
        if not windows or any(not 0<=a<b<=p['duration'] for a,b in windows):
            raise ValueError('需给出有效标志时段')
        if sum(b-a for a,b in windows)>.42*p['duration']:
            notes.append('计划标志覆盖过久，核对商家要求')
    report=dict(brand=mode,shots=clips,word_repeats=words,cues=len(cues),
                voice_tracks=len(voice),flags=notes)
    output(report,d/'preflight.json')
    if notes:
        print('预检需复核',notes,words,clips['overlap'],clips['returns'])
    return report,ref


def video(file,ref):
    args=['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe','-i',str(file),
          '-an','-vf','fps=4,scale=192:-2','-pix_fmt','gray','-f','rawvideo','-']
    v=cv.VideoCapture(str(file))
    height=2*round(96*v.get(4)/max(1,v.get(3)))
    v.release()
    frames=[]
    found=[]
    args[args.index('fps=4,scale=192:-2')]=f'fps=4,scale=192:{height}'
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        while True:
            raw=proc.stdout.read(192*height)
            if not raw:
                break
            im=np.frombuffer(raw,np.uint8).reshape(height,192)
            if ref is not None:
                s,box=locate(im,ref)
                if s>=(.80 if box and box[2]<40 else .74):
                    found.append([(len(frames)+.5)/4,box,round(s,3)])
            frames.append(cv.resize(im,(24,32),interpolation=cv.INTER_AREA))
        if proc.wait()!=0 or not frames:
            raise ValueError('画面解码失败')
    return repeated_frames(frames),found,len(frames)


def inherited(root,clips,hits,ref):
    """区分原片角标与本次加标。只接受来源同帧、近似位置的匹配。"""
    if root is None or not clips or not hits:
        return [],hits
    items={x.get('id',x['file']):x for x in inputs(root)}
    native,added=[],[]
    for hit in hits:
        t,(x,y,w,h),score=hit
        target=added
        for key,start,end,offset in clips:
            if not (start<=t<end and w<48 and key in items):
                continue
            cap=cv.VideoCapture(str(safe(root,items[key]['file'])))
            try:
                cap.set(1,round((t-start+offset)*cap.get(5)))
                ok,img=cap.read()
                if not ok:
                    continue
                H,W=img.shape[:2]
                small=cv.resize(cv.cvtColor(img,cv.COLOR_BGR2GRAY),(192,round(H*192/W)),interpolation=cv.INTER_AREA)
                s,b=locate(small,ref)
                matched=b and s>=.73 and abs(b[0]-x)<12 and abs(b[1]-y)<14 and abs(b[2]-w)<12
                if not matched:
                    # 缩略图会丢掉细字。回原分辨率，在同一位置附近核对。
                    z=W/192
                    patch=img[max(0,int((y-14)*z)):int((y+h+14)*z),
                              max(0,int((x-12)*z)):int((x+w+12)*z)]
                    if patch.size:
                        area=cv.cvtColor(patch,cv.COLOR_BGR2GRAY)
                        for width in range(max(8,int(.8*w*z)),int(1.15*w*z)):
                            height=round(width*ref.shape[0]/ref.shape[1])
                            if not 4<=height<=area.shape[0] or width>area.shape[1]:
                                continue
                            template=cv.resize(ref,(width,height),interpolation=cv.INTER_AREA)
                            if template.std()>8 and cv.matchTemplate(area,template,cv.TM_CCOEFF_NORMED).max()>=.79:
                                matched=True
                                break
                if matched:
                    target=native
                    break
            finally:
                cap.release()
        target.append(hit)
    return native,added


def finish(file,d,report,ref,root=None,clips=None):
    replay,found,n=video(file,ref)
    mode=report['brand']
    notes=report['flags'].copy()
    native,found=inherited(root,clips,found,ref)
    notes.extend(placement(found,n,mode['mode'],mode.get('windows',[])))
    if replay:
        notes.append('运动画面疑似重播，复核对应片段')
    echoes=audio(file)
    if echoes:
        notes.append('混音有重复波形，区分音乐、口播和刻意复现')
    result=dict(**report,sha256=digest(file),native_hits=native,logo_hits=found,video_repeats=replay,audio_repeats=echoes,
                checks=notes,status='需处理或说明' if notes else '未命中规则，仍须实看听')
    output(result,d/'review.json')
    print(file.name,result['status'],notes)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='action',required=True)
    scan=sub.add_parser('scan')
    scan.add_argument('dest',type=Path)
    scan.add_argument('files',nargs='+',type=Path)
    check=sub.add_parser('check')
    check.add_argument('file',type=Path)
    check.add_argument('dest',type=Path)
    check.add_argument('--job',type=Path)
    check.add_argument('--plan',type=Path)
    a=cli.parse_args()
    a.dest.mkdir(parents=True,exist_ok=False)
    if a.action=='scan':
        if any(not f.is_file() or f.is_symlink() for f in a.files):
            raise ValueError('仅传入已授权的本地文件')
        catalog([(f.name,f.resolve()) for f in a.files],a.dest)
    else:
        if bool(a.job)!=bool(a.plan):
            cli.error('--job 和 --plan 一起使用')
        if a.job:
            for e in inputs(a.job):
                if digest(safe(a.job,e['file']))!=e['sha256']:
                    raise ValueError('原件变化，重新盘点')
            report,ref=pre(a.job,a.dest,load(a.plan))
        else:
            report,ref=dict(brand={'mode':'unknown'},flags=['仅核对波形及画面，未核对时间稿和品牌依据']),None
        finish(a.file.resolve(strict=True),a.dest,report,ref,a.job,load(a.plan).get("clips") if a.job else None)

