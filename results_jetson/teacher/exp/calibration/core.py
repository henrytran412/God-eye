import ast, json, os, pickle, sys
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ.setdefault(v,"1")
from pathlib import Path
import numpy as np
from sklearn.cluster import DBSCAN
HERE=Path(__file__).parent; ROOT=Path("D:/Thucbao/Du hoc/SJSU/Fall 2026/GhostGuard"); OUT=ROOT/"jetson_artifacts/out"
V5=dict(CAR_L=4.25,CAR_W=1.70,CAR_H=1.40); SRC=dict(CAR_L=4.27,CAR_W=1.88,CAR_H=1.56)
T=dict(np=np,DBSCAN=DBSCAN,CELL=4.0,L_RANGE=(3.6,5.6),W_RANGE=(1.6,2.2),H_RANGE=(1.35,2.4),**V5)
_t=ast.parse((OUT/"teacher_inputs/label_free_teacher.py").read_text(encoding="utf-8-sig"))
_t.body=[n for n in _t.body if isinstance(n,ast.FunctionDef) and n.name not in("main","as_np")]
exec(compile(_t,"lft","exec"),T)
class NS: 
    def __getattr__(s,k): return T[k]
L=NS()
def size(p): T.update(p)
_F=_Y=None
def frames():
    global _F
    if _F is None: _F=pickle.load(open(HERE/"frames.pkl","rb"))
    return _F
def yolo():
    global _Y
    if _Y is None: _Y=json.load(open(OUT/"teacher/yolo_eval1620.json"))
    return _Y
CARS={"CAR","VAN","EMERGENCY_VEHICLE"}; HEAVY={"TRUCK","TRAILER","BUS"}
def corners(b):
    """8 corners, b = x y z_bottom w l h yaw."""
    c,s=np.cos(b[6]),np.sin(b[6]); u=np.array([1,1,-1,-1,1,1,-1,-1])*b[4]/2; v=np.array([1,-1,-1,1]*2)*b[3]/2; z=np.array([0]*4+[1]*4)*b[5]
    return np.stack([b[0]+u*c-v*s,b[1]+u*s+v*c,b[2]+z],1)
def proj_gt(b,f):
    """clipped cuboid outline as converter does, or None if not in image/range"""
    p=np.c_[corners(b),np.ones(8)]@f["l2c"].T; fg=p[:,2]>.1
    if not fg.any(): return None
    q=p[fg,:3]@f["K"].T; q=q[:,:2]/q[:,2:]; W,H=f["WH"]; a,b2=np.maximum(q.min(0),0),np.minimum(q.max(0),[W,H])
    return None if (b2<=a).any() else np.r_[a,b2]
def gts(f,types=CARS):
    out=[]
    for uid,t,b,occ in f["gt"]:
        if t in types and 0<=b[0]<=102.4 and -51.2<=b[1]<=51.2:
            r=proj_gt(b,f)
            if r is not None: out.append((uid,t,b,occ,r))
    return out
def cloud(f):
    Q=np.load(HERE/f"pc/{f['i']}.npy"); P=Q[:,:3].astype(np.float64); pc=np.c_[P,np.ones(len(P))]@f["l2c"].T
    uv=np.full((len(P),2),-1e9); m=pc[:,2]>.5; uv[m]=(pc[m,:3]@f["K"].T)[:,:2]/pc[m,2:3]
    return P,Q,uv
def insel(uv,b,s=.08):
    mx,my=s*(b[2]-b[0]),s*(b[3]-b[1]); return (uv[:,0]>=b[0]+mx)&(uv[:,0]<=b[2]-mx)&(uv[:,1]>=b[1]+my)&(uv[:,1]<=b[3]-my)
def pmap(fn,jobs,n=14,chunk=8):
    from multiprocessing import Pool
    with Pool(n) as p: return p.map(fn,jobs,chunksize=chunk)
def err(b,g):
    """signed: along ray (+ = farther), across (+ = left)"""
    u=g[:2]/np.linalg.norm(g[:2]); e=np.asarray(b[:2])-g[:2]; return e@u, e@np.array([-u[1],u[0]])
