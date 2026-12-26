"""A3 schedules. Each ID specifies a unique trajectory within this protocol."""
from itertools import product
import numpy as np

MODELS = ("reference", "pop19")
CELLS = (1, 3)
ON = (130,132,134,136,140,144,148,152,159)
DOSE = (.25,.5,.75,1.)
DT = .0125


def job(model, cell, family, onset=None, dose=1., duration=30, group=1,
        drive="p26", delay=None):
    key = f"{model}-{cell}-{drive}"
    label = family if onset is not None or delay is not None else "sham"
    suffix = "sham" if label == "sham" else f"{label}-{onset}-{dose:g}-{delay}"
    return dict(id=f"{key}-{suffix}", sham=key+"-sham", model=model, cell=cell,
                family=label, drive=drive, onset=onset, dose=0 if label=="sham" else dose,
                duration=duration, group=group, delay=delay)


def schedule():
    stages = {k:[] for k in ("anchors","grid","controls","screen","trigger")}
    for m,c in product(MODELS,CELLS):
        stages["anchors"].extend([job(m,c,"sham"),job(m,c,"grid",134)])
        for t,d in product(ON,DOSE):
            if (t,d) != (134,1.):
                stages["grid"].append(job(m,c,"grid",t,d))
        for t in (134,144,159):
            stages["controls"].extend([job(m,c,"short",t,duration=3),
                                       job(m,c,"g0",t,group=0)])
        for t in (130,144,159):
            stages["controls"].append(job(m,c,"release",t,duration=164-t))
        for t in (None,148,171):
            stages["controls"].append(job(m,c,"stress",t,drive="p25"))
        for i in range(8):
            for d in (0,.5,.75,1.):
                stages["screen"].append(job(m,c,"screen",134 if d else None,d,drive=f"j{i}"))
        stages["trigger"].append(job(m,c,"clock",134))
        for lag in (.5,2,5):
            stages["trigger"].append(job(m,c,"trigger",delay=lag))
    return stages


def midpoints(counts):
    for c in CELLS:
        for i,j in product(range(len(ON)),range(len(DOSE))):
            for a,b in ((i+1,j),(i,j+1)):
                if a>=len(ON) or b>=len(DOSE):
                    continue
                if any(counts[m,c,ON[i],DOSE[j]] != counts[m,c,ON[a],DOSE[b]] for m in MODELS):
                    for m in MODELS:
                        yield job(m,c,"mid",(ON[i]+ON[a])/2,(DOSE[j]+DOSE[b])/2)


def parameters(cell, drive):
    if not drive.startswith("j"):
        return 1.,1.,0
    rng = np.random.default_rng([302603,cell,int(drive[1:])])
    return *rng.uniform(.95,1.05,2), int(rng.integers(-2,3))
