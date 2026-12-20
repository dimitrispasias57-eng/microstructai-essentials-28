"""Motion-assisted dark-region estimates. All inputs are in native acquisition pixels."""
import io,csv,json
import numpy as np
from PIL import Image,ImageDraw
import dense,reports

def calibration(c):
    import analysis as a
    mode=c.get('calMode','isotropic' if c.get('scale') else 'pixels')
    if mode=='pixels':return mode,None,None,'Pixel units only. No spatial calibration applied.'
    if mode=='provisional':
        return mode,2000/597,None,'PROVISIONAL X ONLY. Assumes 2,000 µm across 597 pixels (3.35 µm/px). Unverified width. No Y scale, physical speed or area.'
    if mode=='isotropic':
        x=y=a.number(c.get('scale') or 0,1e-6,1e4)
    elif mode=='axes':
        x=a.number(c.get('scale') or 0,1e-6,1e4)
        y=a.number(c.get('scaleY') or 0,1e-6,1e4)
    elif mode=='grid':
        m=c.get('spans')
        if not isinstance(m,list) or len(m)!=4:raise ValueError('Measure two spans per axis.')
        factors=[];prev=None
        for i,s in enumerate(m):
            if not isinstance(s,list) or len(s)!=5:raise ValueError('Invalid ruler measurement.')
            u,v,p,q,d=[a.number(z,0,hi) for z,hi in zip(s,(640,480,640,480,1e6))]
            w,h=abs(p-u),abs(q-v)
            if i>=2:w,h=h,w
            if w<100 or h>.02*w or not 1e-6<=d/w<=1e4:raise ValueError('Check span length and alignment.')
            if i%2 and min(np.hypot(u-x,v-y)+np.hypot(p-j,q-k) for x,y,j,k in (prev,prev[2:]+prev[:2]))<10:
                raise ValueError('Use two different spans per axis.')
            factors.append(d/w);prev=(u,v,p,q)
        x,y=np.mean(np.array(factors).reshape(2,2),1)
        if max(abs(factors[0]-factors[1])/x,abs(factors[2]-factors[3])/y)>.05:raise ValueError('The repeated spans differ by over 5%.')
    else:raise ValueError('Choose a supported calibration method.')
    return mode,float(x),float(y),f'User scale ({mode}) · X {x:.6g} and Y {y:.6g} µm/px. Verify matching optics. Scaled image motion cannot establish fluid velocity.'

def stage(g):
    z,sd=dense.score(g)
    crop=np.uint8(np.clip(134-44*z,0,255))
    return ([dense.candidate(z,sd,level)[:2] for level in (.30,.50,.40)],sd,crop)

def assess(seq,j,shifts):
    levels,sd,g=seq[j]
    counts=[]
    for k,a in enumerate(levels):
        near=[]
        for t in (j-1,j+1):
            if 0<=t<len(seq):
                xy,size=seq[t][0][k]
                if len(xy):near.append((xy+(shifts[t] if t<j else -shifts[j]),size))
        agree=dense.support(a,near)
        num=int(agree.sum());counts.append(num)
    control=int(dense.support(a,[((b[0]+[61,37])%[448,336],b[1]) for b in near]).sum())
    spread=round((max(counts)-min(counts))/max(1,num)*100,2)
    qc=('Low contrast' if sd<2.4 else 'Too few regions' if len(a[0])<15 else 'No usable neighbour' if not near else 'Weak repeatability' if num<.5*len(a[0]) or num<2*control else 'Threshold sensitive' if spread>30 else 'Candidate')
    ok=qc=='Candidate'
    return dict(qc=qc,detected=len(a[0]),support=num,control=control,sensitivity=spread if num else None,
                count=num if ok else None,area=float(np.median(a[1][agree])) if ok else None),a[0][agree],a[1][agree]

def png(g):
    b=io.BytesIO();Image.fromarray(g).save(b,'PNG')
    return 'data:image/png;base64,'+reports.b64(b.getvalue())

def add(seq,rows,cols,shifts,meta,z,thumb):
    meta['dense_index']=len(cols)
    cols.extend([('Persistent regions','','Complete dark regions with a match in at least one adjacent frame. No cell identity is implied.'),
                 ('Median region area','px²','Median projected area of accepted regions. Overlapping structures may merge.'),
                 ('Support','%','Share of detections with a size-consistent neighbour after motion correction where available.'),
                 ('Threshold spread','%','Range of counts at three thresholds divided by the central count. Diagnostic only.')])
    sx,sy=meta['x_um_px'],meta['y_um_px']
    if sy:cols.append(('Scaled region area','µm²','Median region area using both supplied axis scales.'))
    meta['matrix_indices']=[0,1,2,5,6,7,meta['dense_index'],meta['dense_index']+1]
    buf=io.StringIO();w=csv.writer(buf);w.writerow(['frame','qc','matched_x_px','matched_y_px','projected_px2','use_for_count'])
    for j,r in enumerate(rows):
        info,points,areas=assess(seq,j,shifts)
        g=seq[j][2];im=Image.fromarray(g).convert('RGB');draw=ImageDraw.Draw(im)
        valid=info['count'] is not None
        for (x,y),area in zip(points,areas):
            draw.ellipse((x-2,y-2,x+2,y+2),outline='#19fff5' if valid else '#ffba57')
            w.writerow([j+1,info['qc'],round(x,3),round(y,3),int(area),int(valid)])
        r['dense']=dict(**info,preview=thumb(im),patch=png(g[112:224,168:280]),
                        xy=[[int(x)-168,int(y)-112] for x,y in np.rint(points) if 168<=x<280 and 112<=y<224])
        r['v']+= [info['count'],info['area'],100*info['support']/info['detected'] if info['detected'] else None,info['sensitivity']]
        if sy:r['v'].append(info['area']*sx*sy if valid else None)
    z.writestr('region-centres.csv',buf.getvalue())
    return sum(r['dense']['count'] is not None for r in rows)

