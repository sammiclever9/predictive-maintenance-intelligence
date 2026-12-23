import json, unittest
import numpy as np, pandas as pd
from src.features import compute, N
from src.model import read_verified, ROOT, event_episodes, refs

class TestRelease(unittest.TestCase):
    def test_known_synthetic_tone(self):
        t=np.arange(N)/20000.; z=compute(np.sin(2*np.pi*6250*t)[:,None])[0]
        self.assertAlmostEqual(z[0],2**-.5,7)
        self.assertAlmostEqual(z[2],1.5,6)
        self.assertGreater(z[4],.999)
    def test_invalid_signal(self):
        for a in [np.ones((N,1)),np.ones((8,1)),np.full((N,1),np.nan)]:
            with self.assertRaises(ValueError): compute(a)
    def test_persistence(self):
        a=[{'time':f'2020-01-01T{h:02}:00:00','phase':'evaluation','s':v} for h,v in enumerate([1,1,1,1,0,1,1,1])]
        self.assertEqual(event_episodes(a,'s'),[a[2]['time'],a[7]['time']])
        self.assertEqual(event_episodes([a[0],a[1],a[5]],'s'),[])
    def test_future_scaling(self):
        x=pd.DataFrame(np.exp(np.arange(400).reshape(-1,5)/100));z=x.copy();z.iloc[68:]*=20
        np.testing.assert_allclose(refs(x)[:68],refs(z)[:68])
    def test_real_warehouse(self):
        f,m=read_verified()
        self.assertEqual(len(f),660); self.assertEqual(f.time.nunique(),165)
        self.assertEqual(m['runs']['set2']['raw_snapshots'],984)
        self.assertEqual(m['runs']['set2']['archive_sha256'],'b154d5ba1ae5f7f01cdd4f1bde5b08cfdc2f3134d51ad2f6614b1270a86ab632')
    def test_real_replay(self):
        r=json.loads((ROOT/'outputs/studio.json').read_text())
        self.assertEqual(r['metrics']['model']['endpoint_cases'],1)
        self.assertEqual(r['quality']['independent_holdout_runs'],0)
        self.assertEqual(r['metrics']['baseline']['companion_episodes'],5)
        self.assertEqual(r['metrics']['model']['companion_episodes'],4)
        for run in r['runs']:
            for b in run['bearings']:
                p=b['points']
                self.assertEqual([q['phase'] for q in p],['reference']*48+['calibration']*48+['evaluation']*69)
                self.assertEqual([q['time'] for q in p],sorted(q['time'] for q in p))
                for key,col in [('model','model_score'),('baseline','baseline_score')]:
                    e=event_episodes(p,col);self.assertEqual(e,b['metrics'][key]['episode_times'])
                    lead=b['metrics'][key]['lead_hours']
                    self.assertTrue(lead is None if not b['endpoint_fault'] or not e else abs(lead-(pd.Timestamp(run['end'])-pd.Timestamp(e[0])).total_seconds()/3600)<.0001)
