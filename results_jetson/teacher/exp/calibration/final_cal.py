from iter2 import *
def uprights(job):
    """whole poles/trunks: shift where BOTH outer sides sit on image edges"""
    name,q,mode=job; d=Data(name); 
    if name=="s04": Hm=np.load(HERE/"reg_s03s04.npz")["H"]; d3=Data("s03a"); k3,t3=pm(np.array(q,float),d3.K,d3.T); k,t=Hm@k3,t3; k0,t0=Hm@d3.K,d3.T
    else: k,t=pm(np.array(q,float),d.K,d.T); k0,t0=d.K,d.T
    E=np.load(HERE/f"static_{name}.npz")["E"]; side=E[:,-1]; r=14; g=np.arange(-r,r+1,.5); out=[]; uv,ok=proj(d.E,k,t); L=d.lay("grad",1.2); done=np.zeros(len(uv),bool)
    for i in np.argsort(uv[:,1]):
        if done[i] or not ok[i] or not(15<uv[i,0]<1905 and 3<uv[i,1]<1190): continue
        rr=np.hypot(*d.E[i,:2]); m=ok&(np.hypot(*(d.E[:,:2]-d.E[i,:2]).T)<.9)&(uv[:,1]>3)&(uv[:,1]<1195)&(uv[:,0]>15)&(uv[:,0]<1905); done|=m
        l,rt=m&(side<0),m&(side>0)
        if min(l.sum(),rt.sum())<4 or np.ptp(d.E[m][:,2])<1.2: continue
        a=np.array([np.median(samp(L,uv[l]+[dx,0])) for dx in g]); b=np.array([np.median(samp(L,uv[rt]+[dx,0])) for dx in g]); c=np.minimum(a,b); j=c.argmax(); far=c.copy(); far[max(0,j-8):j+9]=-1
        if 2<j<len(g)-3 and c[j]>1.3 and far.max()<.8*c[j]:
            X=d.E[m].mean(0); A,B=proj(X[None],k0,t0)[0][0],proj(X[None],k,t)[0][0]; out.append(("edge",A[0],A[1],B[0]+g[j]-A[0],np.nan,c[j],far.max(),float(np.hypot(*X[:2])),None,X,None,g[j],np.nan))
    return out
CARX=np.array([[34.,-20.5,.6],[38.,-20.,.6],[41.,-14.,.6],[25.,-8.,.6],[26.,8.,.6]])
def eff(q,D): 
    k,t=pm(q,D.K,D.T); return (proj(CARX,k,t)[0]-proj(CARX,D.K,D.T)[0])
def boot(job):
    m,seed,P=job; D=Data.__new__(Data); D.K,D.T=K0,T0; r=np.random.default_rng(seed); bl=np.array([int(x[1]//300)*10+int(x[2]//250) for x in P]); u=np.unique(bl); pk=r.choice(u,len(u)); return full(fitm(m,D,[x for b in pk for x,c in zip(P,bl) if c==b]).x,m)
if __name__=="__main__":
    S,ts=pickle.load(open(HERE/"it2.pkl","rb")); D=Data("s03a"); q0=S["trans"]; U=pmap(uprights,[(n,q,"") for n in("s03a","s03b") for q in(q0,)],2,1); up=U[0]+U[1]
    print("uprights (u,v,range,leftover du after paint-only fit):",[(int(x[1]),int(x[2]),int(x[7]),float(x[11])) for x in up])
    P=[x for x in ts["trans"] if x[0]=="paint"]+up*3                       # few uprights against many overlapping paint tiles
    bl=np.array([int(x[1]//300)*10+int(x[2]//250) for x in P]); best=None
    for m in("rot","rot+fx,fy","rot+trans","rot+fx,fy+trans","all"):
        r=fitm(m,D,P); q=full(r.x,m); cv=np.concatenate([res(fitm(m,D,[x for x,k in zip(P,bl) if k!=B]).x,m,D,[x for x,k in zip(P,bl) if k==B],False)*1.5 for B in np.unique(bl)])
        print(f"{m:16s} med {np.median(np.abs(res(r.x,m,D,P,False)*1.5)):.2f} | left-out blocks med {np.median(np.abs(cv)):.2f} rms(clipped 10) {np.sqrt((np.clip(cv,-10,10)**2).mean()):.2f} | uprights left {np.abs(res(r.x,m,D,up,False)*2).round(1)[:8]} |",q.round(2),"cars:",eff(q,D).round(1).tolist())
    m="rot+fx,fy+trans"; Q=np.array(pmap(boot,[(m,s,P) for s in range(140)],14,5)); q=full(fitm(m,D,P).x,m); sh=np.array([eff(x,D) for x in Q]); print("bootstrap sd of the pixel correction at 5 car spots",sh.std(0).round(1).tolist())
    k,t=pm(q,K0,T0); H=np.load(HERE/"reg_s03s04.npz")["H"]; from scipy.linalg import rq
    kn,Rn=rq(H@k); sg=np.diag(np.sign(np.diag(kn))); kn,Rn=kn@sg,sg@Rn; kn/=kn[2,2]; tn=t.copy(); tn[:3]=Rn@t[:3]; np.savez(HERE/"cal_v2.npz",K_day=k,l2c_day=t,K_night=kn,l2c_night=tn,H=H,q=q)
    print("day K",k.round(2).tolist(),"\nl2c",t.round(5).tolist(),"\nnight K",kn.round(2).tolist(),"\nl2c",tn.round(5).tolist())
    for nm,qq in(("file day calibration",np.zeros(10)),("new day calibration",q)): u=uprights(("s04",qq,"")); print("NIGHT uprights, homography on top of",nm,": n",len(u),"leftover du",[(int(x[1]),float(x[11])) for x in u])
    tg=[x for x in ts["trans"] if x[0]=="paint"]
