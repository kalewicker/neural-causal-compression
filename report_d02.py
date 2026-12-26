"""Offline D02 event, conductance and intact-replay audit."""
from itertools import product
from d02 import OUT, ROOT, PANEL, WARMS, design, json, np
from report_d01 import verify_events, PORTS, PUBLIC as D01
from ncc.registry import file_hash

PUBLIC = D01.with_name("d02.json")
ARMS = ("00","10","01","11")


def effects(counts):
    base,h,d,both = (counts[k] for k in ARMS)
    return dict(history=h-base,decision=d-base,history_given_decision=both-d,
                decision_given_history=both-h,interaction=both-h-d+base)


def rescue(counts):
    if not counts["11"]:
        return "intact silent"
    if counts["00"]:
        return "already active"
    return {(True,True):"either",(True,False):"history sufficient",
            (False,True):"decision sufficient",(False,False):"both required"}[
                counts["10"]>0,counts["01"]>0]


def check_g(edges,history,branch,observed):
    # Reconstruct Exp2Syn from trigger times, delay, peak-normalized weight
    # and the one-step fixed-step recording lag. Keep the conditioning tail.
    t = np.arange(6401)*.05
    peak = np.log(12)/(2-1/6)
    scale = np.exp(-peak/6)-np.exp(-peak/.5)
    expected = np.zeros((6,len(t)))
    for i,e in enumerate(edges):
        for enabled,offset,trains in [(history["history"],0,history["prior"]),
                                      (branch["decision"],220,branch["spikes"])]:
            if enabled:
                for spike in trains[e["src"]]:
                    x = np.maximum(t-offset-spike-e["delay"]-.05,0)
                    expected[i] += e["w"]*(np.exp(-x/6)-np.exp(-2*x))/scale
    np.testing.assert_allclose(observed,expected,rtol=0,atol=1e-10)
    return float(abs(observed-expected).max())


def audit(ctx,warm,parent):
    stem = f"{ctx}-{warm}"
    doc = json.loads((OUT/(stem+".json")).read_text())
    assert (doc["ctx"],doc["warm"],doc["amp"])==(ctx,warm,PANEL[ctx])
    edges = doc["edges"]
    assert len(edges)==6 and all(e["w"]>0 and 2<=e["delay"]<=5 for e in edges)
    assert {(e["src"],e["dst"]) for e in edges}=={(i,j) for i,j in product(range(3),repeat=2) if i!=j}
    index = 0 if ctx=="relay3" else 4
    baseline = ROOT/"E06-D01"/f"{stem}-{index}.npz"
    assert file_hash(baseline)==parent["hashes"][baseline.name]
    arms,starts = {},{}
    worst = 0.
    assert [r["history"] for r in doc["rows"]]==[1,0]
    with np.load(baseline) as old,np.load(OUT/(stem+".npz")) as z:
        assert len(z.files)==14
        for r in doc["rows"]:
            h = r["history"]
            prefix = z[f"h{h}"]
            verify_events(prefix[:3],r["prior"],220)
            assert all(t+5<220 for train in r["prior"] for t in train)
            starts[str(h)] = dict(counts=list(map(len,r["prior"])),onset=r["onset"])
            if h:
                np.testing.assert_array_equal(prefix[:3],old["prefix"])
                record = parent["panels"][ctx]["rows"][index]["short" if warm==1200 else "long"]
                assert r["onset"]==record["onset"]
            assert [(b["decision"],b["port"]) for b in r["branches"]]==list(product((1,0),PORTS))
            for branch in r["branches"]:
                port = branch["port"]
                arm = str(h)+str(branch["decision"])
                trace = z[f"d{arm}_{port}"]
                verify_events(trace[:3],branch["spikes"],100)
                np.testing.assert_array_equal(trace[:3,0],prefix[:3,-1])
                if arm=="11":
                    np.testing.assert_array_equal(trace[:3],old[f"port{port}"])
                observed = np.hstack((prefix[3:],trace[3:,1:]))
                worst = max(worst,check_g(edges,r,branch,observed))
                trains = branch["spikes"]
                arms.setdefault(arm,[]).append(dict(counts=list(map(len,trains)),
                    first_ms=[s[0] if s else None for s in trains]))
    return dict(warm_ms=warm,conditioning=starts,arms=arms,max_error_uS=worst)


def summarize(ctx,runs):
    if [r["warm_ms"] for r in runs]!=list(WARMS):
        raise ValueError("incomplete warmups")
    a,b = design(ctx)[1]
    stable = np.ones((3,3),dtype=bool)
    for k in ARMS:
        x,y = [np.array([v["counts"] for v in r["arms"][k]]) for r in runs]
        if x.shape!=(3,3) or y.shape!=(3,3):
            raise ValueError("missing input")
        stable &= x==y
    arms = runs[0]["arms"]
    outcomes = []
    for i,port in enumerate(PORTS):
        cells = []
        for cell in range(3):
            c = {k:arms[k][i]["counts"][cell] for k in ARMS}
            cells.append(dict(counts=c,classification=rescue(c),effects=effects(c))
                         if stable[i,cell] else None)
        outcomes.append(dict(port=port,cells=cells))
    contrast = None
    if stable[1:,[a,b]].all():
        def gap(k,i):
            counts = arms[k][i]["counts"]
            return counts[a]-counts[b]
        values = {k:gap(k,1)-gap(k,2) for k in ARMS}
        contrast = dict(values=values,effects=effects(values))
    return dict(action_cells=[a+1,b+1],outcomes=outcomes,action_contrast=contrast)


def report():
    parent = json.loads(D01.read_text())
    panels = {}
    for ctx,amp in PANEL.items():
        runs = [audit(ctx,w,parent) for w in WARMS]
        panels[ctx] = dict(nA=amp,runs=runs,summary=summarize(ctx,runs))
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json"))
    assert len(files)==12
    return dict(version="E06-D02",parent=file_hash(D01),ports=PORTS,panels=panels,
                hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
