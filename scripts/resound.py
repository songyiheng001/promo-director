"""只为 V5 工作台的 12 秒试剪重做声音，原视频流逐包复制。"""
import sys,subprocess as sp,json,argparse,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
from media import safe,digest,load,output
from finish import inspect
from studio import local,report
from soundtrack import mix

def stream_hash(f):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(f),'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-']).decode().strip()
def remix(root,d,cues=None,assets=None):
    start=time.perf_counter()
    q=load(safe(root,'qa.json'));timeline=load(safe(root,'timeline.json'))
    prior=safe(root,q['file'])
    if digest(prior)!=q['sha256']:raise ValueError('试剪与检查记录不符')
    if timeline['fps']!=24 or sum(e['frames'] for e in timeline['shots'])!=288:raise ValueError('仅支持 V5 标准短样')
    d.mkdir(parents=True,exist_ok=False);(d/'media').mkdir()
    new=local(assets,d/'media')
    if any(x['role'] not in ('effect','music','voice') for x in new):raise ValueError('换声只接受音轨')
    old=load(safe(root,'provided.json')) if (root/'provided.json').exists() else []
    tracks=[]
    for x in old:
        if x['role'] not in ('voice','music','effect'):continue
        if any(e['role']==x['role'] for e in new):continue
        f=safe(root,'media/'+x['file'])
        if digest(f)!=x['sha256'] or x['private'] is not False or x['permission'] not in ('internal','public'):raise ValueError('原音轨授权或指纹异常')
        imported='prior_'+f.name
        import shutil
        shutil.copyfile(f,d/'media'/imported);tracks.append(dict(x,file=imported))
    tracks.extend(new)
    if not tracks and not old and (root/'sound.json').exists():
        if any(item[0] in ('voice','music') for item in load(safe(root,'sound.json'))):raise ValueError('缺少分轨与授权清单')
    mix(d,timeline['theme'],timeline['shots'],[dict(x,path=safe(d/'media',x['file'])) for x in tracks],marks=load(cues) if cues else None,folder=root,prior=prior)
    out=d/'sample.mp4'
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(prior),'-i',str(d/'mix.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',str(out)],check=True)
    qa=inspect(out,timeline['size'])
    h=stream_hash(prior)
    if h!=stream_hash(out) or not qa['technical']:raise ValueError('视频指纹或音视频检查失败')
    qa.update(sha256=digest(out),file=out.name,seconds_elapsed=round(time.perf_counter()-start,2),needs_review=True,source_sha256=q['sha256'],video_stream=h)
    order=load(safe(root,'order.json'))
    source=load(safe(root,'sources.json'))
    source['assets']=[x for x in source.get('assets',[]) if x.get('role')!='fx']
    source.pop('soundLicense',None)
    source['sound']='本地合成拟音和素材清单中授权音轨。旧片已静音。'
    for name,data in [('order',order),('timeline',timeline),('provided',tracks),('qa',qa),('sources',source)]:
        output(data,d/(name+'.json'))
    report(d,out,qa,timeline['theme'],order,qa['seconds_elapsed'])
    print(d.name,qa['rms_db'],qa['peak_db'],qa['seconds'],h[:22])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','output','--cues','--assets'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    remix(a.source.resolve(),a.output.resolve(),a.cues,a.assets)

