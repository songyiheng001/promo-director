import unittest,sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from film import check_plan
from study import compare
from scout import collect
from mixer import mixdown
class TestFilm(unittest.TestCase):
    def setUp(self):
        self.p=dict(width=720,height=1280,duration=7.5,shots=[dict(at=0,camera='hold',action='prove')],marks=dict(see=2),beds=[[0,7.5,'room',-36]],events=[['see','shutter',-16,.28,0]],**{k:'test' for k in ['evidence','audience','goal','motif','limits','reference','proof']})
    def test_mark(self):self.assertEqual(check_plan(self.p,'test')['events'][0][0],48)
    def test_anchor(self):
        with tempfile.TemporaryDirectory() as p:
            mixdown(Path(p),check_plan(self.p,'test'),7.5,[],'x')
            x=json.loads((Path(p)/'sync.json').read_text('utf8'))[0]
            self.assertAlmostEqual(x['start_sample']+x['lead_ms']*48,96000)
    def test_fact(self):
        with self.assertRaises(ValueError):check_plan(self.p,'other')
    def test_cut(self):
        self.p['shots']*=2
        with self.assertRaises(ValueError):check_plan(self.p,'test')
    def test_duplicates(self):
        a=dict(cuts=[.2,.5],fx=['key'],camera=['pan'],motif='one',fingerprints=['0000'],audio_db_100ms=[3,10])
        self.assertEqual(len(compare(a,a)),6)
    def test_private(self):
        with self.assertRaises(ValueError):collect('商家电话 123',[])
    def test_stop(self):
        class R:
            @staticmethod
            def get(*args,**kwargs):return type('T',(),dict(status_code=429))()
        self.assertEqual(collect('road',['commons','openverse'],R)['requests'],[['commons',429]])
if __name__=='__main__':unittest.main()
