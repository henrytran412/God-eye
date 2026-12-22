from core import *
from PIL import Image
def part(job):
    ids=job; A=[np.asarray(Image.open(frames()[i]["image"]).convert("L"),np.uint8)[::1,::1] for i in ids]; return np.stack(A)
if __name__=="__main__":
    print({Image.open(f["image"]).size for f in frames()[::100]})
    for s,lo,hi in(("s02",0,24),("s03",24,1057),("s04",1057,1620)):
        ids=np.linspace(lo,hi-1,min(120,hi-lo)).astype(int); X=np.concatenate(pmap(part,[ids[k::12] for k in range(12)],12,1))
        M=(np.median(X,0) if s!="s04" else X.mean(0)).astype(np.float32); np.save(HERE/f"avg_{s}.npy",M); print(s,X.shape,M.mean())
