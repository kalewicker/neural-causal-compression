"""One-time reservation and read-only audits. No outcome or release mode."""
import argparse
import json
import os
import secrets

from ncc.registry import BASE, digest, file_hash
from .design import PANEL, generate, slots
from .gate import history

PUBLIC = BASE/"results/e05"
PRIVATE = BASE/"private"/PANEL["version"]
PARENTS = ["PLAN.md","E05.md","environment.json","results/a3/drives.json",
           "results/e03/manifest.json","results/e04/serial.csv","convergence.json",
           "extra-reference-c1-dt0.0125-sham.json","ncc/registry.py",
           "e05/panel.json","e05/design.py","e05/gate.py","e05/lock.py"]


def packed(data):
    return (json.dumps(data,sort_keys=True,allow_nan=False,indent=1)+"\n").encode()


def put(path,value,private=False):
    with path.open("xb") as f:
        f.write(packed(value))
    if private:
        path.chmod(0o400)


def artifacts(keys):
    rows = list(generate(keys))
    sealed = {s:[] for s in PANEL["splits"]}
    ledger = []
    for r in rows:
        ids = {k:v for k,v in r.items() if k not in ("knots_nA","streams")}
        planned = list(slots(r))
        sealed[r["split"]].append(dict(root=r,slots=planned))
        ledger.append(dict(**ids,commitment=digest(r),slot_digest=digest(planned)))
    return sealed,ledger


def reserve():
    if PRIVATE.exists() or (PUBLIC.exists() and any(PUBLIC.iterdir())):
        raise FileExistsError("reservation already exists, never regenerate a missing side")
    os.umask(0o077)
    PRIVATE.mkdir(mode=0o700)
    keys = {s:secrets.token_hex(32) for s in PANEL["splits"]}
    sealed,ledger = artifacts(keys)
    put(PRIVATE/"keys.json",keys,True)
    for split,rows in sealed.items():
        put(PRIVATE/(split+".json"),rows,True)
    PUBLIC.mkdir(exist_ok=True)
    # Only opaque assignments, schedule hashes and planned slot IDs leave private/.
    put(PUBLIC/"manifest.json",ledger)
    put(PUBLIC/"historical.json",history())
    parents = PARENTS+["results/e05/manifest.json","results/e05/historical.json"]
    lock = dict(version=PANEL["version"],parent_hashes={s:file_hash(BASE/s) for s in parents},
                private_hashes={p.name:file_hash(p) for p in PRIVATE.iterdir()},
                status="reserved_no_simulation",learning="unlocked",outcomes=0)
    put(PUBLIC/"lock.json",dict(**lock,commitment=digest(lock)))


def verify(private=False):
    lock = json.loads((PUBLIC/"lock.json").read_text())
    commitment = lock.pop("commitment")
    if digest(lock)!=commitment or lock["version"]!=PANEL["version"]:
        raise ValueError("lock mismatch")
    for name,expected in lock["parent_hashes"].items():
        if file_hash(BASE/name)!=expected:
            raise ValueError("changed lock input "+name)
    if private:
        if {p.name for p in PRIVATE.iterdir()}!=set(lock["private_hashes"]):
            raise ValueError("unexpected private inventory")
        for name,expected in lock["private_hashes"].items():
            if file_hash(PRIVATE/name)!=expected:
                raise ValueError("reservation mismatch")
        sealed,ledger = artifacts(json.loads((PRIVATE/"keys.json").read_text()))
        if packed(ledger)!=(PUBLIC/"manifest.json").read_bytes():
            raise ValueError("private/public assignment mismatch")
        for split,data in sealed.items():
            if packed(data)!=(PRIVATE/(split+".json")).read_bytes():
                raise ValueError("schedule replay mismatch")
    print(PANEL["version"],commitment,"verified", "private and public" if private else "public")


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action",choices=["reserve","verify","audit-private"])
    cmd = p.parse_args().action
    if cmd=="reserve":
        reserve()
    verify(cmd!="verify")
