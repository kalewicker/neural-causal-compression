"""Read-only audit of D05 with independently checked fields and conductances."""
from contextlib import ExitStack
from d05 import (OUT, PARENT, PREVIOUS, PUBLIC, H,
                 WARMS, ARMS, CONTROLS, DECODERS, MASKS, SHIFTS,
                 maps, read_parent, d03, digest, file_hash, np, json)
from report_d01 import verify_events
from report_d03 import conductance

SIZES = {"global":1, "anatomy":2, "bands":4, "shuffled":4, "sections":134, "landmarks":5}


def uses_self(arm):
    return arm in ("untouched","sham") or arm.endswith("_self")


def check_field(arm,values,own,other,layout):
    area,groups,masks,lookup = layout
    assert values.shape==area.shape and np.isfinite(values).all() and (values>0).all()
    source = own if uses_self(arm) else other
    if arm in CONTROLS:
        np.testing.assert_array_equal(values,source)
    elif arm in MASKS:
        mask = masks[arm]
        np.testing.assert_array_equal(values[mask],other[mask])
        np.testing.assert_array_equal(values[~mask],own[~mask])
    elif arm.startswith("landmarks_"):
        np.testing.assert_array_equal(values,source[lookup])
    else:
        shift = arm in SHIFTS
        group = groups[arm.split("_")[1 if shift else 0]]
        for label in np.unique(group):
            ix = group==label
            mu = np.average(source[ix],weights=area[ix])
            assert abs(np.average(values[ix],weights=area[ix])-mu)<=1e-15
            if shift:
                assert np.ptp(values[ix]-own[ix])<=1e-15
            else:
                assert np.ptp(values[ix])==0
    # Native concentrations are mM. Report errors in nM.
    err = (values-source)*1e6
    return dict(rms_nM=float(np.sqrt(np.average(err**2,weights=area))),
                bias_nM=float(np.average(err,weights=area)))


def verify_job(w,d,parent,grandparent):
    tag = f"{w}-{d}"
    data = json.loads((OUT/(tag+".json")).read_text())
    assert (data["warm"],data["donor"])==(w,d)
    assert set(data["records"])=={h+"_"+a for h in H for a in ARMS}
    geo = data["geometry"]
    layout = maps(geo)
    old_path = d03.OUT/f"relay1-{w}.json"
    read_parent(old_path,grandparent)
    doc = json.loads(old_path.read_text())
    incoming = doc["rows"][d]["branches"]["live3"]
    outcomes,errors,means = {},{},{}
    worst = 0.
    with ExitStack() as stack:
        z = stack.enter_context(np.load(OUT/(tag+".npz")))
        assert len(z.files)==2+2*len(data["records"])
        previous = []
        for phase in range(2):
            path = PREVIOUS/f"{phase}-{tag}.npz"
            read_parent(path,parent)
            previous.append(stack.enter_context(np.load(path)))
        native,full = previous
        for h in H:
            other = "0" if h=="1" else "1"
            values = {k:native["state"+h+k].tolist() for k in "SVCG"}
            # Post hoc descriptive summaries, excluded from scoring and decoding.
            area,_,masks,_ = layout
            x = np.array(values["C"])*1e6
            means[h] = {key:round(float(np.average(x[ix],weights=area[ix])),3)
                        for key,ix in [("soma",masks["soma"]),("apical",masks["apical"]),
                                       ("global",slice(None))]}
            assert digest(values)==parent["states"][str(w)][h]
            prefix = z["h"+h]
            np.testing.assert_array_equal(prefix,native["h"+h])
            prior = doc["rows"][h]["prior"]
            verify_events(prefix[:3],prior["spikes"],220)
            expected = []
            for i,e in enumerate(doc["edges"]):
                if i==2:
                    pre,post = prior["inhib"],incoming["inhib"]
                else:
                    pre = prior["spikes"][i] if h=="1" else []
                    post = incoming["spikes"][i]
                expected.append(conductance(pre+[220+t for t in post if t+e["delay"]<100],e))
            outcomes[h],errors[h] = {},{}
            for arm in ARMS:
                key = h+"_"+arm
                v = z[key]
                y = z["write_"+key]
                errors[h][arm] = check_field(arm,y,native["state"+h+"C"],native["state"+other+"C"],layout)
                events = data["records"][key]
                verify_events(v[:3],events["spikes"],100)
                np.testing.assert_array_equal(v[:3,0],prefix[:3,-1])
                if arm in CONTROLS:
                    ref = full[h+"C"] if arm=="full" else native[h+"untouched"]
                    np.testing.assert_array_equal(v[:3],ref[:3])
                    verify_events(ref[:3],events["spikes"],100)
                np.testing.assert_array_equal(v[3:,1:],native[h+"untouched"][3:,1:])
                observed = np.hstack((prefix[3:],v[3:,1:]))
                np.testing.assert_allclose(observed,expected,rtol=0,atol=1e-10)
                worst = max(worst,float(abs(observed-expected).max()))
                spikes = events["spikes"][2]
                outcomes[h][arm] = dict(count=len(spikes),first_ms=spikes[0] if spikes else None)
    return geo,errors,dict(warm_ms=w,EI=d,outcomes=outcomes),worst,means


def score(rows,arm):
    matches = {}
    for h in H:
        binary = exact = timed = paired = 0
        for r in rows:
            a = r["outcomes"][h][arm]
            target = h if uses_self(arm) else ("1" if h=="0" else "0")
            b = r["outcomes"][target]["untouched"]
            binary += bool(a["count"])==bool(b["count"])
            exact += a["count"]==b["count"]
            if a["count"] and b["count"]:
                paired += 1
                timed += abs(a["first_ms"]-b["first_ms"])<=.2+1e-9
        matches[h] = dict(firing=binary,count=exact,timed=timed,paired=paired)
    return dict(matches=matches,passed=all(x["firing"]==4 for x in matches.values()),
                strict=all(x["count"]==4 and x["timed"]==x["paired"] for x in matches.values()))


def summarize(rows):
    if [(r["warm_ms"],r["EI"]) for r in rows]!=[(w,d) for w in WARMS for d in H]:
        raise ValueError("incomplete warmup and donor panel")
    for r in rows:
        for h in H:
            obs = r["outcomes"][h]
            if set(obs)!=set(ARMS):
                raise ValueError("incomplete arm panel")
            for v in obs.values():
                n,t = v["count"],v["first_ms"]
                assert isinstance(n,int) and n>=0 and (0<=t<100 if n else t is None)
            assert obs["untouched"]==obs["sham"]
    scores = {a:score(rows,a) for a in ARMS}
    assert all(scores[a]["strict"] for a in CONTROLS)
    decoders = {k:dict(values=SIZES[k],**{gate:all(scores[k+"_"+mode][gate] for mode in ("self","cross"))
                       for gate in ("passed","strict")}) for k in DECODERS}
    def smallest(gate):
        passed = [k for k,v in decoders.items() if v[gate] and k!="shuffled"]
        return [k for k in passed if SIZES[k]==min(SIZES[j] for j in passed)]
    return dict(scores=scores,decoders=decoders,smallest_firing=smallest("passed"),
                smallest_strict=smallest("strict"))


def report():
    parent = json.loads(PARENT.read_text())
    grand = PARENT.with_name("d03.json")
    assert parent["parent"]==file_hash(grand)
    grandparent = json.loads(grand.read_text())
    rows,errors,means = [],{},{}
    geo = None
    worst = 0.
    for w in WARMS:
        for d in H:
            g,e,r,x,mu = verify_job(w,d,parent,grandparent)
            if geo is None:
                geo = g
            assert geo==g and errors.setdefault(str(w),e)==e
            assert means.setdefault(str(w),mu)==mu
            rows.append(r)
            worst = max(worst,x)
    files = sorted(p for p in OUT.iterdir() if p.suffix in (".npz",".json"))
    assert len(files)==8
    area,groups,masks,_ = maps(geo)
    soma = masks["soma"]
    descriptive = dict(source_nM=means,soma_area_fraction=float(area[soma].sum()/area.sum()),
                       random5_has_soma=bool(masks["random5"][soma].item()),
                       shuffled_soma_pool=int((groups["shuffled"]==groups["shuffled"][soma]).sum()))
    return dict(version="E06-D05",parent=file_hash(PARENT),geometry=digest(geo),
                group_sizes={k:np.bincount(v).tolist() for k,v in groups.items()},
                mask_sizes={k:int(v.sum()) for k,v in masks.items()},rows=rows,field_errors=errors,
                summary=summarize(rows),descriptive=descriptive,max_error_uS=worst,hashes={p.name:file_hash(p) for p in files})


if __name__=="__main__":
    PUBLIC.write_text(json.dumps(report(),indent=2,allow_nan=False)+"\n")
