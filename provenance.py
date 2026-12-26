"""Bind the local build and all inherited numerical inputs to the intake record."""
import json
import os
import platform
import subprocess
from pathlib import Path
from importlib.metadata import distributions

from replay import ROOT
from archive import digest
from neuron import h


def sha(path):
    with path.open("rb") as f:
        return digest(f)


records = json.loads((ROOT/"inventory.json").read_text())
tree = ROOT/"phase26"
inputs = {}
for name, info in records[0]["members"].items():
    if name.startswith("phase26/results/conduct26_") or name.endswith("/"):
        continue
    if sha(ROOT/name) != info["sha256"]:
        raise ValueError(name)
    if name.endswith((".npz", ".json", ".mod", ".py")):
        inputs[name] = info["sha256"]
for parent in (tree, tree/"hay2011"):
    for file in [*parent.glob("mod/*.mod"), *parent.glob("*/libnrnmech.dylib")]:
        inputs[str(file.relative_to(ROOT))] = sha(file)
data = dict(archives=[dict(sha256=r["sha256"], members=len(r["members"])) for r in records],
            inputs=inputs, python=platform.python_version(), platform=platform.platform(),
            cpu_count=os.cpu_count(), neuron=h.nrnversion(), neuron_threads=int(h.ParallelContext().nthread()),
            compiler=subprocess.check_output(["cc","--version"],text=True).splitlines()[0],
            revision=subprocess.check_output(["git","-C",str(tree/"hay2011"),"rev-parse","HEAD"],text=True).strip(),
            packages={d.name:d.version for d in distributions()})
Path("environment.json").write_text(json.dumps(data, indent=2, sort_keys=True)+"\n")
