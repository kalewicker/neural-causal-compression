"""Autonomous D08 circuit. Only schedule and historical model inputs enter workers."""
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
import d03
from d03 import ROOT, np, json, sys

MODELS = ("native","static","soma","two")
OUT = ROOT/"E06-D08"
PUBLIC = ROOT.parent/"results/e06/d08.json"
SCHEDULE = PUBLIC.with_name("d08_schedule.json")
SCALARS = dict(native=574,static=0,soma=1,two=2)


class Field:
    def __init__(self,h,refs):
        self.vec = h.Vector(len(refs))
        self.ptr = h.PtrVector(len(refs))
        for i,ref in enumerate(refs):
            self.ptr.pset(i,ref)
        self.values = self.vec.as_numpy()

    def get(self):
        self.ptr.gather(self.vec)
        return self.values

    def put(self,x):
        self.values[:] = x
        self.ptr.scatter(self.vec)


class Model:
    def __init__(self,name,smoke):
        self.name = name
        self.smoke = smoke
        self.pool_seconds = 0.
        self.cue = [0,8,16]

    def install(self,c,h):
        self.h = h
        self.s = c.segs[0]
        sites = [s for s,_ in c.sk]
        assert len(sites)==573
        assert all((s.CaDynamics_E2.decay,s.CaDynamics_E2.gamma,s.CaDynamics_E2.depth,
                    s.CaDynamics_E2.minCai)==(122.,.000509,.1,.0001) for s in sites)
        if self.name!="native":
            for sec in set(s.sec for s in sites):
                sec.uninsert("CaDynamics_E2")
        if self.name=="static":
            self.s.sec.uninsert("CaDynamics_E2")
        self.remaining = sum(hasattr(s,"CaDynamics_E2") for s in [self.s]+sites)
        assert self.remaining==SCALARS[self.name]-(self.name=="two")
        self.area = np.array([s.area() for s in sites])
        self.area /= self.area.sum()
        self.ca = Field(h,[s._ref_cai for s in sites])
        self.ica = Field(h,[s._ref_ica for s in sites])
        self.z = Field(h,[s.SK_E2._ref_z for s in sites])
        self.ik = Field(h,[s.SK_E2._ref_ik for s in sites])

    def initialize(self):
        if self.name in ("static","soma"):
            self.ca.put(.0001)
        if self.name=="static":
            self.s.cai = .0001
        assert np.ptp(self.ca.get())==0

    def advance(self,duration):
        h,s = self.h,self.s
        data = np.empty((duration*20,7))
        alpha = -np.expm1(-.05/122)
        beta = -np.expm1(-.05)
        factor = 1e4*.000509*122/(2*h.FARADAY*.1)
        two = self.name=="two"
        if two:
            pool = float(self.ca.get()[0])
            self.z.get()
        for row in data:
            h.fadvance()
            current = self.area@self.ica.get()
            if two:
                start = time.perf_counter()
                pool += alpha*(.0001-factor*current-pool)
                self.ca.put(pool)
                gates = self.z.values
                self.z.put(gates+beta*(1/(1+(.00043/pool)**4.8)-gates))
                self.pool_seconds += time.perf_counter()-start
            ca = self.ca.get()
            row[:] = s.cai,self.area@ca,s.SK_E2.ik,self.area@self.ik.get(),current,ca.min(),ca.max()
        assert np.isfinite(data).all() and (data[:,[0,5]]>0).all()
        if self.name!="native":
            np.testing.assert_array_equal(data[:,5],data[:,6])
        if two:
            expected = gates.copy()
            np.testing.assert_array_equal(self.z.get(),expected)
        assert ((self.z.get()>=0)&(self.z.get()<=1)).all()
        self.data = data

    def panel(self,rest,restore,switch,trial,pulses):
        rows = []
        arrays = {}
        schedule = json.loads(SCHEDULE.read_text())
        if self.smoke:
            schedule = [dict(amp=2.32,cue=[0,9,17])]
        elapsed = self.pool_seconds = 0.
        for i,spec in enumerate(schedule):
            self.cue = spec["cue"]
            for history in (1,0):
                restore(rest)
                for p in pulses:
                    p.amp = spec["amp"] if p.delay<rest[2]+200 else 2.4
                switch(history)
                key = f"{i}-{history}"
                arrays[key+"-start"] = self.ca.get().copy()
                start = time.perf_counter()
                v,prior = trial(0,0,220)
                prefix = self.data
                switch(True)
                u,events = trial(220,3,100)
                elapsed += time.perf_counter()-start
                arrays[key+"-signals"] = np.vstack([prefix,self.data])
                arrays[key+"-v"] = np.hstack((v,u))
                rows.append(dict(pair=i,H=history,prior=prior,decision=events))
        if not self.smoke:
            with (OUT/(self.name+".npz")).open("xb") as f:
                np.savez_compressed(f,**arrays)
            with (OUT/(self.name+".json")).open("x") as f:
                json.dump(dict(model=self.name,rows=rows,seconds=elapsed,pool=self.pool_seconds,
                               remaining=self.remaining,faraday=self.h.FARADAY),f,allow_nan=False)


def worker(name):
    with (OUT/(name+".log")).open("x") as log:
        subprocess.run([sys.executable,__file__,name],check=True,stdout=log,stderr=log)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,MODELS))
    else:
        smoke = len(sys.argv)>2
        d03.run("relay1",15 if smoke else 1200,live=Model(sys.argv[1],smoke))
