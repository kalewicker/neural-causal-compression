"""Independent order checks and a Phase 25 circuit smoke test."""
import json
import sys
import time

from replay import ROOT, np


def repeat(cell):
    import conduct26 as old
    i = cell - 1
    c, cfg = old.config(i, "reference", .05)
    baseline = ROOT / "coarse" / f"reference-c{cell}-dt0.05-sham"
    checks = []
    for iteration in range(2):
        old.trial(c, cfg, i, "fresh")
        sham = old.trial(c, cfg, i, "freelong")
        modes = ("cond",) if cell == 3 else ("cond", "own")
        delta = -1. if cell == 3 else -.5
        for mode in ("sham", *modes):
            if mode == "sham":
                x = sham
                spec = ("freelong", .05, -1, 1, 0., mode)
            else:
                x = old.trial(c, cfg, i, "freeburst", 1, 1, delta, mode, .05, sham)
                spec = ("freeburst", .05, 1, 1, delta, mode)
            name = old.path("reference", i, *spec).name
            with np.load(baseline / name) as y:
                checks.append(dict(iteration=iteration, name=name, spikes=x["spikes"].tolist(),
                                   differences=[k for k in x if k != "wall" and
                                                not np.array_equal(x[k], y[k], equal_nan=True)]))
    return checks


def circuit():
    import circuit25
    circuit25.R = ROOT / "circuit"
    circuit25.R.mkdir()
    return circuit25.task((0, "sham", "reference"))


if __name__ == "__main__":
    key = sys.argv[1]
    start = time.perf_counter()
    result = circuit() if key == "circuit" else repeat(int(key))
    with open(f"compat-{key}.json", "x") as file:
        json.dump(dict(seconds=time.perf_counter()-start, result=result), file, indent=2)
