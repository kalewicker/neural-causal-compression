"""E06-P01. Run each detailed history in a fresh interpreter."""
import math
import json
import sys
import os
from replay import ROOT, np

OUT = ROOT / "E06-P01"
ARMS = ("adaptive", "frozen", "independent", "blind")


def schedule(b):
    def rng(stream, t):
        return np.random.default_rng([60601, b, stream, t])

    actions = [i for i in range(3) if i != b % 3]
    trials = []
    for phase in range(2):
        cues = []
        for pair in range(4):
            start = b//2 if pair == 0 else int(rng(1, phase*4+pair).integers(2))
            cues.extend([start, 1-start])
        signs = {i:list(rng(2, 2*phase+i).permutation([-1,-1,1,1])) for i in range(2)}
        for cue in cues:
            t = len(trials)
            times = [0, *map(int, [8,16]+rng(3,t).integers(-1,2,2))]
            trials.append(dict(cue=cue, times=times, target=cue ^ (b//2) ^ phase,
                               sign=int(signs[cue].pop()), uniform=float(rng(4,t).random())))
    return dict(graph=60610+b, actions=actions[::-1] if b%2 else actions,
                ports=[4,3] if b in (1,2) else [3,4], trials=trials)


def learn(w, e, p, action, reward):
    delta = .008*reward*(np.eye(2)[action]-p)*e
    proposed = w*np.exp(np.clip(delta,-.35,.35))
    return np.clip(proposed,.001,.040), delta, proposed


def advance(x, e, events, end):
    # Exact exponential propagation between event times. Arrivals precede spikes.
    last = 0
    for time, kind, j in sorted(events+[(end,2,0)]):
        assert last <= time <= end
        x *= math.exp((last-time)/20)
        e *= math.exp((last-time)/150)
        if kind == 0:
            x[j] += 1
        elif kind == 1:
            e[:,j] += x
        last = time


def circuit(n, spec):
    h = n.h
    cells = []
    for i in range(3):
        os.environ["NEURAL_MORPH"] = f"cell{i+1}"
        c = n.Cell("reference",.05)
        m = n.conf("reference",os.environ["NEURAL_MORPH"])
        m["source22"] = True
        c.configure(m)
        n.apply(c,{})
        n.apply_kin(c,m)
        c.set_params(n.ONES,(1.,)*5,(1.,)*3)
        c.set_sk(1.,0.,1.,False)
        cells.append(c)
    assert len({str(c.segs[0].sec) for c in cells}) == 3
    unit = h.IntFire1()
    unit.tau, unit.refrac = 12., 2.
    keep = [unit]
    def wire(src, dest, weight, delay):
        if src is unit:
            nc = h.NetCon(unit,dest)
        else:
            soma = cells[src].segs[0]
            nc = h.NetCon(soma._ref_v,dest,sec=soma.sec)
            nc.threshold = -10
        nc.weight[0], nc.delay = weight, delay
        keep.extend([dest,nc])

    _,_,_,edges,inh,_ = n.protocol(spec["graph"],1.3)
    for i in range(3):
        wire(i,unit,.65,1.5)
    for a in edges+inh:
        excit = "site" in a
        syn = h.Exp2Syn(cells[a["dst"]].segs[a.get("site",0)])
        syn.tau1, syn.tau2, syn.e = .5, 6 if excit else 10, 0 if excit else -75
        wire(a["src"] if excit else unit,syn,a["w"],a["delay"])
    return cells,keep


def choice(b, arm, warm):
    import network15 as n
    h = n.h
    spec = schedule(b)
    cells, keep = circuit(n,spec)
    out = [cells[i] for i in spec["actions"]]
    h.finitialize(-80)
    assert abs(h.dt-.05)<1e-10
    h.continuerun(warm)
    rest = [[s.cai for s in c.segs[2:]] for c in cells]
    w = np.full((2,2),.0065)
    x, e = np.zeros(2), np.zeros((2,2))
    rows = []
    for t, trial in enumerate(spec["trials"][:2 if warm==240 else 16]):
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
    return dict(rest=rest, rows=rows, spikes=[c.spikes.to_python() for c in cells])


if __name__=="__main__":
    b,arm,warm = sys.argv[1:]
    path = OUT/f"{b}-{arm}-{warm}.json"
    with path.open("x") as f:
        json.dump(choice(int(b),arm,int(warm)),f,allow_nan=False)
