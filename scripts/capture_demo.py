from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
import json
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=sys.argv[1],headless=True,args=['--mute-audio','--disable-background-networking','--disable-gpu'])
 p=b.new_page(viewport={'width':1080,'height':690},device_scale_factor=1.5,offline=True)
 p.goto(Path(__file__).with_name('demo.html').resolve().as_uri());p.set_default_timeout(3500)
 out=[]
 for i in range(3):
  btn=p.locator('#act')
  if i:btn.click()
  ids=p.locator('tbody td:nth-child(2)').all_text_contents()
  state=dict(ids=ids,dups=p.locator('tr.dup').count(),pos=btn.bounding_box())
  print(state);out.append(state)
  p.screenshot(path='state'+str(i)+'.png')
 assert out[1]['dups']==3 and len(out[0]['ids'])==8 and len(ids)==5 and ids==list(dict.fromkeys(out[0]['ids']))
 Path('session.json').write_text(json.dumps(out),'utf8');b.close()
