"""Rebuild additional synthetic examples, including mask-review software fixtures."""
from pathlib import Path
import logging,json,base64,io,zipfile,math
from unittest.mock import patch
import studio,analysis,reports,aggregate_tests,studio_tests
logging.disable(logging.WARNING)
samples=Path('web/Samples')
def save(key,d):
    assert d['demo'] and all(len(r['v'])==len(d['cols']) for r in d['rows'])
    Path('web/examples',key+'.json').write_text(json.dumps(d,allow_nan=False,separators=(',',':')),encoding='utf8')
    print(key,len(d['rows']),flush=True)
def practice(d):
    d['demo']=True
    d['notes'].insert(0,'Synthetic practice data. Any mask reviews in this example are software simulations.')
    return finish(d)
finish=reports.finish
if __name__=='__main__':
    dense=studio.run('movie',[(samples/'Dense.mp4').read_bytes()],dict(input='video',method='embio',practice=True,crop=70))
    save('Dense',dense)
    save('Motion',studio.run('movie',[(samples/'Motion.mp4').read_bytes()],dict(input='video',method='piv',practice=True,profile='local',window=48)))
    with patch.object(reports,'finish',practice):
        save('Groups',aggregate_tests.workflow([p.read_bytes() for p in sorted((samples/'Groups').glob('*.png'))],dict(method='aggregate',resolved=True,diameter=28,polarity='dark',profile='raw',crop=100,input='images',fps=2)))
        save('MovingCell',studio_tests.test('track','MovingCell.mp4','light'))
        save('Cells',studio_tests.test('movie','CellField.mp4','dark'))
        save('Texture',studio.run('movie',[(samples/'Gaps.mp4').read_bytes()],dict(input='video',method='texture')))
        seq=lambda k:[p.read_bytes() for p in sorted((samples/k).glob('*.png'))]
        d=analysis.compute('camera',seq('Positive')+seq('Control'),dict(positive=5,fps=1,trials=2))
        assert d['preset']['synthetic'] and analysis.read_preset(json.dumps(d['preset']).encode(),1)
        save('Camera',d)

