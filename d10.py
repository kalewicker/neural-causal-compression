"""E06-D10 frozen port pairs in fresh native processes."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import subprocess

from p03 import ROOT, DRIVE, circuit, schedule, json, math, sys

OUT = ROOT / "E06-D10"
SCHEDULE = ROOT.parent / "results/e06/d10_schedule.json"
JOBS = list(product(range(4), (2,3), (2,3)))


def design():
    panel = []
    for b,previous,current in JOBS:
        s = schedule(b)
        panel.append(dict(block=b, graph=s["graph"], ports=[previous,current],
                          actions=s["actions"], drive=[DRIVE[i] for i in s["actions"]],
                          times=[r["times"] for r in s["trials"][:2]]))
    return panel


def run(job):
    import network15 as n
    h = n.h
    cells, keep = circuit(n,job)
    clamps = []
    for start in range(1200,1200+220*len(job["ports"]),220):
        for offset in (10,36,62):
            for i,amp in zip(job["actions"],job["drive"]):
                pulse = h.IClamp(cells[i].segs[0])
                pulse.delay, pulse.dur, pulse.amp = start+offset, 5, amp
                clamps.append(pulse)
    h.finitialize(-80)
    assert abs(h.dt-.05)<1e-10
    h.continuerun(1200)
    states, events, counts = [], [], []
    for t,active in enumerate(job["ports"]):
        start = 1200+220*t
        states.append([[float(s.v),float(s.cai)] for c in cells for s in c.segs[2:]])
        for port in schedule(job["block"])["ports"]:
            for i in job["actions"]:
                nc = cells[i].nc[port-1]
                nc.weight[0] = .0065
                for k in [52]+(job["times"][t] if port==active else []):
                    nc.event(start+k)
                    events.append([start+k,i,port,nc.weight[0]])
        h.continuerun(start+100)
        counts.append([sum(0<=round(s-start,6)<100 for s in cells[i].spikes)
                       for i in job["actions"]])
        h.continuerun(start+120)
        for i in job["actions"]:
            for port in (2,3):
                assert cells[i].nc[port-1].weight[0]==.0065
        h.continuerun(start+220)
        assert all(math.isfinite(s.v) and math.isfinite(s.cai) for c in cells for s in c.segs[2:])
    return dict(job=job, states=states, events=events, counts=counts,
                spikes=[c.spikes.to_python() for c in cells])


def worker(index):
    with (OUT/f"{index}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,str(index)],stdout=log,stderr=log,check=True)


if __name__=="__main__":
    jobs = design()
    if sys.argv[1:]==["reserve"]:
        with SCHEDULE.open("x") as f:
            json.dump(jobs,f,indent=2)
            f.write("\n")
    else:
        assert jobs==json.loads(SCHEDULE.read_text())
        if len(sys.argv)==1:
            OUT.mkdir()
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(worker,range(len(jobs))))
        else:
            index = int(sys.argv[1])
            with (OUT/f"{index}.json").open("x") as f:
                json.dump(run(jobs[index]),f,allow_nan=False)
