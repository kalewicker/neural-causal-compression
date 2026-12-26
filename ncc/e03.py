"""Run the E03 native, stepped and restored executions in separate workers."""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .adapters import Cell, Circuit, plain, schedule, np
from .registry import BASE, DT, MODELS, MORPHS, digest, provenance, spec

OUT = BASE/"private"/"e03"
PUBLIC = BASE/"results"/"e03"
CELL_KEYS = ("soma","ports","spikes","mass")
PHASES = ("native","stepped","restored")


def cases():
    return {model+"-"+("-".join(cells) if len(cells)==1 else "circuit"):spec(model,cells)
            for model in MODELS for cells in [(s,) for s in MORPHS]+[MORPHS]}


def store(path,data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(plain(data),indent=2,sort_keys=True,allow_nan=False)+"\n")
    tmp.replace(path)


def fingerprint(obj):
    if isinstance(obj,np.ndarray):
        if not np.isfinite(obj).all():
            raise ValueError("nonfinite output")
        import hashlib
        return dict(shape=list(obj.shape),dtype=str(obj.dtype),
                    sha256=hashlib.sha256(obj.tobytes()).hexdigest())
    return digest(plain(obj))


def native(cfg):
    model = cfg["model"]
    if len(cfg["cells"])==1:
        import conduct26 as old
        i = MORPHS.index(cfg["cells"][0])
        c,m = old.config(i,model,DT)
        result = old.trial(c,m,i,"freelong",dt=DT)
        result = {k:result[k] for k in CELL_KEYS}
        if i in (0,2):
            name = old.path(model,i,"freelong",DT,-1,1,0.,"sham").name
            parent = BASE/"private"/"coarse"/f"{model}-c{i+1}-dt0.05-sham"/name
            with np.load(parent) as original:
                for key in CELL_KEYS:
                    np.testing.assert_array_equal(result[key],original[key])
        return result
    import network15 as net
    return net.run(model,cfg["seed"],"sham",True,cfg["scale"])


def execute(name,phase):
    manifest = json.loads((OUT/"manifest.json").read_text())
    cfg = manifest["cases"][name]
    root = OUT/name
    circuit = len(cfg["cells"])==3
    identity = manifest["identity"]
    began = time.perf_counter()
    if phase=="native":
        run_id = digest([identity,cfg,plain(schedule(cfg))])
        data = native(cfg)
        extra = {}
    else:
        a = (Circuit if circuit else Cell)(cfg,identity)
        run_id = a.run_id
        checkpoint = None
        if phase=="restored":
            checkpoint = json.loads((root/"stepped.json").read_text())["checkpoint"]
            a.restore(checkpoint)
            if circuit:
                pending = plain(a.observe()["pending"])
        else:
            a.initialize()
        while a.k<a.last:
            a.step()
            if checkpoint is None and ((not circuit and a.k==146) or
                    (circuit and a.k>=210 and a.observe()["pending"])):
                checkpoint = a.snapshot()
                if circuit:
                    pending = plain(a.observe()["pending"])
        if checkpoint is None:
            raise ValueError("checkpoint unavailable")
        data = a.finish()
        extra = dict(checkpoint=checkpoint,metadata=a.metadata)
        if circuit:
            if not all(any([q,t]==list(row[:2]) for row in data["deliveries"]) for q,t in pending):
                raise ValueError("pending delivery absent")
            extra["pending"] = pending
    elapsed = time.perf_counter()-began
    data.pop("wall",None)
    if circuit:
        if len(data["weights"])!=36 or len(data["edges"])!=6 or data["y"].shape!=(821,3,10):
            raise ValueError("circuit coverage")
        extra.update(deliveries=len(data["deliveries"]),updates=len(data["weights"]),
                     inhibitory=data["inhib_spikes"],source=data["source_spikes"])
    elif data["ports"].shape!=(4961,6):
        raise ValueError("port coverage")
    arrays = {k:v for k,v in data.items() if isinstance(v,np.ndarray)}
    np.savez_compressed(root/(phase+".npz"),**arrays)
    store(root/(phase+"-events.json"),{k:v for k,v in data.items() if k not in arrays})
    receipt = dict(run_id=run_id,elapsed_s=elapsed,spikes=data["spikes"],
                   fields={k:fingerprint(v) for k,v in data.items()},**extra)
    store(root/(phase+".json"),receipt)


def run_case(name):
    root = OUT/name
    root.mkdir()
    results = {}
    for phase in PHASES:
        with (root/(phase+".log")).open("x") as f:
            p = subprocess.run([sys.executable,"-m","ncc.e03",name,phase],
                               stdout=f,stderr=subprocess.STDOUT,cwd=BASE)
        if p.returncode:
            print(name,phase,"worker failure",flush=True)
            return False
        r = json.loads((root/(phase+".json")).read_text())
        results[phase] = r
        for key in ("run_id","fields"):
            if r[key]!=results["native"][key]:
                print(name,phase,key,"mismatch",flush=True)
                return False
        if phase=="restored":
            for key in ("metadata","checkpoint"):
                if r[key]!=results["stepped"][key]:
                    print(name,phase,key,"mismatch",flush=True)
                    return False
    print(name,"pass",flush=True)
    return True


def main():
    inputs = provenance()
    manifest = dict(inputs=inputs,identity=digest(inputs),cases=cases())
    OUT.mkdir()
    store(OUT/"manifest.json",manifest)
    with ThreadPoolExecutor(max_workers=2) as pool:
        passed = list(pool.map(run_case,manifest["cases"]))
    if not all(passed):
        raise RuntimeError("adapter gate incomplete")
    records = {name:{phase:json.loads((OUT/name/(phase+".json")).read_text())
                     for phase in PHASES} for name in manifest["cases"]}
    PUBLIC.mkdir(exist_ok=True,parents=True)
    store(PUBLIC/"manifest.json",manifest)
    store(PUBLIC/"receipts.json",records)


if __name__=="__main__":
    if len(sys.argv)==1:
        main()
    else:
        execute(*sys.argv[1:])
