"""Dark projected region candidates for the native 448 by 336 EMBIO crop. No cell identity is inferred."""
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
def score(g):
    g=g.astype('f')
    a=nd.gaussian_filter(g,1.35)
    d=nd.uniform_filter(a,29)-a
    sd=float(d.std())
    # Local shading correction and bounded contrast compensation.
    local=np.sqrt(np.maximum(nd.uniform_filter(d*d,49),0))
    return d/np.maximum(local,max(.7*sd,2.4)),sd
def detect(z,level=.40,split=True):
    fg=z>=level
    if split:
        m=(z==nd.maximum_filter(z,9))&(z>=1.12)
        seed,n=nd.label(m)
        lab=watershed(-z,seed,mask=fg,watershed_line=True) if n else seed
    else:
        lab,n=nd.label(fg)
    areas=np.bincount(lab.ravel(),minlength=n+1)
    keep=(areas>=26)&(areas<=360)
    keep[0]=False
    keep[np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]])]=False
    ids=np.flatnonzero(keep)
    pix=np.flatnonzero(keep[lab.ravel()])
    y,x=np.divmod(pix,z.shape[1])
    idx=lab.ravel()[pix]
    coords=np.array([np.bincount(idx,weights=k,minlength=n+1)[ids]/areas[ids] for k in (x,y)]).T
    return coords,areas[ids],lab,ids
def link(a,b):
    # Reciprocal nearest neighbours. Do not assign multiple objects to the same target.
    xy,area=a[:2];uv,size=b[:2]
    if not len(xy) or not len(uv):return np.zeros(len(xy),bool)
    d,j=cKDTree(uv).query(xy)
    _,i=cKDTree(xy).query(uv)
    return (d<=3.5)&(i[j]==np.arange(len(xy)))&(area<=2*size[j])&(size[j]<=2*area)
def support(a,neighbors):
    return np.logical_or.reduce([link(a,b) for b in neighbors]) if neighbors else np.zeros(len(a[0]),bool)
def candidate(z,sd,level=.40):
    if sd<2.4:return (np.empty((0,2)),np.empty(0),np.zeros(z.shape,int),np.empty(0,int))
    return detect(z,level)

