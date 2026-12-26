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
