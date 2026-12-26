"""Native A3 conductance runner. One model and morphology per worker."""
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import ROOT, np
from a1 import windows
from a2 import baseline
from a3_design import DT, MODELS, CELLS, schedule, midpoints, parameters

OUT = ROOT/"a3"


def stimulus(old, r):
    i = r["cell"]-1
    if r["drive"] == "p25":
        import probe25
        return probe25.protocol(i,"free",DT)[2][:249].copy()
    u = old.protocol(i,"free",DT)[2]
    soma, dend, shift = parameters(r["cell"],r["drive"])
    u[:,0] *= soma
    u[:,1:] *= dend
    return np.roll(u,shift,axis=0)


def run(old, c, cfg, r):
    h = old.h
    ref = r["model"] == "reference"
    i = r["cell"]-1
    u = stimulus(old,r)
    c.configure(cfg)
    old.apply(c,cfg.get("calibration",{}))
    c.set_params(old.ONES)
    c.set_sk(1.,cfg["alpha"],1.,not ref)
    old.intervene(c,i,"sham",1.)
    seg,area,bar,frac = old.shares(c,i)
    target = frac[:,r["group"]]
    ids = np.flatnonzero((target>1e-14)&(bar>0))
    mass = float(np.sum(area*bar*target)*.01)
    if not mass>0:
        raise ValueError("empty source")
    tv = h.Vector(np.arange(len(u),dtype=float))
    plays = []
    for cc, col in zip(c.clamps,u.T,strict=True):
        cc.delay,cc.dur = 0.,1e9
        z = h.Vector(col.copy())
        z.play(cc._ref_amp,tv,1)
        plays.append(z)
    onset = r["onset"]
    manual = r["family"] in ("trigger","clock")
    blocked = bar*(1-r["dose"]*target)
    if onset is not None and not manual:
        times = h.Vector([0.,onset,onset+r["duration"],249.])
        for j in ids:
            z = h.Vector([bar[j],blocked[j],bar[j],bar[j]])
            z.play(seg[j]._ref_gNaTa_tbar_NaTa_t,times,0)
            plays.append(z)
    def record(ptr):
        return h.Vector().record(ptr,DT)
    currents = [record(x._ref_i) for x in c.clamps]
    gs = [record(seg[j]._ref_gNaTa_tbar_NaTa_t) for j in ids]
    sv = record(c.segs[0]._ref_v)
    res = None if ref else old.SharedReservoir15(c,i)
    h.finitialize(-80.)
    start = time.perf_counter()
    bi = 0
    tick = 0
    for k in range(len(u)):
        if manual:
            while tick < round(k/DT)+1:
                h.fadvance()
                tick += 1
                if onset is None and c.spikes.size() and 132 <= c.spikes[0] < 180:
                    onset = round(c.spikes[0]/DT)*DT+r["delay"]
                if onset is not None and tick in (round(onset/DT),round((onset+r["duration"])/DT)):
                    values = blocked if tick == round(onset/DT) else bar
                    for j in ids:
                        seg[j].gNaTa_tbar_NaTa_t = float(values[j])
        else:
            h.continuerun(k+DT if not ref else 248+DT)
        if ref and not manual:
            break
        if not ref:
            n = 0
            while bi<int(c.spikes.size()) and int(np.floor(c.spikes[bi]))+1<=k:
                n += 1
                bi += 1
            nodes = np.array([[s.v,s.cai,s.ica_Ca_HVA,s.ica_Ca_LVAst] for s,_ in c.sk])
            _,gate = res.step(nodes,n,u[k],np.zeros(4),old.ONES)
            for (s,_),value in zip(c.sk,gate,strict=True):
                s.local_ca_SK_effective = float(value)
    wall = time.perf_counter()-start
    size = 19841
    direct = np.zeros(size)
    for j,v in zip(ids,gs):
        direct += (bar[j]-np.asarray(v)[:size])*area[j]*.01
    result = dict(soma=np.asarray(sv)[:size].copy(), spikes=np.array(c.spikes.to_python()),
                  current=np.column_stack([np.asarray(x)[:size] for x in currents]),
                  removed=direct,knots=u,mass=mass)
    for v in plays:
        v.play_remove()
    for j in ids:
        seg[j].gNaTa_tbar_NaTa_t = float(bar[j])
    return result,onset,wall


def validate(r,x,onset,anchor):
    if any(not np.isfinite(v).all() for v in x.values()):
        raise ValueError("nonfinite")
    early,late = windows(x["spikes"])
    t = np.arange(19841)*DT
    v = x["soma"]
    crossing = t[1:][(v[:-1]<-10)&(v[1:]>=-10)]
    np.testing.assert_allclose(crossing,x["spikes"],atol=DT+1e-8,rtol=0)
    active = np.flatnonzero(abs(x["removed"])>1e-12)
    if onset is None:
        if len(active):
            raise ValueError("unexpected pulse")
    else:
        if (abs(t[active[0]]-onset)>2*DT+1e-8 or
            abs(t[active[-1]]-onset-r["duration"])>2*DT+1e-8 or np.any(np.diff(active)!=1)):
            raise ValueError("pulse edges")
        np.testing.assert_allclose(x["removed"][active],x["mass"]*r["dose"],atol=1e-8,rtol=0)
    if r["id"] != r["sham"]:
        with np.load(OUT/(r["sham"]+".npz")) as sham:
            np.testing.assert_array_equal(x["current"],sham["current"])
            before = t < (onset if onset is not None else 249)
            np.testing.assert_allclose(v[before],sham["soma"][before],rtol=0,atol=1e-8)
    if anchor:
        with np.load(baseline(r["model"],r["cell"],"cond" if onset else "sham")) as y:
            np.testing.assert_array_equal(x["spikes"], y["spikes"])
            np.testing.assert_allclose(v,y["soma"],rtol=0,atol=1e-8)
    return dict(spikes=x["spikes"].tolist(),initial=len(early),delayed=len(late),
                current_sha256=hashlib.sha256(x["current"].tobytes()).hexdigest(),
                peak_nA=x["current"].max(axis=0).tolist(),mass_uS=float(x["mass"]),
                effective=float(x["removed"].max()/x["mass"]),command_ms=onset,
                sampled_ms=t[active[[0,-1]]].tolist() if len(active) else [])


def worker(plan):
    import conduct26 as old
    jobs = json.loads(plan.read_text())
    c,cfg = old.config(jobs[0]["cell"]-1,jobs[0]["model"],DT)
    for r in jobs:
        path = OUT/(r["id"]+".npz")
        if path.exists():
            raise FileExistsError(path)
        x,onset,wall = run(old,c,cfg,r)
        old.save(path,x)
        result = validate(r,x,onset,plan.name.startswith("anchors"))
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(**r,**result,loop_s=wall)))
        tmp.replace(path.with_suffix(".json"))
        print(r["id"],result["initial"],flush=True)


def launch(path):
    with path.with_suffix(".log").open("x") as f:
        subprocess.run([sys.executable,__file__,str(path)],stdout=f,stderr=subprocess.STDOUT,check=True)


def batch(name,rows):
    plans = []
    for m in MODELS:
        for c in CELLS:
            group = [r for r in rows if r["model"]==m and r["cell"]==c]
            if not group:
                continue
            # Partition independent pulses only after shared shams exist.
            parts = 2 if m=="reference" and name in ("grid","mid") else 1
            for j in range(min(parts,len(group))):
                path = OUT/"plans"/f"{name}-{m}-{c}-{j}.json"
                path.write_text(json.dumps(group[j::parts]))
                plans.append(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(launch,plans))
    print(name,len(rows),"complete",flush=True)


def main():
    for name,sha in json.loads(Path("environment.json").read_text())["inputs"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:
            raise ValueError(name)
    stages = schedule()
    OUT.mkdir()
    (OUT/"plans").mkdir()
    (OUT/"scheduled.json").write_text(json.dumps(stages))
    batch("anchors",stages["anchors"])
    batch("grid",stages["grid"])
    counts = {(r["model"],r["cell"],r["onset"],r["dose"]):
              json.loads((OUT/(r["id"]+".json")).read_text())["initial"]
              for r in stages["anchors"]+stages["grid"] if r["family"]=="grid"}
    batch("mid",list(midpoints(counts)))
    for name in ("controls","screen","trigger"):
        batch(name,stages[name])


if __name__ == "__main__":
    if len(sys.argv)>1:
        worker(Path(sys.argv[1]))
    else:
        main()
