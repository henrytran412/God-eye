import cv2; from core import *
from scipy.optimize import least_squares
def edge(M,s):
    lo,hi=np.percentile(M,[.5,99]); M=np.clip((M-lo)/(hi-lo),0,1)**(.5 if s=="s04" else 1); M=cv2.createCLAHE(4.0,(12,12)).apply((M*255).astype(np.uint8)); return cv2.GaussianBlur(M,(0,0),1.5).astype(np.float32)
I={s:edge(np.load(HERE/f"avg_{s}.npy"),s) for s in("s02","s03","s04")}; K=frames()[30]["K"]
def refine(a,b,H,win=45,rad=30,its=4):
    W,Hh=1920,1200
    for it in range(its):
        B=cv2.warpPerspective(I[b],np.linalg.inv(H),(W,Hh)); r=max(8,rad//(it+1)); P=[];Q=[]
        for y in range(80,1130,30):
            for x in range(80,1850,30):
                t=I[a][y-win:y+win+1,x-win:x+win+1]; s=B[max(0,y-win-r):y+win+r+1,max(0,x-win-r):x+win+r+1]
                if t.shape!=(2*win+1,)*2 or s.shape!=(2*(win+r)+1,)*2 or t.std()<12 or s.min()==0 and (s==0).mean()>.05: continue
                c=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED); _,v,_,m=cv2.minMaxLoc(c)
                if v<.55 or min(m)<2 or max(m)>2*r-2: continue
                # reject patches with a straight edge only: the peak must be sharp both ways
                w=c[m[1]-2:m[1]+3,m[0]-2:m[0]+3]; e=min(v-w[2,0],v-w[2,4],v-w[0,2],v-w[4,2])
                if e<.02: continue
                p=np.array([x+m[0]-r,y+m[1]-r,1.]); q=H@p; P.append((x,y)); Q.append(q[:2]/q[2])
        P,Q=np.float64(P),np.float64(Q); H,mk=cv2.findHomography(P,Q,cv2.USAC_MAGSAC,3.0,maxIters=20000); mk=mk.ravel()>0
        print("  iter",it,"patches",len(P),"inliers",mk.sum())
    return P[mk],Q[mk],H
def model(p,P):
    """same camera centre: day ray, small rotation, night focal scale + radial term about the principal point"""
    r=np.c_[(P-K[[0,1],[2,2]])/K[[0,1],[0,1]],np.ones(len(P))]; r=r@cv2.Rodrigues(p[:3]*1e-3)[0].T; n=r[:,:2]/r[:,2:]; k=1+p[3]+p[4]*(n**2).sum(1,keepdims=True); return n*k*K[[0,1],[0,1]]+K[[0,1],[2,2]]
for a,b,s0 in(("s03","s04",1.05),("s02","s03",1.0)):
    c=K[[0,1],[2,2]]; H=np.array([[s0,0,c[0]*(1-s0)],[0,s0,c[1]*(1-s0)],[0,0,1.]]); print(a,"->",b); P,Q,H=refine(a,b,H)
    np.savez(HERE/f"reg_{a}{b}.npz",P=P,Q=Q,H=H); print("  homography residual px median",np.median(np.linalg.norm(cv2.perspectiveTransform(P[None],H)[0]-Q,axis=1)).round(2),"spread",np.ptp(P,0))
    for nm,free in(("rotation only",3),("+focal",4),("+radial",5)):
        g=lambda p:(model(np.r_[p,np.zeros(5-len(p))],P)-Q).ravel(); r=least_squares(g,np.zeros(free),x_scale=[1,1,1,.01,.01][:free],loss="soft_l1"); e=np.linalg.norm(g(r.x).reshape(-1,2),axis=1); print("  ",nm,r.x.round(4),"median px",np.median(e).round(2),"p90",np.percentile(e,90).round(2))
