"""Verify P03 with direct spike-arrival sums before publishing summaries."""
from p03 import ROOT, OUT, ARMS, schedule, math, json, np, SCHEDULE, JOBS
from report_e06 import scripted, evaluate
from ncc.registry import file_hash

PUBLIC = ROOT.parent/"results/e06/p03.json"


def read(b,arm):
    return json.loads((OUT/f"{b}-{arm}.json").read_text())


def audit(b,arm):
    spec = schedule(b)
    data = read(b,arm)
    warm = 2400 if arm=="extended" else 1200
    assert (data["block"],data["arm"],data["warm"])==(b,arm,warm)
    if arm!="extended":
        assert data["rest"]==read(b,"frozen")["rest"]
    rows = data["rows"]
    assert len(rows)=={"extended":2,"exchange":1}.get(arm,16)
    assert len(data["spikes"])==3
    for train in data["spikes"]:
        assert train==sorted(train) and all(0<=s<=warm+220*len(rows) for s in train)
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
        arrivals[0 if arm=="blind" else trial["cue"] ^ int(arm=="exchange")].extend(start+k for k in trial["times"])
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
        if arm in ("adaptive","blind","independent"):
            weights = np.clip(prop,.001,.04)
        np.testing.assert_allclose(weights,row["after"],rtol=1e-10)
    counts = np.array([r["counts"] for r in rows])
    return dict(block=b,graph=spec["graph"],arm=arm,
                action_cells=[i+1 for i in spec["actions"]],
                spikes=counts.sum(0).tolist(),all_spikes=list(map(len,data["spikes"])),
                sampled_A=sum(r["action"]==0 for r in rows),
                positive_rewards=sum(r["reward"]==1 for r in rows),
                ties=int((counts[:,0]==counts[:,1]).sum()),
                silent=int((counts.sum(1)==0).sum()),
                zero_eligibility=sum(not np.any(r["eligibility"]) for r in rows),
                at_bound=sum(int(np.isin(r["after"],[.001,.04]).sum()) for r in rows),
                max_relative_weight_change=[float(np.max(abs(np.array(r["after"])/.0065-1)))
                                            for r in rows[7::8]],
                target_margins=[sorted(int((c[0]-c[1])*(1-2*t["target"]))
                                       for c,t in zip(counts[i:i+4],spec["trials"][i:i+4]))
                                for i in (4,12)] if len(rows)==16 else [],
                scores=[np.mean([r["score"] for r in rows[i:i+4]]) for i in (4,12)] if len(rows)==16 else [],
                **{k:sum(r[k] for r in rows) for k in ("clips","hits","eligible")})


def summarize(blocks, probes, drift):
    gates = evaluate(blocks,drift<=.05 and probes[0]["extended"]==probes[0]["standard"])
    def margin(counts):
        return counts[0]-counts[1]
    gates["cue_sensitive"] = any(margin(p["standard"][0])!=margin(p["exchange"])
                                 for p in probes)
    means = {a:np.mean([r["scores"] for r in blocks if r["arm"]==a],axis=0).tolist()
             for a in ARMS}
    return dict(phase_means=means,gates=gates,passed=all(gates.values()))


def transitions(b,arm,rows):
    # Exploratory only. Both ports also receive the shared 52 ms event.
    spec = schedule(b)
    previous = "start"
    groups = {}
    for trial,row in zip(spec["trials"],rows):
        port = spec["ports"][0 if arm=="blind" else trial["cue"]]
        group = groups.setdefault(f"{previous}->{port}",dict(n=0,silent=0))
        group["n"] += 1
        group["silent"] += int(not any(row["counts"]))
        previous = port
    return groups


def report():
    assert json.loads(SCHEDULE.read_text())==[schedule(b) for b in range(4)]
    expected = {f"{b}-{a}.json" for b,a in JOBS}
    assert {p.name for p in OUT.glob("*.json")}==expected
    audited = [audit(b,a) for b,a in JOBS]
    blocks = [r for r in audited if r["arm"] in ARMS]
    probes = []
    for b in range(4):
        frozen = read(b,"frozen")
        counts = [r["counts"] for r in frozen["rows"]]
        probe = dict(block=b,standard=counts[:2],exchange=read(b,"exchange")["rows"][0]["counts"])
        if b==0:
            extended = read(0,"extended")
            probe["extended"] = [r["counts"] for r in extended["rows"]]
            drift = float(np.max(abs(np.array(extended["rest"])/frozen["rest"]-1)))
        probes.append(probe)
        for row in blocks:
            if row["block"]!=b:
                continue
            rows = read(b,row["arm"])["rows"]
            row["exploratory_transitions"] = transitions(b,row["arm"],rows)
            if row["arm"]!="blind":
                assert rows[0]["counts"]==counts[0]
            row["changed_counts_vs_frozen"] = sum(r["counts"]!=c for r,c in zip(rows,counts))
            differences = [r["score"]-f["score"] for r,f in zip(rows,frozen["rows"])]
            row["better_than_frozen"] = sum(d>0 for d in differences)
            row["worse_than_frozen"] = sum(d<0 for d in differences)
            row["changed_actions_vs_frozen"] = sum(r["action"]!=f["action"]
                                                   for r,f in zip(rows,frozen["rows"]))
    return dict(version="E06-P03",decisions=sum(len(read(*j)["rows"]) for j in JOBS),
                warmup_relative_max=drift,probes=probes,scripted=scripted(),blocks=blocks,
                **summarize(blocks,probes,drift),schedule_sha256=file_hash(SCHEDULE),
                hashes={name:file_hash(OUT/name) for name in sorted(expected)})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
