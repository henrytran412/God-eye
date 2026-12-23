"""Static-structure LiDAR points per half recording. No labels.
refl: every 3rd..: per (ring, azimuth bin) median position and intensity over sweeps, so moving cars drop out.
edge: beams whose neighbour in azimuth on the same ring is >1.5 m farther: the near side is an object's silhouette."""
import time
from core import *
AZ=2048
def part(ids):
    o=[]
    for i in ids:
        P=np.load(HERE/f"pc/{i}.npy"); az=np.arctan2(P[:,1],P[:,0]); z=P[:,2]-5.23; r=np.sqrt(P[:,0]**2+P[:,1]**2+z*z)
        a=np.round(az/(2*np.pi)*AZ*2).astype(int)                       # half-column bins
        o.append(np.c_[np.full(len(P),i),P[:,4],a,P[:,:3],P[:,5],r].astype(np.float32)[(P[:,0]>-5)&(np.abs(az)<1.6)&(r>5)])
    return np.concatenate(o)
def static(X):
    key=X[:,1].astype(int)*20000+X[:,2].astype(int)+10000; o=np.lexsort((X[:,7],key)); X,key=X[o],key[o]; u,st,n=np.unique(key,return_index=True,return_counts=True); out=[]
    for s,c in zip(st,n):
        if c<6: continue
        m=X[s+c//2]; near=np.abs(X[s:s+c,7]-m[7])<.15+.003*m[7]
        if near.mean()<.6: continue
        out.append((m[1],m[2],*np.median(X[s:s+c][near][:,3:8],0),c))
    return np.array(out)
if __name__=="__main__":
    t=time.time()
    for s,lo,hi in(("s03a",564,1080),("s03b",1080,1597),("s04",1597,2160)):
        S=static(np.concatenate(pmap(part,np.array_split(np.arange(lo,hi,3),12),12,1))); E=[]
        for r in np.unique(S[:,0]):
            q=S[S[:,0]==r]; q=q[np.argsort(q[:,1])]; d=np.diff(q[:,6]); gap=np.diff(q[:,1])
            for k in np.where(np.abs(d)>1.5)[0]:
                if gap[k]<=4: E.append(np.r_[q[k if d[k]>0 else k+1],1 if d[k]>0 else -1])
        np.savez(HERE/f"static_{s}.npz",S=S,E=np.array(E)); print(s,len(S),"static beams",len(E),"silhouette edges",round(time.time()-t,1))
