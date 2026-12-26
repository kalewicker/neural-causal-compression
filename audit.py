"""Audit delivered pulses and compare original-step trials with archived arrays."""
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from a1 import manifest, windows, prior

ROOT = Path("private")


def basename(r):
    case = "freeburst" if r["onset_ms"] == 134 else "freelong"
    stage = -1 if r["mode"] == "sham" else 1
    return (f"conduct26_{r['model']}_{r['archive_index']}_{case}_{r['dt_ms']}_"
            f"{stage}_1_{-r['removal']:+.3f}_{r['mode']}.npz")


def error(x, y):
    if x.shape != y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("shape or finite check failed")
    return float(np.max(np.abs(x-y), initial=0))


def audit(label, dt, archives):
    records = {}
    for r in manifest():
        if r["dt_ms"] != dt:
            continue
        name = basename(r)
        path = ROOT / label / r["sham_id"] / name
        with np.load(path) as f:
            keys = "t soma I mass actual_delta_mass injected pulse_time spikes ports delta".split()
            x = {k: f[k] for k in keys}
            wall = float(f["wall"])
        t = x["t"]
        np.testing.assert_array_equal(t, np.arange(round(248/float(dt))+1)*float(dt))
        early, late = windows(x["spikes"])
        rec = dict(initial=early.tolist(), delayed=late.tolist(), wall_s=wall)
        records[r["case_id"]] = rec
        if not all(np.isfinite(v).all() for v in x.values()):
            raise ValueError(name)
        if archives:
            source = archives[r["model"]].read("phase26/results/"+name)
            with np.load(io.BytesIO(source)) as old:
                rec["archive_max_abs"] = {k: error(v, old[k]) for k,v in x.items()}
                for a,b in zip(windows(old["spikes"]), (early,late)):
                    if len(a) != len(b):
                        raise ValueError(f"historical count mismatch {name}")
        if r["mode"] == "sham":
            sham = x
            continue
        onset = r["onset_ms"]
        rec.update(prior(x["spikes"], onset))
        pre = t < onset
        rec["pre"] = {k:error(x[k][pre], sham[k][pre]) for k in ("soma","I")}
        cond = r["mode"] == "cond"
        signal = x["actual_delta_mass" if cond else "injected"]
        active = np.flatnonzero(np.abs(signal) > 1e-14)
        rec["active_ms"] = [float(t[active[0]]), float(t[active[-1]])]
        if cond:
            target = -r["removal"] * sham["mass"][1]
            rec["dose_error"] = float(np.max(np.abs(signal[active]-target)))
        if (max(rec["pre"].values()) > 1e-8 or rec.get("dose_error", 0)>1e-8
                or x["pulse_time"][1] != onset or x["delta"] != -r["removal"]
                or abs(t[active[0]]-onset)>2*float(dt)+1e-9
                or abs(t[active[-1]]-onset-30)>float(dt)+1e-9):
            raise ValueError((name,rec))
    if len(records) != 72:
        raise ValueError("incomplete batch")
    return records


if __name__ == "__main__":
    label, dt, *files = sys.argv[1:]
    archives = {}
    if dt == "0.05":
        full, pj, blend = map(ZipFile, files)
        archives = dict(reference=full, pop19=pj, joint19=pj, blend75=blend)
    results = audit(label, dt, archives)
    Path(label+".json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")
    print(len(results), "records", sum(r["wall_s"] for r in results.values()), "solver seconds")
