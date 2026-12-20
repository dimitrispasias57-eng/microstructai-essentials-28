"""Synthetic tests for screen-only operation, cleanup and bulk approval."""
import studio,guard28,json,base64,io,zipfile,numpy as np
from studio_tests import root,read,pack,rejects
def run():
    y,x=np.mgrid[:144,:160]
    for seed in range(10):
        rng=np.random.default_rng(128+seed)
        t=np.zeros_like(x,bool)
        for cx,cy in rng.integers([10,10],[150,134],(35,2)):
            t|=(x-cx)**2+(y-cy)**2<rng.integers(3,6)**2
        g=(80+.09*x+rng.normal(0,2,t.shape)+106*t).astype('uint8')
        f,q=guard28.clean(g,t)
        assert np.array_equal(f,t) and q['qc']=='Pass'
        dirty=t|(x<9)|((y>88)&(y<94))
        f,q=guard28.clean(g,dirty)
        assert q['qc']=='Review' and np.array_equal(f,t)
        f,q=guard28.clean(g,dirty,False)
        assert q['qc']=='Withheld' and np.array_equal(f,dirty)
        g[:,3:9]=204
        assert guard28.clean(g,dirty)[1]['qc']=='Withheld'
    assert guard28.clean(np.zeros_like(x),dirty)[1]['qc']=='Withheld'
    print('Synthetic controls PASS',flush=True)
    clip=(root/'CellField.mp4').read_bytes()
    cfg=dict(method='dark',practice=True,input='video')
    launch=lambda v=None:studio.run('movie',[clip],cfg,v)
    p=launch();n=len(p['frames'])
    batch=dict(token=p['token'],count=n,code='AI_TEST',bulk=list(range(n)),inspected=False)
    rejects(lambda:launch(dict(batch,bulk=[])))
    rejects(lambda:launch(dict(batch,bulk=[0,0])))
    rejects(lambda:launch(dict(batch,bulk=[n])))
    m=read(p['frames'][0]['mask'])
    d=launch(dict(batch,edits={'0':pack(studio.nd.binary_erosion(m))}))
    assert d['meta']['review']['approval']=='Bulk' and d['meta']['review']['corrected']==1
    assert all(r['approval']=='Bulk' for r in d['history'])
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['zip']))) as z:
        assert json.loads(z.read('review.json'))['review']['bulk_frames']==list(range(1,n+1))
    track=(root/'MovingCell.mp4').read_bytes()
    cfg.update(method='light')
    launch=lambda v=None:studio.run('track',[track],cfg,v)
    p=launch();n=len(p['frames'])
    batch.update(token=p['token'],count=n,bulk=list(range(2,n)),skip=[1])
    rejects(lambda:launch(batch))
    rejects(lambda:launch(dict(batch,inspected=True,bulk=[1,2])))
    d=launch(dict(batch,inspected=True))
    assert d['meta']['review']['approval']=='Mixed'
    assert d['history'][1]['approval']=='Excluded'
    assert d['rows'][2]['v'][-1] is None and d['rows'][3]['v'][-1]>0
    print('Bulk approval, exclusions and track speed PASS',flush=True)
    cfg.update(method='gaps')
    launch=lambda v=None:studio.run('movie',[(root/'Gaps.mp4').read_bytes()],cfg,v)
    p=launch();n=len(p['frames'])
    d=launch(dict(token=p['token'],count=n,code='AI_TEST',bulk=list(range(n)),inspected=False))
    assert all(r['warning'] for r in d['history'])
    assert sum(r['v'][4]!=None for r in d['rows'])==7
    assert all(r['background']['qc']=='Review' for r in d['rows'])
    assert 'Xi QC detail' in base64.b64decode(d['downloads']['csv']).decode()
    print('Bulk approval retains QC and correlation details PASS',flush=True)
if __name__=='__main__':run()

