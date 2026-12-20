"""Independent, exploratory dark-pattern measurements. No gap-score substitution."""
import numpy as np
from scipy import ndimage as nd
import dense

COLUMNS=[
 ('Dark coverage','%','Share of the image occupied by the selected dark regions.'),
 ('Dark region count','','Complete dark regions detected in this frame, before temporal matching.'),
 ('Mean dark diameter','px','Mean equal-area diameter of complete dark regions. This is a pattern size, not cell diameter.'),
 ('Median dark area','px²','Middle area of complete dark regions in this frame.'),
]
def measure(g):
    z,sd=dense.score(g)
    # Use the same single-frame candidate mask as the central dense threshold.
    pts,sizes,lab,ids=dense.candidate(z,sd,.40)
    keep=np.zeros(int(lab.max())+1,bool)
    keep[ids]=True
    mask=keep[lab]
    n=len(sizes)
    qc='Low contrast' if sd<2.4 else 'No complete regions' if not n else 'Few regions' if n<15 else 'Descriptive'
    stats=[None]*4 if sd<2.4 else [100*mask.mean(),n,float(2*np.mean(np.sqrt(sizes/np.pi))) if n else None,float(np.median(sizes)) if n else None]
    corrected=np.uint8(np.clip(134-44*z,0,255))
    outline=np.repeat(g[...,None],3,axis=2)
    outline[mask&~nd.binary_erosion(mask)]=[0,238,235]
    return mask,corrected,outline,stats,qc

