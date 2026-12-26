"""D02 native replay. Each graph and warmup in a separate interpreter."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
from d01 import ROOT, sys, json, np, design, circuit, WARMS, digest

OUT = ROOT/"E06-D02"
PANEL = {"relay1":2.4,"relay2":2.4,"relay3":1.2}


def run(ctx,warm,smoke=False):
    import network15 as n
    h = n.h
    spec,actions = design(ctx)
    cells,keep = circuit(n,spec)
    wires = keep[2::2]
    rec = wires[3:9]
    syns = keep[7:19:2]
    native = [nc.weight[0] for nc in wires]
    edges = n.protocol(spec["graph"],1.3)[3]
    assert len(wires)==12 and len(rec)==len(edges)==6
    for edge,nc,syn in zip(edges,rec,syns):
        assert nc.weight[0]==edge["w"] and nc.delay==edge["delay"]
        assert (syn.tau1,syn.tau2,syn.e)==(.5,6.,0.)

    def switch(enabled):
        expected = native.copy()
        if not enabled:
            expected[3:9] = [0.]*6
        for nc,w in zip(rec,expected[3:9]):
            nc.weight[0] = w
        assert all(nc.active() and nc.weight[0]==w for nc,w in zip(wires,expected))

    pulses = []
    for i in actions:
        for t in (10,36,230,256):
            pulse = h.IClamp(cells[i].segs[0])
            pulse.delay,pulse.dur = warm+t,5
            pulses.append(pulse)
        for port in (2,3):
            cells[i].nc[port-1].weight[0] = .0065
    vectors = [h.Vector().record(c.segs[0]._ref_v) for c in cells]

    conductance = [h.Vector().record(s._ref_g) for s in syns]

    def state():
        return [[s.v for s in c.segs]+[s.cai for s in c.segs[2:]] for c in cells]

    def checkpoint():
        saved = h.SaveState()
        saved.save()
        return saved,state(),h.t

    def restore(point):
        saved,values,t = point
        saved.restore()
        assert h.t==t and state()==values

    def trial(offset,port,duration):
        start = warm+offset
        assert abs(h.t-start)<1e-5
        for c in cells:
            c.spikes.resize(0)
        h.frecord_init()
        for i in actions:
            for site in (2,3):
                nc = cells[i].nc[site-1]
                assert nc.weight[0]==.0065
                for t in ([0,8,16,52] if site==port else [52]):
                    nc.event(start+t)
        h.continuerun(start+duration)
        v = np.array([vec.to_python() for vec in vectors])
        assert v.shape==(3,20*duration+1) and np.isfinite(v).all()
        spikes = [[round(t-start,6) for t in c.spikes if 0<=round(t-start,6)<duration] for c in cells]
        for trace,events in zip(v,spikes):
            crossings = (np.flatnonzero((trace[:-1]<-10)&(trace[1:]>=-10))+1)/20
            np.testing.assert_allclose(crossings[crossings<duration],events,atol=1e-6)
        assert np.isfinite(state()).all()
        g = np.array([vec.to_python() for vec in conductance])
        assert g.shape==(6,20*duration+1) and np.isfinite(g).all()
        return v,spikes,g

    def initialize(amp):
        for pulse in pulses:
            pulse.amp = amp
        h.finitialize(-80)
        assert abs(h.dt-.05)<1e-10
        h.continuerun(warm)
        assert not any(len(c.spikes) for c in cells)

    amp = PANEL[ctx]
    initialize(amp)
    rest = checkpoint()
    rows,traces = [],{}
    for history in (1,0):
        restore(rest)
        switch(history)
        v,prior,g = trial(0,0,220)
        assert all(t+max(a["delay"] for a in edges)<220 for train in prior for t in train)
        traces[f"h{history}"] = np.vstack([v,g])
        onset = checkpoint()
        branches = []
        for decision in (1,0):
            for port in (0,2,3):
                restore(onset)
                switch(decision)
                v,spikes,g = trial(220,port,100)
                traces[f"d{history}{decision}_{port}"] = np.vstack([v,g])
                branches.append(dict(decision=decision,port=port,spikes=spikes))
        rows.append(dict(history=history,onset=digest(onset[1]),prior=prior,branches=branches))
    dest = (ROOT/"d02-smoke") if smoke else OUT/f"{ctx}-{warm}"
    np.savez_compressed(dest.with_suffix(".npz"),**traces)
    data = dict(ctx=ctx,warm=warm,amp=amp,rows=rows,edges=edges)
    if smoke:
        dest.with_suffix(".json").write_text(json.dumps(data))
    return data


def worker(q):
    ctx,warm = q
    with (OUT/f"{ctx}-{warm}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,ctx,str(warm)],stdout=log,stderr=log,check=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(c,w) for c in PANEL for w in WARMS]))
    else:
        ctx,warm = sys.argv[1:3]
        if len(sys.argv)>3:
            run(ctx,int(warm),True)
        else:
            with (OUT/f"{ctx}-{warm}.json").open("x") as f:
                json.dump(run(ctx,int(warm)),f,allow_nan=False)
