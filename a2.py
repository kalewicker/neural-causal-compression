"""Phase 26 feedback adapter. Run from the project root."""
import hashlib
import inspect
import itertools
import json
import subprocess
import sys
from pathlib import Path

from replay import ROOT, np
from audit import basename
from a1 import manifest, windows

DT = 0.0125
CADENCES = (1., .5, .25)
MODELS = ("pop19", "joint19", "blend75")
OUT = ROOT / "a2"


def drive(u, boundary):
    i = int(boundary)
    f = boundary - i
    return u[i] if not f else (1-f)*u[i] + f*u[i+1]


def consume(spikes, cursor, boundary):
    while cursor < len(spikes) and spikes[cursor] < boundary:
        cursor += 1
    return cursor


def interval(res, step):
    from chem14 import Features
    if step not in CADENCES:
        raise ValueError(step)
    res.a = np.exp(-step/res.taus)[:, None, None]
    res.feat = Features(res.feat.mapping, res.feat.nearest, delta=step)


def adapted(old, step, log):
    # Keep historical initialization, recording and interventions in the
    # original function. Replace only its reduced-model feedback loop.
    def feedback(c, res, u, dt):
        interval(res, step)
        cursor = 0
        for j in range(int(old.TSTOP/step)+1):
            edge = j*step
            old.h.continuerun(edge+dt)
            if abs(old.h.t-edge-dt) > 1e-8:
                raise ValueError("solver clock")
            end = consume(c.spikes, cursor, edge)
            nodes = np.array([[s.v, s.cai, s.ica_Ca_HVA, s.ica_Ca_LVAst] for s,_ in c.sk])
            _, gate = res.step(nodes, end-cursor, drive(u, edge), np.zeros(4), old.ONES)
            for (s,_), value in zip(c.sk, gate, strict=True):
                s.local_ca_SK_effective = float(value)
            log.append([edge, old.h.t, end-cursor, *gate])
            cursor = end

    src = inspect.getsource(old.trial)
    start = src.index("  bi=0\n")
    stop = src.index(" wall=time.perf_counter()", start)
    namespace = dict(vars(old), feedback=feedback)
    exec(src[:start]+"  feedback(c,res,u,dt)\n"+src[stop:], namespace)
    return namespace["trial"]


def folder(model, cell, step):
    return OUT / f"{model}-c{cell}-chem{step:g}"


def baseline(model, cell, mode):
    row, = [r for r in manifest() if r["model"] == model and r["cell"] == cell
            and float(r["dt_ms"]) == DT and r["mode"] == mode
            and (mode == "sham" or (r["onset_ms"] == 134 and r["removal"] == 1))]
    return ROOT / "fine" / row["sham_id"] / basename(row)


def validate(x, mode, step, sham):
    t = x["t"]
    np.testing.assert_array_equal(t, np.arange(19841)*DT)
    windows(x["spikes"])
    log = x["feedback"]
    edges = np.arange(int(248/step)+1)*step
    np.testing.assert_array_equal(log[:,0], edges)
    np.testing.assert_allclose(log[:,1], edges+DT, atol=1e-8, rtol=0)
    np.testing.assert_array_equal(log[:,2].cumsum(), np.searchsorted(x["spikes"], edges))
    for k in ("feedback","soma","I","ports","mass","actual_delta_mass","v"):
        if not np.isfinite(x[k]).all():
            raise ValueError(k)
    signal = x["actual_delta_mass"]
    if mode == "sham":
        np.testing.assert_array_equal(signal, 0)
        return
    for k in ("soma","I","ports"):
        np.testing.assert_array_equal(x[k][t<134], sham[k][t<134])
    np.testing.assert_array_equal(log[edges<134], sham["feedback"][edges<134])
    active = np.flatnonzero(abs(signal)>1e-14)
    if (abs(t[active[0]]-134)>2*DT+1e-9 or abs(t[active[-1]]-164)>DT+1e-9
            or np.any(np.diff(active)!=1)):
        raise ValueError("pulse edges")
    np.testing.assert_allclose(signal[active], -sham["mass"][1], atol=1e-8, rtol=0)


def worker(model, cell, step):
    import conduct26 as old
    dest = folder(model, cell, step)
    dest.mkdir()
    i = cell-1
    c, cfg = old.config(i, model, DT)
    log = []
    trial = adapted(old, step, log)
    sham = None
    for mode in ("sham","cond"):
        log.clear()
        block = mode == "cond"
        x = trial(c, cfg, i, "freeburst" if block else "freelong",
                  1 if block else -1, 1, -1. if block else 0., mode, DT)
        x["feedback"] = np.array(log)
        old.save(dest / (mode+".npz"), x)
        validate(x, mode, step, sham)
        if step == 1:
            with np.load(baseline(model, cell, mode)) as y:
                if set(x) != set(y.files) | {"feedback"}:
                    raise ValueError("legacy fields")
                for k in y.files:
                    if k != "wall" and not np.array_equal(x[k], y[k], equal_nan=True):
                        raise ValueError((dest.name, mode, k))
        if not block:
            sham = old.load(dest / "sham.npz")
    print(dest.name, "passed", flush=True)


def run():
    for name, digest in json.loads(Path("environment.json").read_text())["inputs"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    subprocess.run([sys.executable, "-m", "unittest", "-v", "adapter_checks"], check=True)
    OUT.mkdir()
    for step in CADENCES:
        for model, cell in itertools.product(MODELS, (3,1)):
            subprocess.run([sys.executable, __file__, model, str(cell), str(step)], check=True)
        (OUT / f"passed-{step:g}").touch(exist_ok=False)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    else:
        worker(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]))
