"""Validated identity of the E03 historical fixtures."""
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TREE = BASE/"private"/"phase26"
MODELS = {"reference":"Hay L5PCbiophys3", "pop19":"pop23",
          "joint19":"joint19", "blend75":"blend75"}
PORTS = ("soma","basal","prox","nexus","hot","tuft")
MORPHS = ("cell1","cell2","cell3")
DT = .05


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,
                                     separators=(",",":")).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def spec(model, cells, intervention="sham"):
    if model not in MODELS or intervention != "sham":
        raise ValueError("unsupported model or intervention")
    cells = tuple(cells)
    if cells != MORPHS and (len(cells)!=1 or cells[0] not in MORPHS):
        raise ValueError("unsupported morphology or circuit order")
    circuit = cells == MORPHS
    return dict(model=model, cells=list(cells), intervention=intervention,
                protocol="p25-0" if circuit else "p26-free", dt_ms=DT,
                initialization_mV=-80, celsius=34, split="historical_development",
                feedback="native" if model=="reference" else "SharedReservoir15/1ms",
                calibration="native" if model=="reference" else "selected19/native13",
                matrix=MODELS[model],learning="legacy-local" if circuit else None,
                seed=105610 if circuit else 106261+100*MORPHS.index(cells[0]),
                scale=1.3 if circuit else None, target_index=2 if circuit else None)


def verify_inputs(root, hashes):
    for name,expected in hashes.items():
        if file_hash(root/name)!=expected:
            raise ValueError(f"input changed: {name}")


def provenance():
    env = json.loads((BASE/"environment.json").read_text())
    verify_inputs(TREE.parent, env["inputs"])
    extra = [TREE/"hay2011"/"morphologies"/(m+".asc") for m in MORPHS]
    extra.extend((TREE/"hay2011"/"models").glob("*.hoc"))
    return dict(environment=file_hash(BASE/"environment.json"),
                inputs=digest(env["inputs"]),
                morphology_and_hoc={str(p.relative_to(TREE)):file_hash(p) for p in extra},
                code={p.name:file_hash(p) for p in (BASE/"ncc").glob("*.py")})
