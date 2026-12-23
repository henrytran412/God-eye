from core import *
from PIL import Image
def part(ids): return np.stack([np.asarray(Image.open(frames()[i]["image"]).convert("L")) for i in ids])
if __name__=="__main__":
    for s,lo,hi in(("s03a",24,540),("s03b",540,1057)):
        ids=np.linspace(lo,hi-1,60).astype(int); np.save(HERE/f"avg_{s}.npy",np.median(np.concatenate(pmap(part,[ids[k::12] for k in range(12)],12,1)),0).astype(np.float32))
