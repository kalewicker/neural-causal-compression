"""Render the CPU report from the public receipts and inventory."""
import json

from analyze_e04 import PUBLIC, summarize
from bench_e04 import FIXTURES, MODES, MODELS

NAMES = dict(reference="Reference",pop19="Pop19",joint19="Joint19",blend75="Blend75")
FIX = dict(cell1="Cell 1",circuit="3E/1I")


def pretty(key):
    f,mode,model = key
    return f"{FIX[f]} | {mode} | {NAMES[model]}"


def census(record):
    return [sum(cell["states"][k] for cell in record["cells"])
            for k in ("voltage","gates","bulk_ca","reservoir","filter_and_history","local_ca")]


def render():
    batches = [json.loads(line) for line in (PUBLIC/"batches.jsonl").read_text().splitlines()]
    inventory = json.loads((PUBLIC/"state.json").read_text())["cases"]
    serial,parallel = summarize(batches)
    rows = {(r["fixture"],r["mode"],r["model"]):r for r in serial}
    rates = {(r["fixture"],r["mode"],r["model"],r["workers"]):r for r in parallel}
    order = [(f,o,m) for f in FIXTURES for o in MODES for m in MODELS]
    lines = ["# E04 · Matched CPU costs","",
             "The unit of timing is one fresh process running a fixed historical episode.",
             "All comparisons use the same fixture, output mode and numerical settings.",
             "Each cell episode spans 248 ms. Each 3E/1I episode spans 820 ms for the entire circuit.",
             "Each row has five measured batches after one excluded warmup.",
             "The bracketed values are the first and third quartiles.",
             "These repetitions measure execution variability on a single machine.","",
             "![Serial phase costs](cost.png)","",
             "## Serial latency","",
             "Cost includes process launch, imports, construction, stepping, output and validation.",
             "Speedup divides reference median by candidate median. Peak RSS is the largest",
             "individual process high-water mark in the five timed serial batches.","",
             "| Fixture | Output | Model | Wall s / sim s [Q1, Q3] | Speedup | Peak MiB | Output bytes |",
             "|---|---|---|---:|---:|---:|---:|"]
    for key in order:
        s = rows[key]
        lines.append(f"| {pretty(key)} | {s['wall_per_sim_s']:.3f} [{s['q1']:.3f}, {s['q3']:.3f}] | "
                     f"{s['speedup']:.2f}× | {s['peak_MiB']:.1f} | {s['output_bytes']:,} |")
    lines.extend(["","## Worker time by phase","",
                  "Values are independent medians in milliseconds per episode. Outside includes",
                  "imports and teardown. Advance includes automatic sampling in NEURON.",
                  "Other loop includes Python, NumPy, chemistry and any weight updates.",
                  "Export includes materializing outputs and the cell diagnostic clamp check.","",
                  "| Fixture | Output | Model | Outside | Setup | Advance | Other loop | Export | Evaluate |",
                  "|---|---|---|---:|---:|---:|---:|---:|---:|"])
    for key in order:
        cols = ("outside_worker_s","setup_s","advance_s","other_loop_s","recording_s","evaluation_s")
        lines.append(f"| {pretty(key)} | "+" | ".join(f"{1000*rows[key][k]:.2f}" for k in cols)+" |")
    lines.extend(["","## Throughput","",
                  "Median simulated seconds completed per wall second. Each parallel batch",
                  "runs independent copies of the same episode. Scaling is relative to one worker.",
                  "The CSV also reports dispersion and peak worker RSS for parallel runs.","",
                  "| Fixture | Output | Model | 1 worker | 2 workers | 4 workers | 4 vs 1 |",
                  "|---|---|---|---:|---:|---:|---:|"])
    for key in order:
        values = " | ".join(f"{rates[*key,n]['sim_s_per_wall_s']:.3f}" for n in (1,2,4))
        lines.append(f"| {pretty(key)} | {values} | {rates[*key,4]['throughput_vs_one']:.2f}× |")
    lines.extend(["","### Capacity planning","",
                  "The fixed workload repeats each of the 16 configurations 100 times.",
                  "For a given concurrency its estimate sums 100 × episode duration divided",
                  "by the measured median rate. To check contention, the last two columns",
                  "compare five waves per configuration under perfect serial-based scaling",
                  "with actual timed batch sums. The wave workload grows with concurrency.",
                  "These checks use the benchmark sample itself, with no independent forecast test.","",
                  "| Workers | Fixed workload (hours) | Episodes in measured waves | Ideal (s) | Actual (s) |",
                  "|---:|---:|---:|---:|---:|"])
    for n in (1,2,4):
        sub = [r for r in parallel if r["workers"]==n]
        lines.append(f"| {n} | {sum(r['forecast_100_h'] for r in sub):.3f} | {80*n} | "
                     f"{sum(r['ideal_parallel_s'] for r in sub):.1f} | "
                     f"{sum(r['actual_batch_total_s'] for r in sub):.1f} |")
    lines.extend(["",f"Elapsed time including warmups and orchestration was {batches[-1]['elapsed']:.1f} s.",
                  "Historical fitting time is unknown. For fitting overhead F in seconds,",
                  "divide F by saved_s_per_trial in serial.csv and round up. Nonpositive",
                  "savings give no break-even point. Include shared teacher generation,",
                  "passive identification, calibration and failed searches in that overhead.","",
                  "## Logical state inventory","",
                  "The untimed inventory counts voltage nodes, density-mechanism gates,",
                  "native bulk calcium, learned reservoir values, filter/history values and",
                  "the held local calcium driving SK. Gates include inserted mechanisms with",
                  "zero conductance. The count excludes solver workspace and does not measure degrees",
                  "of freedom or a byte estimate for a complete process.","",
                  "| Fixture | Model | V | Gates | Ca | Reservoir | History | SK input | Listed total |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
    for f in FIXTURES:
        for m in MODELS:
            c = census(inventory[m+"-"+f])
            lines.append(f"| {FIX[f]} | {NAMES[m]} | "+" | ".join(map(str,c+[sum(c)]))+" |")
    lines.extend(["","### Buffers and event costs","",
                  "Selected static arrays are G, C, projection weights, pooling matrices and",
                  "the reservoir fit for each reduced cell. The native teacher has no corresponding",
                  "arrays. Morphology, mechanism parameters, auxiliary objects, solver workspace,",
                  "native queue allocation and library memory are outside this partial census.",
                  "Buffer bytes cover the listed diagnostic vectors and episode arrays in state.json.",
                  "Queue peaks below exclude external events and are reconstructed from source",
                  "times and delays across all recurrent routes. They measure event counts.","",
                  "| Fixture | Model | Selected arrays (bytes) | Diagnostic buffers (bytes) | External events | Peak recurrent in flight |",
                  "|---|---|---:|---:|---:|---:|"])
    for f in FIXTURES:
        for m in MODELS:
            a = inventory[m+"-"+f]
            static = sum(sum(c["static_bytes"].values()) for c in a["cells"])
            edges = a["edges"]
            lines.append(f"| {FIX[f]} | {NAMES[m]} | {static:,} | {sum(a['buffers'].values()):,} | "
                         f"{edges.get('input_events',0)} | {edges.get('peak_logical_recurrent',0)} |")
    lines.extend(["","Each excitatory cell has five external Exp2Syn sites. The circuit adds",
                  "six recurrent excitatory synapses, three inhibitory synapses and three",
                  "connections to the point inhibitor. Each Exp2Syn contributes two kinetic",
                  "states. Each learned edge retains one weight, one pretrace and an 821-sample",
                  "pretrace history. The legacy learner also holds twelve rest values,",
                  "821 arrival buckets and six update records per edge. Increasing fan-in",
                  "raises edge and history storage even at a fixed cell count. The number",
                  "of queued events also depends on traffic and delay.","",
                  "[Protocol](../../E04.md) · [Reproduction](../../REPRODUCE.md#e04) · "
                  "[Serial CSV](serial.csv) · [Throughput CSV](throughput.csv) · [State details](state.json)"])
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    (PUBLIC/"report.md").write_text(render())
