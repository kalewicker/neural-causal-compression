"""D04 state transplants from the two conditioned native checkpoints."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import d03
from d03 import ROOT, WARMS, digest, np, json, sys
from ncc.registry import file_hash
from report_d01 import verify_events
from report_d03 import PUBLIC as PARENT, conductance

OUT = ROOT/"E06-D04-B"
PUBLIC = PARENT.with_name("d04.json")
H = ("1","0")
PHASES = (("untouched","sham","S","V"),("C","G","VC","VG","CG","VCG"))
GATES = {name:"mh" for name in ("NaTa_t","NaTs2_t","Nap_Et2","K_Pst","K_Tst","Ca_HVA","Ca_LVAst")}
GATES.update(Ih="m",Im="m",SKv3_1="m",SK_E2="z")


def inventory(cell):
    soma = cell.segs[0]
    assert soma.sec.nseg==1
    groups = {"S":[(soma,"v")],"V":[],"C":[],"G":[]}
    # A child endpoint can alias its parent, including the soma node.
    seen = {soma.node_index()}
    for sec in soma.sec.wholetree():
        for s in sec.allseg():
            if s.node_index() not in seen:
                seen.add(s.node_index())
                groups["V"].append((s,"v"))
        for s in sec:
            for mech in s:
                key = mech.name()
                if key=="CaDynamics_E2":
                    groups["C"].append((s,"cai"))
                elif key in GATES:
                    groups["G"].extend((mech,k) for k in GATES[key])
                elif key not in ("pas","ca_ion","na_ion","k_ion"):
                    raise ValueError(key)
    return groups


def snapshot(groups):
    result = {k:[float(getattr(obj,attr)) for obj,attr in refs] for k,refs in groups.items()}
    assert all(np.isfinite(v).all() and len(v)>0 for v in result.values())
    return result


def transplant(groups,own,other,arm):
    assert snapshot(groups)==own
    target = own.copy()
    keys = {"untouched":"","sham":"SVCG"}.get(arm,arm)
    if "V" in keys and "S" not in keys:
        keys = "S"+keys
    for k in keys:
        target[k] = (own if arm=="sham" else other)[k]
        for (obj,attr),value in zip(groups[k],target[k],strict=True):
            setattr(obj,attr,value)
    assert snapshot(groups)==target
    return digest(target)


def panel(warm,donor,phase,smoke=False):
    stem = f"relay1-{warm}"
    # Smoke uses a short warmup with an archived decision stream.
    if smoke:
        stem = "relay1-1200"
    parent = json.loads(PARENT.read_text())
    for ext in (".json",".npz"):
        assert file_hash(d03.OUT/(stem+ext))==parent["hashes"][stem+ext]
    doc = json.loads((d03.OUT/(stem+".json")).read_text())
    source = doc["rows"][donor]["branches"]["live3"]
    tag = f"{phase}-{warm}-{donor}"

    def branches(cells,points,rows,traces,restore,switch,trial,incoming):
        assert incoming==doc["edges"]
        groups = inventory(cells[2])
        states = {}
        for h in H:
            restore(points[h])
            states[h] = snapshot(groups)
        fingerprints = {h:digest(s) for h,s in states.items()}
        if phase and not smoke:
            assert read(0,warm,donor)["states"]==fingerprints
        records = {}
        with np.load(d03.OUT/(stem+".npz")) as old:
            for h in H:
                baseline = f"{h}EI{donor}3"
                if not smoke:
                    np.testing.assert_array_equal(traces["h"+h][:3],old["h"+h][:3])
                    assert rows[h]["onset"]==doc["rows"][h]["onset"]
                    assert rows[h]["prior"]==doc["rows"][h]["prior"]
                for arm in PHASES[phase]:
                    restore(points[h])
                    switch(True,"EI"+donor)
                    edited = transplant(groups,states[h],states[str(1-int(h))],arm)
                    trace,events = trial(220,3,100,"EI"+donor,source)
                    snapshot(groups)
                    if not smoke:
                        np.testing.assert_array_equal(trace[3:,1:],old[baseline][3:,1:])
                        if arm in ("untouched","sham"):
                            np.testing.assert_array_equal(trace[:3],old[baseline][:3])
                            assert events==doc["rows"][h]["branches"][f"EI{donor}3"]
                    if arm=="sham":
                        np.testing.assert_array_equal(trace[:3],traces[h+"untouched"][:3])
                    traces[h+arm] = trace
                    records[h+arm] = dict(events=events,edited=edited)
        data = dict(phase=phase,warm=warm,donor=donor,states=fingerprints,records=records,
                    size={k:len(v) for k,v in groups.items()})
        if not smoke:
            with (OUT/(tag+".npz")).open("xb") as f:
                np.savez_compressed(f,**traces,**{"state"+h+k:v for h,s in states.items() for k,v in s.items()})
            with (OUT/(tag+".json")).open("x") as f:
                json.dump(data,f,allow_nan=False)
        return data["size"]
    return d03.run("relay1",warm,branch_panel=branches)


def read(phase,warm,donor):
    return json.loads((OUT/f"{phase}-{warm}-{donor}.json").read_text())


def worker(job):
    with (OUT/("-".join(map(str,job))+".log")).open("x") as log:
        subprocess.run([sys.executable,__file__,"run",*map(str,job)],check=True,stdout=log,stderr=log)


if __name__=="__main__":
    mode = sys.argv[1]
    if mode=="smoke":
        print(panel(15,"1",int(sys.argv[2]),True))
    elif mode=="run":
        panel(int(sys.argv[3]),sys.argv[4],int(sys.argv[2]))
    elif mode in ("voltage","factorial"):
        phase = int(mode=="factorial")
        if phase:
            from report_d04 import audit
            assert audit(0)["advance"]
        else:
            OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(phase,w,d) for w in WARMS for d in H]))
