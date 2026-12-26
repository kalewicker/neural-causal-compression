"""Read-only D01 audit. Counts indexed by physical cell, never by cue label."""
from itertools import product
from d01 import ROOT, OUT, GAINS, WARMS, CONTEXTS, BRANCHES, design, np, json
from ncc.registry import file_hash

PUBLIC = ROOT.parent/"results/e06/d01.json"
PORTS = (0,2,3)


def verify_events(v,events,duration):
    if v.shape!=(3,20*duration+1) or not np.isfinite(v).all() or len(events)!=3:
        raise ValueError("bad trace")
    for trace,spikes in zip(v,events):
        times = np.where((trace[1:]>=-10)&(trace[:-1]<-10))[0]+1
        if list(times[times<duration*20]/20)!=spikes:
            raise ValueError("spike mismatch")


def load(ctx,warm):
    p = OUT/f"{ctx}-{warm}.json"
    data = json.loads(p.read_text())
    assert data["ctx"]==ctx and data["warm"]==warm
    assert len(data["rows"])==len(GAINS)
    summaries = []
    for g,(amp,row) in enumerate(zip(GAINS,data["rows"])):
        assert amp==row["nA"]
        records = row["records"]
        assert tuple((r["order"],r["label"],r["port"]) for r in records)==BRANCHES
        counts,first,peak = [],[],[]
        with np.load(OUT/f"{ctx}-{warm}-{g}.npz") as traces:
            verify_events(traces["prefix"],row["prior"],220)
            for port in PORTS:
                a,b = [r["spikes"] for r in records if r["port"]==port]
                assert a==b
                v = traces[f"port{port}"]
                verify_events(v,a,100)
                np.testing.assert_array_equal(v[:,0],traces["prefix"][:,-1])
                peak.append(v[:,:-1].max(axis=1).tolist())
                counts.append(list(map(len,a)))
                first.append([s[0] if s else None for s in a])
        summaries.append(dict(nA=amp,onset=row["onset"],prefix_counts=list(map(len,row["prior"])),
                              counts=counts,first_ms=first,peak_mV=peak))
    return np.array(data["rest"])[:,6:],summaries


def classify(ctx,left,right):
    x,y = np.asarray(left),np.asarray(right)
    if any(a.shape!=(3,3) or a.dtype.kind not in "iu" or (a<0).any() for a in (x,y)):
        raise ValueError("expected three conditions by three cells")
    stable = (x==y).all(axis=0)
    active = x[1:].max(axis=0)>0
    difference = x[1]-x[2]
    _,idx = design(ctx)
    result = dict(stable=stable.tolist(),active=active.tolist(),
                  cue_minus_background=(x[1:]-x[0]).tolist(),
                  proximal_minus_nexus=difference.tolist())
    if ctx=="isolated":
        result["qualify"] = (stable & active & (difference!=0)).tolist()
    else:
        a,b = idx
        gap = int(difference[a]-difference[b])
        result.update(action_cells=[a+1,b+1],contrast=gap,
                      qualify=bool((stable & active)[idx].all() and gap!=0))
    return result


def verdict(contexts):
    if set(contexts)!=set(CONTEXTS):
        raise ValueError("missing panel")
    windows = [[] for _ in range(3)]
    common,network = [],[]
    for ctx in CONTEXTS:
        panel = contexts[ctx]
        if not 0<=panel["drift"]<=.01:
            raise ValueError("warmup drift")
        if [r["nA"] for r in panel["rows"]]!=list(GAINS):
            raise ValueError("incomplete grid")
        for row in panel["rows"]:
            check = classify(ctx,row["short"]["counts"],row["long"]["counts"])
            if row["check"]!=check:
                raise ValueError("contrast mismatch")
            if ctx=="isolated":
                for i,ok in enumerate(check["qualify"]):
                    if ok:
                        windows[i].append(row["nA"])
                if all(check["qualify"]):
                    common.append(row["nA"])
    for g,amp in enumerate(GAINS):
        if all(contexts[c]["rows"][g]["check"]["qualify"] for c in CONTEXTS[1:]):
            network.append(amp)
    return dict(per_cell=windows,common_isolated=common,common_circuit=network,
                cellwise_options=[list(p) for p in product(*windows)] if not common else [])


def report():
    contexts = {}
    for ctx in CONTEXTS:
        (a,left),(b,right) = [load(ctx,w) for w in WARMS]
        assert a.shape==b.shape==(3,4) and (a>0).all() and (b>0).all()
        rows = [dict(nA=x["nA"],short=x,long=y,check=classify(ctx,x["counts"],y["counts"]))
                for x,y in zip(left,right)]
        contexts[ctx] = dict(drift=float(abs(b/a-1).max()),rows=rows)
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".json",".npz"))
    assert len(files)==48
    return dict(version="E06-D01",warm_ms=WARMS,ports=PORTS,panels=contexts,
                decision=verdict(contexts),hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
