"""D07. Windowed SK readout using the unchanged D06 mechanism build."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
from d06 import run, ROOT, H, WARMS

OUT = ROOT/"E06-D07"
PUBLIC = ROOT.parent/"results/e06/d07.json"
CUTS = (10,30,36,42,60)
WINDOWS = {"native":(0,0),"read":(0,100)}
for cut in CUTS:
    WINDOWS[f"pre{cut}"] = (0,cut)
    WINDOWS[f"post{cut}"] = (cut,100)
WINDOWS.update(mid30=(30,42),mid36=(36,42))


def worker(job):
    w,d = job
    with (OUT/f"{w}-{d}.log").open("x") as f:
        subprocess.run([sys.executable,__file__,str(w),d],stdout=f,stderr=f,check=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(w,d) for w in WARMS for d in H]))
    elif sys.argv[1]=="smoke":
        run(15,"1",True,{"native":(0,0),"mid36":(36,42),"post60":(60,100)})
    else:
        run(int(sys.argv[1]),sys.argv[2],windows=WINDOWS,destination=OUT)
