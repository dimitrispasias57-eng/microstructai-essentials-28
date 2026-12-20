from pathlib import Path
import studio,base64,io,zipfile,csv,json,numpy as np,regions26
def invalid(cb):
    try:cb()
    except ValueError:return
    raise AssertionError('Expected rejection')
def test():
    clip=Path('web/Samples/Dense.mp4').read_bytes()
    def run(**c):
        d=studio.run('movie',[clip],dict(method='embio',input='video',crop=70,practice=True,**c))
        assert d['meta']['dense'] and d['meta']['eligible_regions']>5
        assert d['rows'][-1]['v'][2] is None
        assert all(len(r['v'])==len(d['cols']) and len(r['dense']['xy']) for r in d['rows'])
        assert len(d['matrix'])==8
        data={k:base64.b64decode(v) for k,v in d['downloads'].items()}
        assert data['pdf'].startswith(b'%PDF')
        for k in ('xlsx','evidence'):assert zipfile.ZipFile(io.BytesIO(data[k])).testzip() is None
        z=zipfile.ZipFile(io.BytesIO(data['evidence']))
        assert 'region-centres.csv' in z.namelist()
        assert json.loads(z.read('calibration.json'))['method']==d['meta']['calibration']
        rows=list(csv.DictReader(io.StringIO(data['csv'].decode())))
        assert len(rows)==10 and rows[0]['Calibration']==d['meta']['calibration']
        print(d['meta']['calibration'],d['meta']['eligible_regions'],d['summary'][2],d['summary'][15],flush=True)
        return d
    p=run()
    assert p['cols'][15][0]=='Persistent regions' and not p['meta']['x_um_px']
    x=run(calMode='provisional')
    assert x['meta']['y_um_px'] is None and x['cols'][15][0]=='Provisional X motion'
    assert all(c[1]!='µm²' for c in x['cols'])
    for r in x['rows'][:-1]:assert np.isclose(r['v'][15],r['v'][9]*2000/597)
    s=[[0,0,200,0,100],[0,30,200,30,100],[0,0,0,200,200],[30,0,30,200,200]]
    grid=run(calMode='grid',spans=s)
    axes=run(calMode='axes',scale=.5,scaleY=1)
    assert grid['summary']==axes['summary']
    assert abs(grid['summary'][15][2]-np.hypot(1.5,1))<.2
    assert np.isclose(axes['rows'][0]['v'][next(i for i,c in enumerate(axes['cols']) if c[:2]==['Scaled region area','µm²'])],.5*p['rows'][0]['v'][16])
    assert regions26.calibration({'scale':.25})[1:3]==(.25,.25)
    for spans in [[],[s[0]]*4,[*s[:3],[20,0,20,400,40]]]:
        invalid(lambda:regions26.calibration(dict(calMode='grid',spans=spans)))
    invalid(lambda:regions26.calibration(dict(calMode='axes',scale=1)))
    invalid(lambda:studio.run('movie',[Path('web/Samples/EMBIO.mp4').read_bytes()],dict(method='embio',input='video',calMode='provisional')))
    print('Dense analysis and scale checks passed')
if __name__=='__main__':test()

