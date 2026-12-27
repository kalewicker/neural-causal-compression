"""Frozen replay through one scored trial per previous-port exchange."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys

from d10 import ROOT, DRIVE, run, schedule, json
from ncc.registry import file_hash

OUT = ROOT / "E06-D11"
SCHEDULE = ROOT.parent / "results/e06/d11_schedule.json"


def design():
    panel = []
    for b in range(4):
        s = schedule(b)
        ports = [s["ports"][t["cue"]] for t in s["trials"]]
        for n in range(2,17):
            changed = ports[:n]
            changed[-2] = 5-changed[-2]
            panel.append(dict(block=b,graph=s["graph"],trial=n,ports=changed,
                              actions=s["actions"],drive=[DRIVE[i] for i in s["actions"]],
                              times=[r["times"] for r in s["trials"][:n]]))
    return panel


def originals():
    source = json.loads(SCHEDULE.with_name("p03_schedule.json").read_text())
    assert source==[schedule(b) for b in range(4)]
    hashes = json.loads(SCHEDULE.with_name("p03.json").read_text())["hashes"]
    records = []
    for b in range(4):
        path = ROOT/"E06-P03"/f"{b}-frozen.json"
        assert file_hash(path)==hashes[path.name]
        records.append(json.loads(path.read_text()))
    return records


def worker(index):
    with (OUT/f"{index}.log").open("x") as log:
        return subprocess.run([sys.executable,__file__,str(index)],stdout=log,stderr=log).returncode


if __name__=="__main__":
    jobs = design()
    if sys.argv[1:]==["reserve"]:
        originals()
        with SCHEDULE.open("x") as f:
            f.write("[\n"+",\n".join(map(json.dumps,jobs))+"\n]\n")
    else:
        assert jobs==json.loads(SCHEDULE.read_text())
        if len(sys.argv)==1:
            originals()
            OUT.mkdir()
            with ThreadPoolExecutor(6) as pool:
                codes = list(pool.map(worker,sorted(range(60),key=lambda i:-jobs[i]["trial"])))
            if any(codes):
                raise RuntimeError(f"{sum(bool(c) for c in codes)} failed jobs")
        else:
            index = int(sys.argv[1])
            with (OUT/f"{index}.json").open("x") as f:
                json.dump(run(jobs[index]),f,allow_nan=False)
