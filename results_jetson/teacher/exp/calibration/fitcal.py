from tiles import *
from scipy.optimize import least_squares
T=pickle.load(open(HERE/"tiles.pkl","rb"))
def sel(o): return [t for t in o if (t[0]=="edge") or (t[5]>.55 and t[5]-t[6]>.08)]
SC=np.array([1,1,1,.1,.1,1,1,1,1.,1.])          # mrad, 0.1 %, cm ; last two: principal point px
def pm(q,K,Tm):
    k,t=pmat(np.r_[q[:3]*1,q[3:5],q[5:8]],K,Tm); k=k.copy(); k[0,2]+=q[8]; k[1,2]+=q[9]; return k,t
MOD={"rot":[0,1,2],"rot+f":[0,1,2,3],"rot+fx,fy":[0,1,2,3,4],"rot+trans":[0,1,2,5,6,7],"rot+fx,fy+trans":[0,1,2,3,4,5,6,7],"rot+fx,fy+pp":[0,1,2,3,4,8,9],"all":list(range(10))}
PRI=np.array([20,20,20,5,5,15,15,15,30,30.])     # weak prior widths: mrad, %, cm, px
def full(p,m):
    q=np.zeros(10); q[MOD[m]]=p
    if m=="rot+f": q[4]=q[3]
    return q
def res(p,m,D,ts,prior=True):
    k,t=pm(full(p,m),D.K,D.T); X=np.array([x[9] for x in ts]); u0,_=proj(X,D.K,D.T); u1,_=proj(X,k,t); e=[]
    for i,x in enumerate(ts):
        d=u1[i]-u0[i]
        if x[0]=="edge": e+= [(d[0]-x[3])/2.0]
        else:                                                      # along a stripe the match is loose: weight by the peak's shape
            I=np.asarray(x[8]); w,V=np.linalg.eigh(I); w=np.clip(w/np.abs(w).max(),.05,1); r=V.T@(d-np.array([x[3],x[4]])); e+=list(np.sqrt(w)*r/1.5)
    e=np.array(e); return np.r_[e,p/PRI[MOD[m]]] if prior else e
def fitm(m,D,ts): 
    r=least_squares(res,np.zeros(len(MOD[m])),args=(m,D,ts),loss="soft_l1",f_scale=1.5,x_scale=PRI[MOD[m]]/5); return r
if __name__=="__main__":
    D=Data("s03a"); a,b=sel(T["s03a"]),sel(T["s03b"]); al=a+b; print("tiles a,b",len(a),len(b))
    same=[(np.hypot(x[3]-y[3],x[4]-y[4])) for x in a for y in b if x[0]==y[0]=="paint" and x[1:3]==y[1:3]]; print("same tile, first half vs second half, shift difference px: median",np.median(same).round(2),"p90",np.percentile(same,90).round(2),len(same))
    rng=np.random.default_rng(0); blocks=np.array([int(x[1]//330)*10+int(x[2]//300) for x in al])
    med=lambda e:np.median(np.abs(e*1.5))
    print("null error px",med(res(np.zeros(3),"rot",D,al,False)).round(2))
    for m in MOD:
        r=fitm(m,D,al); tr=fitm(m,D,a); cv=np.concatenate([res(fitm(m,D,[x for x,k in zip(al,blocks) if k!=B]).x,m,D,[x for x,k in zip(al,blocks) if k==B],False) for B in np.unique(blocks)])
        print(f"{m:16s} fit err {med(res(r.x,m,D,al,False)):.2f} | fit on 1st half, 2nd half err {med(res(tr.x,m,D,b,False)):.2f} | left-out image blocks med {med(cv):.2f} p90 {np.percentile(np.abs(cv*1.5),90):.2f}",full(r.x,m).round(2))
