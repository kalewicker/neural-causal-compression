"""Untimed inventory of E03 objects. Run separately after the timing batches."""
import collections
import json
import re
import subprocess
import sys

from ncc.registry import BASE, TREE, MODELS

OUT = BASE/"private/e04-inventory-v3"


def mechanism_states():
    # The pinned density mechanisms declare one scalar per STATE line.
    fields = {"pas":[]}
    for d in (TREE/"hay2011/mod",TREE/"mod"):
        for path in sorted(d.glob("*.mod")):
            text = path.read_text()
            suffix = re.search(r"^\s*SUFFIX\s+(\w+)",text,re.M)
            if suffix:
                block = re.search(r"^STATE\s*\{([^}]*)\}",text,re.M)
                fields[suffix[1]] = [] if not block else [
                    s.split()[0] for s in block[1].splitlines() if s.strip()]
    return fields


def cell_inventory(c,res,fields):
    sections = c.orig.cell.all if c.kind=="reference" else c.sections
    segments = [s for sec in sections for s in sec]
    names = collections.Counter(m.name() for s in segments for m in s
                                if not m.name().endswith("_ion"))
    if any(hasattr(s,"CaDynamics_E2") and not hasattr(s,"cai") for s in segments):
        raise ValueError("missing shared intracellular calcium")
    gates = sum(n*len(fields[k]) for k,n in names.items() if k!="CaDynamics_E2")
    counts = dict(voltage=len(segments),gates=gates,bulk_ca=names["CaDynamics_E2"],
                  reservoir=0,filter_and_history=0,local_ca=names["SK_effective"])
    static = {}
    if res is not None:
        f = res.feat
        counts["reservoir"] = res.q.size
        counts["filter_and_history"] = f.s8.size+f.s35.size+1+f.prev.size+f.base.size
        static = dict(G=c.passive_G.nbytes,C=c.passive_C.nbytes,
                      projection=c.projection_weights.nbytes,pool=res.pool.nbytes,
                      reservoir_fit=sum(a.nbytes for a in res.d.values()))
    return dict(states=counts,mechanisms=dict(names),static_bytes=static,
                input_synapses=len(c.syn),record_sites=len(c.sk))


def max_queue(events):
    # Logical continuous-time queue occupancy, release before insertion at ties.
    count = peak = 0
    for _,inc in sorted((time,inc) for a,b in events for time,inc in ((a,1),(b,-1))):
        count += inc
        peak = max(peak,count)
    return peak


def worker(name):
    from ncc.adapters import Cell,Circuit
    from ncc.e03 import fingerprint
    import neuron
    cfg = json.loads((BASE/"results/e03/manifest.json").read_text())
    ref = json.loads((BASE/"results/e03/receipts.json").read_text())[name]["native"]
    fields = mechanism_states()
    circuit = name.endswith("circuit")
    a = (Circuit if circuit else Cell)(cfg["cases"][name],cfg["identity"])
    a.initialize()
    peak_pending = 0
    while a.k<a.last:
        a.step()
        if circuit:
            peak_pending = max(peak_pending,len(a.observe()["pending"]))
    if not circuit:
        cells = [cell_inventory(a.c,a.res,fields)]
        buffers = {"electrical_vectors":8*sum(len(v) for v in a.volt+a.current)}
        edges = {}
    else:
        live = a.generator.gi_frame.f_locals
        cells = [cell_inventory(c,res,fields) for c,res in zip(live["cells"],live["new"],strict=True)]
        # newvec contains one None per reference cell without a reservoir.
        if any((v is None)!=(res is None) for v,res in zip(live["newvec"],live["new"],strict=True)):
            raise ValueError("recorder and reservoir disagree")
        def vector_bytes(v):
            if v is None:
                return 0
            if isinstance(v,list):
                return sum(map(vector_bytes,v))
            return len(v)*8
        buffers = {key:vector_bytes(live[key]) for key in ("vec","ic","ch","skv","newvec")}
        buffers.update({key:live[key].nbytes for key in ("y","ica","caout","gout","amp","pp")})
        edges = dict(input_events=sum(len(seq) for cell in live["events"] for seq in cell),
                     excitatory=len(live["nc"]),inhibitory=len(live["inh_nc"]),
                     to_inhibitor=len(live["hold"]),learned_weights=len(live["nc"]),
                     pretrace=live["pre"].size,rest=live["rest"].size,
                     pending_slots=len(live["pending"]),peak_python_pending=peak_pending,
                     stored_deliveries=sum(map(len,live["pending"])))
    data = a.finish()
    data.pop("wall",None)
    if {k:fingerprint(v) for k,v in data.items()}!=ref["fields"]:
        raise ValueError("inventory sham failed")
    if circuit:
        arrivals = [(t,t+e["delay"]) for e in data["edges"] for t in data["source_spikes"][e["src"]]]
        arrivals.extend((t,t+1.5) for cell in data["source_spikes"] for t in cell)
        arrivals.extend((t,t+e["delay"]) for e in data["ie"] for t in data["inhib_spikes"][e["src"]])
        edges["peak_logical_recurrent"] = max_queue(arrivals)
    # Verify the state widths against the compiled density mechanisms.
    for key in set().union(*(c["mechanisms"] for c in cells)):
        # USEION ca WRITE cai exposes the integrated concentration through
        # ca_ion, without a second mechanism-local range state.
        h = neuron.h
        desc = h.MechanismStandard(key,3)
        if key=="CaDynamics_E2":
            ions = h.MechanismStandard("ca_ion",0)
            names = []
            refname = h.ref("")
            for j in range(int(ions.count())):
                ions.name(refname,j)
                names.append(refname[0])
            if desc.count()!=0 or fields[key]!=["cai"] or "cai" not in names:
                raise ValueError("shared calcium mapping")
        elif desc.count()!=len(fields[key]):
            raise ValueError(("NMODL width",key))
    record = dict(cells=cells,buffers=buffers,edges=edges,run_id=a.run_id)
    (OUT/(name+".json")).write_text(json.dumps(record,sort_keys=True))


def main():
    OUT.mkdir()
    records = {}
    for model in MODELS:
        for fixture in ("cell1","circuit"):
            name = model+"-"+fixture
            subprocess.run([sys.executable,__file__,name],check=True)
            records[name] = json.loads((OUT/(name+".json")).read_text())
    summary = dict(mechanisms=mechanism_states(),cases=records)
    (BASE/"results/e04/state.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    if len(sys.argv)==1:
        main()
    else:
        worker(sys.argv[1])
