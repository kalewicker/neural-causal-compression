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
