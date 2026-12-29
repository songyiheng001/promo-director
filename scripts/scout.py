"""查找图片或无声视频候选，仅返回来源线索。第三方内容必须另行核对。"""
import argparse,sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from media import output
import requests
def collect(term,providers,session=requests):
    if not re.fullmatch(r'[a-z][a-z -]{1,46}',term):raise ValueError('只接受公开的英文物件、场景词，不传原文')
    rows=[];log=[]
    for name in providers:
        if name=='openverse':
            url='https://api.openverse.org/v1/images/';params=dict(q=term,license='cc0,pdm',page_size=6)
        elif name=='commons':
            url='https://commons.wikimedia.org/w/api.php';params=dict(action='query',generator='search',gsrsearch=term+' filetype:bitmap',gsrnamespace=6,gsrlimit=8,prop='imageinfo',iiprop='extmetadata|url',format='json')
        else:raise ValueError('未知来源')
        try:
            r=session.get(url,params=params,headers={'User-Agent':'PromoDirector/6.0 (local stock media research; contact via user)'},timeout=14,allow_redirects=False)
            log.append([name,r.status_code])
            if r.status_code in (401,403,429):break
            if r.status_code!=200:continue
            j=r.json()
            if name=='openverse':
                for x in j.get('results',[]):
                    if x.get('license') in ('cc0','pdm'):rows.append(dict(provider=name,title=x.get('title'),page=x.get('foreign_landing_url'),url=x.get('url'),license=x.get('license')))
            else:
                for x in j.get('query',{}).get('pages',{}).values():
                    for m in x.get('imageinfo',[]):
                        lic=m.get('extmetadata',{}).get('LicenseShortName',{}).get('value','')
                        if lic.lower() in ('public domain','cc0','cc0 1.0'):rows.append(dict(provider=name,title=x.get('title'),page=m.get('descriptionurl'),url=m.get('url'),license=lic))
        except (requests.RequestException,ValueError) as e:log.append([name,type(e).__name__])
    return dict(requests=log,unverified=rows,note='仅为候选，未下载。逐条审看原页、用途和权利。无可用项则使用有权原件或另行设计原创图示。')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('term');a.add_argument('file',type=Path)
    a.add_argument('--sources',nargs='+',choices=['openverse','commons'],required=True)
    p=a.parse_args();output(collect(p.term,p.sources),p.file)

