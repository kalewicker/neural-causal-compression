"""D06 private native SK input intervention and dose recording."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys

from build_d06 import MODEL, ORIGINAL, instrument
from d05 import (ROOT, H, WARMS, d03, inventory, snapshot, digest, read_parent,
                 OUT as PRIOR, PUBLIC as PARENT, np, json, file_hash)

OUT = ROOT/"E06-D06"
PUBLIC = PARENT.with_name("d06.json")
# Actual starting calcium from opposite history, SK start from opposite, block
ARMS = {
    "native": (False,False,None),
    "sham": (False,False,None),
    "calcium": (True,True,None),
    "read": (False,True,None),
    "bypass": (True,False,None),
    "soma_off": (False,False,"soma"),
    "soma_off_ca": (True,True,"soma"),
    "apical_off": (False,False,"apical"),
    "apical_off_ca": (True,True,"apical"),
}
SIGNALS = ("cai","ica","ek","read","clock","z","ik","apical_ik")


def validate_signal(v,signals,params,actual,start,blocked,window=(0,100)):
    """Independent cnexp step checks. Voltage and reversal use pre-step samples."""
    assert signals.shape==(len(SIGNALS),2001) and np.isfinite(signals).all(), signals.shape
    c,ica,ek,read,clock,z,ik,apical = signals
    assert c[0]==actual and (c>0).all() and (read[1:]>1e-7).all()
    np.testing.assert_allclose(np.diff(clock[1:]),.05,atol=1e-8,rtol=0)
    assert abs(clock[1]-params["onset"]-.05)<1e-7
    tau = params["decay"]
    alpha = -np.expm1(-.05/tau)
    equilibrium = params["floor"]-1e4*ica[1:]*params["gamma"]*tau/(2*params["faraday"]*params["depth"])
    for initial,values in ((actual,c),(start,read)):
        x = initial
        expected = []
        for target in equilibrium:
            x += alpha*(target-x)
            expected.append(x)
        if values is read:
            lo,hi = window
            ticks = np.arange(2000)
            expected = np.where((ticks>=20*lo)&(ticks<20*hi),expected,c[1:])
        np.testing.assert_allclose(values[1:],expected,rtol=0,atol=1e-12)
    z_inf = 1/(1+(.00043/read[1:])**4.8)
    np.testing.assert_allclose(z[1:],z[:-1]-np.expm1(-.05)*(z_inf-z[:-1]),rtol=0,atol=1e-10)
    g = 0. if blocked=="soma" else params["gbar"]
    np.testing.assert_allclose(ik[1:],g*z[:-1]*(v[:-1]-ek[:-1]),rtol=0,atol=1e-10)
    if blocked=="apical":
        assert np.max(abs(apical[1:]))==0
    else:
        assert np.max(abs(apical[1:]))>0


def run(warm,donor,smoke=False,windows=None,destination=OUT):
    arms = ARMS if windows is None else {
        k:(False,k!="native",None) for k in windows}
    import reference
    reference.MODEL = MODEL
    from neuron import h
    assert (MODEL/"mod/SK_E2.mod").read_text()==instrument((ORIGINAL/"mod/SK_E2.mod").read_text())
    w = 1200 if smoke else warm
    tag = f"{w}-{donor}"
    parent = json.loads(PARENT.read_text())
    for ext in (".npz",".json"):
        read_parent(PRIOR/(tag+ext),parent)
    path = d03.OUT/f"relay1-{w}.json"
    read_parent(path,json.loads(PARENT.with_name("d03.json").read_text()))
    doc = json.loads(path.read_text())
    donor_events = doc["rows"][donor]["branches"]["live3"]

    sensors = []
    def observe(cells):
        s = cells[2].segs[0]
        sensors.extend([h.Vector().record(ref) for ref in (
            s._ref_cai,s._ref_ica,s._ref_ek,s.SK_E2._ref_d06_read,s.SK_E2._ref_d06_clock,
            s.SK_E2._ref_z,s.SK_E2._ref_ik,cells[2].segs[3].SK_E2._ref_ik)])

    def branches(cells,points,rows,traces,restore,switch,trial,incoming):
        assert incoming==doc["edges"]
        cell = cells[2]
        groups = inventory(cell)
        s = cell.segs[0]
        segments = [s]+[seg for seg,_ in cell.sk]
        assert len(segments)==574 and len({seg.node_index() for seg in segments})==574
        bars = np.array([seg.SK_E2.gSK_E2bar for seg in segments])
        assert (bars>0).all()
        idx, = [i for i,(seg,_) in enumerate(groups["C"]) if seg.node_index()==s.node_index()]
        dyn = s.CaDynamics_E2
        assert dyn.decay==460.
        params = dict(decay=dyn.decay,gamma=dyn.gamma,depth=dyn.depth,floor=dyn.minCai,
                      faraday=h.FARADAY,gbar=bars[0],onset=warm+220,soma_index=idx)
        states = {}
        for r in H:
            restore(points[r])
            states[r] = snapshot(groups)
        records = {}
        traces["density"] = bars
        with np.load(PRIOR/(tag+".npz")) as old:
            for r in H:
                if not smoke:
                    np.testing.assert_array_equal(traces["h"+r],old["h"+r])
                own = states[r]["C"][idx]
                other = states["0" if r=="1" else "1"]["C"][idx]
                for arm,(change_ca,change_read,block) in arms.items():
                    restore(points[r])
                    switch(True,"EI"+donor)
                    assert snapshot(groups)==states[r]
                    expected = bars.copy()
                    if block=="soma":
                        expected[0] = 0.
                    if block=="apical":
                        expected[1:] = 0.
                    for seg,value in zip(segments,expected,strict=True):
                        seg.SK_E2.gSK_E2bar = value
                    actual,start = (other if change_ca else own),(other if change_read else own)
                    if arm!="native":
                        s.cai = actual
                    sk = s.SK_E2
                    sk.d06_offset = start-actual
                    sk.d06_start = h.t
                    sk.d06_decay = dyn.decay
                    edited = states[r]["C"].copy()
                    edited[idx] = actual
                    assert snapshot(groups)==dict(states[r],C=edited)
                    assert all(seg.SK_E2.d06_offset==0 for seg in segments[1:])
                    def dose():
                        return np.array([seg.SK_E2.gSK_E2bar for seg in segments])
                    key = r+"_"+arm
                    traces["dose_"+key] = dose()
                    np.testing.assert_array_equal(traces["dose_"+key],expected)
                    window = (0,100) if windows is None else windows[arm]
                    lo,hi = window
                    changes = []
                    if lo:
                        sk.d06_offset = 0.
                        changes.append((lo,lambda: setattr(sk,"d06_offset",start-actual)))
                    if 0<hi<100:
                        changes.append((hi,lambda: setattr(sk,"d06_offset",0.)))
                    trace,events = trial(220,3,100,"EI"+donor,donor_events,changes)
                    snapshot(groups)
                    np.testing.assert_array_equal(dose(),expected)
                    signals = np.array([vec.to_python() for vec in sensors])
                    validate_signal(trace[2],signals,params,actual,start,block,window)
                    if not smoke:
                        np.testing.assert_array_equal(trace[3:,1:],old[r+"_untouched"][3:,1:])
                        if arm in ("native","sham","calcium"):
                            baseline = r+("_soma" if arm=="calcium" else "_untouched")
                            np.testing.assert_array_equal(trace[:3],old[baseline][:3])
                    if arm=="sham":
                        np.testing.assert_array_equal(trace[:3],traces[r+"_native"][:3])
                    traces[key] = trace
                    traces["signal_"+key] = signals
                    records[key] = events
        data = dict(warm=warm,donor=donor,params=params,records=records,
                    states={r:digest(state) for r,state in states.items()})
        if not smoke:
            with (destination/(tag+".npz")).open("xb") as f:
                np.savez_compressed(f,**traces)
            with (destination/(tag+".json")).open("x") as f:
                json.dump(data,f,allow_nan=False)
    d03.run("relay1",warm,branch_panel=branches,observe=observe)


def worker(job):
    warm,donor = job
    with (OUT/f"{warm}-{donor}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,str(warm),donor],check=True,stdout=log,stderr=log)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(w,d) for w in WARMS for d in H]))
    elif sys.argv[1]=="smoke":
        run(15,"1",True)
    else:
        run(int(sys.argv[1]),sys.argv[2])
