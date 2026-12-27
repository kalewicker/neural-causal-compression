"""Audit D06 against D03 event streams, D04 states and D05 controls."""
from d06 import (ARMS, OUT, PRIOR, PUBLIC, PARENT, H, WARMS, d03, np, json,
                 validate_signal, file_hash, read_parent, MODEL, ORIGINAL)
from report_d01 import verify_events
from report_d03 import conductance


def audit_job(w,d,parents):
    tag = f"{w}-{d}"
    record = json.loads((OUT/(tag+".json")).read_text())
    assert (record["warm"],record["donor"])==(w,d)
    assert record["states"]==parents[4]["states"][str(w)]
    for ext in (".npz",".json"):
        read_parent(PRIOR/(tag+ext),parents[5])
    prior = json.loads((PRIOR/(tag+".json")).read_text())
    path = d03.OUT/f"relay1-{w}.json"
    read_parent(path,parents[3])
    doc = json.loads(path.read_text())
    donor = doc["rows"][d]["branches"]["live3"]
    params = record["params"]
    idx = params["soma_index"]
    assert idx==prior["geometry"]["anchors"][0] and params["onset"]==w+220
    assert params["decay"]==460 and params["depth"]==.1 and params["gamma"]==.000501
    assert set(record["records"])=={h+"_"+a for h in H for a in ARMS}
    worst = 0.
    outcomes,followup = {},{}
    with np.load(OUT/(tag+".npz")) as z,np.load(PRIOR/(tag+".npz")) as old:
        assert len(z.files)==3+3*len(record["records"])
        bars = z["density"]
        assert bars.shape==(574,) and (bars>0).all() and bars[0]==params["gbar"]
        for h in H:
            prefix = z["h"+h]
            np.testing.assert_array_equal(prefix,old["h"+h])
            before = doc["rows"][h]["prior"]
            verify_events(prefix[:3],before["spikes"],220)
            expected = []
            for j,edge in enumerate(doc["edges"]):
                pre = before["inhib"] if j==2 else before["spikes"][j] if h=="1" else []
                post = donor["inhib"] if j==2 else donor["spikes"][j]
                expected.append(conductance(pre+[220+t for t in post if t+edge["delay"]<100],edge))
            native = old[h+"_untouched"]
            own,other = (float(old["write_"+h+"_"+k][idx]) for k in ("untouched","soma"))
            outcomes[h] = {}
            for arm,(ca,read,block) in ARMS.items():
                key = h+"_"+arm
                v = z[key]
                events = record["records"][key]
                verify_events(v[:3],events["spikes"],100)
                np.testing.assert_array_equal(v[:3,0],prefix[:3,-1])
                np.testing.assert_array_equal(v[3:,1:],native[3:,1:])
                observed = np.hstack((prefix[3:],v[3:,1:]))
                np.testing.assert_allclose(observed,expected,atol=1e-10,rtol=0)
                worst = max(worst,float(abs(observed-expected).max()))
                if arm in ("native","sham","calcium"):
                    ref = h+("_soma" if arm=="calcium" else "_untouched")
                    np.testing.assert_array_equal(v[:3],old[ref][:3])
                    assert events==prior["records"][ref]
                dose = z["dose_"+key]
                assert dose[0]==(0. if block=="soma" else bars[0])
                np.testing.assert_array_equal(dose[1:],np.zeros(573) if block=="apical" else bars[1:])
                signals = z["signal_"+key]
                validate_signal(v[2],signals,params,other if ca else own,other if read else own,block)
                assert signals[5,0]==z["signal_"+h+"_native"][5,0]
                times = events["spikes"][2]
                outcomes[h][arm] = dict(count=len(times),first_ms=times[0] if times else None,
                    early_SK_uA_cm2=float(signals[6,1:201].mean()*1000))
        # Descriptive follow-up from the same branches, outside the gate.
        for x,y in (("calcium","read"),("native","bypass")):
            pairs = {}
            for h in H:
                a,b = h+"_"+x,h+"_"+y
                trains = [record["records"][k]["spikes"][2] for k in (a,b)]
                shift = None
                if all(len(t)>=2 for t in trains):
                    shift = round(trains[1][1]-trains[0][1],6)
                pairs[h] = dict(second_shift_ms=shift,
                    max_voltage_gap_mV=float(abs(z[a][2]-z[b][2]).max()))
            followup[y+"_vs_"+x] = pairs
    return dict(warm_ms=w,EI=d,outcomes=outcomes,descriptive=followup),worst


def matches(pairs):
    assert len(pairs)==8
    firing = counts = paired = timely = 0
    gaps = []
    for a,b in pairs:
        firing += bool(a["count"])==bool(b["count"])
        counts += a["count"]==b["count"]
        if a["count"] and b["count"]:
            paired += 1
            gaps.append(abs(a["first_ms"]-b["first_ms"]))
            timely += gaps[-1]<=.2+1e-9
    return dict(firing=firing,counts=counts,paired=paired,within_02ms=timely,
                max_paired_gap_ms=round(max(gaps),6) if gaps else None)


def summarize(rows):
    if [(r["warm_ms"],r["EI"]) for r in rows]!=[(w,d) for w in WARMS for d in H]:
        raise ValueError("incomplete contexts")
    for row in rows:
        for h in H:
            samples = row["outcomes"][h]
            if set(samples)!=set(ARMS):
                raise ValueError("incomplete arms")
            assert samples["native"]==samples["sham"]
            assert bool(samples["native"]["count"])==(h=="0")
            for v in samples.values():
                assert isinstance(v["count"],int) and v["count"]>=0
                assert 0<=v["first_ms"]<100 if v["count"] else v["first_ms"] is None
    def compare(test,ref,opposite=False):
        return matches([(r["outcomes"][h][test],r["outcomes"][H[1-i] if opposite else h][ref])
                        for r in rows for i,h in enumerate(H)])
    scores = dict(calcium_vs_opposite=compare("calcium","native",True),
                  read_vs_calcium=compare("read","calcium"),
                  read_vs_opposite=compare("read","native",True),
                  bypass_vs_native=compare("bypass","native"))
    passed = all(s["firing"]==8 for s in scores.values())
    blocks = {}
    for loc in ("soma_off","apical_off"):
        pairs = [(r["outcomes"][h][loc]["count"],r["outcomes"][h][loc+"_ca"]["count"],h)
                 for r in rows for h in H]
        blocks[loc] = dict(reversals=sum(bool(a)==(h=="0") and bool(b)==(h=="1") for a,b,h in pairs),
                           firing_changes=sum(bool(a)!=bool(b) for a,b,h in pairs),
                           count_changes=sum(a!=b for a,b,_ in pairs),
                           fires_before=sum(a>0 for a,b,h in pairs),
                           fires_after=sum(b>0 for a,b,h in pairs))
    return dict(passed=passed,comparisons=scores,blocks=blocks)


def report():
    parents = {i:json.loads(PUBLIC.with_name(f"d0{i}.json").read_text()) for i in (3,4,5)}
    for i in (3,4):
        assert parents[i+1]["parent"]==file_hash(PUBLIC.with_name(f"d0{i}.json"))
    rows,errors = zip(*(audit_job(w,d,parents) for w in WARMS for d in H))
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json"))
    assert len(files)==8
    return dict(version="E06-D06",parent=file_hash(PARENT),rows=rows,summary=summarize(rows),
                max_error_uS=max(errors),source_SK=file_hash(ORIGINAL/"mod/SK_E2.mod"),
                instrumented_SK=file_hash(MODEL/"mod/SK_E2.mod"),
                hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
