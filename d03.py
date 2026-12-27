"""D03 native replay. Each graph and warmup in a separate interpreter."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
from d01 import ROOT, sys, json, np, design, circuit, WARMS, digest

OUT = ROOT/"E06-D03"
PANEL = {"relay1":2.4,"relay2":2.4}


PORTS = (0,2,3)
ARMS = ("live","cut","E1","E0","EI1","EI0")


def source(events,edge):
    return events["spikes"][edge["src"]] if "site" in edge else events["inhib"]


def run(ctx,warm,smoke=False,branch_panel=None,observe=None,live=None):
    import network15 as n
    h = n.h
    spec,actions = design(ctx)
    if hasattr(live,"graph"):
        spec = dict(spec,graph=live.graph)
    cells,keep = circuit(n,spec)
    if live is not None:
        live.install(cells[2],h)
    wires = keep[2::2]
    rec = wires[3:9]
    syns = keep[7:19:2]
    native = [nc.weight[0] for nc in wires]
    edges = n.protocol(spec["graph"],1.3)[3]
    assert len(wires)==12 and len(rec)==len(edges)==6
    for edge,nc,syn in zip(edges,rec,syns):
        assert nc.weight[0]==edge["w"] and nc.delay==edge["delay"]
        assert (syn.tau1,syn.tau2,syn.e)==(.5,6.,0.)

    inhibitory = n.protocol(spec["graph"],1.3)[4]
    indices = [i for i,e in enumerate(edges+inhibitory) if e["dst"]==2]
    assert len(indices)==3 and indices[-1]==8
    incoming = [(edges+inhibitory)[i] for i in indices]
    targets = [keep[7+2*i] for i in indices]
    replay = [h.NetCon(None,s) for s in targets]
    for nc,e,i in zip(replay,incoming,indices):
        nc.weight[0] = e["w"]
        assert wires[3+i].delay==e["delay"] and native[3+i]==e["w"]
    monitor = h.NetCon(keep[0],None)
    times = h.Vector()
    monitor.record(times)

    def switch(enabled,arm="live",scale=1.):
        expected = native.copy()
        expected[3:9] = [w*scale for w in native[3:9]]
        if not enabled:
            expected[3:9] = [0.]*6
        if arm!="live":
            for i in indices[:3 if arm.startswith("EI") else 2]:
                expected[3+i] = 0.
        for nc,w in zip(wires[3:],expected[3:]):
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
    if hasattr(live,"monitor"):
        live.monitor(pulses,edges)
    vectors = [h.Vector().record(c.segs[0]._ref_v) for c in cells]

    conductance = [h.Vector().record(s._ref_g) for s in targets]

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

    def trial(offset,port,duration,arm="live",donor=None,boundaries=()):
        start = warm+offset
        assert abs(h.t-start)<1e-5
        for c in cells:
            c.spikes.resize(0)
        times.resize(0)
        h.frecord_init()
        if donor is not None:
            for j,(nc,e) in enumerate(zip(replay,incoming)):
                if j==2 and not arm.startswith("EI"):
                    continue
                assert nc.weight[0]==e["w"]
                for t in source(donor,e):
                    arrival = t+e["delay"]
                    if arrival<duration:
                        nc.event(start+arrival)
        cue = [0,8,16] if live is None else live.cue
        for i in actions:
            for site in (2,3):
                nc = cells[i].nc[site-1]
                assert nc.weight[0]==.0065
                for t in ([*cue,52] if site==port else [52]):
                    nc.event(start+t)
        for ms,change in boundaries:
            h.continuerun(start+ms)
            assert abs(h.t-start-ms)<1e-6
            change()
        if live is None:
            h.continuerun(start+duration)
        else:
            live.advance(duration)
        v = np.array([vec.to_python() for vec in vectors])
        assert v.shape==(3,20*duration+1) and np.isfinite(v).all()
        spikes = [[round(t-start,6) for t in c.spikes if 0<=round(t-start,6)<duration] for c in cells]
        for trace,events in zip(v,spikes):
            crossings = (np.flatnonzero((trace[:-1]<-10)&(trace[1:]>=-10))+1)/20
            np.testing.assert_allclose(crossings[crossings<duration],events,atol=1e-6)
        assert np.isfinite(state()).all()
        g = np.array([vec.to_python() for vec in conductance])
        assert g.shape==(3,20*duration+1) and np.isfinite(g).all()
        inhib = [round(t-start,6) for t in times if 0<=round(t-start,6)<duration]
        return np.vstack((v,g)),dict(spikes=spikes,inhib=inhib)

    def initialize(amp):
        for pulse in pulses:
            pulse.amp = amp
        h.finitialize(-80)
        assert abs(h.dt-.05)<1e-10
        if live is None:
            h.continuerun(warm)
        else:
            live.initialize()
            live.advance(warm)
        assert not any(len(c.spikes) for c in cells)

    amp = PANEL[ctx]
    if observe is not None:
        observe(cells)
    initialize(amp)
    rest = checkpoint()
    if live is not None:
        return live.panel(rest,restore,switch,trial,pulses)
    rows,traces,points = {},{},{}
    for history in ("1","0"):
        restore(rest)
        switch(int(history))
        trace,prior = trial(0,0,220)
        assert all(t+5<220 for train in prior["spikes"]+[prior["inhib"]] for t in train)
        traces["h"+history] = trace
        points[history] = checkpoint()
        rows[history] = dict(onset=digest(points[history][1]),prior=prior,branches={})
    if branch_panel is not None:
        return branch_panel(cells,points,rows,traces,restore,switch,trial,incoming)
    for arm in ARMS:
        for history in ("1","0"):
            for port in PORTS:
                restore(points[history])
                switch(True,arm)
                donor = rows[arm[-1]]["branches"][f"live{port}"] if arm.startswith("E") else None
                trace,events = trial(220,port,100,arm,donor)
                key = f"{arm}{port}"
                rows[history]["branches"][key] = events
                traces[history+key] = trace
    dest = (ROOT/"d03-smoke") if smoke else OUT/f"{ctx}-{warm}"
    np.savez_compressed(dest.with_suffix(".npz"),**traces)
    data = dict(ctx=ctx,warm=warm,amp=amp,rows=rows,edges=incoming)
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
