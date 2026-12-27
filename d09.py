"""D09 live stress panel. All calcium updates inherited from D08."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from d08 import Model, ROOT, np, json, sys, d03

OUT = ROOT/"E06-D09"
PUBLIC = ROOT.parent/"results/e06/d09.json"
SCHEDULE = PUBLIC.with_name("d09_schedule.json")
GRID = json.loads(SCHEDULE.read_text())
MODELS = ("native","soma","two")


class Stress(Model):
    def monitor(self,pulses,edges):
        self.currents = [self.h.Vector().record(p._ref_i) for p in pulses]
        self.edges = edges

    def panel(self,rest,restore,switch,trial,pulses):
        records,arrays = [],{}
        grid = GRID["conditions"] if not self.smoke else [["test",120,2,.8]]
        for name,length,n,scale in grid:
            for history in (1,0):
                restore(rest)
                key = f"{name}-{history}"
                arrays[key] = self.ca.get().copy()
                signals,events = [],[]
                for b in range(n+1):
                    decision = b==n
                    switch(history or decision,scale=scale)
                    offset = b*length
                    duration = 100 if decision else length
                    for j,p in enumerate(pulses):
                        p.delay = 1200+offset+(10,36,62,10000)[j%4]
                        p.amp = 2.4 if j%4<2+decision else 0.
                    v,ev = trial(offset,3 if decision else 0,duration)
                    currents = np.array([s.to_python() for s in self.currents])
                    arrays[f"{key}-{b}"] = np.vstack((v,currents))
                    signals.append(self.data)
                    events.append(ev)
                arrays[key+"-signals"] = np.vstack(signals)
                records.append(dict(key=key,events=events))
        dest = ROOT/"d09-smoke" if self.smoke else OUT/f"{self.graph}-{self.name}"
        with dest.with_suffix(".npz").open("xb") as f:
            np.savez_compressed(f,**arrays)
        with dest.with_suffix(".json").open("x") as f:
            json.dump(dict(graph=self.graph,model=self.name,edges=self.edges,records=records,
                           faraday=self.h.FARADAY),f,allow_nan=False)


def worker(job):
    graph,name = job
    with (OUT/f"{graph}-{name}.log").open("x") as f:
        subprocess.run([sys.executable,__file__,str(graph),name],stdout=f,stderr=f,check=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(worker,[(g,m) for g in GRID["graphs"] for m in MODELS]))
    else:
        model = Stress(sys.argv[2],len(sys.argv)>3)
        model.graph = int(sys.argv[1])
        d03.run("relay1",1200,live=model)
