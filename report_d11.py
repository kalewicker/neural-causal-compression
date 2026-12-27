"""Paired silence and decision margin audit for D11."""
from d11 import OUT, SCHEDULE, design, originals, file_hash, json
from report_d10 import check, prefix

PUBLIC = SCHEDULE.with_name("d11.json")


def summarize(rows):
    result = dict(n=len(rows),lost=0,gained=0,retained=0,active_both=0,
                  same_previous_counts=0,silence_changed_same_counts=0,
                  margin_changed_same_counts=0,margin_changed=0,
                  silence_2_minus_3=0,margin_2_minus_3=0)
    for row in rows:
        prior,base = row["original"]
        other,changed = row["exchanged"]
        a,b = int(sum(base)==0),int(sum(changed)==0)
        delta = (base[0]-base[1])-(changed[0]-changed[1])
        sign = 1 if row["ports"][0]==2 else -1
        outcome = ("retained" if b else "lost") if a else ("gained" if b else "active_both")
        result[outcome] += 1
        result["silence_2_minus_3"] += sign*(a-b)
        result["margin_2_minus_3"] += sign*delta
        result["margin_changed"] += int(delta!=0)
        if prior==other:
            result["same_previous_counts"] += 1
            result["silence_changed_same_counts"] += int(a!=b)
            result["margin_changed_same_counts"] += int(delta!=0)
    return result


def analyze(rows):
    jobs = design()
    assert len(rows)==len(jobs)==60
    for row,job in zip(rows,jobs):
        p,c = job["ports"][-2:]
        assert (row["graph"],row["trial"],row["ports"])==(job["graph"],job["trial"],[5-p,c])
        for key in ("original","exchanged"):
            assert len(row[key])==2
            for pair in row[key]:
                assert len(pair)==2 and all(type(x) is int and x>=0 for x in pair)
    groups = {"all":rows,"first":[r for r in rows if r["trial"]==2],
              "later":[r for r in rows if r["trial"]>2]}
    for c in (2,3):
        groups[f"current_{c}"] = [r for r in rows if r["ports"][1]==c]
        for p in (2,3):
            groups[f"{p}->{c}"] = [r for r in rows if r["ports"]==[p,c]]
    for g in range(60301,60305):
        groups[str(g)] = [r for r in rows if r["graph"]==g]
    return {k:summarize(v) for k,v in groups.items()}


def audit(job,data,base):
    check(data,job)
    n = job["trial"]
    onset = 1200+220*(n-2)
    assert prefix(data,onset)==prefix(base,onset)
    assert [s[1] for s in data["states"][0]]==[v for cell in base["rest"] for v in cell]
    counts = [r["counts"] for r in base["rows"][:n]]
    assert data["counts"][:-2]==counts[:-2]
    for t,pair in enumerate(counts):
        start = 1200+220*t
        assert pair==[sum(start<=round(s,6)<start+100 for s in base["spikes"][i])
                      for i in job["actions"]]
    p,c = job["ports"][-2:]
    return dict(graph=job["graph"],trial=n,ports=[5-p,c],original=counts[-2:],
                exchanged=data["counts"][-2:])


def report():
    jobs = design()
    assert json.loads(SCHEDULE.read_text())==jobs
    assert {p.name for p in OUT.glob("*.json")}=={f"{i}.json" for i in range(60)}
    bases = originals()
    d10 = json.loads(PUBLIC.with_name("d10.json").read_text())
    pairs = {(r["block"],*r["ports"]):r["counts"] for r in d10["rows"]}
    rows = []
    reference_states = {}
    for i,job in enumerate(jobs):
        path = OUT/f"{i}.json"
        b = job["block"]
        data = json.loads(path.read_text())
        row = audit(job,data,bases[b])
        # Before the switched burst, all jobs reaching this onset unedited agree.
        for t,state in enumerate(data["states"][:-1]):
            assert reference_states.setdefault((b,t),state)==state
        if job["trial"]==2:
            assert row["exchanged"]==pairs[b,*job["ports"]]
            assert row["original"]==pairs[b,*row["ports"]]
        rows.append(dict(**row,sha256=file_hash(path)))
    return dict(version="E06-D11",schedule_sha256=file_hash(SCHEDULE),
                simulated_trials=sum(j["trial"] for j in jobs),
                summary=analyze(rows),rows=rows)


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
