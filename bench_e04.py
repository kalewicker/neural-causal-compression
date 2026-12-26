"""E04 CPU benchmark. The parent never imports the simulator."""
import hashlib
import itertools
import json
import os
import random
import resource
import subprocess
import sys
import time
from pathlib import Path

from ncc.registry import BASE, MODELS, file_hash

RAW = BASE/"private/e04"
E03 = BASE/"results/e03"
SEED = 40403
MODES = ("lean","diagnostic")
FIXTURES = ("cell1","circuit")
DURATION = {"cell1":.248,"circuit":.820}
CLOCK = time.perf_counter


def plan():
    rng = random.Random(SEED)
    for n in (1,2,4):
        for rep in range(6):
            block = list(itertools.product(MODELS,FIXTURES,MODES))
            rng.shuffle(block)
            for model,fixture,mode in block:
                yield dict(workers=n,rep=rep,model=model,fixture=fixture,mode=mode)


class TimedHoc:
    """Forward HOC access, timing the fixed-step integration boundary."""
    def __init__(self,h):
        self.h = h
        self.first = None
        self.total = 0.
        self.calls = 0

    def __getattr__(self,name):
        return getattr(self.h,name)

    def continuerun(self,stop):
        start = CLOCK()
        if self.first is None:
            self.first = start
        self.h.continuerun(stop)
        self.total += CLOCK()-start
        self.calls += 1


def measure(name,mode):
    import inspect
    import textwrap
    from ncc.adapters import Cell, Circuit, np, plain
    from ncc.e03 import fingerprint
    from threadpoolctl import threadpool_info
    import conduct26
    import network15
    from neuron import h

    manifest = json.loads((E03/"manifest.json").read_text())
    cfg = manifest["cases"][name]
    expected = json.loads((E03/"receipts.json").read_text())[name]["native"]
    circuit = cfg["protocol"]=="p25-0"
    lean = mode=="lean"
    probe = TimedHoc(h)
    if circuit:
        network15.h = probe
    elif lean:
        # Remove only diagnostic vector construction, keeping identical inputs.
        src = textwrap.dedent(inspect.getsource(Cell.initialize))
        left = src.index("    self.volt = ")
        right = src.index("    self.res = ",left)
        scope = dict(Cell.initialize.__globals__)
        exec(src[:left]+src[right:],scope)
        Cell.initialize = scope["initialize"]
    began = CLOCK()
    a = (Circuit if circuit else Cell)(cfg,manifest["identity"])
    if a.run_id!=expected["run_id"]:
        raise ValueError("input mismatch")
    a.initialize()
    if not circuit:
        a.h = probe
    while a.k<a.last:
        a.step()
    end_loop = CLOCK()
    if circuit:
        data = a.finish()
        data.pop("wall")
        if lean:
            data = {k:data[k] for k in ("spikes","weights")}
    elif lean:
        data = dict(spikes=np.array(a.c.spikes.to_python()))
        for v in a.play:
            v.play_remove()
    else:
        data = a.finish()
    recorded = CLOCK()
    fields = {k:fingerprint(v) for k,v in data.items()}
    keys = ({"spikes","weights"} if circuit else {"spikes"}) if lean else set(expected["fields"])
    if set(fields)!=keys or any(v!=expected["fields"][k] for k,v in fields.items()):
        raise ValueError("E03 comparison failed")
    trace = sum(v.nbytes for v in data.values() if isinstance(v,np.ndarray))
    events = {k:v for k,v in data.items() if not isinstance(v,np.ndarray)}
    log_bytes = len(json.dumps(plain(events),separators=(",",":")).encode()) if events else 0
    done = CLOCK()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    threads = [int(h.ParallelContext().nthread())]+[p["num_threads"] for p in threadpool_info()]
    if probe.calls!=a.last+1 or max(threads)!=1:
        raise ValueError((probe.calls,threads))
    return dict(setup=probe.first-began,advance=probe.total,
                other_loop=end_loop-probe.first-probe.total,
                recording=recorded-end_loop,evaluation=done-recorded,
                total=done-began,peak_bytes=rss,trace_bytes=trace,event_bytes=log_bytes,
                calls=probe.calls,threads=threads,run_id=a.run_id,
                field_digest=hashlib.sha256(json.dumps(fields,sort_keys=True).encode()).hexdigest())


def host():
    def command(*args):
        return subprocess.check_output(args,text=True)
    return dict(power=command("pmset","-g","batt").splitlines()[0],
                low_power=[line.strip() for line in command("pmset","-g","custom").splitlines()
                           if "lowpowermode" in line],
                free_percent=int(command("memory_pressure","-Q").split("percentage:")[-1].strip(" %\n")))


def launch():
    from ncc.registry import provenance
    if sys.platform!="darwin":
        raise RuntimeError("RSS units and pressure checks configured for macOS")
    if provenance()!=json.loads((E03/"manifest.json").read_text())["inputs"]:
        raise ValueError("E03 inputs changed")
    RAW.mkdir()
    jobs = list(plan())
    start = CLOCK()
    meta = dict(script=file_hash(Path(__file__)),receipts=file_hash(E03/"receipts.json"),
                start_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),host=host(),jobs=jobs)
    (RAW/"plan.json").write_text(json.dumps(meta,indent=1))
    for i,j in enumerate(jobs):
        if CLOCK()-start>=1800:
            raise TimeoutError("30 minute cap")
        state = host()
        if state["free_percent"]<15:
            raise RuntimeError("memory pressure")
        cmd = [sys.executable,__file__,j["model"]+"-"+j["fixture"],j["mode"]]
        with (RAW/f"{i:03}.log").open("x") as log:
            began = CLOCK()
            children = [subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log,text=True)
                        for _ in range(j["workers"])]
            outputs = [p.communicate()[0] for p in children]
            elapsed = CLOCK()-began
        if any(p.returncode for p in children):
            raise RuntimeError(f"batch {i} failed")
        records = [json.loads(o.splitlines()[-1]) for o in outputs]
        receipt = dict(**j,index=i,host=state,batch_s=elapsed,children=records,elapsed=CLOCK()-start)
        tmp = RAW/f"{i:03}.tmp"
        tmp.write_text(json.dumps(receipt,allow_nan=False))
        tmp.replace(tmp.with_suffix(".json"))
        if (i+1)%16==0:
            print(i+1,"batches",round(CLOCK()-start,2),"s",flush=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        launch()
    else:
        print(json.dumps(measure(*sys.argv[1:]),allow_nan=False))
