"""仅用固定公开分类词，不发送用户正文。少量定向取材，私有缓存不进发行包。"""
from pathlib import Path
from urllib.parse import urlparse,urljoin
from datetime import datetime,timezone
import re,hashlib,json,concurrent.futures as cf
import requests
from bs4 import BeautifulSoup

BASE='https://mixkit.co'
def redirect_category(src,dst):
    full=urljoin(src,dst)
    if not dst or not re.fullmatch(r'https://mixkit[.]co/free-stock-video/[a-z0-9-]+/?',full):
        raise ValueError('非站内公开分类跳转')
    return full

def exclude(words):
    return bool(words.intersection({'smoking','cigarette','cigarettes','cigar','tobacco','vape','pistol','gun','blood','violent','nude','nudity','drugs','lingerie','bikini','underwear'}))

def request(url,limit=2300000,hops=0):
    u=urlparse(url)
    if u.scheme!='https' or u.netloc not in ('mixkit.co','assets.mixkit.co') or '..' in u.path:
        raise ValueError('非允许的公开来源')
    with requests.get(url,timeout=(8,24),stream=True,allow_redirects=False) as r:
        if r.status_code in (301,302,307,308) and hops<2 and re.fullmatch(r'https://mixkit[.]co/free-stock-video/[a-z0-9-]+/?',url):
            dest=redirect_category(url,r.headers.get('Location',''))
            r.close()
            return request(dest,limit,hops+1)
        if r.status_code!=200:raise ValueError(str(r.status_code))
        b=bytearray()
        for part in r.iter_content(65536):
            b.extend(part)
            if len(b)>limit:raise ValueError('超过单件限额')
        return bytes(b)
def soup(url):return BeautifulSoup(request(url),'html.parser')
def log_error(e):
    return str(e)[:130] if isinstance(e,ValueError) else type(e).__name__
def license_check(kind):
    url=BASE+'/license/modal/'+kind+'/'
    text=soup(url).get_text(' ',strip=True)
    if 'commercial and non-commercial' not in text or 'free' not in text.lower():raise ValueError('许可页变化，请手动核权')
    return url
def fetch_video(url,folder):
    i=url.rstrip('/').split('-')[-1]
    raw=request(url).decode('utf8')
    if not re.search(r'data-license="videoFree"',raw) or 'data-license="videoRestricted"' in raw:raise ValueError('无明确免费商用标志')
    ids=re.findall('https://assets.mixkit.co/videos/'+i+'/'+i+r'-(?:720|1080)\.mp4',raw)
    if not ids:raise ValueError('页面无公开高清文件')
    link=next((x for x in ids if '720.mp4' in x),ids[0])
    data=request(link,64000000)
    if b'ftyp' not in data[:32]:raise ValueError('文件不符')
    fn='clip'+i+'.mp4'
    (folder/fn).write_bytes(data)
    return dict(file=fn,page=url,source=link,sha256=hashlib.sha256(data).hexdigest(),role='stock')
def gather(folder,recipe,video=True):
    folder.mkdir(parents=True,exist_ok=True)
    meta=dict(created=datetime.now(timezone.utc).isoformat(),assets=[],skipped=[],candidates=[])
    def note(x):
        if isinstance(x,dict):meta['assets'].append(x)
        else:meta['skipped'].append(x)
    def safe(f,x):
        try:return f(x,folder)
        except Exception as exc:return str(x)+' '+log_error(exc)
    if video:
        meta['videoLicense']=license_check('videoFree')
        seen=set();terms=recipe['terms']
        for cat in recipe['cats'][:3]:
            try:doc=soup(BASE+'/free-stock-video/'+cat+'/')
            except Exception as e:note(cat+' '+log_error(e));continue
            for a in doc.select('a[href]'):
                p=a['href'].removeprefix(BASE)
                if not re.fullmatch(r'/free-stock-video/[a-z0-9-]+-\d+/',p) or p in seen:continue
                seen.add(p)
                words=set(p.split('/')[2].split('-'))
                if exclude(words) or words.intersection({'animated','animation','cartoon','naked','sexy','logo','3d','vertical','timelapse','child','children','kids','baby','gun'}):continue
                if recipe['name']=='能源' and cat.startswith('solar') and not words.intersection({'solar','panels','photovoltaic'}):continue
                count=sum(1 for w in terms if w in words)
                if count:meta['candidates'].append((count,BASE+p))
            if len(meta['candidates'])>=7 and recipe['look']!='steel' and recipe['name']!='商务住宿':break
        ranked=sorted(meta['candidates'],key=lambda t:-t[0])
        # 先选同题材、不同动作的镜头。最多下载四个合格片段。
        ordered=[];covered=set()
        while ranked and len(ordered)<(22 if recipe["look"]=="steel" else 14):
            def priority(t):
                parts=set(t[1].split('-')); bonus=0
                if recipe['name']=='商务住宿':
                    target=['meeting conference discussion','room hotel bed','business meeting','hotel room'][len(ordered)%4].split()
                    bonus=5*bool(parts.intersection(target))
                return t[0]+1.25*len(parts.intersection(terms)-covered)+bonus
            s,url=max(ranked,key=priority)
            covered.update(url.split('-'));ordered.append(url);ranked.remove((s,url))
        with cf.ThreadPoolExecutor(3) as pool:
            while ordered and len(meta['assets'])<4:
                k=4-len(meta['assets'])
                for result in pool.map(lambda u:safe(fetch_video,u),ordered[:k]):note(result)
                ordered=ordered[k:]
    meta['sound']='本地生成环境和物件拟音，不请求外站音效'
    (folder.parent/'sources.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),'utf8')
    return meta['assets']

