"""V6.3 · 为单独的商家委托执行宿主助手编写的项目。仅本地，24fps。"""
from pathlib import Path
import sys,os,base64,argparse,subprocess as sp,json,shutil,re,math
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import review
from media import load,output,safe,digest
from intake import intake
from studio import local
import cv2,numpy as np
from finish import video_file,inspect
from study import features,signature,compare
from spot import validate
from mixer import mixdown
from music import decide,encode_check,default_library
from score import match,conform
def check_plan(p,brief):
    n=p['duration']*24
    if not 96<=n<=7200 or int(n)!=n:raise ValueError('样片长度 4–300 秒，须对齐整帧')
    if (p['width'],p['height']) not in ((1280,720),(720,1280),(1080,1080),(1920,1080),(1080,1920)):raise ValueError('画幅无效')
    if not p['evidence'].strip() or p['evidence'] not in brief:raise ValueError('需求依据应来自原话')
    for k in ['audience','goal','motif','limits','reference','proof']:
        if not str(p.get(k,'')).strip():raise ValueError('未写明 '+k)
    times=[x['at'] for x in p['shots']]
    if not times or times[0]!=0 or times!=sorted(set(times)) or times[-1]>=p['duration']:raise ValueError('分镜起点或顺序不正确')
    if any(not s.get('camera') or not s.get('action') for s in p['shots']):raise ValueError('缺少镜头任务')
    if any(b-a<.12 for a,b in zip(times,times[1:]+[p['duration']])):raise ValueError('镜头过短')
    marks=p.get('marks',{})
    def fr(x):return round((marks[x] if isinstance(x,str) else x)*24)
    for value in marks.values():
        if not 0<=value<p['duration']:raise ValueError('时间标记越界')
    cues=dict(beds=[[fr(a),fr(b),k,g] for a,b,k,g in p['beds']],events=[[fr(a),k,g,d,pan] for a,k,g,d,pan in p['events']],align='peak',duck_music=True)
    return validate(cues,int(n))
def verify_files(root):
    txt=safe(root,'request.txt').read_text('utf-8-sig').strip()
    if not txt:raise ValueError('没有原话')
    return txt,intake(txt)
def encode(file):
    return base64.b64encode(file).decode('ascii')
def prep_media(items,d):
    stills={};videos={}
    for x in items:
        key=x.get('id',x['file']);path=safe(d/'media',x['file'])
        if x['role']=='photo':
            from finish import read_image
            img=read_image(path)
            if max(img.shape)>4000:img=cv2.resize(img,None,fx=4000/max(img.shape),fy=4000/max(img.shape))
            stills[key]=encode(cv2.imencode('.jpg',img,[1,96])[1])
        if x['role'] in ('stock','action','screen'):
            videos[key]=video_file(path)
    return stills,videos
def renderer(page,p,videos,frames,path,sheet):
    w,h=p['width'],p['height']
    cmd=['ffmpeg','-nostdin','-v','error','-n','-f','image2pipe','-vcodec','mjpeg','-r','24','-i','-','-i',str(path/'mix.wav'),'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709,format=yuv420p','-threads','3','-c:v','libx264','-preset','veryfast','-crf','16','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','224k','-movflags','+faststart',str(path/'sample.mp4')]
    out=None if sheet else sp.Popen(cmd,stdin=sp.PIPE)
    mini=[]
    try:
        for n in frames:
            feed={}
            for k,a,b,offset in p.get('clips',[]):
                if not a<=n/24<b:continue
                v=videos[k];target=round((n/24-a+offset)*v.get(5))
                if target<0 or target>=v.get(7):raise ValueError('视频片段不足')
                if int(v.get(1))!=target:v.set(1,target)
                ok,frame=v.read()
                if not ok:raise ValueError('视频读取失败')
                feed[k]=encode(cv2.imencode('.jpg',frame,[1,95])[1])
            image=base64.b64decode(page.evaluate('([n,feed])=>render(n,feed)',[int(n),feed]))
            if sheet:
                x=cv2.imdecode(np.frombuffer(image,'uint8'),1)
                mini.append(cv2.resize(x,(360,round(h*360/w)),interpolation=cv2.INTER_AREA))
            else:out.stdin.write(image)
    finally:
        for v in videos.values():v.release()
        if out:out.stdin.close();rc=out.wait()
    if sheet:
        m=np.vstack([np.hstack(mini[i:i+3]) for i in range(0,12,3)])
        (path/'keyframes.jpg').write_bytes(cv2.imencode('.jpg',m,[1,90])[1].tobytes())
    elif rc:raise ValueError('编码失败')
def soundtrack(a,root,d,p,brief,items,cues):
    audio=[dict(x,path=safe(d/'media',x['file'])) for x in items if x['role'] in ('voice','music','effect')]
    for x in audio:x.pop('auto_score',None)
    if audio and not a.tracks:raise ValueError('复核导入音轨用途后用 --tracks')
    library=default_library(root,a.library,a.tracks)
    if (root/'score.json').exists() and not (a.action=='rescore' and a.replace_music):
        if a.track_id:raise ValueError('已锁定音乐规划，换曲时用 rescore --replace-music')
        report,choice=match(root,library,p,audio,a.music,a.tracks,a.replace_music)
    else:
        report,choice=decide(brief,{k:v for k,v in p.items() if k!='bounds'},audio,library,a.music,a.tracks,a.replace_music,a.track_id)
    if report['state'] in ('selected','off'):
        audio=[x for x in audio if x['role']!='music']
    if choice:
        if digest(choice['path'])!=choice['sha256']:raise ValueError('曲目发生变化')
        audio.append(choice)
    output(report,d/'music.json')
    ref=mixdown(d,cues,p['duration'],audio,p['motif']+digest(root/'request.txt'))
    if report['state'] in ('selected','locked') and ref is None:raise ValueError('音乐未入混音')
    print('配乐',report['state'],report.get('selected',{}).get('title',''),report['alerts'])
    return report,ref

def remux(a,root,d,brief,items,code):
    if not a.base:raise ValueError('换配乐请指定 --base 原渲染目录')
    old=a.base.resolve()
    qa=load(safe(old,'qa.json'))
    src=safe(old,'sample.mp4')
    if (not qa['technical'] or digest(src)!=qa['sha256'] or digest(code)!=qa['plan_sha256']
        or digest(root/'request.txt')!=qa['request_sha256'] or items!=load(safe(old,'provided.json'))):
        raise ValueError('原片、项目或素材与渲染记录不匹配，请重新渲染')
    p=load(safe(old,'plan.json'))
    review.pre(root,d,p)
    cues=check_plan(p,brief)
    output(p,d/'plan.json')
    report,ref=soundtrack(a,root,d,p,brief,items,cues)
    f=d/'sample.mp4'
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(src),'-i',str(d/'mix.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(f)],check=True)
    def video_hash(file):
        return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(file),'-map','0:v:0','-c','copy','-f','hash','-']).decode().strip()
    if video_hash(src)!=video_hash(f):raise ValueError('视频流发生变化')
    return p,report,ref

def run(a):
    from playwright.sync_api import sync_playwright
    root=a.project.resolve();d=a.dest.resolve()
    brief,order=verify_files(root)
    if order['service'] in ('plan','raw'):raise ValueError('请核对委托，文案和原始素材单不扩做')
    if not a.concept:raise ValueError('样片需要概念演示范围 --concept')
    if a.action!='rescore' and not a.browser:raise ValueError('缺少本机浏览器路径')
    if d.exists():raise ValueError('不能覆盖已有目录')
    d.mkdir(parents=True);(d/'media').mkdir()
    manifest=root/'assets.json'
    items=local(manifest,d/'media') if manifest.is_file() else []
    output(items,d/'provided.json')
    output(order,d/'order.json')
    code=safe(root,'film.js')
    review.catalog([(e.get('id',e['file']),safe(root,e['file'])) for e in review.inputs(root)
                    if e['role'] in ('photo','action','screen','stock')],d)
    if a.action=='rescore':
        p,report,ref=remux(a,root,d,brief,items,code)
        return finish_job(a,d,p,root,code,report,ref)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(Path(a.browser).resolve()),headless=True,args=['--disable-background-networking','--mute-audio','--disable-gpu'])
        page=browser.new_page(offline=True);page.set_default_timeout(15000)
        page.set_content("""<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src data:;style-src 'unsafe-inline';script-src 'unsafe-inline'"><canvas id="cv"></canvas>""")
        errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
        for path in (HERE.parent/'assets/stage.js',code):page.add_script_tag(content=path.read_text('utf8'))
        if errors:raise ValueError(errors[0])
        p=page.evaluate('JSON.parse(JSON.stringify(globalThis.film))')
        if (root/'score.json').exists():
            p=conform(p,load(safe(root,'score.json')))
            page.evaluate('data=>Object.assign(globalThis.film,data)',p)
        cues=check_plan(p,brief);n=int(24*p['duration'])
        output(p,d/'plan.json')
        review.pre(root,d,p)
        report,ref=soundtrack(a,root,d,p,brief,items,cues)
        media,vid=prep_media(items,d)
        page.evaluate("""async data=>{
          const cv=document.getElementById('cv');cv.width=film.width;cv.height=film.height;
          const c=cv.getContext('2d',{alpha:false}),images={};
          const fill=c.fillText.bind(c);
          globalThis.drawn=[];let index=0;
          c.fillText=(text,x,y,...rest)=>{
            if(c.globalAlpha>.5&&String(text).length>1)
              drawn.push([index,Math.round(c.getTransform().transformPoint({x,y}).y),String(text)]);
            return fill(text,x,y,...rest)
          };
          async function load(m){for(let [k,v] of Object.entries(m)){let im=new Image();im.src='data:image/jpeg;base64,'+v;await im.decode();images[k]=im}}
          await load(data);
          globalThis.render=async (n,feed)=>{index=n;await load(feed);directorFrame(c,film,n,images);return cv.toDataURL('image/jpeg',.965).split(',')[1]}
        }""",media)
        sheet=a.action=='proof'
        renderer(page,p,vid,np.linspace(6,n-7,12).astype(int) if sheet else range(n),d,sheet)
        if not sheet:
            output(review.screen_words(page.evaluate('drawn')),d/'screen-repeats.json')
        browser.close()
    if sheet:
        loops=review.audio(d/'mix.wav')
        output(loops,d/'mix-repeats.json')
        print('静帧与混音',d,'混音复用',loops)
        return
    return finish_job(a,d,p,root,code,report,ref)

def finish_job(a,d,p,root,code,report,ref):
    n=int(p['duration']*24)
    f=d/'sample.mp4';qa=inspect(f,(p['width'],p['height']),n)
    m=features(f,d);sig=signature(p,m);alerts=list(report['alerts'])
    qa.update(music=report['state'],video_copy=a.action=='rescore')
    if ref is not None:
        qa['music_projection']=encode_check(f,ref)
        qa['music_sha256']=report['selected']['sha256'] if 'selected' in report else '+'.join(x['sha256'] for x in load(d/'provided.json') if x['role']=='music')
        sig['music_sha256']=qa['music_sha256']
    for ref in a.compare or []:
        prior=load(ref)
        issues=compare(sig,prior)
        if sig.get('music_sha256') and prior.get('music_sha256')==sig['music_sha256']:alerts.append(['同曲复用',ref.parent.name])
        if issues:alerts.append([ref.parent.name,issues])
    if m['longest_hold']>2:alerts.append(['停留',m['longest_hold']])
    if qa['dark_frames']>n*.25:alerts.append(['暗帧',qa['dark_frames']])
    audit=load(d/'preflight.json')
    record=(a.base if a.action=='rescore' else d)/'screen-repeats.json'
    if record.is_file():
        audit['screen_repeats']=load(safe(record.parent,record.name))
        if a.action=='rescore':output(audit['screen_repeats'],d/'screen-repeats.json')
        if audit['screen_repeats']:audit['flags'].append('屏幕相邻文字复述，回听对应口播')
    check=review.finish(f,d,audit,review.reference(root,review.inputs(root))[1],root,p.get('clips'))
    alerts.extend([['同片检查',x] for x in check['checks']])
    qa.update(editorial=check['status'],review_file='review.json')
    qa.update(file=f.name,sha256=digest(f),plan_sha256=digest(code),request_sha256=digest(root/'request.txt'),alerts=alerts,needs_review=True)
    for k,x in [('metrics',m),('signature',sig),('qa',qa)]:output(x,d/(k+'.json'))
    print(qa['technical'],qa['seconds'],qa['rms_db'],qa['peak_db'],alerts)
    if not qa['technical']:raise ValueError('技术检查未通过')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=['new','proof','render','rescore']);a.add_argument('project',type=Path);a.add_argument('dest',type=Path);a.add_argument('--browser',default=os.environ.get('PROMO_BROWSER'));a.add_argument('--concept',action='store_true');a.add_argument('--tracks',action='store_true');a.add_argument('--compare',nargs='+',type=Path)
    a.add_argument('--library',type=Path)
    a.add_argument('--base',type=Path)
    a.add_argument('--music',choices=['auto','required','off'],default='auto')
    a.add_argument('--replace-music',action='store_true')
    a.add_argument('--track-id',help='在已核准的曲库内指定试听条目')
    args=a.parse_args()
    if args.action=='new':
        txt=args.project.read_text('utf-8-sig').strip()
        if not txt:raise ValueError('需求为空')
        args.dest.mkdir(parents=True,exist_ok=False);(args.dest/'request.txt').write_text(txt,'utf8')
        output(intake(txt),args.dest/'order.json')
        print('原话已保留。由助手按 references/film.md 创作本期 film.js')
    else:run(args)

