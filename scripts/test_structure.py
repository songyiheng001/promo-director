import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import conform
from film import check_plan
class Structure(unittest.TestCase):
    def setUp(self):
        self.r={'selected':{'duration':75,'moves':[[3,3.125],[6,5.875],[14,14.125]]}}
        self.p=dict(duration=75,shots=[{'at':a,'camera':'push','action':'look','elastic':a!=14} for a in [0,3,6,14]],marks={'touch':6},events=[],beds=[[0,75,'studio',-44]],width=720,height=1280,**{k:'test' for k in ('evidence','audience','goal','motif','limits','reference','proof')})
    def test_long(self):
        check_plan(self.p,'test')
        self.p['duration']=301
        with self.assertRaises(ValueError):check_plan(self.p,'test')
    def test_anchors(self):
        self.assertEqual(conform(self.p,self.r)['musicCuts'],[[3,3.125]])
        self.assertEqual(self.p['shots'][1]['at'],3)
    def test_no_handles(self):
        self.p['clips']=[['l',0,3,0],['r',3,6,0]]
        self.assertFalse(conform(self.p,self.r)['musicCuts'])
        self.p['shots'][1]['preRoll']=.15
        self.assertEqual(conform(self.p,self.r)['clips'][0][2],3.125)
    def test_fixed(self):
        self.p['duration']=74
        with self.assertRaises(ValueError):conform(self.p,self.r)
if __name__=='__main__':unittest.main()
