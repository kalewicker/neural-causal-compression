"""M01 root ownership and stimulus generation. No simulation imports."""
import json
import math

from ncc.registry import BASE, digest

PANEL = json.loads((BASE/"e05/panel.json").read_text())
SOURCES = json.loads((BASE/"results/a3/drives.json").read_text())
SLOTS = ("reference","challenger")


def number(seed, purpose, index):
    """A separate deterministic draw address for every purpose and index."""
    if not isinstance(index,int) or index<0:
        raise ValueError("index")
    return int(digest([seed,purpose,index])[:13],16)/2**52


def drive(cell, family, seed):
    soma,dend = [.95+.1*number(seed,"scale",j) for j in range(2)]
    offset = int(5*number(seed,"shift",0))-2
    shifts = [offset]*6
    if family=="staggered_ports":
        # A distinct relative timing pattern is guaranteed, without rejection.
        others = [i for i in range(-2,3) if i!=offset]
        shifts[3] = others[int(4*number(seed,"shift",3))]
        for j in (4,5):
            shifts[j] = int(5*number(seed,"shift",j))-2
    elif family!="common_shift":
        raise ValueError(family)
    out = [[0.]*6 for _ in range(249)]
    for t,*amplitudes in SOURCES[f"c{cell}-p26"]["knots_nA"]:
        for j,value in enumerate(amplitudes):
            out[t+shifts[j]][j] = value*(soma if j==0 else dend)
    return [[i,*v] for i,v in enumerate(out) if any(v)]


def root_id(split,cell,index):
    return digest([PANEL["version"],split,PANEL["splits"][split]["family"],cell,index])


def root(split,cell,index,key):
    design = PANEL["splits"][split]
    if cell not in PANEL["cells"] or not 0<=index<design["per_cell"]:
        raise ValueError("outside reserved design")
    address = [PANEL["version"],split,design["family"],cell,index]
    streams = {name:digest([key,*address,name]) for name in PANEL["streams"]}
    knots = drive(cell,design["family"],streams["input"])
    return dict(id=root_id(split,cell,index),split=split,cell=cell,index=index,
                family=design["family"],streams=streams,knots_nA=knots,
                input_id=digest(knots))


def branch(parent, kind, index):
    """Only the root assigns ownership, also for nested descendants."""
    if kind not in ("sham","intervention","replay","ablation","collision","branch"):
        raise ValueError(kind)
    return dict(id=digest([parent["id"],kind,index]),parent=parent["id"],
                root=parent.get("root",parent["id"]),split=parent["split"],
                cell=parent["cell"],family=parent["family"],input_id=parent["input_id"])


def collision(left,right):
    """Keep both lineages and reject cross-split or cross-cell joins."""
    if (left["split"],left["cell"],left["family"])!=(right["split"],right["cell"],right["family"]):
        raise ValueError("incompatible collision parents")
    return (branch(left,"collision",right["id"]),branch(right,"collision",left["id"]))


def slots(r):
    for step in PANEL["step_ms"]:
        for role in SLOTS:
            sham = branch(r,"sham",[step,role])
            for arm in PANEL["arms"]:
                child = sham if arm=="sham" else branch(r,"intervention",[step,role,arm])
                yield dict(**child,dt_ms=step,role=role,arm=arm,sham_id=sham["id"],
                           pair_id=digest([r["id"],step,arm]),attempts=0,
                           status="conditional" if step==PANEL["step_ms"][-1] else "reserved")


def generate(keys):
    if set(keys)!=set(PANEL["splits"]) or len(set(keys.values()))!=len(keys):
        raise ValueError("require distinct split keys")
    historical = {digest(d["knots_nA"]) for d in SOURCES.values()}
    used = set(historical)
    seen = set()
    for split,plan in PANEL["splits"].items():
        for cell in PANEL["cells"]:
            for i in range(plan["per_cell"]):
                r = root(split,cell,i,keys[split])
                streams = set(r["streams"].values())
                if (r["input_id"] in used or seen & streams or
                    len(streams)!=len(PANEL["streams"])):
                    raise ValueError("duplicate waveform or stream")
                used.add(r["input_id"])
                seen.update(streams)
                yield r


def contrast(t0,ta,m0,ma):
    if not all(math.isfinite(x) for x in (t0,ta,m0,ma)):
        raise ValueError("incomplete contrast")
    t,m = ta-t0,ma-m0
    return dict(raw=[t0,ta,m0,ma],baseline=m0-t0,teacher=t,candidate=m,
                gap=m-t,disagree=(m!=t),informative=(t!=0))


def upper(errors,n):
    """Exact one-sided binomial limit by inversion of the lower tail."""
    if not 0<=errors<=n:
        raise ValueError("counts")
    if errors==n:
        return 1.
    lo,hi = 0.,1.
    for _ in range(64):
        p = (lo+hi)/2
        tail = sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(errors+1))
        if tail>PANEL["one_sided_alpha"]:
            lo = p
        else:
            hi = p
    return hi
