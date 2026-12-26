"""One isolated model configuration per process. No in-process global reuse."""
import inspect
import os
import sys
from .registry import DT, MORPHS, PORTS, TREE, digest, spec

for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np

sys.path.insert(0,str(TREE/"src"))


def plain(obj):
    if isinstance(obj,(np.ndarray,np.generic)):
        return obj.tolist()
    if isinstance(obj,(tuple,list)):
        return [plain(x) for x in obj]
    if isinstance(obj,dict):
        return {k:plain(v) for k,v in obj.items()}
    return obj


def schedule(cfg):
    if cfg != spec(cfg["model"],cfg["cells"],cfg["intervention"]):
        raise ValueError("inconsistent configuration")
    if len(cfg["cells"])==1:
        import conduct26
        i = MORPHS.index(cfg["cells"][0])
        return conduct26.protocol(i,"freelong",DT)[2]
    import network15 as net
    if net._CACHE:
        raise RuntimeError("circuit requires a fresh process")
    net.MORPHS = cfg["cells"].copy()
    net.TARGETS = {cfg["target_index"]}
    net.PHASE22 = True
    return net.protocol(cfg["seed"],cfg["scale"])


def describe(c):
    fields = ("ena","ek","eca","ina","ik","ica","cai","ica_Ca_HVA","ica_Ca_LVAst",
              "ik_SK_E2","ik_SK_effective","local_ca_SK_effective","ina_NaTa_t")
    ports = []
    for j,(name,s) in enumerate(zip(PORTS,c.segs,strict=True)):
        ports.append(dict(index=j,name=name,segment=str(s),current_clamp=True,
                          synapse="Exp2Syn" if j else None,
                          ion_fields=[k for k in fields if hasattr(s,k)]))
    if len({p["segment"] for p in ports})!=6 or float(c.count.thresh)!=-10:
        raise ValueError("physical port or detector mismatch")
    sections = c.orig.cell.all if c.kind=="reference" else c.sections
    return dict(ports=ports,kind=c.kind,segments=sum(s.nseg for s in sections),
                sk_sites=len(c.sk),detector_mV=float(c.count.thresh))


class Adapter:
    def __init__(self,cfg,identity):
        self.cfg = cfg
        self.inputs = schedule(cfg)
        self.run_id = digest([identity,cfg,plain(self.inputs)])
        self.k = -1
        self.started = False

    def snapshot(self):
        if self.k<0:
            raise RuntimeError("no observations")
        return dict(run_id=self.run_id,k=self.k,observation=digest(plain(self.observe())))

    def restore(self,recipe):
        if self.k!=-1 or recipe["run_id"]!=self.run_id or not 0<=recipe["k"]<=self.last:
            raise ValueError("restore requires a matching fresh configuration")
        self.initialize()
        while self.k<recipe["k"]:
            self.step()
        if self.snapshot()!=recipe:
            raise ValueError("prefix mismatch")


class Cell(Adapter):
    last = 248

    def initialize(self):
        import conduct26 as old
        if self.started:
            raise RuntimeError("already initialized")
        self.started = True
        i = MORPHS.index(self.cfg["cells"][0])
        c,m = old.config(i,self.cfg["model"],DT)
        self.c,self.h = c,old.h
        c.configure(m)
        old.apply(c,m.get("calibration",{}))
        c.set_params(old.ONES)
        c.set_sk(1.,m["alpha"],1.,c.kind!="reference")
        old.intervene(c,i,"sham",1.)
        _,area,bar,frac = old.shares(c,i)
        weights = area[:,None]*bar[:,None]*frac
        self.mass = weights[weights.sum(1)>1e-16].sum(0)*.01
        self.clock = self.h.Vector(np.arange(self.last+1,dtype=float))
        self.play = []
        for cl,u in zip(c.clamps,self.inputs.T,strict=True):
            cl.delay,cl.dur = 0.,1e9
            v = self.h.Vector(u.copy())
            v.play(cl._ref_amp,self.clock,1)
            self.play.append(v)
        self.volt = [self.h.Vector().record(s._ref_v,DT) for s in c.segs]
        self.current = [self.h.Vector().record(cl._ref_i,DT) for cl in c.clamps]
        self.res = None if c.kind=="reference" else old.SharedReservoir15(c,i)
        self.cursor = 0
        self.h.finitialize(-80.)
        self.metadata = describe(c)
        self.metadata["reservoir_shape"] = list(self.res.q.shape) if self.res else None

    def step(self):
        import conduct26 as old
        if self.k>=self.last:
            raise StopIteration
        self.k += 1
        self.h.continuerun(self.k+DT)
        if self.res:
            c = self.c
            start = self.cursor
            while self.cursor<len(c.spikes) and c.spikes[self.cursor]<self.k:
                self.cursor += 1
            nodes = np.array([[s.v,s.cai,s.ica_Ca_HVA,s.ica_Ca_LVAst] for s,_ in c.sk])
            _,g = self.res.step(nodes,self.cursor-start,self.inputs[self.k],np.zeros(4),old.ONES)
            for (s,_),x in zip(c.sk,g,strict=True):
                s.local_ca_SK_effective = float(x)

    def observe(self):
        return dict(t_ms=float(self.h.t),v_mV=[s.v for s in self.c.segs],
                    spikes=self.c.spikes.to_python(),cursor=self.cursor,
                    apical_cai=[s.cai for s in self.c.segs[2:]],
                    reservoir=self.res.q.copy() if self.res else None)

    def finish(self):
        if self.k!=self.last:
            raise RuntimeError("unfinished")
        def stack(vec):
            return np.column_stack([np.asarray(v)[:4961] for v in vec])
        volt = stack(self.volt)
        actual = stack(self.current)
        times = (np.arange(4961)-.5)*DT
        expected = np.column_stack([np.interp(times,np.arange(249),x) for x in self.inputs.T])
        np.testing.assert_allclose(actual,expected,atol=1e-8,rtol=0)
        for v in self.play:
            v.play_remove()
        return dict(soma=volt[:,0],ports=volt.astype("float32"),mass=self.mass,
                    spikes=np.array(self.c.spikes.to_python()))


class Circuit(Adapter):
    last = 820

    def initialize(self):
        import network15 as net
        if self.started:
            raise RuntimeError("already initialized")
        self.started = True
        # Suspend the pinned loop after each complete update. Keep all native
        # NetCons, buffers, eligibility and Python state alive in the generator.
        src = inspect.getsource(net.run)
        end = src.index("    wall=time.perf_counter()-wall0")
        hook = """        yield k, cells, y[k].copy(), caout[k].copy(), list(weights), \\
            [list(v) for v in srcs], [a for bucket in pending[k+1:] for a in bucket]
"""
        scope = dict(vars(net))
        exec(src[:end]+hook+src[end:],scope)
        self.generator = scope["run"](self.cfg["model"],self.cfg["seed"],"sham",True,self.cfg["scale"])

    def step(self):
        k,cells,v,ca,weights,events,pending = next(self.generator)
        if k!=self.k+1:
            raise ValueError("circuit clock")
        if k==0:
            self.metadata = [describe(c) for c in cells]
        self.k = k
        self.frame = dict(k=k,y=v,chemical=ca,weights=weights,source=events,pending=pending)

    def observe(self):
        return self.frame

    def finish(self):
        if self.k!=self.last:
            raise RuntimeError("unfinished")
        try:
            next(self.generator)
        except StopIteration as done:
            return done.value
        raise RuntimeError("extra circuit output")
