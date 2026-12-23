def still(n,p,opt=""):   # tracking exactly as c03aai
    return asm(n,p,f"--track {opt}")
def arm(n,expect,opt,y="$Y",plain=True,extra=()):
    p=n+"p"; body=list(extra)+[prop(p,opt,y)]
    if plain: body.append(asm(n,p))
    body.append(still(n+"_T",p)); job(n,expect,*body)
T="OFFLINE rows end in _T: tracking as in c03aai. "
C="--edges $O/edges_lidar_m640.json --edge-bins"; HV="--heavy $O/types_virtuallidar.json"; BG="--bg $O/bg.pkl --seeds"; RT="--retry inset,ground,four,all"
SRC="configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/default.yaml"

F3="--fuse --heads $O/heads.pkl "; T3="All on the V3 fit. OFFLINE. "
def v3(n,e,opt,y="$Y",plain=True,h=F3,extra=()):
    p=n+"p"; job(n,T3+e,*extra,prop(p,h+opt,y),*([asm(n,p)] if plain else []),still(n+"_T",p))
v3("f04_lidarfirst","vs f02bz. Moving LiDAR clusters without a camera box: recall +3 to +8 at 1 FP, more distinct night cars",BG,plain=False)
v3("f06_nocrop","vs f02b and f02bz. Without the 8% crop, which deletes the car's near side: distance error falls, 3D +1","--shrink 0")
v3("f07_retry","vs f02b and f02bz. Combination 1, part A1: rejected fits retried with relaxed gates; CD +1",RT)
job("f08_rank",T3+"vs f02b and f07. Combination 1: geometry ranking alone, then with the retries. Ranking only; recall unchanged",asm("f08_georank","f02b","--georank"),asm("f08_combo1","f07_retryp","--georank"))
job("f09_heights",T3+"vs f02b and f02bz. Per-vehicle height from its own track: 3D +1 to +2; few tracks have enough returns","run python3 $X/links.py $O/c03aah.props --clip $O/clip_virtuallidar.json --out $O/f09.links",prop("f09",F3+"--heights $O/f09.links"),asm("f09_heights","f09"),still("f09_heights_T","f09"))
job("f10_pool",T3+"vs f02b and f02bz. Combination 3: three aligned sweeps per car, alone and with tracking",prop("f10",F3+"--links $O/f09.links"),asm("f10_pool","f10"),still("f10_pool_T","f10"))
v3("f10b_heavy","vs f02b and f02bz. Trucks and buses with source sizes, now placed by the better fit: merged 3D and BEV +2",HV)
v3("f10c_oldmap","vs f02b and f02bz. The road map before growing: some grown cells put boxes too high. If this scores higher, the grown cells are at fault","--roadmap $O/road_s03.pkl")
job("f11_yolo_caches","no score. More 2D boxes at 1280 than 640, most at night",'run "cd $R/godeye/exp/weights && python3 $X/yolo_cache.py $R/bevfusion/$CFG --weights $R/godeye/weights/yolo11m.pt --imgsz 1280 --out $O/yolo_m1280.json"','run "cd $R/godeye/exp/weights && python3 $X/yolo_cache.py $R/bevfusion/$CFG --weights yolo11x.pt --imgsz 1280 --out $O/yolo_x1280.json"')
def newheads(n,y): return [prop(n+"q","",y),f"run python3 $X/headings.py $O/{n}q.props --out $O/{n}.heads"]     # headings follow the 2D boxes
v3("f12_m1280","vs f02b and f02bz. Same YOLO at twice the input size: recall up, CD +2 to +5","","$O/yolo_m1280.json",h="--fuse --heads $O/f12_m1280.heads ",extra=newheads("f12_m1280","$O/yolo_m1280.json"))
v3("f13_x1280","vs f12. Larger YOLO11x at 1280: a little more recall","","$O/yolo_x1280.json",h="--fuse --heads $O/f13_x1280.heads ",extra=newheads("f13_x1280","$O/yolo_x1280.json"))
job("f14_fuse",T3+"vs f02bz. V2XFusion cars merged only where they match a teacher box: better ranking and centres",still("f14_fuse_T","f02b","--fuse match"))
ALL=dict(heavy=HV,lidarfirst=BG,retry=RT); X1="$O/yolo_x1280.json"; HX="--fuse --heads $O/f13_x1280.heads "
def full(n,e,drop=None,y=X1,h=HX):
    p=n+"p"; job(n,T3+e,prop(p,h+" ".join(v for k,v in ALL.items() if k!=drop),y),still(n+"_T",p))
full("g01_all","Everything: trucks, LiDAR-first, retries, YOLO11x at 1280. vs f02bz and the best single arm")
full("g02_no_heavy","One-out: g01 without trucks and buses",drop="heavy")
full("g03_no_lidarfirst","One-out: g01 without LiDAR-first proposals and background removal",drop="lidarfirst")
full("g05_no_retry","One-out: g01 without retries",drop="retry")
full("g06_no_x1280","One-out: g01 with the original YOLO boxes",y="$Y",h=F3)
job("g07_no_track",T3+"One-out: g01 without tracking",asm("g07_no_track","g01_allp"))
job("g09_official","The original evaluator confirms f02b, f02bz and g01 to 0.01",*[f"run python3 $X/score.py $CFG $O/{n}.pkl --name {n} --official --work $O/work --ledger $O/unused.jsonl --check $O/scores.jsonl" for n in("f02b_v3","f02bz_v3_track","g01_all_T")])
