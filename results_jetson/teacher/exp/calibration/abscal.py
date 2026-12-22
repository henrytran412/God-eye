"""LiDAR to camera, label-free: painted markings (reflectivity) and silhouettes (depth edges) against the averaged image."""
import cv2,sys
from core import *
from scipy.optimize import minimize
f0=frames()[30]; K0,T0=f0["K"],f0["l2c"]; NC=np.load(HERE/"night_cal.npz")
def base(s): 
    if s!="s04": return K0,T0
    T=T0.copy(); T[:3]=NC["R"]@T0[:3]; return NC["K"],T
def highpass(X):
    """LiDAR paint contrast: intensity over the running median along its own ring, x range"""
    out=np.zeros(len(X)); 
    for r in np.unique(X[:,0]):
        k=np.where(X[:,0]==r)[0]; k=k[np.argsort(X[k,1])]; v=X[k,5]*(X[k,6]/30); n=len(k)
        med=np.array([np.median(v[max(0,j-20):j+21]) for j in range(n)]); out[k]=np.clip(v/np.maximum(med,1e-3)-1.15,0,2)
    return out
class Data:
    def __init__(s,name,img=None):
        d=np.load(HERE/f"static_{name}.npz"); S=d["S"]; E=d["E"]; s.K,s.T=base(name); M=np.load(HERE/f"avg_{img or name}.npy")
        lo,hi=np.percentile(M,[1,99.5]); M=np.clip((M-lo)/(hi-lo),0,1)**(.6 if name=="s04" else 1); s.M=M
        s.w=highpass(S); s.X=S[:,2:5]; far=S[:,6]<60; k=far&(s.X[:,2]<1.2); s.X,s.w=s.X[k],s.w[k]          # near-road surfaces
        a=E[:,7+0] if False else E[:,-1]; az=np.arctan2(E[:,3],E[:,2])+a*.5*2*np.pi/2048; r=np.hypot(E[:,2],E[:,3]); s.E=np.c_[r*np.cos(az),r*np.sin(az),E[:,4]]
        hp=M-cv2.medianBlur((M*255).astype(np.uint8),61)/255.; s.paint=np.clip(hp-.08,0,.4).astype(np.float32)
        gx=np.abs(cv2.Sobel(cv2.GaussianBlur(M.astype(np.float32),(0,0),1.2),cv2.CV_32F,1,0)); s.grad=np.minimum(gx/(cv2.GaussianBlur(gx,(0,0),25)+.02),6)
        s.cache={}
    def lay(s,n,sig):
        if (n,sig) not in s.cache: s.cache[n,sig]=cv2.GaussianBlur(getattr(s,n),(0,0),sig)
        return s.cache[n,sig]
def pmat(p,K,T):
    """p: rotation mrad (3), focal % (2), translation cm (3)"""
    p=np.r_[p,np.zeros(8-len(p))]; k=K.copy(); k[0]*=[1+p[3]/100,1+p[3]/100,1]; k[1]*=[1,1+p[4]/100,1]; R=cv2.Rodrigues(np.asarray(p[:3])*1e-3)[0]; t=T.copy(); t[:3]=R@T[:3]; t[:3,3]+=p[5:8]*.01; return k,t
def proj(X,k,t): c=np.c_[X,np.ones(len(X))]@t.T; q=c[:,:3]@k.T; return q[:,:2]/np.maximum(q[:,2:],1e-3),c[:,2]>1
def samp(L,uv): return cv2.remap(L,uv[:,0].astype(np.float32)[None],uv[:,1].astype(np.float32)[None],cv2.INTER_LINEAR,borderValue=0)[0]
def paint(p,d,sig,m=None):
    uv,ok=proj(d.X,*pmat(p,d.K,d.T)); v=samp(d.lay("paint",sig),uv)*ok; w=d.w; i=(uv[:,0]>5)&(uv[:,0]<1914)&(uv[:,1]>5)&(uv[:,1]<1194)&ok
    if m is not None: i=i&m
    v,w=v[i],w[i]; return ((v-v.mean())*(w-w.mean())).mean()/(v.std()*w.std()+1e-9)
def edge(p,d,sig,m=None):
    uv,ok=proj(d.E,*pmat(p,d.K,d.T)); i=(uv[:,0]>5)&(uv[:,0]<1914)&(uv[:,1]>5)&(uv[:,1]<1194)&ok
    if m is not None: i=i&m
    L=d.lay("grad",sig); return (samp(L,uv)[i].mean()-L.mean())/L.std()
def fit(fn,d,free=5,m=None,sigs=(8,4,2),p0=None):
    p=np.zeros(free) if p0 is None else np.array(p0,float)
    for s in sigs:
        step=np.r_[[6,6,8,1.5,1.5,5,5,5][:free]]*s/8; sim=np.vstack([p,p+np.diag(step)]); r=minimize(lambda q:-fn(q,d,s,m),p,method="Nelder-Mead",options=dict(initial_simplex=sim,maxiter=260,xatol=.02,fatol=1e-5)); p=r.x
    return p
PROBE=np.array([[300,300],[960,300],[1600,300],[600,700],[1400,600]],float)
def shift(p,K,T,depth=38.):
    """what the correction does to pixels: a point seen at (u,v), depth 38 m, moves by"""
    r=np.c_[(PROBE-K[[0,1],[2,2]])/K[[0,1],[0,1]],np.ones(len(PROBE))]*depth; X=(np.c_[r,np.ones(len(r))]@np.linalg.inv(T).T)[:,:3]; return proj(X,*pmat(p,K,T))[0]-PROBE
