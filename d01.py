"""Frozen teacher, matched branches after a cue-free conditioning trial."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from p02 import ROOT, GAINS, schedule, circuit, sys, json, np
from ncc.registry import digest

OUT = ROOT/"E06-D01"
WARMS = (1200,2400)
CONTEXTS = ("isolated","relay1","relay2","relay3")
BRANCHES = ((0,"X",2),(0,"Y",3),(0,"none",0),
            (1,"none",0),(1,"Y",2),(1,"X",3))


def design(ctx):
    isolated = ctx=="isolated"
    spec = schedule(0 if isolated else int(ctx[-1])-1)
    return spec, list(range(3)) if isolated else spec["actions"]


def run(ctx,warm,smoke=False):
    import network15 as n
    h = n.h
    spec,actions = design(ctx)
    cells,keep = circuit(n,spec)
    if ctx=="isolated":
        for nc in keep[2::2]:
            nc.active(False)
            assert not nc.active()
        assert len(keep)==25
    pulses = []
    for i in actions:
        for t in (10,36,230,256):
            pulse = h.IClamp(cells[i].segs[0])
            pulse.delay,pulse.dur = warm+t,5
            pulses.append(pulse)
        for port in (2,3):
            cells[i].nc[port-1].weight[0] = .0065
    vectors = [h.Vector().record(c.segs[0]._ref_v) for c in cells]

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
        return v,spikes

    def initialize(amp):
        for pulse in pulses:
            pulse.amp = amp
        h.finitialize(-80)
        assert abs(h.dt-.05)<1e-10
        h.continuerun(warm)
        assert not any(len(c.spikes) for c in cells)

    initialize(GAINS[0])
    rest = checkpoint()
    rows = []
    for g,amp in enumerate(GAINS[:1] if smoke else GAINS):
        restore(rest)
        for pulse in pulses:
            pulse.amp = amp
        prefix,prior = trial(0,0,220)
        onset = checkpoint()
        records = []
        traces = {}
        for order,label,port in BRANCHES:
            restore(onset)
            v,spikes = trial(220,port,100)
            if port in traces:
                assert np.array_equal(v,traces[port])
                assert spikes==next(r["spikes"] for r in records if r["port"]==port)
            traces[port] = v
            records.append(dict(order=order,label=label,port=port,spikes=spikes))
        if g==0:
            initialize(amp)
            v,s = trial(0,0,220)
            assert np.array_equal(v,prefix) and s==prior and state()==onset[1]
            v,s = trial(220,2,100)
            assert np.array_equal(v,traces[2]) and s==records[0]["spikes"]
        if not smoke:
            np.savez_compressed(OUT/f"{ctx}-{warm}-{g}.npz",prefix=prefix,
                                **{f"port{k}":v for k,v in traces.items()})
        rows.append(dict(nA=amp,onset=digest(onset[1]),prior=prior,records=records))
    return dict(ctx=ctx,warm=warm,rest=rest[1],rows=rows)


def worker(q):
    ctx,warm = q
    with (OUT/f"{ctx}-{warm}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,ctx,str(warm)],stdout=log,stderr=log,check=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(c,w) for c in CONTEXTS for w in WARMS]))
    else:
        ctx,warm = sys.argv[1:3]
        if len(sys.argv)>3:
            run(ctx,int(warm),True)
        else:
            with (OUT/f"{ctx}-{warm}.json").open("x") as f:
                json.dump(run(ctx,int(warm)),f,allow_nan=False)
