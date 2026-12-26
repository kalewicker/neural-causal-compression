"""One isolated process per model, morphology and solver step."""
import os
import sys
from pathlib import Path

for key in ("OMP", "OPENBLAS", "MKL", "VECLIB_MAXIMUM", "NUMEXPR"):
    os.environ[key + "_NUM_THREADS" if key != "VECLIB_MAXIMUM" else "VECLIB_MAXIMUM_THREADS"] = "1"

import numpy as np
from a1 import manifest

ROOT = Path(__file__).resolve().parent / "private"
sys.path.insert(0, str(ROOT / "phase26/src"))


def run(label, model, cell, step):
    import conduct26 as old
    rows = [r for r in manifest() if (r["model"], r["cell"], r["dt_ms"]) == (model, cell, step)]
    if len(rows) != 9:
        raise ValueError("unknown configuration")
    dest = ROOT / label / rows[0]["sham_id"]
    dest.mkdir(parents=True)
    i, dt = cell - 1, float(step)
    c, cfg = old.config(i, model, dt)
    for left, right in zip(old.protocol(i, "freelong", dt), old.protocol(i, "freeburst", dt)):
        np.testing.assert_array_equal(left, right)
    sham = None
    for r in rows:
        case = "freeburst" if r["onset_ms"] == 134 else "freelong"
        stage = -1 if r["mode"] == "sham" else 1
        args = (stage, 1, -float(r["removal"]) if stage == 1 else 0., r["mode"])
        out = old.trial(c, cfg, i, case, *args, dt, sham)
        if stage == -1:
            sham = out
        filename = old.path(model, i, case, dt, *args).name
        old.save(dest / filename, out)
        print(filename, out["spikes"], flush=True)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
