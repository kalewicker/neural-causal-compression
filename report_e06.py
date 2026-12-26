"""Audit E06-P01 private histories and publish block summaries only."""
from e06 import ARMS, OUT, ROOT, advance, learn, schedule, math, np, json
from ncc.registry import file_hash


def scripted():
    # Both outputs fire after X, equal decision probability. Reward A, punish B.
    x,e = np.zeros(2), np.zeros((2,2))
    advance(x,e,[(0,0,0),(8,0,0),(16,0,0),(20,1,0),(20,1,1)],120)
    w = np.full((2,2),.0065)
    p = np.array([.5,.5])
    plus = learn(w,e,p,0,1)[0]
    minus = learn(w,e,p,1,-1)[0]
    assert np.array_equal(plus,minus) and plus[0,0]>w[0,0]>plus[0,1]
    assert np.array_equal(plus[1],w[1])
    return dict(active_eligibility=e[0,0],after_uS=plus.tolist())


def summarize(b,arm,data):
    rows = data["rows"]
    spec = schedule(b)
    assert len(rows)==16
    w = np.full((2,2),.0065)
    for r,t in zip(rows,spec["trials"]):
        a,z = r["counts"]
        p = 1/(1+math.exp(z-a))
        action = int(t["uniform"]>=p)
        assert action==r["action"] and r["score"]==[p,1-p][t["target"]]
        assert r["reward"]==(t["sign"] if arm=="independent" else 1 if action==t["target"] else -1)
        assert np.array_equal(w,r["weights"])
        if arm!="frozen":
            w = learn(w,np.array(r["eligibility"]),np.array([p,1-p]),action,r["reward"])[0]
        assert np.array_equal(w,r["after"])
    counts = np.array([r["counts"] for r in rows])
    return dict(block=b,arm=arm,action_cells=[i+1 for i in spec["actions"]],
                spikes=counts.sum(0).tolist(),all_spikes=list(map(len,data["spikes"])),
                sampled_A=sum(r["action"]==0 for r in rows),
                positive_rewards=sum(r["reward"]==1 for r in rows),
                ties=int((counts[:,0]==counts[:,1]).sum()),
                silent=int((counts.sum(1)==0).sum()),
                zero_eligibility=sum(not np.any(r["eligibility"]) for r in rows),
                at_bound=sum(np.isin(r["after"],[.001,.04]).sum().item() for r in rows),
                scores=[np.mean([r["score"] for r in rows[i:i+4]]) for i in (4,12)],
                **{k:sum(r[k] for r in rows) for k in ("clips","hits","eligible")})


def evaluate(blocks,warm):
    assert len(blocks)==16 and {(r["block"],r["arm"]) for r in blocks}=={
        (i,a) for i in range(4) for a in ARMS}
    scores = {a:np.mean([r["scores"] for r in blocks if r["arm"]==a],axis=0) for a in ARMS}
    adaptive = scores["adaptive"]
    n,hits = [sum(r[k] for r in blocks if r["arm"]=="adaptive") for k in ("eligible","hits")]
    return dict(warmup=warm,activity=all(min(r["spikes"])>0 and 0<r["sampled_A"]<16 for r in blocks),
                silence=all(sum(r["silent"] for r in blocks if r["arm"]==a)<.2*64 for a in ARMS),
                bounds=bool(hits/n<.01) if n else None,
                performance=bool(np.all((adaptive>=.65)&(adaptive<=.90))),
                advantage=all(np.all(adaptive-scores[a]>=.10) for a in ("independent","frozen")),
                chance=all(np.all(abs(scores[a]-.50)<=.05) for a in ("frozen","blind")))


def report():
    def read(name):
        return json.loads((OUT/(name+".json")).read_text())
    assert read("schedule")==[schedule(i) for i in range(4)]
    short,long = read("0-frozen-120"),read("0-frozen-240")
    drift = float(np.max(abs(np.array(long["rest"])/short["rest"]-1)))
    counts_match = [r["counts"] for r in short["rows"][:2]]==[r["counts"] for r in long["rows"]]
    blocks = [summarize(b,a,read(f"{b}-{a}-120")) for b in range(4) for a in ARMS]
    gates = evaluate(blocks,counts_match and drift<=.05)
    return dict(version="E06-P01",warmup_relative_max=drift,warmup_counts_match=counts_match,
                gates=gates,passed=all(gates.values()),scripted=scripted(),blocks=blocks,
                hashes={p.name:file_hash(p) for p in sorted(OUT.glob("*.json"))})


if __name__=="__main__":
    (ROOT.parent/"results/e06/choice.json").write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
