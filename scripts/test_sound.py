"""python -I -B -X utf8 scripts/test_sound.py"""
import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from scipy.io import wavfile
import spot,foley,mixer
class Audio(unittest.TestCase):
    def test_event_range(self):
        for k in foley.EFFECTS:
            d=spot.LENGTH[k]
            x=foley.sound(np.random.default_rng(1),k,d)
            self.assertEqual(len(x),round(foley.SR*d))
            self.assertGreater(abs(x).max(),.05)
            self.assertTrue(np.isfinite(x).all())
    def test_invalid(self):
        for e in [[288,'key',-21,.4,0],[0,'bad',-12,.4,.2],[4,'mouse',float('nan'),.31,0],[12,'pen',-4,.9,5]]:
            with self.assertRaises(ValueError):spot.validate(dict(beds=[[0,288,'car',-33]],events=[e]),288)
    def test_click(self):
        self.assertEqual([r[0] for r in spot.demo()['events'] if r[1]=='mouse'],[106,164])
    def test_cut_is_silent(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            edits=[dict(at=j*72,file='pic',frames=72,photo=True) for j in range(4)]
            a=spot.plan(dict(name='服装'),edits,d,d)
            b=spot.plan(dict(name='商务住宿'),edits,d,d)
            self.assertFalse(a['events'] or b['events'])
            self.assertNotEqual(a['beds'],b['beds'])
            self.assertEqual(len(b['beds']),1)
    def test_peaks(self):
        self.assertEqual(spot.peaks([0]*32),[])
        self.assertEqual(spot.peaks([0]*9+[9]+[0]*33),[9])
    def test_automatic(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            (d/'provided.json').write_text(json.dumps([dict(file='file',action='翻页')]),'utf8')
            (d/'file').touch()
            seq=[np.zeros((54,96,3),np.uint8) for i in range(24)]
            seq[11][:,:35]=197
            with patch('finish.frames',return_value=seq):
                a=spot.plan(dict(name='商务住宿'),[dict(file='file',frames=24,at=0)],d,d)
            self.assertEqual(a['events'][0][1],'paper')
            json.dumps(a,allow_nan=False)
    def test_repeat(self):
        r=np.random.default_rng(41)
        x,y=[foley.sound(r,'chop',.25) for i in range(2)]
        self.assertFalse(np.array_equal(x,y))
    def test_buses(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            t=foley.axis(1)
            wavfile.write(str(d/'speech.wav'),foley.SR,np.int16(5400*np.sin(400*t)*(t<.45)))
            plan={'beds':[[0,24,'office',-40]],'events':[[12,'key',-12,.25,.21]]}
            mixer.mixdown(d,plan,1,[dict(path=d/'speech.wav',file='speech.wav',role='voice')],'test')
            rate,a=wavfile.read(d/'mix.wav')
            self.assertEqual(a.shape,(48000,2))
            self.assertLess(np.max(np.abs(a)),27000)
            self.assertGreater(np.std(a[:10000]),np.std(a[-10000:])*2)
if __name__=='__main__':unittest.main()


