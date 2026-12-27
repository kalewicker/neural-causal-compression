"""D07 event and window audit. Public evidence contains ordinal timing errors."""
from d07 import H, WARMS, WINDOWS, OUT, PUBLIC
from d06 import (OUT as PRIOR, PUBLIC as PARENT, file_hash, json, np,
                 read_parent, validate_signal)
from report_d01 import verify_events


def compare(events,target):
    gaps = [round(x-y,6) if x is not None else None
            for x,y in zip(list(events)+[None]*len(target),target)]
    return dict(count=len(events),target=len(target),gaps_ms=gaps)


def audit(w,d,parent):
    tag = f"{w}-{d}"
    for ext in (".json",".npz"):
        read_parent(PRIOR/(tag+ext),parent)
    old = json.loads((PRIOR/(tag+".json")).read_text())
    data = json.loads((OUT/(tag+".json")).read_text())
    for field in ("warm","donor","states","params"):
        assert data[field]==old[field]
    assert (data["warm"],data["donor"])==(w,d)
    assert set(data["records"])=={h+"_"+a for h in H for a in WINDOWS}
    results = {}
    with np.load(OUT/(tag+".npz")) as z,np.load(PRIOR/(tag+".npz")) as ref:
        assert len(z.files)==3+3*len(data["records"])
        np.testing.assert_array_equal(z["density"],ref["density"])
        for h in H:
            np.testing.assert_array_equal(z["h"+h],ref["h"+h])
            native = h+"_native"
            target = old["records"][h+"_read"]["spikes"][2]
            physical = old["records"][h+"_calcium"]["spikes"][2]
            results[h] = {"read_vs_calcium":compare(target,physical)}
            actual = ref["signal_"+native][0,0]
            other = ref["signal_"+h+"_calcium"][0,0]
            for arm,(lo,hi) in WINDOWS.items():
                key = h+"_"+arm
                row = data["records"][key]
                v = z[key]
                verify_events(v[:3],row["spikes"],100)
                np.testing.assert_array_equal(z["dose_"+key],ref["density"])
                np.testing.assert_array_equal(v[3:,1:],ref[native][3:,1:])
                signals = z["signal_"+key]
                validate_signal(v[2],signals,data["params"],actual,other,None,(lo,hi))
                assert signals[5,0]==ref["signal_"+native][5,0]
                # Up to intervention onset match native, or full through prefix release.
                source,end = (native,lo) if lo else (h+"_read",hi)
                np.testing.assert_array_equal(v[:3,:20*end+1],ref[source][:3,:20*end+1])
                if arm in ("read","native"):
                    np.testing.assert_array_equal(v[:3],ref[key][:3])
                    assert row==old["records"][key]
                results[h][arm] = compare(row["spikes"][2],target)
    return dict(warm=w,EI=d,results=results)


def score(cases):
    n = len(cases)
    assert n==8
    firing = counts = trains = 0
    ordinal = [[0,0],[0,0]]
    for case in cases:
        actual,target,gaps = case["count"],case["target"],case["gaps_ms"]
        assert len(gaps)==target and actual>=0
        firing += bool(actual)==bool(target)
        counts += actual==target
        good = actual==target
        for i,gap in enumerate(gaps):
            assert (gap is None)==(i>=actual)
            ok = gap is not None and abs(gap)<=.2
            good &= ok
            if i<2:
                ordinal[i][0] += ok
                ordinal[i][1] += 1
        trains += good
    return dict(firing=firing,counts=counts,trains=trains,ordinal=ordinal)


def summarize(rows):
    if [(r["warm"],r["EI"]) for r in rows]!=[(w,d) for w in WARMS for d in H]:
        raise ValueError("missing context")
    names = [*WINDOWS,"read_vs_calcium"]
    for r in rows:
        for h in H:
            if set(r["results"][h])!=set(names):
                raise ValueError("missing branch")
    scores = {k:score([r["results"][h][k] for r in rows for h in H]) for k in names}
    assert scores["read"]["trains"]==8 and scores["native"]["firing"]==0
    shortest = {}
    for endpoint in ("firing","counts","trains"):
        lengths = {k:b-a for k,(a,b) in WINDOWS.items() if scores[k][endpoint]==8}
        shortest[endpoint] = [k for k,v in lengths.items() if v==min(lengths.values())]
    return dict(scores=scores,shortest=shortest)


def report():
    parent = json.loads(PARENT.read_text())
    rows = [audit(w,d,parent) for w in WARMS for d in H]
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json"))
    assert len(files)==8
    return dict(version="E06-D07",windows=WINDOWS,parent=file_hash(PARENT),
                rows=rows,summary=summarize(rows),hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
