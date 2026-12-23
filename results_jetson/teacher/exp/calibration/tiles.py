from abscal import *
np.set_printoptions(precision=1,suppress=True,linewidth=170)
R=36
def surf(L,uv,w,r=R):
    """normalised correlation of point weights with image layer over integer shifts"""
    g=np.arange(-r,r+1); out=np.zeros((2*r+1,)*2,np.float32); base=uv; W=w-w.mean(); sw=np.sqrt((W**2).sum())
    for a,dy in enumerate(g):
        v=np.stack([samp(L,base+[dx,dy]) for dx in g]); v=v-v.mean(1,keepdims=True); out[a]=(v@W)/(np.sqrt((v**2).sum(1))*sw+1e-6)
    return out
def peak(C,r=R):
    a,b=np.unravel_index(C.argmax(),C.shape); far=C.copy(); far[max(0,a-8):a+9,max(0,b-8):b+9]=-1; amb=far.max()
    ok=2<a<2*r-2 and 2<b<2*r-2
    # information: how fast the score falls in each direction around the peak
    yy,xx=np.mgrid[-2:3,-2:3]; P=C[a-2:a+3,b-2:b+3] if ok else np.zeros((5,5)); A=np.c_[np.ones(25),xx.ravel(),yy.ravel(),xx.ravel()**2/2,xx.ravel()*yy.ravel(),yy.ravel()**2/2]
    c=np.linalg.lstsq(A,P.ravel(),rcond=None)[0]; return np.array([b-r,a-r],float),C.max(),amb,ok,-np.array([[c[3],c[4]],[c[4],c[5]]])
def tiles(name,p=np.zeros(8),step=110,half=110):
    d=Data(name); out=[]; k,t=pmat(p,d.K,d.T); uv,ok=proj(d.X,k,t); L=d.lay("paint",2.0)
    for y in range(110,1190,step):
        for x in range(110,1900,step):
            m=ok&(np.abs(uv[:,0]-x)<half)&(np.abs(uv[:,1]-y)<half)
            if m.sum()<60 or (d.w[m]>.2).sum()<8: continue
            C=surf(L,uv[m],d.w[m]); s,c,amb,good,I=peak(C)
            if good and c>.35 and amb<c-.06: out.append(("paint",x,y,*s,c,amb,float(np.median(np.linalg.norm(d.X[m][d.w[m]>.2][:,:2],axis=1))),I,d.X[m][d.w[m]>.2].mean(0),uv[m][d.w[m]>.2].mean(0)))
    uv,ok=proj(d.E,k,t); L=d.lay("grad",1.5); rg=np.hypot(d.E[:,0],d.E[:,1])
    for y in range(80,700,160):
        for x in range(40,1900,60):
            m0=ok&(np.abs(uv[:,0]-x)<40)&(np.abs(uv[:,1]-y)<100)
            if m0.sum()<6: continue
            m=m0&(np.abs(rg-np.median(rg[m0]))<3)
            if m.sum()<6: continue
            g=np.arange(-R,R+1); c=np.array([samp(L,uv[m]+[dx,0]).mean() for dx in g]); j=c.argmax(); far=c.copy(); far[max(0,j-6):j+7]=-1
            if 2<j<2*R-2 and c[j]>2.0 and far.max()<.8*c[j]: out.append(("edge",x,y,g[j],np.nan,c[j],far.max(),float(np.median(rg[m])),None,d.E[m].mean(0),uv[m].mean(0)))
    return name,out
if __name__=="__main__":
    T=dict(pmap(tiles,["s03a","s03b","s04"],3,1)); pickle.dump(T,open(HERE/"tiles.pkl","wb"))
    for n,o in T.items():
        print(n,"paint tiles",sum(t[0]=="paint" for t in o),"edge tiles",sum(t[0]=="edge" for t in o))
        if n!="s03b":
            for t in o: print("  ",t[0],"u,v",t[1:3],"shift needed",np.round([t[3],t[4]],1),"score",round(float(t[5]),2),"next",round(float(t[6]),2),"range",round(t[7]))
