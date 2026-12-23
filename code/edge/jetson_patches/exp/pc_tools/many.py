# build many jobs and send them over one connection
import subprocess, os, pathlib, tempfile, tarfile, io, sys
S=os.environ["GODEYE_SCRATCH"]                 # scratch folder holding these helpers
src=open(S+"/job.sh",encoding="utf8").read()
head=src.split("cat <<'P'\n")[1].split("\nP\n")[0]
P="run python3 $X/propose.py $CFG --yolo {y} --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json {opt} --out $O/{n}.props"
A="run python3 $X/assemble.py $O/{p}.props --base $BASE {opt} --out $O/{n}.pkl && score {n} $O/{n}.pkl"
jobs={}
def job(n,expect,*body): jobs[n]="#EXPECT "+expect+"\n"+head+"\n"+"\n".join(body)+"\n"
def prop(n,opt,y="$Y"): return P.format(n=n,opt=opt,y=y)
def asm(n,p,opt=""): return A.format(n=n,p=p,opt=opt)
exec(open(sys.argv[1],encoding="utf8").read())
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode="w") as t:
    for n,b in jobs.items():
        d=b.encode(); i=tarfile.TarInfo(n+".job"); i.size=len(d); i.mode=0o644; t.addfile(i,io.BytesIO(d))
r=subprocess.run(["bash",S+"/js.sh","mkdir -p ~/godeye/exp/in && cd ~/godeye/exp/in && tar xmf - && for j in *.job; do [ -e ../done/$j ] && echo ALREADY-RUN $j && rm $j; done; mv *.job ../jobs/ 2>/dev/null; ls ../jobs | wc -l; ls ../jobs | tr '\\n' ' '"],input=buf.getvalue(),capture_output=True)
print(len(jobs),"sent;",r.stdout.decode(),r.stderr.decode()[-300:])
