"""Offline state, voltage, event, and input checks for D04."""
from d04 import (OUT, PARENT, PUBLIC, WARMS, H, PHASES, read, d03, verify_events,
                 digest, file_hash, conductance, np, json)


def projected(arm):
    if arm in ("untouched","sham"):
        return set()
    return set(arm)|({"S"} if "V" in arm else set())


def verify_job(phase,warm,donor,parent):
    stem = f"relay1-{warm}"
    tag = f"{phase}-{warm}-{donor}"
    record = read(phase,warm,donor)
    assert (record["phase"],record["warm"],record["donor"])==(phase,warm,donor)
    for ext in (".npz",".json"):
        assert file_hash(d03.OUT/(stem+ext))==parent["hashes"][stem+ext]
    doc = json.loads((d03.OUT/(stem+".json")).read_text())
    source = doc["rows"][donor]["branches"]["live3"]
    outcomes = {}
    worst = 0.
    with np.load(OUT/(tag+".npz")) as z,np.load(d03.OUT/(stem+".npz")) as old:
        states = {h:{k:z["state"+h+k].tolist() for k in "SVCG"} for h in H}
        assert len(z.files)==10+len(H)*len(PHASES[phase])
        assert len(record["records"])==len(H)*len(PHASES[phase])
        for h in H:
            other = "0" if h=="1" else "1"
            assert digest(states[h])==record["states"][h]
            assert {k:len(v) for k,v in states[h].items()}==record["size"]
            prefix = z["h"+h]
            np.testing.assert_array_equal(prefix[:3],old["h"+h][:3])
            assert states[h]["S"]==[prefix[2,-1]]
            prior = doc["rows"][h]["prior"]
            verify_events(prefix[:3],prior["spikes"],220)
            base = f"{h}EI{donor}3"
            expected = []
            for i,edge in enumerate(doc["edges"]):
                pre = prior["inhib"] if i==2 else prior["spikes"][i] if h=="1" else []
                post = source["inhib"] if i==2 else source["spikes"][i]
                expected.append(conductance(pre+[220+t for t in post if t+edge["delay"]<100],edge))
            outcomes[h] = {}
            for arm in PHASES[phase]:
                row = record["records"][h+arm]
                wanted = {k:states[other if k in projected(arm) else h][k] for k in "SVCG"}
                assert digest(wanted)==row["edited"]
                v = z[h+arm]
                assert v[2,0]==wanted["S"][0]
                np.testing.assert_array_equal(v[:2,0],prefix[:2,-1])
                verify_events(v[:3],row["events"]["spikes"],100)
                if arm in ("untouched","sham"):
                    np.testing.assert_array_equal(v[:3],old[base][:3])
                    assert row["events"]==doc["rows"][h]["branches"][f"EI{donor}3"]
                np.testing.assert_array_equal(v[3:,1:],old[base][3:,1:])
                observed = np.hstack((prefix[3:],v[3:,1:]))
                np.testing.assert_allclose(observed,expected,atol=1e-10,rtol=0)
                worst = max(worst,float(abs(observed-expected).max()))
                spikes = row["events"]["spikes"][2]
                outcomes[h][arm] = dict(count=len(spikes),first_ms=spikes[0] if spikes else None)
    return outcomes,record["states"],record["size"],worst


def summarize(rows,arms):
    assert [(r["warm_ms"],r["EI"]) for r in rows]==[(w,d) for w in WARMS for d in H]
    results = {}
    for arm in arms:
        success,exact,stable = {},{},{}
        for h in H:
            other = "0" if h=="1" else "1"
            observed = [r["outcomes"][h][arm]["count"] for r in rows]
            target = [r["outcomes"][other]["untouched"]["count"] for r in rows]
            assert all(bool(x)==(h=="1") for x in target)
            success[h] = sum(bool(x)==bool(y) for x,y in zip(observed,target))
            exact[h] = sum(x==y for x,y in zip(observed,target))
            stable[h] = {d:observed[i]==observed[i+2]==target[i]==target[i+2]
                         for i,d in enumerate(H)}
        results[arm] = dict(firing_matches=success,count_matches=exact,stable_count_match=stable,
                            reciprocal=all(n==4 for n in success.values()))
    passing = [a for a in arms if results[a]["reciprocal"]]
    minimal = [a for a in passing if not any(projected(b)<projected(a) for b in passing)]
    return results,minimal


def audit(phase):
    parent = json.loads(PARENT.read_text())
    rows = []
    fingerprints = {}
    inventory = None
    worst = 0.
    for w in WARMS:
        for d in H:
            outcomes = {h:{} for h in H}
            for stage in range(phase+1):
                values,states,size,error = verify_job(stage,w,d,parent)
                assert fingerprints.setdefault(str(w),states)==states
                if inventory is None:
                    inventory = size
                assert inventory==size
                worst = max(worst,error)
                for h in H:
                    outcomes[h].update(values[h])
            rows.append(dict(warm_ms=w,EI=d,outcomes=outcomes))
    arms = list(PHASES[0][2:])+(list(PHASES[1]) if phase else [])
    results,minimal = summarize(rows,arms)
    advance = not any(results[a]["reciprocal"] for a in ("S","V"))
    assert phase==0 or advance
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json") and int(p.name[0])<=phase)
    assert len(files)==8*(phase+1)
    return dict(version="E06-D04-B",parent=file_hash(PARENT),phase=phase,advance=advance,
                size=inventory,states=fingerprints,max_error_uS=worst,rows=rows,
                results=results,minimal=minimal,hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    stage = audit(0)
    result = audit(1) if stage["advance"] else stage
    PUBLIC.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
