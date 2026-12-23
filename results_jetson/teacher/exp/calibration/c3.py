import pandas as pd
from core import *
from scipy.linalg import rq
H=np.load(HERE/"reg_s03s04.npz")["H"]; f=frames()[1100]; M=H@f["K"]; K4,R=rq(M); sg=np.diag(np.sign(np.diag(K4))); K4,R=K4@sg,sg@R; K4/=K4[2,2]; print("night K from day K and homography\n",K4.round(2),"\nrot mrad",(1e3*np.array([R[2,1],R[0,2],R[1,0]])).round(2),"det",np.linalg.det(R).round(3)); np.savez(HERE/"night_cal.npz",K=K4,R=R)
D=pd.read_pickle("cd.pkl"); d=D[D.seq=="s04"].copy(); out=[]
for r in d.itertuples():
    f=frames()[r.i]; g=next(x for x in f["gt"] if x[0]==r.uid)[2]; l=f["l2c"].copy(); l[:3]=R@l[:3]; p=np.c_[corners(g),np.ones(8)]@l.T; q=p[:,:3]@K4.T; q=q[:,:2]/q[:,2:]; a,b=q.min(0),q.max(0); out.append(((a[0]+b[0]-r.q0-r.q2)/2,(a[1]+b[1]-r.q1-r.q3)/2))
d[["du2","dv2"]]=out; d["uc"]=(d.q0+d.q2)/2
for u,e in d.groupby("uid"): 
    for lo,hi in((0,480),(480,960),(960,1440),(1440,1920)):
        x=e[(e.uc>=lo)&(e.uc<hi)]
        if len(x)>3: print(u[:4],"u",lo,hi,"n",len(x),"speed",x.sp.median().round(1),"label minus YOLO centre before",x[["du","dv"]].median().round(1).tolist(),"after",x[["du2","dv2"]].median().round(1).tolist())
