"""Synthetic dark-region and preprocessing regression checks."""
import studio,aggregate,dark28
from pathlib import Path
import numpy as np,base64,io,json,zipfile
from PIL import Image
root=Path('web/Samples')
def unpack(uri):
    return np.array(Image.open(io.BytesIO(base64.b64decode(uri.split(',')[1]))))
def test():
    y,x=np.mgrid[:160,:220]
    centres=[(a,b) for a in range(25,210,47) for b in range(23,155,37)]
    truth=np.zeros_like(x,bool)
    for a,b in centres:truth|=(x-a)**2+(y-b)**2<7**2
    g=np.uint8(138+.35*x+.12*y-78*truth)
    corrected=aggregate.processed(g,'shade')
    assert corrected[~truth].std()<1 and g[~truth].std()>15
    mask,_,_,stats,qc=dark28.measure(g)
    assert stats[1]==len(centres) and qc=='Descriptive'
    assert dark28.measure(np.full_like(g,180))[-2]==[None]*4
    buf=io.BytesIO();Image.fromarray(g).save(buf,'PNG')
    files=[buf.getvalue()]
    for method in ('dark','aggregate'):
        for profile in ('raw','shade','local','original'):
            opts=dict(method=method,input='images',profile=profile,diameter=14,resolved=True)
            out=studio.run('movie',files,opts)
            frame=out['frames'][0]
            assert np.array_equal(unpack(frame['src']),g)
            if profile!='raw':assert np.array_equal(unpack(frame['processed']),aggregate.processed(g,profile))
            if profile=='shade':
                m=unpack(frame['mask'])>0
                dice=2*(m&truth).sum()/(m.sum()+truth.sum())
                assert dice>.96
                print(method,round(dice,4),flush=True)
    clip=(root/'Dense.mp4').read_bytes()
    d=studio.run('movie',[clip],dict(method='embio',input='video',practice=True,darkRegions=True))
    ref=json.loads(Path('web/examples/Dense.json').read_bytes())
    for r,s in zip(d['rows'],ref['rows'],strict=True):
        assert np.allclose(r['v'][:15],s['v'][:15],equal_nan=True) if None not in r['v'][:15] else r['v'][:15]==s['v'][:15]
        assert r['darkQC']=='Descriptive'
        assert r['v'][d['meta']['dark_index']+1]==r['dense']['detected']
        assert r['background']['diam_raw'] is not None
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['evidence']))) as z:
        assert len([k for k in z.namelist() if k.startswith('dark/')])==10
        assert z.testzip() is None
    print('Dark region masks and independent gap outputs PASS',flush=True)
if __name__=='__main__':test()
