"""使用本地噪声夹具验证选曲与封装检查，不依赖用户曲库。"""
from pathlib import Path
import tempfile,unittest,sys,json
import numpy as np
from scipy.io import wavfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from music import decide,profile,encode_check
from mixer import mixdown
from media import digest

class Music(unittest.TestCase):
    def setUp(self):
        self.p={'duration':4,'shots':[{'at':0},{'at':2}]}
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.lib=self.root/'library.json'
        self.asset=self.root/'source.wav'
        wavfile.write(str(self.asset),48000,np.random.default_rng(150).normal(0,.08,48000*6).astype('f'))
        self.item=dict(title='test',file=self.asset.name,private=False,permission='internal',use='内部试验',basis='噪声夹具',instrumental=True,bpm=104,tags=['warm','light'],sha256=digest(self.asset))
        self.lock=[{'role':'music'}]
    def pick(self,**kwargs):
        self.lib.write_text(json.dumps(dict(items=[dict(self.item,**kwargs)])),'utf8')
        return decide('餐厅',self.p,[],self.lib,allow=True)
    def test_intent(self):
        for text in ['不用配乐','不要背景音乐','只留原声','无BGM','只做拟音','no music']:
            self.assertEqual(decide(text,self.p,[])[0]['state'],'off')
        with self.assertRaises(ValueError):decide('不要BGM',self.p,[],mode='required')
    def test_lock(self):
        self.assertEqual(decide('保留原曲',self.p,self.lock,replace=True)[0]['state'],'locked')
        self.assertEqual(decide('演出',self.p,self.lock)[0]['state'],'locked')
        with self.assertRaises(ValueError):decide('保留原曲',self.p,[])
        with self.assertRaises(ValueError):decide('演出',self.p,self.lock,replace=True)
    def test_missing(self):
        self.assertEqual(decide('到店',self.p,[])[0]['state'],'missing')
        with self.assertRaises(ValueError):decide('必须有音乐',self.p,[])
        with self.assertRaises(ValueError):decide('到店',self.p,[],self.lib)
    def test_exclusions(self):
        for x in [dict(private=True),dict(permission='unknown'),dict(basis=''),dict(file='../bad.wav'),dict(instrumental=False),dict(sha256='bad'),dict(tags=None)]:
            self.assertEqual(self.pick(**x)[0]['state'],'missing')
        self.p['duration']=9
        self.assertEqual(self.pick()[0]['state'],'missing')
    def test_instrument(self):
        self.pick()
        self.assertTrue(decide('古筝',self.p,[],self.lib,allow=True)[0]['alerts'])
        with self.assertRaises(ValueError):decide('必须用古筝',self.p,[],self.lib,allow=True)
    def test_profile(self):
        self.assertLess(profile('工艺示意',self.p,True)['ratio_db'],profile('美食',self.p,True)['ratio_db'])
        self.assertEqual(profile('舞池',self.p,False)['style'],'动感')
    def test_real_layer(self):
        report,choice=self.pick()
        self.assertEqual(report['state'],'selected')
        y,layer=mixdown(self.root,{'beds':[[0,96,'room',-43]],'events':[]},4,[choice],'demo')
        self.assertAlmostEqual(encode_check(self.root/'mix.wav',(y,layer)),1,places=3)
        f=self.root/'missing.wav'
        wavfile.write(str(f),48000,(y-layer).astype('f'))
        with self.assertRaises(ValueError):encode_check(f,(y,layer))
if __name__=='__main__':unittest.main()

