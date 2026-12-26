"""Read-only SK instrumentation of the legacy teacher in an isolated process."""
import csv
import math
from e06 import ROOT, OUT, json, np


def replay():
    import network15 as n
    import circuit25
    seed,scale,n.MORPHS,target = circuit25.SCENARIOS[0]
    n.TARGETS, n.PHASE22 = {target}, True
    vectors = []
    original = n.Cell.skvec

    def record(c):
        v = original(c)
        vectors.append(v)
        return v

    n.Cell.skvec = record
    try:
        data = n.run("reference",seed,"sham",True,scale)
    finally:
        n.Cell.skvec = original
    sk = np.array([[v.to_python() for v in row] for row in vectors])
    np.save(OUT/"legacy-sk.npy",sk)
    assert sk.shape[:2]==(3,4) and np.isfinite(sk).all()
    base = ROOT/"circuit"
    old = json.loads(next(base.glob("*events*.json")).read_text())
    for key,value in old.items():
        assert json.loads(json.dumps(data[key]))==value, key
    with np.load(next(base.glob("*.npz"))) as f:
        for key in ("y","chemical","gate_ca","ica"):
            np.testing.assert_array_equal(data[key],f[key])
    with next(base.glob("*.csv")).open() as f:
        prior = list(csv.DictReader(f))
    assert len(prior)==len(data["weights"])==36
    for old,row in zip(prior,data["weights"]):
        for k,v in old.items():
            assert abs(float(v)-row[k])<1e-12
    edges = []
    for j,a in enumerate(data["edges"]):
        rows = data["weights"][j::6]
        assert all(x["after"]==y["before"] for x,y in zip(rows,rows[1:]))
        arrivals = [(t,w) for q,t,w in data["deliveries"] if q==j]
        expected = [t+a["delay"] for t in data["source_spikes"][a["src"]] if t+a["delay"]<=820]
        assert expected==[t for t,w in arrivals]
        cell,site = a["dst"],a["site"]-2
        edges.append(dict(edge=j,source=a["src"]+1,destination=cell+1,port=site+2,
                          delay_ms=a["delay"],arrivals=len(arrivals),
                          peak_ca_mM=float(data["chemical"][:,cell,site].max()),
                          peak_abs_SK_mA_cm2=float(abs(sk[cell,site]).max()),
                          log_ratio=[math.log(x["after"]/x["before"]) for x in rows],
                          initial_uS=rows[0]["before"],final_uS=rows[-1]["after"]))
    return dict(edges=edges,counts=list(map(len,data["spikes"]+data["inhib_spikes"])),
                matched=list(oldkey for oldkey in ("events","weights","y","chemical","gate_ca","ica")))


if __name__=="__main__":
    result = replay()
    (ROOT.parent/"results/e06/legacy.json").write_text(json.dumps(result,indent=2)+"\n")
