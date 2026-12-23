from fitcal import *
import tiles as TL
def grass(name):
    """grass against asphalt/kerb: bright in LiDAR, dark in the day image. Matched as |local contrast| of smooth region boundaries"""
def measure(job):
    name,q=job; d=Data(name); k,t=pm(np.array(q,float),d.K,d.T); r=14; out=[]
    uv0,_=proj(d.X,d.K,d.T); uv,ok=proj(d.X,k,t); L=d.lay("paint",1.5)
    for y in range(80,1190,70):
        for x in range(60,1900,70):
            m=ok&(np.abs(uv[:,0]-x)<80)&(np.abs(uv[:,1]-y)<60)
            if m.sum()<30 or (d.w[m]>.2).sum()<6: continue
            C=surf(L,uv[m],d.w[m],r); s,c,amb,good,I=peak(C,r); w=d.w[m]>.2
            if good and c>.55: 
                X=d.X[m][w].mean(0); a,b=proj(X[None],d.K,d.T)[0][0],proj(X[None],k,t)[0][0]; tot=b+s-a; out.append(("paint",a[0],a[1],tot[0],tot[1],c,amb,float(np.hypot(*X[:2])),I,X,None,*s))
    # silhouettes: each pole/trunk side separately, one-sided: near surface left or right of the jump
    E=np.load(HERE/f"static_{name}.npz")["E"]; side=E[:,-1]; uv,ok=proj(d.E,k,t); L=d.lay("grad",1.2); rg=np.hypot(d.E[:,0],d.E[:,1]); done=np.zeros(len(uv),bool)
    for i in np.argsort(uv[:,1]):
        if done[i] or not ok[i] or not(15<uv[i,0]<1905 and 5<uv[i,1]<1190): continue
        m=ok&(np.abs(d.E[:,0]-d.E[i,0])<.6)&(np.abs(d.E[:,1]-d.E[i,1])<.6)&(uv[:,1]>3)&(uv[:,1]<1195)&(uv[:,0]>15)&(uv[:,0]<1905); done|=m
        if m.sum()<5 or np.ptp(d.E[m][:,2])<.8 or min((side[m]>0).sum(),(side[m]<0).sum())<2: continue     # an upright seen from both sides
        g=np.arange(-r,r+1); c=np.array([samp(L,uv[m]+[dx,0]).mean() for dx in g]); j=c.argmax(); far=c.copy(); far[max(0,j-4):j+5]=-1
        if 1<j<2*r-1 and c[j]>1.8 and far.max()<.75*c[j]:
            X=d.E[m].mean(0); a,b=proj(X[None],d.K,d.T)[0][0],proj(X[None],k,t)[0][0]; out.append(("edge",a[0],a[1],b[0]+g[j]-a[0],np.nan,c[j],far.max(),float(np.hypot(*X[:2])),None,X,None,g[j],np.nan))
    return name,out
if __name__=="__main__":
    S={"focal":[9.6,-.6,-1.7,.6,-1.7,0,0,0,0,0],"trans":[-.5,-1.2,-3.4,0,0,-.3,-18.2,-7.3,0,0]}; J=[(n,q) for q in S.values() for n in("s03a","s03b")]; O=pmap(measure,J,4,1); D=Data("s03a")
    ts={"focal":O[0][1]+O[1][1],"trans":O[2][1]+O[3][1]}; pickle.dump((S,ts),open(HERE/"it2.pkl","wb"))
    for st,o in ts.items():
        p=[x for x in o if x[0]=="paint"]; e=[x for x in o if x[0]=="edge"]; print("\nstart",st,"paint",len(p),"edge",len(e)); 
        for lo,hi in((0,20),(20,25),(25,32),(32,40),(40,70)):
            s=np.array([x[11:13] for x in p if lo<=x[7]<hi]); h=np.array([x[11] for x in e if lo<=x[7]<hi]); print(f"  range {lo}-{hi}: paint n {len(s)} leftover",np.median(s,0).round(1) if len(s) else "","| uprights n",len(h),"leftover du",np.median(h).round(1) if len(h) else "",sorted(int(z) for z in h))
        for m in("rot","rot+fx,fy","rot+trans","rot+fx,fy+trans","all"): r=fitm(m,D,o); err=res(r.x,m,D,o,False)*1.5; E1=err[-0:]; print("  ",f"{m:16s} med {np.median(np.abs(err)):.2f} p90 {np.percentile(np.abs(err),90):.2f}",full(r.x,m).round(1),"edges only",np.median(np.abs(res(r.x,m,D,e,False)*2)).round(2) if e else "","shift at parked cars (u1350-1584,v330-440)",*[tuple((lambda q:(proj(q,*pm(full(r.x,m),D.K,D.T))[0]-proj(q,D.K,D.T)[0])[0].round(1))(np.array([X]))) for X in ([34.,-20.5,.6],[38.,-20.,.6])])
