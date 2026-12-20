from pathlib import Path
import studio,analysis,scores27,io,numpy as np,zipfile,base64,json
from unittest.mock import patch
from PIL import Image
def test():
    b=Path('web/Samples/Dense.mp4').read_bytes()
    cfg=dict(input='video',method='embio',practice=True,crop=70)
    standard=json.loads(Path('web/examples/Dense.json').read_bytes())
    ref=[r['v'] for r in standard['rows']]
    assert np.allclose([r[14] for r in ref if r[14]!=None],[74.18631508, 35.20972822, 65.34100797, 33.42117071, 37.82074005, 63.55012628, 43.15078653, 65.41575555, 53.32325527, 56.11638957],atol=1e-6)
    assert np.allclose([r[5] for r in ref if r[5]!=None],[61.12693138, 32.7034159, 55.1520632, 45.28443595, 53.61457923, 67.2946272, 35.68336083, 52.37785115, 38.61558227, 52.4988256],atol=1e-6)
    original=np.logspace
    class Rounding:
        def __init__(self,k):self.k=k
        def __getattr__(self,k):return getattr(np,k)
        def logspace(self,*a,**kw):
            x=original(*a,**kw)
            return x+self.k*np.spacing(x)
    results=[]
    for k in (-8,8):
        with patch.object(scores27,'np',Rounding(k)):
            d=studio.run('movie',[b],cfg)
            assert np.allclose(np.array([r['v'] for r in d['rows']],float),np.array(ref,float),equal_nan=True,atol=1.e-9,rtol=0)
            a=analysis.compute('movie',[Path('web/Samples/Gaps.mp4').read_bytes()],{},demo=True)
            results.append(np.asarray([r['v'] for r in a['rows']],float))
    assert np.allclose(*results,equal_nan=True,atol=1.e-9,rtol=0)
    assert np.isfinite(results[0][:,7]).sum()>0
    print('Both score paths stable under perturbations',flush=True)
if __name__=='__main__':test()

