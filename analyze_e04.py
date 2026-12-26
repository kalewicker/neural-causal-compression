"""Calculate E04 cost tables from the complete fixed schedule."""
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from statistics import median, quantiles

from bench_e04 import BASE, DURATION, E03, RAW, plan
from ncc.registry import file_hash

PUBLIC = BASE/"results/e04"
PARTS = ("setup","advance","other_loop","recording","evaluation")


def verify(batches,meta):
    if meta["script"]!=file_hash(BASE/"bench_e04.py") or meta["receipts"]!=file_hash(E03/"receipts.json"):
        raise ValueError("implementation or parent receipt changed")
    jobs = list(plan())
    if jobs!=meta["jobs"] or len(batches)!=len(jobs):
        raise ValueError("plan mismatch")
    baselines = json.loads((E03/"receipts.json").read_text())
    elapsed = 0
    volume = {}
    for i,(job,b) in enumerate(zip(jobs,batches,strict=True)):
        if b["index"]!=i or any(b[k]!=v for k,v in job.items()) or len(b["children"])!=job["workers"]:
            raise ValueError(f"wrong batch {i}")
        if not 0<b["batch_s"]<=b["elapsed"]-elapsed or b["host"]["free_percent"]<15:
            raise ValueError("timing or pressure violation")
        elapsed = b["elapsed"]
        parent = baselines[b["model"]+"-"+b["fixture"]]["native"]
        keys = parent["fields"]
        if b["mode"]=="lean":
            keys = {k:v for k,v in keys.items() if k in ("spikes","weights")}
        expected = hashlib.sha256(json.dumps(keys,sort_keys=True).encode()).hexdigest()
        for r in b["children"]:
            if (r["field_digest"]!=expected or r["run_id"]!=parent["run_id"] or
                r["calls"]!={"cell1":249,"circuit":821}[job["fixture"]] or set(r["threads"])!={1}):
                raise ValueError("output or worker mismatch")
            if (not 0<r["total"]<=b["batch_s"] or min(r[p] for p in PARTS)<0 or
                not math.isclose(sum(r[p] for p in PARTS),r["total"],abs_tol=1e-9)):
                raise ValueError("component sum mismatch")
            trace_id = (r["run_id"],b["mode"])
            sizes = (r["trace_bytes"],r["event_bytes"])
            if volume.setdefault(trace_id,sizes)!=sizes or min(sizes)<0 or r["peak_bytes"]<=0:
                raise ValueError("unstable output size")


def spread(values):
    q1,_,q3 = quantiles(values,n=4,method="inclusive")
    return median(values),q1,q3


def summarize(batches):
    groups = defaultdict(list)
    for b in batches:
        if b["rep"]:
            groups[b["fixture"],b["mode"],b["model"],b["workers"]].append(b)
    table = {}
    for key,group in sorted(groups.items()):
        fixture,mode,model,n = key
        duration = DURATION[fixture]
        wall = [b["batch_s"] for b in group]
        workers = [r for b in group for r in b["children"]]
        mid,q1,q3 = spread(wall)
        speed = [n*duration/t for t in wall]
        rate,low,high = spread(speed)
        row = dict(fixture=fixture,mode=mode,model=model,workers=n,batches=len(group),
                   batch_median_s=mid,batch_q1_s=q1,batch_q3_s=q3,
                   sim_s_per_wall_s=rate,rate_q1=low,rate_q3=high,
                   worker_peak_MiB=max(r["peak_bytes"] for r in workers)/2**20,
                   worker_median_peak_MiB=median(r["peak_bytes"] for r in workers)/2**20,
                   trace_bytes=workers[0]["trace_bytes"],event_bytes=workers[0]["event_bytes"],
                   forecast_100_h=100*duration/rate/3600,actual_batch_total_s=sum(wall))
        table[key] = row
    serial = []
    for key,row in table.items():
        fixture,mode,model,n = key
        one = table[fixture,mode,model,1]
        row["throughput_vs_one"] = row["sim_s_per_wall_s"]/one["sim_s_per_wall_s"]
        row["ideal_parallel_s"] = row["batches"]*one["batch_median_s"]
        row["effective_scaling"] = row["throughput_vs_one"]/n
        if n!=1:
            continue
        group = groups[key]
        duration = DURATION[fixture]
        children = [b["children"][0] for b in group]
        ref = table[fixture,mode,"reference",1]["batch_median_s"]
        cost = row["batch_median_s"]
        s = dict(fixture=fixture,mode=mode,model=model,
                 wall_per_sim_s=cost/duration,q1=row["batch_q1_s"]/duration,
                 q3=row["batch_q3_s"]/duration,speedup=ref/cost,
                 target_2x=ref>=2*cost,saved_s_per_trial=ref-cost)
        for part in PARTS:
            s[part+"_s"] = median(r[part] for r in children)
        s["loop_s"] = median(r["advance"]+r["other_loop"] for r in children)
        s["worker_s"] = median(r["total"] for r in children)
        s["outside_worker_s"] = median(b["batch_s"]-b["children"][0]["total"] for b in group)
        s["peak_MiB"] = row["worker_peak_MiB"]
        s["output_bytes"] = row["trace_bytes"]+row["event_bytes"]
        serial.append(s)
    return serial,list(table.values())


def csv_data(data):
    out = io.StringIO()
    w = csv.DictWriter(out,fieldnames=list(data[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(data)
    return out.getvalue()


def main():
    meta = json.loads((RAW/"plan.json").read_text())
    batches = [json.loads(p.read_text()) for p in sorted(RAW.glob("[0-9]*.json"))]
    verify(batches,meta)
    serial,throughput = summarize(batches)
    (PUBLIC/"plan.json").write_bytes((RAW/"plan.json").read_bytes())
    (PUBLIC/"batches.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in batches))
    (PUBLIC/"serial.csv").write_text(csv_data(serial))
    (PUBLIC/"throughput.csv").write_text(csv_data(throughput))
    for n in (1,2,4):
        rows = [r for r in throughput if r["workers"]==n]
        print(n,"forecast 100 each (h)",sum(r["forecast_100_h"] for r in rows),
              "ideal five waves (s)",sum(r["ideal_parallel_s"] for r in rows),
              "actual five waves (s)",sum(r["actual_batch_total_s"] for r in rows))
    print("elapsed",batches[-1]["elapsed"],"minimum free %",min(r["host"]["free_percent"] for r in batches))
    print("power",set((b["host"]["power"],tuple(b["host"]["low_power"])) for b in batches))


if __name__=="__main__":
    main()
