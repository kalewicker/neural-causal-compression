"""Verify P02 with direct spike-arrival sums before publishing summaries."""
from p02 import (ROOT, OUT, TIMES, GAINS, ARMS, read, schedule, key, drifts,
                 pair, screen, winner, math, json, np)
from report_e06 import scripted, evaluate
from ncc.registry import file_hash

PUBLIC = ROOT.parent/"results/e06/p02.json"


def audit(b,arm,warm,g):
    spec = schedule(b)
    data = read(key(b,arm,warm,g))
    assert (data["block"],data["arm"],data["warm"],data["gain"])==(b,arm,warm,g)
    np.testing.assert_allclose(data["rest"],read("warm")[TIMES.index(warm)],rtol=1e-9)
    rows = data["rows"]
    assert len(rows)==(2 if b<4 else 16)
    spikes = [[round(v-warm,6) for v in data["spikes"][i]] for i in spec["actions"]]
    arrivals = [[],[]]
    weights = np.full((2,2),.0065)
    for t,(trial,row) in enumerate(zip(spec["trials"],rows)):
        start = 220*t
        end = start+120
        counts = [sum(start<=s<start+100 for s in train) for train in spikes]
        assert counts==row["counts"]
        arrivals[0].append(start+52)
        arrivals[1].append(start+52)
        arrivals[0 if arm=="blind" else trial["cue"]].extend(start+k for k in trial["times"])
        # Presynaptic memory spans the history. Only spikes since last reward contribute.
        e = np.array([[sum(math.exp((a-s)/20+(s-end)/150)
                           for s in train if end-220<=s<end for a in seq if a<=s)
                       for train in spikes] for seq in arrivals])
        np.testing.assert_allclose(row["eligibility"],e,atol=1e-12,rtol=1e-10)
        pa = 1/(1+math.exp(counts[1]-counts[0]))
        action = int(trial["uniform"]>=pa)
        reward = trial["sign"] if arm=="independent" else (1 if action==trial["target"] else -1)
        assert row["action"]==action and row["reward"]==reward
        assert row["score"]==[pa,1-pa][trial["target"]]
        np.testing.assert_allclose(weights,row["weights"],rtol=1e-10)
        credit = (action==0)-pa
        delta = .008*reward*e*np.array([credit,-credit])
        prop = weights*np.exp(np.clip(delta,-.35,.35))
        assert row["clips"]==int((abs(delta)>.35).sum())
        assert row["eligible"]==int((delta!=0).sum())
        assert row["hits"]==int(((prop<=.001)|(prop>=.04)).sum())
        if arm!="frozen":
            weights = np.clip(prop,.001,.04)
        np.testing.assert_allclose(weights,row["after"],rtol=1e-10)
    counts = np.array([r["counts"] for r in rows])
    return dict(block=b%4,graph=spec["graph"],arm=arm,
                action_cells=[i+1 for i in spec["actions"]],
                spikes=counts.sum(0).tolist(),all_spikes=list(map(len,data["spikes"])),
                sampled_A=sum(r["action"]==0 for r in rows),
                positive_rewards=sum(r["reward"]==1 for r in rows),
                ties=int((counts[:,0]==counts[:,1]).sum()),
                silent=int((counts.sum(1)==0).sum()),
                zero_eligibility=sum(not np.any(r["eligibility"]) for r in rows),
                at_bound=sum(int(np.isin(r["after"],[.001,.04]).sum()) for r in rows),
                scores=[np.mean([r["score"] for r in rows[i:i+4]]) for i in (4,12)] if b>=4 else [],
                **{k:sum(r[k] for r in rows) for k in ("clips","hits","eligible")})


def report():
    assert read("schedule")==[schedule(b) for b in range(8)]
    panel,blocks = [],[]
    selected = None
    if pair():
        short,long = pair()
        for g in range(len(GAINS)):
            for b in range(4):
                audit(b,"frozen",short,g)
            audit(0,"frozen",long,g)
            panel.append(screen(g))
        selected = winner()
        if selected is not None:
            blocks = [audit(b,a,short,selected) for b in range(4,8) for a in ARMS]
    gates = evaluate(blocks,True) if blocks else {}
    files = sorted(OUT.glob("*.json"))
    assert len(files)==2+5*len(panel)+len(blocks)
    return dict(version="E06-P02",warmup_ms=TIMES,drift=drifts(),pair=pair(),screen=panel,
                selected_nA=None if selected is None else GAINS[selected],blocks=blocks,
                gates=gates,passed=bool(gates) and all(gates.values()),scripted=scripted(),
                hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
