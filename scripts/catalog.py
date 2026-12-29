"""离线整理公开目录元数据。不会下载音乐或把曲目写进已授权的本机库。"""
import re,json,csv,sys,hashlib,argparse
from pathlib import Path
from collections import Counter

def rows(root):
    def read(name):return json.loads((root/name).read_text('utf-8-sig'))
    for r in read('audio.json')['tracks']:
        t=r['tags'];q=r['licence']
        if t.get('excluded'):continue
        meta=r['analysis']['summary']
        tags=' '.join(str(x) for key in ('styles','character','scenes','moods','instruments','shape') for x in ([t.get(key)] if isinstance(t.get(key),str) else t.get(key) or []))
        yield ['AudioScape',r['title'],r['artist'],round(r['duration'],2),q['licence'],tags,q['source'],meta.get('tempo'),r['remote'].get('sha256'),q.get('evidenceURL'),t.get('vocal')]
    for r in read('brief.json')['items']:
        if r['kind']!='music':continue
        yield ['BriefRoute',r['title'],r['creator'],r['durationSeconds'],r['license'],r['tags'],r['sourceUrl'],None,r['sha256'],r['proof'],None]
    with (root/'vision.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            yield ['VisionAI',r['title'],r['artist'],int(r['durationMs'])/1000,r['license'],r['category']+' '+r['moods'].replace('|',' '),r['sourceUrl'],r['bpm'] or None,r['audioSha256'],None,None]

def build(root,dest):
    src=list(rows(root))
    unique={}
    for r in src:
        key=r[8] or str(r[:3])
        if key in unique and r[4]!=unique[key][4]:unique[key][4]='REVIEW'
        else:unique.setdefault(key,r)
    result=list(unique.values())
    data=dict(columns='source title artist seconds licence tags source_page bpm sha256 evidence vocal'.split(),items=result)
    dest.mkdir(exist_ok=True)
    for name,obj in [('index.json',data),('stats.json',dict(input=len(src),kept=len(result),licenses=Counter(r[4] for r in result),sources=Counter(r[0] for r in result),checksums={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (root/'audio.json',root/'brief.json',root/'vision.csv')}))]:
        with (dest/name).open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False)
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',type=Path);a.add_argument('dest',type=Path)
    b=a.parse_args();print(len(build(b.root,b.dest)))

