"""D03 offline event audit and count contrasts."""
from d03 import OUT, ROOT, WARMS, PANEL, PORTS, ARMS, np, json
from report_d01 import verify_events
from ncc.registry import file_hash

PUBLIC = ROOT.parent/"results/e06/d03.json"
PARENT = PUBLIC.with_name("d02.json")
H = ("1","0")


def conductance(times,edge):
    decay = 6 if "site" in edge else 10
    peak = np.log(decay/.5)/(2-1/decay)
    scale = np.exp(-peak/decay)-np.exp(-2*peak)
    t = np.arange(6401)*.05
    g = np.zeros_like(t)
    for s in times:
        x = np.maximum(t-s-edge["delay"]-.05,0)
        g += edge["w"]*(np.exp(-x/decay)-np.exp(-2*x))/scale
    return g


def check(doc,z):
    rows,edges = doc["rows"],doc["edges"]
    assert set(rows)==set(H) and len(z.files)==38
    assert [e["src"] for e in edges[:2]]==[0,1] and "site" not in edges[2]
    assert all(e["dst"]==2 and e["w"]>0 for e in edges)
    worst = 0.
    for h in H:
        prefix = z["h"+h]
        prior = rows[h]["prior"]
        verify_events(prefix[:3],prior["spikes"],220)
        assert all(t+5<220 for train in prior["spikes"]+[prior["inhib"]] for t in train)
        branches = rows[h]["branches"]
        assert len(branches)==18
        for p in PORTS:
            for arm in ARMS:
                k = f"{arm}{p}"
                data = branches[k]
                v = z[h+k]
                verify_events(v[:3],data["spikes"],100)
                np.testing.assert_array_equal(v[:3,0],prefix[:3,-1])
                if arm in ("E"+h,"EI"+h):
                    assert data==branches[f"live{p}"]
                    np.testing.assert_array_equal(v[:3],z[f"{h}live{p}"][:3])
                for j,edge in enumerate(edges):
                    donor = data
                    if arm.startswith("E") and (j<2 or arm.startswith("EI")):
                        donor = rows[arm[-1]]["branches"][f"live{p}"]
                    if j==2:
                        before,after = prior["inhib"],donor["inhib"]
                    else:
                        before = prior["spikes"][j] if h=="1" else []
                        after = [] if arm=="cut" else donor["spikes"][j]
                    times = before+[220+s for s in after if s+edge["delay"]<100]
                    expected = conductance(times,edge)
                    observed = np.r_[prefix[3+j],v[3+j,1:]]
                    np.testing.assert_allclose(observed,expected,rtol=0,atol=1e-10)
                    worst = max(worst,float(np.max(abs(observed-expected))))
    return worst


def audit(ctx,warm,parent):
    name = f"{ctx}-{warm}"
    doc = json.loads((OUT/(name+".json")).read_text())
    assert (doc["ctx"],doc["warm"],doc["amp"])==(ctx,warm,PANEL[ctx])
    old = ROOT/"E06-D02"/(name+".npz")
    assert file_hash(old)==parent["hashes"][old.name]
    comparison,history = {},{}
    with np.load(old) as baseline,np.load(OUT/(name+".npz")) as z:
        worst = check(doc,z)
        for h in H:
            r = doc["rows"][h]
            np.testing.assert_array_equal(baseline["h"+h][:3],z["h"+h][:3])
            prev, = [v for v in parent["panels"][ctx]["runs"] if v["warm_ms"]==warm]
            assert r["onset"]==prev["conditioning"][h]["onset"]
            branches = r["branches"]
            history[h] = {}
            for p in PORTS:
                np.testing.assert_array_equal(baseline[f"d{h}1_{p}"][:3],z[f"{h}live{p}"][:3])
                history[h][str(p)] = {
                    arm:dict(counts=list(map(len,b["spikes"])),
                             first_ms=[s[0] if s else None for s in b["spikes"]])
                    for arm in ARMS for b in [branches[f"{arm}{p}"]]}
        for p in PORTS:
            def arrivals(h):
                live = doc["rows"][h]["branches"][f"live{p}"]
                return [[round(t+e["delay"],6) for t in train if t+e["delay"]<100]
                        for e,train in zip(doc["edges"],live["spikes"][:2]+[live["inhib"]])]
            a,b = map(arrivals,H)
            comparison[str(p)] = dict(same_events=[x==y for x,y in zip(a,b)],
                                      events_H1=list(map(len,a)),events_H0=list(map(len,b)))
        # Descriptive checks added after the primary contrasts. SaveState can
        # leave g at sample zero stale, so compare from the first step onward.
        onset = {h:float(z["h"+h][2,-1]) for h in H}
        tails = {f"EI{h}{p}":np.max(abs(z[f"1EI{h}{p}"][3:,1:]-
                                       z[f"0EI{h}{p}"][3:,1:]),axis=1).tolist()
                 for h in H for p in PORTS}
    return dict(warm_ms=warm,history=history,donors=comparison,max_error_uS=worst,
                descriptive=dict(cell3_start_mV=onset,max_matched_g_difference_uS=tails))


def effect(x,y):
    if len(x)!=2 or len(y)!=2:
        raise ValueError("missing warmup")
    def delta(a,b):
        return int(a[0])-int(b[0]) if a[0]==a[1] and b[0]==b[1] else None
    return dict(count=delta(x,y),firing=delta(list(map(bool,x)),list(map(bool,y))))


def summarize(runs):
    if [r["warm_ms"] for r in runs]!=list(WARMS):
        raise ValueError("incomplete panel")
    result = {}
    for p in map(str,PORTS):
        def spikes(h,arm):
            return [r["history"][h][p][arm]["counts"][2] for r in runs]
        result[p] = dict(
            live_minus_cut={h:effect(spikes(h,"live"),spikes(h,"cut")) for h in H},
            H0_minus_H1={arm:effect(spikes("0",arm),spikes("1",arm)) for arm in ARMS},
            donor0_minus_donor1={h:{mode:effect(spikes(h,mode+"0"),spikes(h,mode+"1"))
                                    for mode in ("E","EI")} for h in H})
    return result


def report():
    parent = json.loads(PARENT.read_text())
    panels = {}
    for ctx in PANEL:
        runs = [audit(ctx,w,parent) for w in WARMS]
        panels[ctx] = dict(runs=runs,effects=summarize(runs))
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json"))
    assert len(files)==8
    return dict(version="E06-D03",parent=file_hash(PARENT),panels=panels,
                hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
