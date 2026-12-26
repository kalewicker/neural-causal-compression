"""Build and independently check the A3 public tables."""
import csv
import hashlib
import json
import math
from itertools import product
from pathlib import Path

import numpy as np

from a1 import windows
from a3_design import MODELS, CELLS, DOSE, ON, DT, schedule, parameters, midpoints

OUT = Path("results/a3")
RAW = Path("private/a3")


def expected(rows):
    stages = schedule()
    base = stages["anchors"] + stages["grid"]
    counts = {(r["model"],r["cell"],r["onset"],r["dose"]):rows[r["id"]]["initial"]
              for r in base if r["family"]=="grid"}
    stages["mid"] = list(midpoints(counts))
    jobs = [r for stage in stages.values() for r in stage]
    if len({r["id"] for r in jobs}) != len(jobs) or len(jobs)>576:
        raise ValueError("duplicate or oversized design")
    return jobs


def check(rows):
    jobs = expected(rows)
    if set(rows) != {r["id"] for r in jobs}:
        raise ValueError("incomplete or unexpected jobs")
    for spec in jobs:
        r = rows[spec["id"]]
        if any(r[k]!=v for k,v in spec.items()):
            raise ValueError(r["id"])
        early, late = windows(r["spikes"])
        if (len(early),len(late)) != (r["initial"],r["delayed"]):
            raise ValueError("event partition")
        if r["current_sha256"] != rows[r["sham"]]["current_sha256"]:
            raise ValueError("sham mismatch")
        match = rows[r["id"].replace("reference-","pop19-")]
        if r["current_sha256"] != match["current_sha256"]:
            raise ValueError("drive mismatch")
        on = r["onset"]
        if r["family"] == "trigger" and len(early):
            on = round(early[0]/DT)*DT+r["delay"]
        if r["command_ms"] != on:
            raise ValueError("trigger mismatch")
        if on is None:
            if r["sampled_ms"] or r["effective"] != 0:
                raise ValueError("uncommanded pulse")
        else:
            np.testing.assert_allclose(r["sampled_ms"],[on,on+r["duration"]],rtol=0,atol=2*DT+1e-8)
            np.testing.assert_allclose(r["effective"],r["dose"],rtol=0,atol=1e-8)
    return jobs


def audit_raw():
    rows = {p.stem:json.loads(p.read_text()) for p in RAW.glob("*.json") if p.stem!="scheduled"}
    jobs = check(rows)
    if {p.stem for p in RAW.glob("*.npz")} != set(rows):
        raise ValueError("raw file coverage")
    drives = {}
    for job in jobs:
        k = job["id"]
        r = rows[k]
        path = RAW/(k+".npz")
        r["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        with np.load(path) as x:
            np.testing.assert_array_equal(x["spikes"],r["spikes"])
            v = x["soma"]
            crossings = (np.flatnonzero((v[:-1]<-10)&(v[1:]>=-10))+1)*DT
            np.testing.assert_allclose(x["spikes"],crossings,rtol=0,atol=DT+1e-8)
            current = x["current"]
            if hashlib.sha256(current.tobytes()).hexdigest()!=r["current_sha256"]:
                raise ValueError("current digest")
            drive_id = f"c{r['cell']}-{r['drive']}"
            if drive_id not in drives:
                knots = x["knots"]
                t = (np.arange(19841)-.5)*DT
                ideal = np.column_stack([np.interp(t,np.arange(249),a) for a in knots.T])
                np.testing.assert_allclose(current,ideal,rtol=0,atol=1e-8)
                drives[drive_id] = dict(parameters=parameters(r["cell"],r["drive"]),
                    knots_nA=[[i,*a] for i,a in enumerate(knots) if a.any()],
                    max_current_error_nA=float(np.abs(current-ideal).max()),
                    current_sha256=r["current_sha256"])
            removed = x["removed"]
            target = np.zeros_like(removed)
            if r["sampled_ms"]:
                a,b = [round(v/DT) for v in r["sampled_ms"]]
                target[a:b+1] = r["dose"]*float(x["mass"])
            np.testing.assert_allclose(removed,target,rtol=0,atol=1e-8)
            r["max_mass_error_uS"] = float(np.max(np.abs(removed-target)))
    for name,data in (("drives",drives),("records",rows)):
        (OUT/(name+".json")).write_text(json.dumps(data,sort_keys=True,allow_nan=False,indent=1)+"\n")
    return rows


def change(rows,r):
    return r["initial"]-rows[r["sham"]]["initial"]


def wilson(k,n):
    z = 1.959963984540054
    p = k/n
    center = (p+z*z/(2*n))/(1+z*z/n)
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0.,center-half),min(1.,center+half)


def effects(rows):
    for job in check(rows):
        if job["model"]!="reference" or job["family"]=="sham":
            continue
        a = rows[job["id"]]
        b = rows[a["id"].replace("reference-","pop19-")]
        base = dict(cell=a["cell"],family=a["family"],drive=a["drive"],
                    onset=a["onset"],dose=a["dose"],delay=a["delay"])
        for arm,name in ((a,"ref"),(b,"pop")):
            sham = rows[arm["sham"]]
            first,_ = windows(arm["spikes"])
            base.update({name+"_id":arm["id"],name+"_sham":sham["initial"],
                         name+"_count":arm["initial"],name+"_change":change(rows,arm),
                         name+"_terminal_ms":first[-1] if len(first) else None,
                         name+"_delayed_change":arm["delayed"]-sham["delayed"],
                         name+"_command_ms":arm["command_ms"]})
        base["gap"] = base["pop_change"]-base["ref_change"]
        yield base


def screen(pairs):
    for c,model in product(CELLS,("ref","pop")):
        for dose in (.5,.75,1.):
            group = [p for p in pairs if p["cell"]==c and p["family"]=="screen" and p["dose"]==dose]
            assert len({p["drive"] for p in group}) == len(group) == 8
            diff = [p[model+"_change"] for p in group]
            gains = sum(d>0 for d in diff)
            timing = [p[model+"_terminal_ms"] for p in group if p[model+"_terminal_ms"] is not None]
            low,high = wilson(gains,8)
            yield dict(cell=c,model=model,dose=dose,gains=gains,losses=sum(d<0 for d in diff),
                       p=gains/8,lower=low,upper=high,terminal_n=len(timing),
                       median_terminal_ms=float(np.median(timing)) if timing else None)


def brackets(rows):
    for m,c,i in product(MODELS,CELLS,range(8)):
        arms = sorted((r for r in rows.values() if (r["model"],r["cell"],r["drive"])==
                       (m,c,f"j{i}")),key=lambda x:x["dose"])
        for a,b in zip(arms,arms[1:]):
            if a["initial"] != b["initial"]:
                yield dict(model=m,cell=c,drive=a["drive"],low=a["dose"],high=b["dose"],
                           before=a["initial"],after=b["initial"])


def write_csv(name,data):
    with (OUT/(name+".csv")).open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


if __name__=="__main__":
    rows = audit_raw()
    pairs = list(effects(rows))
    write_csv("effects",pairs)
    write_csv("screen",list(screen(pairs)))
    write_csv("brackets",list(brackets(rows)))
    print(len(rows), "traces", len(pairs), "contrasts", sum(x["loop_s"] for x in rows.values()), "loop seconds")
