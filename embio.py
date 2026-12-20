"""One timebase for automatic gap, texture and motion measurements."""
import json,regions26,guard28,dark28
import analysis as a,engine as e,aggregate as ag,piv,reports
import numpy as np,pandas as pd
import io,base64,csv,zipfile,warnings
from PIL import Image
from scipy import ndimage as nd
b=e.b

from scores27 import stable_area_slope, shi, gap_stats

def summary(engine,records,p):
    # Apply the original quality and normalization steps once across the whole run.
    issues=[]
    tab=pd.DataFrame(records)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',pd.errors.PerformanceWarning)
        tab=engine.add_large_gap_artefact_summary(tab,p,issues)
        tab=engine.compute_rbc_aggregation_scores(tab)
        tab=engine.add_rbc_qc_classification(tab,p,issues)
        tab,_=engine.add_startup_transient_fallback_flags(tab,p,'RBC Gap Mode',issues)
        tab=engine.add_rbc_mask_based_score_columns(tab,p)
        tab=engine.add_rbc_qc_aware_score_columns(tab,p)
        tab=engine.apply_normalized_syllectogram_outputs(tab,p)
    if len(tab)!=len(records) or list(tab.imageIndex)!=list(range(len(records))):
        raise ValueError('Gap analysis lost frame alignment. Check input order.')
    guard28.diagnostics(tab)
    return a.movie_metrics(tab),issues

def gap(engine,g,j,p,last,adapter=None):
    r,row=(adapter or guard28.scoped(engine)).analyze_rbc_frame_with_optional_repair(g,f'frame_{j:03}.png',p)
    row.update(engine.image_index_metadata(None,j))
    row.update(time_s=j/p['matlab_fps'],matlabTime_s=j/p['matlab_fps'],rbcMode=p['rbcAnalysisMethod'],
               selectedRBCMethod=p['rbcAnalysisMethod'],finalPreprocessingSource=p['rbcSegmentationInputSource'],
               finalMaskSource='Standard RBC seed-grow mask',finalAreaFracSource='areaFrac',
               areaFracFinal=row['areaFrac'],standardAreaFrac=row['areaFrac'],standardNObjects=row['nObjects'],
               nObjectsFinal=row['nObjects'])
    camera=r.get('camera_crop_gray',r['crop_gray'])
    if p.get('enableStartupTransientFallback',False):
        row.update(engine.compute_startup_transient_metrics(camera,last,p))
    return r['gap_mask'].astype(bool),row,camera

def thumb(im):
    if isinstance(im,np.ndarray):im=Image.fromarray(im)
    im.thumbnail((288,216))
    data=io.BytesIO()
    im.save(data,'JPEG',quality=84,subsampling=0)
    return 'data:image/jpeg;base64,'+reports.b64(data.getvalue())

def run(files,c):
    from studio import inputs
    frames,fps=inputs(files,c)
    n=len(frames)
    if not 3<=n<=200 or not fps:raise ValueError('Choose 3–200 consecutive frames or a constant-rate clip with at least three frames.')
    compact=c.get('compact') is True
    crop=a.number(c.get('crop',70),40,100)
    mode,sx,sy,scale_note=regions26.calibration(c)
    seq=[];shifts=[];near_limit=0;eligible=None
    if compact and (crop!=70 or c['input']!='images'):raise ValueError('Compact mode requires a 70% crop and numbered PNGs.')
    w=48
    engine=b.rbc_engine()
    adapter=guard28.scoped(engine,c.get('cleanup',True))
    p=b.rbc_defaults()
    p.update(matlab_fps=fps,cropFrac=1.,enableStructuralIntelligence=False)
    cols=[a.cols['movie'][0],ag.texture_cols[0],
          ('Apparent speed','px/s','Median image speed from this frame to the next. The last frame has no next pair.'),
          a.cols['movie'][1],a.cols['movie'][5],a.cols['movie'][2],a.cols['movie'][3],ag.texture_cols[3],
          ('Valid windows','%','Share of windows passing PIV checks for the next pair.'),
          ('Horizontal motion','px/s','Median velocity toward the right.'),
          ('Vertical motion','px/s','Median velocity downward.'),
          ag.texture_cols[4],a.cols['movie'][4],a.cols['movie'][6],a.cols['movie'][7]]
    if sy:cols.append(('Scaled motion','µm/s','Median image speed after scaling each vector component by its supplied spacing.'))
    elif sx:cols.append(('Provisional X motion','µm/s','Signed horizontal component only. Assumes 2,000 µm per 597 px. No vertical conversion.'))
    meta=dict(view='embio',method='Automatic EMBIO',version='Essentials 2.8',fps=fps,window=w,
              crop=crop,compact=compact,user_um_per_pixel=sx if sy==sx else None,calibration=mode,x_um_px=sx,y_um_px=sy,scale_note=scale_note,spans=c.get("spans") if mode=="grid" else None,motion_indices=[2,8,9,10]+([15] if sx else []),metric_count=8,
              sha256=[b.native.sha_bytes(f) for f in files],processing='Iraw01, original gap analysis and PIV. Texture from camera grayscale.',
              timing='Frame timestamps. Motion from each frame to the next. Midpoints included in exports.')
    dark=c.get('darkRegions') is True
    meta['darkRegions']=dark
    rows=[];records=[];last=None;pixels=0
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED) as z:
        with io.StringIO() as buf:
            table=csv.writer(buf)
            table.writerow(['frame','next','midpoint_s','x_px','y_px','dx_px','dy_px','correlation','ratio','window_ok','pair_ok','vx_px_s','vy_px_s'])
            for j,f in enumerate(frames):
                if compact and len(f)!=448*336:raise ValueError('Invalid cropped frame.')
                g=np.frombuffer(f,np.uint8).reshape((336,448)) if compact else ag.crop(ag.gray(e.load(f)),crop)
                if j and g.shape!=prev.shape:raise ValueError('Use one consistent frame grid.')
                if j==0:
                    native=g.shape==(336,448) and crop==70 and (compact or e.load(f).shape[:2]==(480,640))
                    if mode in ('grid','provisional') and not native:raise ValueError('This calibration requires native 640 × 480 frames and the 70% crop. Choose pixel units or supply measured axes for other resolutions.')
                if native:seq.append(regions26.stage(g))
                pixels+=g.size
                if min(g.shape)<2*w or pixels>32000000:raise ValueError('Use a crop at least 96 px per side and at most 32 million crop pixels in total.')
                mask,record,last=gap(engine,g,j,p,last,adapter)
                # Use integer-aware gap area endpoints for the combined report.
                fixed = stable_area_slope(mask)
                for key in ('gapAreaSlope','gapAreaSlope_R2','gapAreaSlope_nBins'):
                    record[key] = fixed[key]
                records.append(record)
                if mask.shape!=g.shape:raise ValueError('Gap grid mismatch. No measurements exported.')
                z.writestr(f'gaps/{j+1:03}.png',b.native.png_bytes(mask.astype('uint8')*255))
                texture=ag.texture(g)
                processed=ag.processed(g,'original')
                current=piv.prepare(processed,w,'raw')
                if j:
                    result=piv.pair(first,current,w)
                    speed,vx,vy,coverage,kept,peak=piv.summarize(result,fps)
                    *vectors,im=piv.vectors(prev,result,w)
                    pair_time=(j-.5)/fps
                    for v in vectors:
                        table.writerow([j,j+1,pair_time,*v,int(speed is not None),*[x*fps if x is not None and speed is not None else None for x in v[2:4]]])
                    prevrow=rows[-1]
                    prevrow['v'][2]=speed
                    prevrow['v'][8:11]=coverage,vx,vy
                    if native:
                        x,y,_,_,ok=result
                        shifts.append(np.median(np.rint(np.c_[x[ok],y[ok]]*10000),0)*.0001 if speed is not None else np.zeros(2))
                    if speed is not None and sx:
                        x,y,_,_,ok=result
                        prevrow['v'][15]=float(np.median(np.hypot(x[ok]*sx,y[ok]*sy))*fps) if sy else vx*sx
                    if speed is not None and speed/fps>=9:near_limit+=1
                    prevrow['pics'].append(thumb(im))
                    prevrow['pairTime']=pair_time
                rim=np.repeat(g[...,None],3,axis=2)
                rim[mask&~nd.binary_erosion(mask)]=[255,164,50]
                v=[mask.mean()*100,texture[0],None,record['nObjects'],None,None,None,texture[3],None,None,None,texture[4],None,None,None]
                if sx:v.append(None)
                rows.append(a.row(v,[thumb(g),thumb(processed),thumb(rim)],'Review','',j/fps))
                rows[-1].update(background=record['background28'],shi=shi(mask),slope=fixed['gapAreaSlope'],gapstats=gap_stats(mask,fixed))
                if dark:
                    dm,corrected,outline,stats,qc=dark28.measure(g)
                    rows[-1].update(darkQC=qc,darkStats=stats,darkPics=[thumb(corrected),thumb(outline)])
                    z.writestr(f'dark/{j+1:03}.png',b.native.png_bytes(dm.astype('uint8')*255))
                prev=g;first=current
            z.writestr('vectors.csv',buf.getvalue())
        if native:eligible=regions26.add(seq,rows,cols,shifts,meta,z,thumb)
        if dark:
            meta['dark_index']=len(cols)
            cols.extend(dark28.COLUMNS)
            for row in rows:row['v'].extend(row.pop('darkStats'))
            z.writestr('Dark regions.txt','White pixels in dark/ are complete dark candidates of 26 to 360 px squared, after local shading correction and watershed. Empty masks on low contrast frames are withheld. These are single-frame patterns, not persistent regions or verified cells.')
        meta.update(dense=native,eligible_regions=eligible,near_limit=near_limit)
        z.writestr('calibration.json',json.dumps(dict(method=mode,x_um_px=sx,y_um_px=sy,spans=meta['spans'],note=scale_note,fps=fps,practice=bool(c.get('practice'))),ensure_ascii=False))
        z.writestr('Read me.txt',scale_note+' Region centres are crop-relative candidates, not cell counts. Use only rows marked 1 for use_for_count. '+'White = automatic bright gap pixels on centre crops. Check the overlays. Vectors are in crop pixels (+x right, +y down). Rejected windows and pair velocities are blank. Each time is the pair midpoint.')
    extra,issues=summary(engine,records,p)
    meta.update(width=g.shape[1],height=g.shape[0],gap_warnings=list(map(str,issues))[:6])
    for j,(r,(vals,status,why)) in enumerate(zip(rows,extra)):
        v=r['v']
        v[5],v[6],v[12],v[4],v[13],v[14]=vals
        q=r['background']
        if q['qc']=='Withheld':
            for index in (4,5,6,12,13,14):v[index]=None
            status='Withheld'
        elif q['qc']=='Review' and status=='Pass':status='Review'
        r['gapQC']=status
        r['note']=guard28.text(q)+' Automatic gap mask. '+('Gap score withheld. ' if v[5] is None else 'Inspect orange outlines. ')
        if v[7] is None:r['note']+='No reliable texture length. '
        if j==n-1:r['note']+='End of sequence. No next pair.'
        elif v[2] is None:r['note']+='Motion withheld for low vector coverage.'
        else:r['note']+=f'Motion to frame {j+2} at {r["pairTime"]:.4g} s (midpoint).'
        r['motionQC']='End' if j==n-1 else 'Withheld' if v[2] is None else 'Near displacement limit' if v[2]/fps>=9 else 'Available'
        if r['motionQC']=='Near displacement limit':r['note']+=' Caution near the 12 px search limit.'
        if native:r['note']+=' Dense regions · '+r['dense']['qc']+'.'
        if dark:r['note']+=' Dark mask · '+r['darkQC']+'.'
        if why:r['note']+=' '+str(why).split(';')[0].strip().rstrip('.')+'.'
    counts=[sum(r['v'][k] is not None for r in rows) for k in (5,7,2)]
    notes=[f'{counts[0]}/{n} gap scores, {counts[1]}/{n} texture lengths and {counts[2]}/{n-1} motion pairs available. Automatic masks have not been manually reviewed.',
           f'{fps:g} fps. Centre {crop:g}% of each dimension. Iraw01 corrects background, filters noise and removes column offsets. Original gap scores are relative to this run. Inspect orange outlines before comparing.',
           'Texture uses camera grayscale with local background removal. A blank value means insufficient evidence. Gap area and count describe the automatic mask even when the score is withheld.',
           'PIV uses 48 px windows with half overlap. Each frame carries motion to the next. Cyan arrows show 3x displacement. Orange crosses mark rejected windows. At least 30% coverage and four vectors are required.',
           'Changing texture and camera motion can bias apparent speed. These measures cannot establish cell counts, adhesion or blood flow. Use Gap analysis to correct masks separately.']
    notes.insert(1,scale_note)
    if dark:notes.insert(1,'Dark regions use local shading correction and watershed. Cyan outlines show complete 26–360 pixel regions before temporal matching. Low contrast suppresses geometry. Sizes depend on resolution. Only bright gaps feed gap scores.')
    if native:
        notes.insert(2,f'{eligible}/{n} frames with persistent dark regions. Marker watershed separates narrow links. Matches use a 3.5 px radius after PIV alignment where available. Overlap can hide aggregates or split one structure into several.')
    else:notes.insert(2,'Dense-region counting requires native 640 × 480 frames. Gap, texture and motion measurements remain available.')
    notes.append(f'{near_limit} pairs near the search limit (9 px/frame or higher). Check these displacements carefully.')
    if compact:notes.append('Input fingerprints refer to grayscale crops prepared in the browser.')
    if c.get('practice'):notes.insert(0,'Synthetic practice only. This changing texture has no verified aggregation. Gap geometry remains visible when quality checks withhold normalized scores.')
    d=reports.finish(b.json_safe(dict(title='EMBIO · Combined analysis',mode='movie',demo=bool(c.get('practice')),meta=meta,rows=rows,cols=cols,notes=notes)))
    d['downloads']['evidence']=reports.b64(data.getvalue())
    return d
