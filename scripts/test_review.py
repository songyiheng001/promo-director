import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from continuity import wording,screen_words,repeated_audio,repeated_frames,sources
from branding import candidate,locate,placement,reference
from review import pre
import numpy as np
import cv2 as cv
import json
class CheckEditing(unittest.TestCase):
    def test_join(self):
        self.assertEqual(wording([(0,1,'外面有火炉。'),(1,2,'我们的火炉上面呢')])[0]['word'],'火炉')
        self.assertEqual(wording([(0,1,'橘子橘子橘子')])[0]['word'],'橘子')
        self.assertFalse(wording([(0,1,'在门店里用餐'),(1,2,'只要从门店里经过')]))
        self.assertFalse(wording([(0,1,'外面有火炉'),(3,4,'火炉')]))
    def test_dynamic_labels(self):
        rows=[[i,380,'示例店'] for i in range(60)]
        rows+=[[i,900,'有火炉' if i<30 else '我们的火炉上面呢'] for i in range(60)]
        self.assertEqual(screen_words(rows),[dict(at=1.25,word='火炉',context='有火炉 / 我们的火炉上面呢')])
    def test_replay(self):
        rng=np.random.default_rng(24)
        x=rng.normal(0,.1,12600)
        tail=x*.65+rng.normal(0,.009,len(x))
        self.assertEqual(repeated_audio(np.r_[x,tail])[0]['at'],[0,3.15])
        self.assertFalse(repeated_audio(np.zeros(25000)))
        self.assertFalse(repeated_audio(rng.normal(0,.1,30000)))
    def test_pixels(self):
        x=np.random.default_rng(6).integers(0,255,(12,32,24),dtype=np.uint8)
        self.assertTrue(repeated_frames(np.vstack([x,x])))
        self.assertFalse(repeated_frames(np.stack([x[0]]*25)))
    def test_recut(self):
        items=[dict(file=k,origin='same',source_start=t) for k,t in [('a',4),('b',5)]]
        self.assertEqual(sources([['a',0,2,0],['b',3,6,0]],items)['overlap'][0]['overlap'],1)
        cues=[['a',0,1,0],['x',1,2,0],['a',2,3,2],['a',3,4,3]]
        self.assertEqual(len(sources(cues,items)['returns']),1)
        self.assertFalse(sources(cues,items)['overlap'])
    def test_mark(self):
        g=np.zeros((342,192),np.uint8)
        cv.putText(g,'TEST',(58,173),0,.92,255,2)
        self.assertTrue(candidate(cv.cvtColor(g,cv.COLOR_GRAY2BGR)))
        self.assertGreater(locate(g,g[145:182,58:135])[0],.94)
        self.assertFalse(placement([[4,[50,100,77,32],.98]],25,'use',[[3,5]]))
        self.assertTrue(placement([[1,[50,100,77,32],.98]],25,'use',[[3,5]]))
        self.assertTrue(placement([],25,'use',[[3,5]]))
        self.assertFalse(placement([],25,'none',[]))
    def test_no_fabrication(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            (p/'assets.json').write_text(json.dumps(dict(items=[dict(file='v.wav',role='voice',sha256='a')])))
            r,_=pre(p,p,{'duration':3})
            self.assertGreaterEqual(len(r['flags']),2)
            (p/'brand.json').write_text(json.dumps(dict(mode='use',source='fake',evidence='mock')))
            with self.assertRaises(ValueError):reference(p,[])
if __name__=='__main__':unittest.main()
