"""Recheck saved A2 traces and emit public per-pair numerical evidence."""
import hashlib
import itertools
import json
from pathlib import Path

from a2 import CADENCES, DT, MODELS, OUT, baseline, folder, np, validate
from a1 import compare, windows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    with np.load(path) as f:
        return {k:f[k] for k in f.files}


def delta(trains):
    return len(windows(trains[1])[0])-len(windows(trains[0])[0])


def metrics(current, previous, ratio):
    gate = current["feedback"][::ratio]
    original = previous["feedback"]
    np.testing.assert_array_equal(gate[:,0], original[:,0])
    return dict(soma_rms_mV=float(np.sqrt(np.mean((current["soma"]-previous["soma"])**2))),
                sk_input_rms_mM=float(np.sqrt(np.mean((gate[:,3:]-original[:,3:])**2))))


def pair(model, cell):
    teacher = []
    for mode in ("sham","cond"):
        with np.load(baseline("reference",cell,mode)) as f:
            teacher.append(f["spikes"].tolist())
    previous = None
    results = []
    for step in CADENCES:
        traces, arms = [], []
        for mode in ("sham","cond"):
            path = folder(model, cell, step)/(mode+".npz")
            x = load(path)
            validate(x, mode, step, traces[0] if traces else None)
            v = x["soma"]
            crossings = x["t"][1:][(v[:-1] < -10) & (v[1:] >= -10)]
            np.testing.assert_allclose(crossings, x["spikes"], atol=1e-8, rtol=0)
            item = dict(mode=mode, spikes_ms=x["spikes"].tolist(), sha256=digest(path),
                        updates=len(x["feedback"]), loop_s=float(x["wall"]),
                        max_clock_error_ms=float(abs(x["feedback"][:,1]-x["feedback"][:,0]-DT).max()))
            if mode == "cond":
                signal = x["actual_delta_mass"]
                active = np.flatnonzero(abs(signal)>1e-14)
                item["active_ms"] = x["t"][active[[0,-1]]].tolist()
                item["max_dose_error_uS"] = float(abs(signal[active]+traces[0]["mass"][1]).max())
            if previous is None:
                saved = baseline(model, cell, mode)
                y = load(saved)
                keys = sorted(set(y)-{"wall"})
                if set(x) != set(y)|{"feedback"} or any(
                        not np.array_equal(x[k], y[k], equal_nan=True) for k in keys):
                    raise ValueError(saved)
                item.update(parent_sha256=digest(saved), exact_fields=keys)
            else:
                item["vs_previous"] = metrics(x, previous[len(traces)], 2)
            arms.append(item)
            traces.append(x)
        trains = [a["spikes_ms"] for a in arms]
        change = delta(trains)
        row = dict(interval_ms=step, arms=arms, change=change, gap=change-delta(teacher))
        if previous:
            row["vs_previous"] = compare([x["spikes"] for x in previous], trains)
        results.append(row)
        previous = traces
    return dict(model=model, cell=cell, teacher_ms=teacher, teacher_change=delta(teacher),
                cadences=results)


if __name__ == "__main__":
    if any(not (OUT/f"passed-{s:g}").exists() for s in CADENCES):
        raise RuntimeError("incomplete run")
    if len(list(OUT.glob("*/*.npz"))) != 36:
        raise RuntimeError("unexpected trace count")
    rows = [pair(m,c) for m,c in itertools.product(MODELS,(1,3))]
    Path("results/a2/pairs.json").write_text(json.dumps(rows,indent=2,allow_nan=False)+"\n")
