"""Versioned Essentials scores. Frozen upstream sources stay unchanged."""
import io, base64, warnings, math
import numpy as np
from scipy import ndimage as nd
from PIL import Image

def stable_area_slope(mask, n_bins=12):
    """Fit log counts over geometric area bins, including the two integer extrema."""
    sizes=np.bincount(nd.label(mask,np.ones((3,3)))[0].ravel())[1:]
    out=dict(gapAreaSlope=np.nan,gapAreaSlope_R2=np.nan,gapAreaSlope_nBins=0)
    if sizes.size<3 or np.ptp(sizes)==0:return out
    lo,hi=float(sizes.min()),float(sizes.max())
    edges=np.logspace(np.log10(lo),np.log10(hi),n_bins+1)
    near=np.rint(edges)
    edges=np.where(np.abs(edges-near)<=64*np.spacing(edges),near,edges)
    edges[0],edges[-1]=lo,hi
    counts=np.histogram(sizes,bins=edges)[0]
    if counts.sum()!=len(sizes):raise ValueError('Gap histogram lost a component.')
    keep=counts>0
    out['gapAreaSlope_nBins']=int(keep.sum())
    if keep.sum()<3:return out
    x=np.log10(np.sqrt(edges[:-1]*edges[1:])[keep])
    y=np.log10(counts[keep].astype(float))
    slope,bias=np.polyfit(x,y,1)
    residual=((y-(slope*x+bias))**2).sum()
    total=((y-y.mean())**2).sum()+np.finfo(float).eps
    out.update(gapAreaSlope=float(slope),gapAreaSlope_R2=float(np.clip(1-residual/total,0,1)))
    return out

def rescore(engine,table,previews,params):
    """Use final masks. Preserve the engine's frame exclusions and trust gates."""
    import pandas as pd
    t=table.copy()
    revised=[stable_area_slope(np.asarray(p['mask'],bool)) for p in previews]
    if len(revised)!=len(t):raise ValueError('Frame and mask counts differ.')
    for key in revised[0]:t[key]=[r[key] for r in revised]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',pd.errors.PerformanceWarning)
        t=engine.compute_rbc_aggregation_scores(t)
        t=engine.add_rbc_mask_based_score_columns(t,params)
        t=engine.add_rbc_qc_aware_score_columns(t,params)
    return t

def shi(m):
    h,w=m.shape
    if min(h,w)<4 or not m.any():return None
    fractions=[a.mean() for s in np.array_split(m, [i*h//4 for i in (1,2,3)]) for a in np.array_split(s,[i*w//4 for i in (1,2,3)],axis=1)]
    return float(np.std(fractions,ddof=1)/np.mean(fractions))

def geometry(m):
    lab,n=nd.label(m,np.ones((3,3)))
    a=np.bincount(lab.ravel())[1:]
    if not n:return [None,0,None,None,None,0,0,None,None,None]
    edge=len(set(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]])-{0})
    x=m.astype(float)-m.mean()
    v=x.var()
    first=half=None
    last=1
    if v>0:
        for i in range(1,min(32,min(m.shape)//3)+1):
            c=((x[:,i:]*x[:,:-i]).mean()+(x[i:]*x[:-i]).mean())/(2*v)
            if i==1:first=float(c)
            if c<=.5:
                half=float(i-1+(last-.5)/(last-c))
                break
            last=c
    return [float(np.median(a)),int(a.sum()),float(100*a.std()/a.mean()),float(2*np.mean(np.sqrt(a/np.pi))),float(100*a.max()/a.sum()),edge,1e6*n/m.size,first,half,shi(m)]

SHI=('Tile heterogeneity','SHI','Sample SD of white coverage across 16 tiles divided by their mean. Higher means a less even distribution.')
FIELD=[('Median area','px²','Middle area of connected white regions.'),('Total area','px²','All selected pixels.'),('Area CV','%','Population SD of component areas relative to their mean.'),('Mean diameter','px','Mean equal-area circle diameter.'),('Largest share','%','Share of selected pixels in the largest region.'),('Edge regions','','Patches touching at least one edge.'),('Density per megapixel','','Regions per million image pixels.'),('Mask correlation at 1 px','','Mean horizontal and vertical lag-one autocovariance divided by binary field variance.'),('Mask half-length','px','First interpolated half-height of binary autocorrelation, up to 32 pixels or one third of the shorter side.'),SHI]

def gap_stats(m,fit):
    sizes=np.bincount(nd.label(m,np.ones((3,3)))[0].ravel())[1:]
    return [float(fit['gapAreaSlope_R2']) if np.isfinite(fit['gapAreaSlope_R2']) and fit['gapAreaSlope_R2']<1-1e-14 else fit_quality(sizes,fit),
            int(fit['gapAreaSlope_nBins']),float(np.median(sizes)) if len(sizes) else None,
            float(100*sizes.std()/sizes.mean()) if len(sizes) else None,float(100*sizes.max()/sizes.sum()) if len(sizes) else None]

def fit_quality(sizes,fit):
    if not np.isfinite(fit['gapAreaSlope_R2']) or abs(fit['gapAreaSlope'])<1.e-14:return None
    return float(fit['gapAreaSlope_R2'])

GAP_STATS=[('Slope fit R²','','Fraction of log-count variation explained by the fitted line. Blank for a constant or insufficient distribution.'),
           ('Occupied area bins','','Number of occupied log-area bins out of 12. Zero when no histogram can be fitted. At least three are required for a slope.'),
           ('Median gap area','px²','Middle area among connected gaps. Less sensitive to a large gap than the mean.'),
           ('Gap area CV','%','Population standard deviation of gap areas divided by their mean, as a percentage.'),
           ('Largest gap share','%','Fraction of all gap pixels belonging to the largest gap. A high value can indicate merged regions.')]

def extend(d):
    mode=d['mode'];cols=d['cols'];rows=d['rows'];meta=d['meta']
    meta['version']='Essentials 2.8'
    labels=[c[0] for c in cols]
    if 'AggIndex' in labels and 'Gap area slope' in labels:
        return
    if 'AggIndex' in labels:
        meta['score_method']='2.7 / inclusive integer gap histogram, 12 log bins'
        d['notes'].append('AggIndex uses 50% GapScore, 30% PTI and 20% internal structure. GapScore is required. Missing PTI or structure can contribute a neutral 50. SASI is separate. Reprocess older recordings before comparing versions.')
    def add(c,values,position=None):
        i=len(cols) if position is None else position
        cols.insert(i,c)
        for r,v in zip(rows,values,strict=True):r['v'].insert(i,None if r['status']=='Withheld' else v)
    if mode=='structure':
        vals=[geometry(np.asarray(Image.open(io.BytesIO(base64.b64decode(r['pics'][1].split(',')[1]))))>0) for r in rows]
        for c,x in zip(FIELD,zip(*vals)):add(c,x)
    if mode in ('track','cell'):
        i,j=labels.index('Major axis'),labels.index('Minor axis')
        add(('Eccentricity','','Ellipse eccentricity. Zero for equal axes.'),[math.sqrt(max(0,1-(r['v'][j]/r['v'][i])**2)) if r['v'][i] and r['v'][j] else None for r in rows])
        if 'Equivalent diameter' not in labels:
            add(('Equivalent diameter','px','Diameter of a circle of equal area.'),[2*math.sqrt(r['v'][labels.index('Area')]/math.pi) if r['v'][labels.index('Area')] else None for r in rows])
    if mode=='track' and 'Centre X' in labels and len(rows)>1:
        x=labels.index('Centre X');y=labels.index('Centre Y')
        step=[None];speed=[None]
        for prev,cur in zip(rows,rows[1:]):
            pts=[r['v'][k] for r in (prev,cur) for k in (x,y)]
            dt=cur['t']-prev['t']
            distance=None if None in pts else math.dist(pts[:2],pts[2:])
            step.append(distance);speed.append(distance/dt if dt>0 and distance is not None else None)
        add(('Centroid step','px','Distance from the preceding centre. Exclusions break the path.'),step)
        add(('Centroid speed','px/s','Step divided by elapsed time. Includes any camera motion.'),speed)
    if mode=='compare':
        add(('Jaccard','%','Intersection divided by union.'),[100*r['v'][0]/(200-r['v'][0]) for r in rows])
    if 'Cell candidates' in labels:
        add(('Grouped candidates','','Cell candidates minus singles.'),[r['v'][4]-r['v'][6] if r['v'][4]!=None and r['v'][6]!=None else None for r in rows],8)
        add(('Grouped area','px²','Total projected area of multi-cell groups.'),[r['v'][0]*r['v'][2] if r['v'][2]!=None else None for r in rows],9)
    if mode=='movie' and 'AggIndex' in labels:
        if meta.get('view')=='embio':
            for c,key in [(SHI,'shi'),(('Gap area slope','','Slope of log counts over occupied log area bins. Integer endpoints included.'),'slope')]:
                cols.append(c)
                for r in rows:r['v'].append(r.pop(key,None))
        else:
            cols.extend([SHI,('Gap area slope','','Slope of log counts over occupied log area bins. Integer endpoints included.')])
            for r in rows:
                m=np.asarray(Image.open(io.BytesIO(base64.b64decode(r['pics'][1].split(',')[1]))))>0
                fit=stable_area_slope(m);slope=fit['gapAreaSlope'];r['gapstats']=gap_stats(m,fit)
                r['v'].extend([shi(m),slope if np.isfinite(slope) else None])
        cols.extend(GAP_STATS)
        for r in rows:r['v'].extend(r.pop('gapstats'))
        d['notes'].append('Gap area slope describes how counts change with gap size. Read it alongside fit R² and occupied bins. Mask geometry remains descriptive when scores are withheld.')
        n_diam=sum(r['v'][labels.index('Mean gap diameter')] is not None for r in rows)
        measured=sum(r['background'].get('diam_raw') is not None for r in rows)
        d['notes'].append(f'Mean gap diameter measured on {measured} frames, with {n_diam} included by QC. See the CSV or workbook for excluded measurements and reasons. A summary exclusion does not invalidate every measurement on a frame.')
        usable=sum(r['v'][labels.index('Correlation length ξ')] is not None for r in rows)
        raw=sum(r['background'].get('xi_raw') is not None for r in rows)
        d['notes'].append(f'Horizontal mask correlation length (xi) was calculated on {raw} frames and included on {usable}. See the diagnostic curve and the CSV for individual exclusions. Only the QC series feeds the scores.')
    if any(len(r['v'])!=len(cols) for r in rows):raise ValueError('Mismatched measurement columns.')

