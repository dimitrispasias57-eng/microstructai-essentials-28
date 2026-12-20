"""Synthetic integration checks. No grade on study data."""
import studio,json,base64,csv,io
import numpy as np
from pathlib import Path
def run():
    sample=Path('web/Samples/Gaps.mp4').read_bytes()
    cfg=dict(method='gaps',practice=True,input='video')
    def compute(review=None):return studio.run('movie',[sample],cfg,review)
    preview=compute()
    n=len(preview['frames'])
    assert n==12
    v=dict(inspected=True,code='AI_TEST',count=n,token=preview['token'],edits={},skip=[])
    d=compute(v)
    gold=json.loads(Path('web/examples/Gaps.json').read_bytes())
    assert list(map(list,d['cols']))==gold['cols'] and len(d['cols'])==15, d['cols']
    assert [r['v'] for r in d['rows']]==[r['v'] for r in gold['rows']]
    assert sum('Open Scores in the app' in x for x in d['notes'])==1
    assert len(d['matrix'])==len(d['spearman'])==8
    print('Unedited review has fifteen unique columns and matches all automatic scores',flush=True)
    mask=studio.e.load(base64.b64decode(preview['frames'][0]['mask'].split(',')[1]))>0
    mask[0,0]=~mask[0,0]
    v['edits']={'0':base64.b64encode(np.packbits(mask).tobytes()).decode()}
    d=compute(v)
    assert len(d['cols'])==len(d['matrix'])==len(d['spearman'])==4
    assert 'AggIndex' not in base64.b64decode(d['downloads']['csv']).decode('utf-8-sig').splitlines()[0]
    assert not any('PTI' in s for s in d['notes'])
    print('Edited gaps retain geometry only and rebuild both matrices',flush=True)
if __name__=='__main__':run()

