"""Cross-check local E03 arrays and public records without importing NEURON."""
import json
import hashlib

import numpy as np

from ncc.registry import BASE, digest, file_hash


def read(path):
    return json.loads(path.read_text())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def circuit(events, rec):
    arrivals = [(q,t+edge["delay"]) for q,edge in enumerate(events["edges"])
                for t in events["source_spikes"][edge["src"]] if t+edge["delay"]<=820]
    logged = [(q,t) for q,t,w in events["deliveries"]]
    require(sorted(arrivals)==sorted(logged),"event coverage")
    require(len(logged)==len(set(logged))==rec["deliveries"],"duplicates")
    require(all(w>0 for q,t,w in events["deliveries"]),"nonpositive weight")
    updates = events["weights"]
    require({(w["bout"],w["edge"]) for w in updates} ==
            {(b,e) for b in range(6) for e in range(6)},"update coverage")
    for edge in range(6):
        sequence = [r for r in updates if r["edge"]==edge]
        require(sequence[0]["before"]==events["edges"][edge]["w"],"initial weight")
        for a,b in zip(sequence,sequence[1:]):
            require(a["after"]==b["before"],"weight discontinuity")
    k = rec["checkpoint"]["k"]
    for q,t in rec["pending"]:
        require(t>k and (q,t) in logged and t-events["edges"][q]["delay"]<=k+.05+1e-8,
                "not in flight")


def audit():
    public = BASE/"results/e03"
    root = BASE/"private/e03"
    index = read(public/"manifest.json")
    records = read(public/"receipts.json")
    require(read(root/"manifest.json")==index,"manifest")
    require(set(index["cases"])==set(records) and len(records)==16,"coverage")
    fits = {}
    for i in range(3):
        path = BASE/f"private/phase26/results/shared15_fold{i}.npz"
        key = str(path.relative_to(BASE/"private"))
        require(file_hash(path)==read(BASE/"environment.json")["inputs"][key],"fit digest")
        with np.load(path) as f:
            fits[f"cell{i+1}"] = dict(path=key,sha256=file_hash(path),
                                      taus_ms=f["taus"].tolist(),feature_ids=f["ids"].tolist())
    circuits = {}
    for name,phases in records.items():
        directory = root/name
        native = read(directory/"native-events.json")
        if name.endswith("-circuit"):
            circuit(native,phases["stepped"])
            circuits[name] = native
        with np.load(directory/"native.npz") as original:
            for phase,r in phases.items():
                events = read(directory/(phase+"-events.json"))
                require(events==native,"event mismatch")
                require(r==read(directory/(phase+".json")),"receipt mismatch")
                with np.load(directory/(phase+".npz")) as actual:
                    require(set(actual.files)==set(original.files),"fields")
                    require(set(actual.files)|set(events)==set(r["fields"]),"receipt fields")
                    for key in actual.files:
                        value = actual[key]
                        require(np.isfinite(value).all(),"nonfinite output")
                        np.testing.assert_array_equal(value,original[key],strict=True)
                        require(hashlib.sha256(value.tobytes()).hexdigest()==r["fields"][key]["sha256"],
                                "array digest")
                    for key,v in events.items():
                        require(digest(v)==r["fields"][key],"event digest")
                require(r["fields"]==phases["native"]["fields"],"native comparison")
    (public/"fits.json").write_text(json.dumps(fits,indent=2)+"\n")
    (public/"events.json").write_text(json.dumps(circuits,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print("16 cases, 48 raw outputs verified")


if __name__ == "__main__":
    audit()
