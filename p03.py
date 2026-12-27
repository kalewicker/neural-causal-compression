"""E06-P03 detailed teacher. Each invocation owns a fresh process."""
from e06 import ROOT, ARMS, circuit, advance, learn, np, json, math, sys

OUT = ROOT / "E06-P03"
DRIVE = (1.2,1.2,2.4)



def schedule(b):
    def rng(stream,t):
        return np.random.default_rng([60603,b,stream,t])

    k = b%4
    actions = [i for i in range(3) if i!=k%3]
    trials = []
    for phase in range(2):
        cues = []
        for pair in range(4):
            start = k%2 ^ int(pair!=0 and np.random.default_rng([603,phase,pair]).integers(2))
            cues.extend([start,1-start])
        signs = {i:list(rng(2,2*phase+i).permutation([-1,-1,1,1])) for i in range(2)}
        for cue in cues:
            t = len(trials)
            times = [0,*map(int,[8,16]+rng(3,t).integers(-1,2,2))]
            trials.append(dict(cue=cue,times=times,target=cue ^ (k//2) ^ phase,
                               sign=int(signs[cue].pop()),uniform=float(rng(4,t).random())))
    return dict(graph=60301+b,actions=actions[::-1] if k in (1,2) else actions,
                ports=[3,2] if k in (1,2) else [2,3],trials=trials)


def choice(b, arm):
    warm = 2400 if arm=="extended" else 1200
    import network15 as n
    h = n.h
    spec = schedule(b)
    cells, keep = circuit(n,spec)
    out = [cells[i] for i in spec["actions"]]
    length = {"extended":2,"exchange":1}.get(arm,16)
    clamps = []
    for t in range(length):
        for offset in (10,36,62):
            for i,c in zip(spec["actions"],out):
                pulse = h.IClamp(c.segs[0])
                pulse.delay = warm+220*t+offset
                pulse.dur = 5
                pulse.amp = DRIVE[i]
                clamps.append(pulse)
    h.finitialize(-80)
    assert abs(h.dt-.05)<1e-10
    h.continuerun(warm)
    rest = [[s.cai for s in c.segs[2:]] for c in cells]
    w = np.full((2,2),.0065)
    x, e = np.zeros(2), np.zeros((2,2))
    rows = []
    for t, trial in enumerate(spec["trials"][:length]):
        start = warm+220*t
        events = []
        for i,port in enumerate(spec["ports"]):
            times = [52]+(trial["times"] if i==(0 if arm=="blind" else trial["cue"] ^ int(arm=="exchange")) else [])
            events.extend((k,0,i) for k in times)
            for j,c in enumerate(out):
                nc = c.nc[port-1]
                nc.weight[0] = w[i,j]
                for k in times:
                    nc.event(start+k)
        def spikes(lo,hi):
            return [(round(float(s)-start,6)-lo,1,j) for j,c in enumerate(out)
                    for s in c.spikes if lo<=round(float(s)-start,6)<hi]
        h.continuerun(start+100)
        counts = [sum(j==idx for _,_,j in spikes(0,100)) for idx in range(2)]
        pa = 1/(1+math.exp(counts[1]-counts[0]))
        p = np.array([pa,1-pa])
        action = int(trial["uniform"]>=pa)
        h.continuerun(start+120)
        advance(x,e,events+spikes(0,120),120)
        reward = trial["sign"] if arm=="independent" else (1 if action==trial["target"] else -1)
        new,delta,prop = learn(w,e,p,action,reward)
        if arm in ("frozen","extended","exchange"):
            new = w
        for i,port in enumerate(spec["ports"]):
            for j,c in enumerate(out):
                c.nc[port-1].weight[0] = new[i,j]
        assert all(c.nc[port-1].weight[0]==new[i,j] for i,port in enumerate(spec["ports"])
                   for j,c in enumerate(out))
        rows.append(dict(counts=counts,action=action,reward=reward,score=float(p[trial["target"]]),
                         weights=w.tolist(),after=new.tolist(),eligibility=e.tolist(),
                         clips=int((abs(delta)>.35).sum()),eligible=int((delta!=0).sum()),
                         hits=int(((prop<=.001)|(prop>=.04)).sum())))
        w = new
        e.fill(0)
        h.continuerun(start+220)
        advance(x,e,spikes(120,220),100)
        assert all(math.isfinite(s.v) and math.isfinite(s.cai) for c in cells for s in c.segs[2:])
    return dict(block=b,arm=arm,warm=warm,rest=rest, rows=rows, spikes=[c.spikes.to_python() for c in cells])


from concurrent.futures import ThreadPoolExecutor
import subprocess

SCHEDULE = ROOT.parent/"results/e06/p03_schedule.json"
JOBS = [(b,a) for b in range(4) for a in (*ARMS,"exchange")]+[(0,"extended")]


def worker(job):
    b,a = job
    with (OUT/f"{b}-{a}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,str(b),a],stdout=log,stderr=log,check=True)


if __name__=="__main__":
    specs = [schedule(i) for i in range(4)]
    if sys.argv[1:]==["reserve"]:
        with SCHEDULE.open("x") as f:
            json.dump(specs,f,indent=1)
            f.write("\n")
    else:
        assert specs==json.loads(SCHEDULE.read_text())
        if len(sys.argv)==1:
            OUT.mkdir()
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(worker,JOBS))
        else:
            _,b,a = sys.argv
            with (OUT/f"{b}-{a}.json").open("x") as f:
                json.dump(choice(int(b),a),f,allow_nan=False)
