"""Cache development frames 540-2159 only: cloud, calibration, labels, 2D boxes, times."""
import ast, json, os, pickle, sys, time
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ.setdefault(v,"1")
from pathlib import Path
import numpy as np
from multiprocessing import Pool
ROOT=Path("D:/Thucbao/Du hoc/SJSU/Fall 2026/GhostGuard"); RAW=ROOT/"raw/dataset/TUMTraf"
CAM="s110_camera_basler_south1_8mm"; LID="s110_lidar_ouster_south"; HERE=Path(__file__).parent
def yawq(x,y,z,w): return float(np.arctan2(2*(w*z+x*y),1-2*(y*y+z*z)))
def one(job):
    i,path=job; path=Path(path); assert 540<=i<2160
    ol=json.loads(path.read_text(encoding="utf-8"))["openlabel"]; fr=next(iter(ol["frames"].values())); fp=fr["frame_properties"]
    ims=fp["image_file_names"]; ims=json.loads(ims.replace("'",'"')) if isinstance(ims,str) else ims
    im=next(n for n in ims if CAM in n)
    T=np.array(ol["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"],float).reshape(4,4)
    ip=ol["streams"][CAM]["stream_properties"]["intrinsics_pinhole"]; K=np.array(ip["camera_matrix_3x4"],float).reshape(3,4)[:,:3]
    l2c=T.copy(); l2c[:3,3]-=5.23*T[:3,2]
    pcd=path.parents[2]/"point_clouds"/LID/(fp.get("point_cloud_file_name") or path.with_suffix(".pcd").name)
    raw=open(pcd,"rb").read(); k=raw.index(b"DATA ascii")+len(b"DATA ascii"); hdr=raw[:k].decode()
    fields=next(l for l in hdr.splitlines() if l.startswith("FIELDS")).split()[1:]
    A=np.array(raw[k:].split(),dtype=np.float64).reshape(-1,len(fields)); g=lambda n:A[:,fields.index(n)]
    P=np.stack([g("x"),g("y"),g("z"),g("t")*1e-9,g("ring"),g("intensity")],1).astype(np.float32); P[:,2]+=np.float32(5.23)
    gt=[]
    for uid,o in fr.get("objects",{}).items():
        od=o["object_data"]; c=od.get("cuboid",{}).get("val")
        if not c: continue
        x,y,z,qx,qy,qz,qw,l,w,h=c[:10]
        att={t["name"]:t["val"] for t in od["cuboid"].get("attributes",{}).get("text",[])}
        gt.append((uid,od["type"],np.array([x,y,z+5.23-h/2,w,l,h,yawq(qx,qy,qz,qw)]),att.get("occlusion_level","")))
    st=lambda n: int(n.split("_")[0])+int(n.split("_")[1])*1e-9
    np.save(HERE/f"pc/{i}.npy",P)
    return dict(i=i,seq=path.parents[2].name[-3:],K=K,l2c=l2c,WH=(ip["width_px"],ip["height_px"]),gt=gt,image=str(path.parents[2]/"images"/CAM/im),t_img=st(im),t_pc=st(pcd.name),stamp=float(fp["timestamp"]))
if __name__=="__main__":
    os.makedirs(HERE/"pc",exist_ok=True); t=time.time()
    files=sorted(RAW.glob(f"a9_dataset_r02_s0*/a9_dataset_r02_s0*/labels_point_clouds/{LID}/*.json"))
    assert len(files)==2160,len(files)
    with Pool(12) as p: F=p.map(one,[(i,str(files[i])) for i in range(540,2160)],chunksize=10)
    pickle.dump(F,open(HERE/"frames.pkl","wb")); print(len(F),time.time()-t)
    from collections import Counter; print(Counter(f["seq"] for f in F),Counter(g[1] for f in F for g in f["gt"]))
