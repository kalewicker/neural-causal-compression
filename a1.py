"""Planned factors and paired spike diagnostics. No simulator or cache."""
import csv
import itertools
import sys

import numpy as np


def manifest():
    models = ("reference", "pop19", "joint19", "blend75")
    steps = ("0.05", "0.025", "0.0125")
    for dt, model, cell in itertools.product(steps, models, (3, 1)):
        base = f"{model}-c{cell}-dt{dt}"
        sham = base + "-sham"
        common = dict(model=model, cell=cell, archive_index=cell-1, dt_ms=dt,
                      feedback_ms="native" if model == "reference" else 1,
                      drive="phase26_free", duration_ms=248, sham_id=sham,
                      status="unstarted")
        yield dict(common, case_id=sham, mode="sham", group="", onset_ms="",
                   pulse_ms="", removal=0)
        for onset, dose, mode in itertools.product((134, 159), (1.0, 0.5), ("cond", "own")):
            yield dict(common, case_id=f"{base}-{onset}-{dose}-{mode}",
                       mode=mode, group="g1", onset_ms=onset, pulse_ms=30, removal=dose)


def events(raw):
    t = np.asarray(raw)
    if (t.ndim != 1 or t.dtype.kind not in "fiu" or not np.isfinite(t).all()
            or np.any(t[1:] <= t[:-1]) or np.any((t < 0) | (t > 248))):
        raise ValueError("expected increasing finite spike times in [0,248] ms")
    return t.astype(float)


def windows(raw):
    t = events(raw)
    return t[(132 <= t) & (t < 180)], t[t >= 180]


def prior(raw, onset):
    t = events(raw)
    previous = t[t < onset]
    return dict(has_prior=bool(previous.size),
                age_ms=float(onset - previous[-1]) if previous.size else None)


def compare(coarse, fine):
    """Each argument holds (sham, intervention) at one resolution."""
    s, p = coarse
    u, v = fine
    result = {}
    for label, arms in zip(("initial", "delayed"), zip(*map(windows, (s, p, u, v)))):
        a, b, c, d = arms
        deltas = [len(b)-len(a), len(d)-len(c)]
        matched = len(a) == len(c) and len(b) == len(d)
        shift = None
        if matched:
            shift = float(np.max(np.abs(np.r_[a-c, b-d]), initial=0))
        result[label] = dict(times_ms=[x.tolist() for x in arms], count_changes=deltas,
                             max_shift_ms=shift, resolved=matched and shift <= 0.2 + 1e-12)
    return result


if __name__ == "__main__":
    rows = list(manifest())
    if (len(rows) != 216 or len({r["case_id"] for r in rows}) != 216
            or sum(r["mode"] == "sham" for r in rows) != 24):
        raise RuntimeError("unexpected A1 schedule")
    writer = csv.DictWriter(sys.stdout, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
