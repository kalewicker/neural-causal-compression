"""D08 read-only live-circuit audit and paired split summaries."""
from d08 import ROOT, PUBLIC, SCHEDULE, MODELS, OUT, SCALARS, json, np
from report_d01 import verify_events
from ncc.registry import file_hash


def verify_pool(signals,start,faraday):
    x = float(start[0])
    np.testing.assert_array_equal(start,np.full(573,x))
    factor = 1e4*.000509*122/(2*faraday*.1)
    expected = []
    for current in signals[:,4]:
        eq = .0001-factor*current
        x = eq+(x-eq)*np.exp(-.05/122)
        expected.append(x)
    for j in (1,5,6):
        np.testing.assert_allclose(signals[:,j],expected,rtol=0,atol=1e-12)


def audit(name):
    doc = json.loads((OUT/(name+".json")).read_text())
    assert doc["model"]==name and doc["remaining"]==SCALARS[name]-(name=="two")
    assert [(r["pair"],r["H"]) for r in doc["rows"]]==[(i,h) for i in range(5) for h in (1,0)]
    base = ROOT/"E06-D02/relay1-1200.npz"
    assert file_hash(base)==json.loads(PUBLIC.with_name("d02.json").read_text())["hashes"][base.name]
    with np.load(OUT/(name+".npz")) as z,np.load(base) as anchor:
        assert len(z.files)==30
        rest = z["0-1-start"]
        for r in doc["rows"]:
            i,h = r["pair"],r["H"]
            key = f"{i}-{h}"
            v = z[key+"-v"]
            assert v.shape==(6,6402) and np.isfinite(v).all()
            verify_events(v[:3,:4401],r["prior"]["spikes"],220)
            verify_events(v[:3,4401:],r["decision"]["spikes"],100)
            np.testing.assert_array_equal(v[:3,4400],v[:3,4401])
            if name=="native" and i==0:
                np.testing.assert_array_equal(v[:3,:4401],anchor[f"h{h}"][:3])
                np.testing.assert_array_equal(v[:3,4401:],anchor[f"d{h}1_3"][:3])
            signals = z[key+"-signals"]
            assert signals.shape==(6400,7) and np.isfinite(signals).all()
            assert (signals[:,[0,5]]>0).all()
            np.testing.assert_array_equal(rest,z[key+"-start"])
            if name=="two":
                verify_pool(signals,rest,doc["faraday"])
            if name in ("static","soma"):
                np.testing.assert_allclose(signals[:,[1,5,6]],.0001,rtol=0,atol=1e-15)
            if name=="static":
                assert (signals[:,0]==.0001).all()
    return doc


def summarize(rows):
    if len(rows)!=10:
        raise ValueError("incomplete model")
    summary = {}
    for split,part in (("anchor",rows[:2]),("fresh",rows[2:])):
        teacher = [r["target"] for r in part]
        counts = [r["count"] for r in part]
        gaps = [r["gaps_ms"] for r in part]
        def differences(x):
            return [b-a for a,b in zip(x[::2],x[1::2])]
        discordant = sum(bool(a)!=bool(b) for a,b in zip(teacher[::2],teacher[1::2]))
        correct = dict(firing=sum(bool(a)==bool(b) for a,b in zip(counts,teacher)),
                       count=sum(a==b for a,b in zip(counts,teacher)),
                       train=sum(a==b and all(abs(t)<=.2 for t in g)
                                 for a,b,g in zip(counts,teacher,gaps)))
        summary[split] = dict(matches=correct,discordant=discordant,
            passes={k:bool(discordant and v==len(part)) for k,v in correct.items()},
            effect=differences(counts),target_effect=differences(teacher),
            rms=[float(x) for x in np.sqrt(np.mean(np.square([r["rms"] for r in part]),axis=0))])
    return summary


def report():
    records = {name:audit(name) for name in MODELS}
    models = {}
    with np.load(OUT/"native.npz") as ref:
        for name,doc in records.items():
            rows = []
            with np.load(OUT/(name+".npz")) as z:
                for r,t in zip(doc["rows"],records["native"]["rows"],strict=True):
                    key = f'{r["pair"]}-{r["H"]}-signals'
                    a,b = [x["decision"]["spikes"][2] for x in (r,t)]
                    rms = np.sqrt(np.mean((z[key][:,:4]-ref[key][:,:4])**2,axis=0))*[1e6,1e6,1e3,1e3]
                    rows.append(dict(pair=r["pair"],H=r["H"],count=len(a),target=len(b),
                                     gaps_ms=[round(x-y,6) for x,y in zip(a,b)],rms=rms.tolist()))
            models[name] = dict(rows=rows,summary=summarize(rows),seconds=doc["seconds"],
                                pool_seconds=doc["pool"],scalars=SCALARS[name])
    return dict(version="E06-D08",schedule=file_hash(SCHEDULE),models=models,
                rms_order=["soma_nM","apical_nM","soma_SK_uA_cm2","apical_SK_uA_cm2"],
                hashes={p.name:file_hash(p) for p in sorted(OUT.iterdir()) if p.suffix in (".json",".npz")})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
