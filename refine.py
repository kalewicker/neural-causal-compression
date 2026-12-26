"""Refine only unresolved pairs, with one fresh sham for each configuration."""
import json
import sys
from pathlib import Path

from replay import ROOT, np
from a1 import compare, manifest
from audit import basename

DT = 0.00625


def assess(arms):
    result = compare(arms[:2], arms[2:])
    result["resolved"] = all(x["resolved"] for x in result.values())
    return result


def select():
    jobs = {}
    results = {}
    for r in manifest():
        if r["mode"] == "sham" or r["dt_ms"] != "0.0125":
            continue
        arms = []
        for label, dt in (("medium","0.025"), ("fine","0.0125")):
            for key in (r["sham_id"], r["case_id"]):
                data = json.loads(Path(label+".json").read_text())[key.replace("0.0125",dt)]
                arms.append(data["initial"] + data["delayed"])
        v = assess(arms)
        results[r["case_id"]] = v
        if not v["resolved"]:
            jobs.setdefault(r["sham_id"], []).append(r)
    if len(results) != 64:
        raise ValueError("incomplete comparisons")
    Path("convergence.json").write_text(json.dumps(results, indent=2)+"\n")
    return jobs


def refine(rows):
    import conduct26 as old
    r = rows[0]
    dest = ROOT / "extra" / r["sham_id"]
    dest.mkdir(parents=True, exist_ok=True)
    i = r["archive_index"]
    c, cfg = old.config(i, r["model"], DT)
    if not (dest/"sham.npz").exists():
        old.save(dest/"sham.npz", old.trial(c, cfg, i, "freelong", dt=DT))
    # NumPy views of NEURON vectors can change during subsequent trials.
    sham = old.load(dest/"sham.npz")
    results = {}
    for r in rows:
        onset = r["onset_ms"]
        case = "freeburst" if onset == 134 else "freelong"
        path = dest/(r["case_id"]+".npz")
        if not path.exists():
            x = old.trial(c, cfg, i, case, 1, 1, -r["removal"], r["mode"], DT, sham)
            old.save(path, x)
        x = old.load(path)
        arms = []
        for item in manifest():
            if item["case_id"] in (r["sham_id"], r["case_id"]):
                with np.load(ROOT/"fine"/r["sham_id"]/basename(item)) as f:
                    arms.append(f["spikes"])
        v = assess(arms+[sham["spikes"],x["spikes"]])
        signal = x["actual_delta_mass"] if r["mode"] == "cond" else x["injected"]
        active = np.flatnonzero(abs(signal)>1e-14)
        v.update(dt_ms=DT, solver_ms=float(old.h.dt), record_end_ms=float(x["t"][-1]),
                 first_last_active_ms=x["t"][active[[0,-1]]].tolist(),
                 sham_s=float(sham["wall"]), trial_s=float(x["wall"]))
        if r["mode"] == "cond":
            target = -r["removal"]*sham["mass"][1]
            np.testing.assert_allclose(signal[active], target, atol=1e-8, rtol=0)
        np.testing.assert_array_equal(x["t"], np.arange(39681)*DT)
        for y in (x,sham):
            crossing = np.flatnonzero((y["soma"][:-1]<-10)&(y["soma"][1:]>=-10))+1
            np.testing.assert_allclose(y["t"][crossing], y["spikes"], atol=DT+1e-8, rtol=0)
        results[r["case_id"]] = v
    with open("extra-"+r["sham_id"]+".json", "x") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    jobs = select()
    if len(sys.argv) == 1:
        print(*jobs, sep="\n")
    else:
        refine(jobs[sys.argv[1]])
