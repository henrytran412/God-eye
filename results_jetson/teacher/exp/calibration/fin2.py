from final_cal import *
import pandas as pd
from scipy.linalg import rq
S,ts=pickle.load(open(HERE/"it2.pkl","rb")); D=Data("s03a"); P=[x for x in ts["trans"] if x[0]=="paint"]; m="rot+fx,fy"; q=full(fitm(m,D,P).x,m); k,t=pm(q,K0,T0); H=np.load(HERE/"reg_s03s04.npz")["H"]
def night(k,t):
    kn,Rn=rq(H@k); sg=np.diag(np.sign(np.diag(kn))); kn,Rn=kn@sg,sg@Rn; kn/=kn[2,2]; tn=t.copy(); tn[:3]=Rn@t[:3]; return kn,tn
kn,tn=night(k,t); np.savez(HERE/"cal_v2.npz",K_day=k,l2c_day=t,K_night=kn,l2c_night=tn,H=H,q=q)
print("params rot mrad, fx% fy%",q[:5].round(2)); print("K_day",k.round(2).tolist(),"\nl2c_day",t.round(6).tolist(),"\nK_night",kn.round(2).tolist(),"\nl2c_night",tn.round(6).tolist())
print("paint tiles by quarter of image, leftover px (measured minus fitted):")
u0=proj(np.array([x[9] for x in P]),K0,T0)[0]; u1=proj(np.array([x[9] for x in P]),k,t)[0]; M=np.array([x[3:5] for x in P],float); L=M-(u1-u0)
for a,b,c,d in((0,700,0,350),(700,1300,0,350),(1300,1920,0,480),(0,700,350,1200),(700,1300,350,1200),(1300,1920,480,1200)):
    s=(u0[:,0]>=a)&(u0[:,0]<b)&(u0[:,1]>=c)&(u0[:,1]<d); print("  u",a,b,"v",c,d,"n",s.sum(),"needed",np.median(M[s],0).round(1) if s.any() else "","left after fit",np.median(L[s],0).round(1) if s.any() else "")
print("depth-edge score (independent cue, higher = better)")
for n in("s03a","s03b","s04"):
    d=Data(n); cals={"file":(K0,T0),"new day":(k,t)} if n!="s04" else {"file":(K0,T0),"homography only":night(K0,T0),"homography+day":(kn,tn)}
    for c,(kk,tt) in cals.items():
        uv,ok=proj(d.E,kk,tt); i=ok&(uv[:,0]>5)&(uv[:,0]<1914)&(uv[:,1]>5)&(uv[:,1]<1194); G=d.lay("grad",2.); print("  ",n,c,round(float((samp(G,uv)[i].mean()-G.mean())/G.std()),2))
# labels as diagnosis: is the sideways gap in the label itself? compare label faces with the car's own points
D2=pd.read_pickle("cd.pkl"); R=pickle.load(open("v5.pkl","rb")); rows=[]
for r in D2.itertuples():
    f=frames()[r.i]; g=next(x for x in f["gt"] if x[0]==r.uid)[2]; Pt,_,_=cloud(f); d=Pt[:,:2]-g[:2]; c,s=np.cos(g[6]),np.sin(g[6]); a=d@[c,s]; b=d@[-s,c]; z=Pt[:,2]-g[2]; i=(np.abs(a)<g[4]/2+.6)&(np.abs(b)<g[3]/2+.6)&(z>.3)&(z<g[5]+.3)
    if i.sum()<8: rows.append([np.nan]*6); continue
    to=-g[:2]; A=1 if to@[c,s]>0 else -1; B=1 if to@[-s,c]>0 else -1; fa=g[4]/2-np.percentile(A*a[i],95); fb=g[3]/2-np.percentile(B*b[i],95); K,T=(k,t) if r.seq=="s03" else (kn,tn); p=np.c_[corners(g),np.ones(8)]@T.T; uv=p[:,:3]@K.T; uv=uv[:,:2]/uv[:,2:]; lo,hi=uv.min(0),uv.max(0)
    rows.append([fa,fb,*(np.r_[lo,hi]-[r.q0,r.q1,r.q2,r.q3])])
D2[["gap_end","gap_side","nL","nT","nR","nB"]]=rows
for n,e in(("day standing",D2[(D2.seq=="s03")&(D2.sp<.3)]),("day moving",D2[(D2.seq=="s03")&(D2.sp>2)]),("night standing",D2[(D2.seq=="s04")&(D2.sp<.3)]),("night moving",D2[(D2.seq=="s04")&(D2.sp>2)])):
    w=1/e.groupby("uid").i.transform("size"); cm=e.groupby("uid")[["gap_end","gap_side","nL","nT","nR","nB","rng"]].median(); old=np.stack([e.p0-e.q0,e.p1-e.q1,e.p2-e.q2,e.p3-e.q3],1)
    print(n,"cars",len(cm),"label face beyond the points, end/side m",cm.gap_end.median().round(2),cm.gap_side.median().round(2),"| cuboid-YOLO L T R B px per-car median: file",np.array([pd.Series(old[:,j],index=e.uid).groupby(level=0).median().median() for j in range(4)]).round(1),"new",cm[["nL","nT","nR","nB"]].median().round(1).tolist())
D2.to_pickle("cd2.pkl")
