"""Conservative gap-mask screening against the original camera plane."""
import numpy as np
from scipy import ndimage as nd

def clean(g,m,enabled=True,min_area=20):
    """Only remove proposed pixels. No growth beyond the segmentation."""
    normalized=np.issubdtype(np.asarray(g).dtype,np.floating)
    g=np.asarray(g,dtype=np.float32)
    if normalized and g.max()<=1:g=g*255.
    m=np.asarray(m,bool)
    if m.shape!=g.shape:raise ValueError('Gap mask and camera grid differ.')
    count=int(m.sum())
    hist=np.bincount(np.clip(g+.5,0,255).astype('uint8').ravel(),minlength=256).cumsum()
    low,mid,high=np.searchsorted(hist,np.array([.05,.5,.99])*g.size)
    # A separated bright population permits a stricter intensity floor.
    separated=high-mid>=42 and high-mid>3.0*max(mid-low,5)
    blur=nd.uniform_filter(g,3)
    response=blur-nd.uniform_filter(g,39)
    contrast=float(response.std())
    if separated:
        support=g>=mid+.38*(high-mid)
    else:
        # Keep weak shoulders beside credible local peaks. Reject flat swaths.
        peak=response>=max(3.,.78*contrast)
        support=(nd.maximum_filter(peak,5)&(response>=-max(1.,.18*contrast)))|(response>=max(2.,.40*contrast))
    suspect=m & ~support
    candidate=m & support
    lab,n=nd.label(candidate,np.ones((3,3)))
    if n:
        sizes=np.bincount(lab.ravel())
        ok=sizes>=max(3,min(12,int(min_area)//2))
        ok[0]=False
        candidate=ok[lab]
    removed=m & ~candidate
    loss=100.*int(removed.sum())/max(1,count)
    weak=100.*int(suspect.sum())/max(1,count)
    # Long, nearly continuous axial lines are suspicious even if very bright.
    axis=max(float(m.mean(0).max()),float(m.mean(1).max()))
    col=axis>.68 and axis>m.mean()+.34
    severe=not count or not candidate.any() or contrast<1.6 or (not separated and loss>55) or (not enabled and loss>20)
    # Large uncertain corrections are withheld rather than reported as reliable.
    final=candidate if enabled else m
    reasons=[]
    if not count:reasons.append('empty proposal')
    if contrast<1.6:reasons.append('weak local contrast')
    if loss>=12:reasons.append('possible background leakage')
    if col:reasons.append('long axial streak')
    if count and not candidate.any():reasons.append('no supported foreground')
    if not separated and loss>55:reasons.append('too little reliable signal')
    if col and max(final.mean(0).max(),final.mean(1).max())>.68:severe=True
    qc='Withheld' if severe else 'Review' if reasons else 'Pass'
    info=dict(qc=qc,enabled=bool(enabled),before=count,after=int(final.sum()),removed_pct=round(loss if enabled else 0.,3),suspect_pct=round(loss,3),weak_pct=round(weak,3),contrast=round(contrast,3),axial_pct=round(axis*100,2),separated=bool(separated),reason=', '.join(reasons))
    return final,info


def scoped(engine,enabled=True):
    """Request-local adapters. Recompute upstream metrics on the final mask."""
    from types import FunctionType,SimpleNamespace
    scope=engine.analyze_rbc_frame_once.__globals__.copy()
    def bind(name):
        fn=getattr(engine,name)
        fresh=FunctionType(fn.__code__,scope,name,fn.__defaults__,fn.__closure__)
        fresh.__kwdefaults__=fn.__kwdefaults__
        scope[name]=fresh
        return fresh
    def segment(img,params):
        res=engine.segment_rbc_gaps_seedgrow(img,params)
        prior=res['gap_mask']
        final,screen=clean(res['camera_crop_gray'],prior,enabled,params.get('minAreaPx',20))
        res['background28']=screen
        res['gap_mask']=final
        res['unscreened28']=prior
        ar=np.bincount(nd.label(final,np.ones((3,3)))[0].ravel())[1:]
        res['large_gap_diagnostics']['largestGapFrac_afterFilter']=float(ar.max()/final.size) if len(ar) else 0.
        return res
    scope['segment_rbc_gaps_seedgrow']=segment
    bind('analyze_rbc_frame_once')
    repair=bind('analyze_rbc_frame_with_optional_repair')
    def guarded(img,filename,params):
        res,row=repair(img,filename,params)
        info=res['background28']
        row['background28']=info
        if info['qc']=='Withheld':
            row.update(hardBadMaskFlag=True,badMaskFlag=True,reliableForMaskScore=False)
        return res,row
    scope['analyze_rbc_frame_with_optional_repair']=guarded
    for name in ['_analyze_standard_dataset_v3','analyze_standard_dataset','analyze_dataset']:bind(name)
    return SimpleNamespace(analyze_dataset=scope['analyze_dataset'],analyze_rbc_frame_with_optional_repair=guarded)

def text(q):
    return ('Background '+q['qc']+' · '+str(q['removed_pct'])+'% removed' if q['enabled'] else 'Screen only · '+q['qc']+' · '+str(q['suspect_pct'])+'% suspect')+('. '+q['reason'] if q['reason'] else '')+'.'

def gate(entry,q):
    vals,status,why=entry
    if q['qc']=='Withheld':
        vals=[None]*len(vals)
        status='Withheld'
    elif q['qc']=='Review' and status=='Pass':status='Review'
    return vals,status,(text(q)+' '+why).strip()

def describe(d):
    rows=d['rows']
    checks=[r['background'] for r in rows if r.get('background')]
    if not checks:return
    d['meta']['background_mode']='Clean and check' if checks[0]['enabled'] else 'Screen only'
    counts=[sum(q['qc']==s for q in checks) for s in ('Review','Withheld')]
    d['notes'].insert(0,f"Background QC on automatic proposals · {counts[0]} review, {counts[1]} withheld of {len(checks)}. Check the original field. Gap scores are withheld on severe failures. Texture and motion use independent checks.")

def diagnostics(table):
    """Keep measured values out of the trusted series unless the original plot view allows them."""
    from analysis import qc_plotting
    view=qc_plotting.metric_view(table,'Xi')
    diam=qc_plotting.metric_view(table,'diameter')
    for (_,r),(_,v),(_,dv) in zip(table.iterrows(),view.iterrows(),diam.iterrows()):
        q=r['background28']
        raw=float(v.raw_value)
        q['xi_raw']=raw if np.isfinite(raw) else None
        reasons=[]
        if q['qc']=='Withheld':reasons.append('background failure')
        if not np.isfinite(raw):
            if r.get('areaFrac',0)<.03 or r.get('areaFrac',0)>.97:reasons.append('coverage outside 3–97%')
            if r.get('nObjects',0)<10:reasons.append('fewer than 10 gaps')
            if not reasons:reasons.append('no usable horizontal 1/e crossing')
        why=str(r.get('Xi_QC_reason',''))
        if 'before stable start' in why:reasons.append('before stable start')
        if r.get('hugeGapFlag',False):reasons.append('oversized gap')
        if r.get('hardBadMaskFlag',False):reasons.append('hard mask failure')
        if r.get('sparseMaskMorphologyFiltered',False):reasons.append('sparse mask')
        if not v.status.startswith(('Accepted','Warning')) and not reasons:reasons.append(str(v.reason))
        q['xi_reason']=', '.join(reasons) if reasons else v.status
        # The original plotting view masks valid geometry before the detected start.
        diameter=float(r.get('gapMeanDiam_px',np.nan))
        q['diam_raw']=diameter if np.isfinite(diameter) and r.get('nObjects',0)>0 else None
        if q['qc']=='Withheld':reason='background failure'
        elif q['diam_raw'] is None:reason='no measurable gaps'
        elif dv.status.startswith(('Accepted','Warning')):reason=dv.status
        elif 'before stable start' in why:reason='before stable start'
        elif r.get('hugeGapFlag',False):reason='oversized gap'
        elif r.get('hardBadMaskFlag',False):reason='hard mask failure'
        elif r.get('sparseMaskMorphologyFiltered',False):reason='sparse mask'
        else:reason=str(dv.reason)
        q['diam_reason']=reason
