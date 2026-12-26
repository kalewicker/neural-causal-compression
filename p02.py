"""E06-P02 detailed teacher. Each invocation owns a fresh process."""
from e06 import ROOT, ARMS, circuit, advance, learn, np, json, math, sys

OUT = ROOT / "E06-P02"
GAINS = (1.2, 1.5, 1.8, 2.1, 2.4)
TIMES = (300,600,1200,2400)


def schedule(b):
    def rng(stream,t):
        return np.random.default_rng([60602,b,stream,t])

    k = b%4
    actions = [i for i in range(3) if i!=k%3]
    trials = []
    for phase in range(2):
        cues = []
        for pair in range(4):
            start = k%2 if pair==0 else int(rng(1,phase*4+pair).integers(2))
            cues.extend([start,1-start])
        signs = {i:list(rng(2,2*phase+i).permutation([-1,-1,1,1])) for i in range(2)}
        for cue in cues:
            t = len(trials)
            times = [0,*map(int,[8,16]+rng(3,t).integers(-1,2,2))]
            trials.append(dict(cue=cue,times=times,target=cue ^ (k//2) ^ phase,
                               sign=int(signs[cue].pop()),uniform=float(rng(4,t).random())))
    return dict(graph=60620+b,actions=actions[::-1] if k in (1,2) else actions,
                ports=[3,2] if k%2 else [2,3],trials=trials)


def calcium(cells):
    return [[s.cai for s in c.segs[2:]] for c in cells]


def warmup():
    import network15 as n
    cells,keep = circuit(n,schedule(0))
    n.h.finitialize(-80)
    samples = []
    for t in TIMES:
        n.h.continuerun(t)
        samples.append(calcium(cells))
    assert not any(len(c.spikes) for c in cells)
    return samples


def save(name,fn):
    with (OUT/(name+".json")).open("x") as f:
        json.dump(fn(),f,allow_nan=False)


if __name__=="__main__" and sys.argv[1]=="warm":
    OUT.mkdir()
    save("schedule",lambda:[schedule(i) for i in range(8)])
    save("warm",warmup)


def choice(b, arm, warm, gain):
    import network15 as n
    h = n.h
    spec = schedule(b)
    cells, keep = circuit(n,spec)
    out = [cells[i] for i in spec["actions"]]
    length = 2 if b<4 else 16
    clamps = []
    for t in range(length):
        for offset in (10,36):
            for c in out:
                pulse = h.IClamp(c.segs[0])
                pulse.delay = warm+220*t+offset
                pulse.dur = 5
                pulse.amp = GAINS[gain]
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
            times = [52]+(trial["times"] if i==(0 if arm=="blind" else trial["cue"]) else [])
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
        if arm=="frozen":
            new = w
        for i,port in enumerate(spec["ports"]):
            for j,c in enumerate(out):
                c.nc[port-1].weight[0] = new[i,j]
        rows.append(dict(counts=counts,action=action,reward=reward,score=float(p[trial["target"]]),
                         weights=w.tolist(),after=new.tolist(),eligibility=e.tolist(),
                         clips=int((abs(delta)>.35).sum()),eligible=int((delta!=0).sum()),
                         hits=int(((prop<=.001)|(prop>=.04)).sum())))
        w = new
        e.fill(0)
        h.continuerun(start+220)
        advance(x,e,spikes(120,220),100)
        assert all(math.isfinite(s.v) and math.isfinite(s.cai) for c in cells for s in c.segs[2:])
    return dict(block=b,arm=arm,warm=warm,gain=gain,rest=rest, rows=rows, spikes=[c.spikes.to_python() for c in cells])


def read(name):
    return json.loads((OUT/(name+".json")).read_text())


def drifts():
    samples = np.array(read("warm"))
    assert samples.shape==(4,3,4) and np.all(samples>0)
    return abs(samples[1:]/samples[:-1]-1).max(axis=(1,2)).tolist()


def pair():
    return next((TIMES[i:i+2] for i,d in enumerate(drifts()) if d<=.05),None)


def key(b,arm,warm,gain):
    return f"{b}-{arm}-{warm}-{gain}"


def screen(g):
    short,long = pair()
    def counts(b,w):
        d = read(key(b,"frozen",w,g))
        assert (d["block"],d["arm"],d["warm"],d["gain"])==(b,"frozen",w,g)
        assert len(d["rows"])==2
        return [r["counts"] for r in d["rows"]]
    x = np.array([counts(b,short) for b in range(4)])
    extended = counts(0,long)
    silence = int((x.sum(2)==0).sum())
    contrasts = x[:,:,0]-x[:,:,1]
    changes = int((contrasts[:,0]!=contrasts[:,1]).sum())
    active = int((x.sum(1)>0).all(axis=1).sum())
    stable = x[0].tolist()==extended
    return dict(nA=GAINS[g],counts=x.tolist(),extended=extended,stable=stable,
                active_blocks=active,silent=silence,changes=changes,
                passed=stable and active==4 and silence<1.6 and changes>0)


def winner():
    panel = [screen(g) for g in range(len(GAINS))]
    return next((g for g,r in enumerate(panel) if r["passed"]),None)


def launch(stage):
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    assert read("schedule")==[schedule(i) for i in range(8)]
    if not pair():
        return
    short,long = pair()
    if stage=="screen":
        jobs = [(b,"frozen",w,g) for g in range(5) for b,w in
                [(i,short) for i in range(4)]+[(0,long)]]
    else:
        g = winner()
        if g is None:
            return
        jobs = [(b,a,short,g) for b in range(4,8) for a in ARMS]

    def run(q):
        with (OUT/(key(*q)+".log")).open("x") as f:
            subprocess.run([sys.executable,__file__,"run",*map(str,q)],
                           stdout=f,stderr=f,check=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run,jobs))


if __name__=="__main__":
    if sys.argv[1]=="run":
        _,_,b,a,w,g = sys.argv
        args = int(b),a,int(w),int(g)
        save(key(*args),lambda:choice(*args))
    elif sys.argv[1] in ("screen","learn"):
        launch(sys.argv[1])
