"""Score only published historical controls. Synthetic counts test future rules."""
import json

from ncc.registry import BASE
from .design import PANEL, contrast, upper, root_id


def history():
    initial = json.loads((BASE/"convergence.json").read_text())
    extra = json.loads((BASE/"extra-reference-c1-dt0.0125-sham.json").read_text())
    results = {}
    for model in PANEL["historical_models"][1:]:
        rows = []
        for cell in PANEL["cells"]:
            for tag,onset,dose in (("primary",134,1.),("late",159,1.),("half",134,.5)):
                ids = [f"{m}-c{cell}-dt0.0125-{onset}-{dose}-cond" for m in ("reference",model)]
                for key in ids:
                    if not initial[key]["resolved"] and not extra[key]["resolved"]:
                        raise ValueError(f"ambiguous historical contrast {key}")
                    if key in extra and extra[key]["initial"]["count_changes"][-1]!=initial[key]["initial"]["count_changes"][-1]:
                        raise ValueError("refinement changed historical effect")
                # Compare at the common 0.0125 ms grid, after checking refinement.
                def counts(window):
                    return contrast(*(len(x) for k in ids for x in initial[k][window]["times_ms"][2:]))
                rows.append(dict(cell=cell,arm=tag,parents=ids,
                                 initial=counts("initial"),delayed=counts("delayed")))
        anchors = [r["initial"] for r in rows if r["arm"]=="primary"]
        if any(a["teacher"]!=1 for a in anchors):
            raise ValueError("anchor changed")
        results[model] = dict(rows=rows,anchor_pass=all(a["candidate"]>0 for a in anchors))
    return results


def count_gate(cell, observations):
    """Conditional primary endpoint only, after eligibility and validity checks."""
    n = PANEL["splits"]["confirmation"]["per_cell"]
    if cell not in PANEL["cells"] or len(observations)!=n:
        raise ValueError("missing or extra roots")
    ids = {r["id"] for r in observations}
    if ids!={root_id("confirmation",cell,i) for i in range(n)}:
        raise ValueError("foreign or duplicated root")
    if any(r["valid"] is not True for r in observations):
        return {"status":"invalid"}
    if any(len(r["raw"])!=4 or any(type(x)!=int or x<0 for x in r["raw"]) for r in observations):
        raise ValueError("expected four nonnegative integer counts")
    effects = [contrast(*r["raw"]) for r in observations]
    active = [v for v in effects if v["informative"]]
    errors = sum(v["disagree"] for v in active)
    false = sum(v["disagree"] for v in effects if not v["informative"])
    bound = upper(errors,len(active))
    status = "pass" if bound<PANEL["disagreement_upper_exclusive"] else "inconclusive"
    if false or (active and errors/len(active)>=PANEL["disagreement_upper_exclusive"]):
        status = "fail"
    return dict(status=status,informative=len(active),errors=errors,upper=bound,
                nulls=n-len(active),false_changes=false,
                mean_gap=sum(v["gap"] for v in effects)/n,
                mean_absolute_gap=sum(abs(v["gap"]) for v in effects)/n)
