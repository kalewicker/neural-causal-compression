"""Post-pilot instrumentation only. Fixed block 0 frozen prefix, no scoring."""
from e06 import OUT, ROOT, circuit, schedule, json, np


def diagnostic():
    import network15 as n
    h = n.h
    spec = schedule(0)
    cells,keep = circuit(n,spec)
    records = []
    for j in spec["actions"]:
        c = cells[j]
        for port in spec["ports"]:
            records.append((j,port,[h.Vector().record(ref) for ref in (
                c.syn[port-1]._ref_g,c.segs[port]._ref_v,c.segs[0]._ref_v)]))
    h.finitialize(-80)
    h.continuerun(120)
    for t,trial in enumerate(spec["trials"][:2]):
        for j in spec["actions"]:
            for i,port in enumerate(spec["ports"]):
                nc = cells[j].nc[port-1]
                nc.weight[0] = .0065
                for time in [52]+(trial["times"] if i==trial["cue"] else []):
                    nc.event(120+220*t+time)
        h.continuerun(340+220*t)
    report = []
    for j,port,vs in records:
        g,local,soma = np.array([v.to_python() for v in vs])
        np.savez(OUT/f"delivery-{j}-{port}.npz",g=g,local=local,soma=soma)
        active = next(i for i,t in enumerate(spec["trials"][:2]) if spec["ports"][t["cue"]]==port)
        start = (120+220*active)*20
        win = slice(start,start+100*20)
        peaks = int(((g[1:-1]>g[:-2])&(g[1:-1]>=g[2:])&(g[1:-1]>.001)).sum())
        assert peaks==5
        report.append(dict(cell=j+1,port=port,peaks_two_trials=peaks,
                           peak_uS=g[win].max(),local_peak_mV=local[win].max(),
                           soma_peak_mV=soma[win].max(),soma_start_mV=soma[start]))
    return report


if __name__=="__main__":
    (ROOT.parent/"results/e06/delivery.json").write_text(json.dumps(diagnostic(),indent=2)+"\n")
