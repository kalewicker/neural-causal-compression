"""D09 offline signal and live delivery audit."""
from d09 import OUT, PUBLIC, SCHEDULE, GRID, MODELS, np, json
from report_d08 import verify_pool, verify_events, file_hash
from ncc.registry import digest


def pulses(samples,decision):
    expected = np.zeros_like(samples)
    for j in range(2+int(decision)):
        tick = (10,36,62)[j]*20
        expected[j::4,tick+1:tick+101] = 2.4
    np.testing.assert_array_equal(samples[:,1:],expected[:,1:])


def delivery(edges,events,length,n,history,scale,observed):
    t = np.arange(observed.shape[1])*.05

    worst = 0.
    for j,e in enumerate(edges):
        exc = "site" in e
        tau = 6 if exc else 10
        peak = np.log(tau*2)/(2-1/tau)
        norm = np.exp(-peak/tau)-np.exp(-2*peak)
        expected = np.zeros_like(t)
        for b,ev in enumerate(events):
            for s in (ev["spikes"][e["src"]] if exc else ev["inhib"]):
                if exc and b<n and not history:
                    assert b*length+s+e["delay"]<n*length
                    continue
                x = np.maximum(t-b*length-s-e["delay"]-.05,0)
                expected += (scale if exc else 1)*e["w"]*(np.exp(-x/tau)-np.exp(-2*x))/norm
        np.testing.assert_allclose(observed[j],expected,rtol=0,atol=1e-10)
        worst = max(worst,float(abs(observed[j]-expected).max()))
    return worst


def audit(graph,model):
    path = OUT/f"{graph}-{model}"
    doc = json.loads(path.with_suffix(".json").read_text())
    assert (graph,model)==(doc["graph"],doc["model"])
    edges = doc["edges"]
    assert len(edges)==6 and len(doc["records"])==12
    rng = np.random.default_rng(graph)
    rng.uniform(.0045,.0085,(3,5))
    for edge in edges:
        assert edge["w"]==rng.uniform(.012,.020)*1.3 and edge["delay"]==rng.integers(2,6)
    inh = [dict(w=rng.uniform(.008,.016),delay=int(rng.integers(2,5))) for _ in range(3)]
    incoming = [e for e in edges if e["dst"]==2]+[inh[2]]
    result = []
    with np.load(path.with_suffix(".npz")) as z:
        for i,(name,length,n,scale) in enumerate(GRID["conditions"]):
            for h in (1,0):
                key = f"{name}-{h}"
                r = doc["records"][2*i+1-h]
                assert r["key"]==key and len(r["events"])==n+1
                segments = []
                for b,ev in enumerate(r["events"]):
                    v = z[f"{key}-{b}"]
                    duration = 100 if b==n else length
                    assert v.shape==(14,20*duration+1) and np.isfinite(v).all()
                    verify_events(v[:3],ev["spikes"],duration)
                    pulses(v[6:],b==n)
                    if b:
                        np.testing.assert_array_equal(v[:3,0],segments[-1][:3,-1])
                    segments.append(v)
                g = np.hstack([v[3:6,int(b>0):] for b,v in enumerate(segments)])
                err = delivery(incoming,r["events"],length,n,h,scale,g)
                signals = z[key+"-signals"]
                assert signals.shape==((length*n+100)*20,7) and np.isfinite(signals).all()
                assert (signals[:,[0,5]]>0).all()
                np.testing.assert_array_equal(z[key],z["reference-1"])
                if model=="two":
                    verify_pool(signals,z[key],doc["faraday"])
                if model=="soma":
                    np.testing.assert_allclose(signals[:,[1,5,6]],.0001,rtol=0,atol=1e-15)
                result.append((r["events"][-1]["spikes"][2],signals,err))
    return digest(edges),result


def compare(a,b):
    return dict(count=len(a),target=len(b),gaps_ms=[round(x-y,6) for x,y in zip(a,b)])


def train(r):
    assert len(r["gaps_ms"])==min(r["count"],r["target"])
    return r["count"]==r["target"] and all(abs(t)<=.2 for t in r["gaps_ms"])


def summarize(rows):
    expected = [(g,c[0],h) for g in GRID["graphs"] for c in GRID["conditions"] for h in (1,0)]
    if [(r["graph"],r["case"],r["H"]) for r in rows]!=expected:
        raise ValueError("incomplete or reordered grid")
    graphs = {}
    for graph in GRID["graphs"]:
        part = [r for r in rows if r["graph"]==graph]
        a = [r["count"] for r in part]
        b = [r["target"] for r in part]
        def effects(counts):
            return [y-x for x,y in zip(counts[::2],counts[1::2])]
        later = sum(max(0,t-1) for t in b)
        graphs[str(graph)] = dict(firing=sum(bool(x)==bool(y) for x,y in zip(a,b)),
            count=sum(x==y for x,y in zip(a,b)),train=sum(map(train,part)),
            later_target=later,later_matched=sum(abs(t)<=.2 for r in part for t in r["gaps_ms"][1:]),
            missing=sum(max(0,y-x) for x,y in zip(a,b)),extra=sum(max(0,x-y) for x,y in zip(a,b)),
            discordant=sum(bool(x)!=bool(y) for x,y in zip(b[::2],b[1::2])),
            effects=effects(a),native_effects=effects(b))
    passes = {k:all(v[k]==12 and v["discordant"]>0 and (k!="train" or v["later_target"]>0)
                    for v in graphs.values()) for k in ("firing","count","train")}
    first = next((i for i,r in enumerate(rows) if not train(r)),None)
    return dict(graphs=graphs,passes=passes,first_failure_index=first)


def report():
    rows = {m:[] for m in MODELS}
    hashes = {}
    worst = 0.
    for g in GRID["graphs"]:
        for model in MODELS:
            tag,records = audit(g,model)
            assert hashes.setdefault(str(g),tag)==tag
            if model=="native":
                native = records
            for i,((a,x,e),(b,y,_)) in enumerate(zip(records,native,strict=True)):
                worst = max(worst,e)
                rms = np.sqrt(np.mean((x[:,:4]-y[:,:4])**2,axis=0))*[1e6,1e6,1e3,1e3]
                rows[model].append(dict(graph=g,case=GRID["conditions"][i//2][0],H=1-i%2,
                                        rms=rms.tolist(),**compare(a,b)))
    assert len(set(hashes.values()))==2
    return dict(version="E06-D09",schedule=file_hash(SCHEDULE),graphs=hashes,max_error_uS=worst,
                rms_order=["soma_nM","apical_nM","soma_SK_uA_cm2","apical_SK_uA_cm2"],
                models={m:dict(rows=r,summary=summarize(r)) for m,r in rows.items()},
                hashes={p.name:file_hash(p) for p in sorted(OUT.iterdir()) if p.suffix in (".json",".npz")})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
