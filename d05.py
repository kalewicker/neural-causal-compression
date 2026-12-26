"""D05. Fixed calcium reconstructions and paired D03 teacher replays."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys

from d04 import (ROOT, H, WARMS, inventory, snapshot, d03, digest, file_hash,
                 OUT as PREVIOUS, PUBLIC as PARENT, np, json)

OUT = ROOT/"E06-D05"
PUBLIC = PARENT.with_name("d05.json")
POOLS = ("global", "anatomy", "bands", "shuffled", "sections")
DECODERS = POOLS + ("landmarks",)
MASKS = ("soma", "apical", "near", "far", "five", "random5")
SHIFTS = ("shift_global", "shift_bands")
CONTROLS = ("untouched", "sham", "full")
ARMS = CONTROLS + tuple(f"{d}_{mode}" for d in DECODERS for mode in ("self","cross")) + MASKS + SHIFTS


def geometry(cell,refs):
    from neuron import h
    segs = [seg for seg,key in refs]
    landmarks = [cell.segs[i] for i in (0,2,3,4,5)]
    nodes = [s.node_index() for s in segs]
    assert len(set(nodes))==len(nodes)==574
    assert all(seg.CaDynamics_E2.depth==.1 for seg in segs)
    sections = {}
    return dict(area=[s.area() for s in segs],
                section=[sections.setdefault(s.sec.name(),len(sections)) for s in segs],
                distance=[[h.distance(s,a) for a in landmarks] for s in segs],
                anchors=[nodes.index(a.node_index()) for a in landmarks])


def maps(geo):
    a = np.asarray(geo["area"])
    dist = np.asarray(geo["distance"])
    anchors = np.asarray(geo["anchors"])
    assert a.shape==(574,) and (a>0).all() and np.isfinite(a).all()
    assert dist.shape==(574,5) and (dist>=0).all() and (dist<1e6).all()
    assert np.array_equal(dist[anchors,np.arange(5)],np.zeros(5))
    nearest = dist.argmin(axis=1)
    assert np.array_equal(nearest[anchors],np.arange(5))
    soma = np.arange(len(a))==anchors[0]
    bands = np.where(soma,0,1+np.digitize(dist[:,0],[400,800]))
    groups = dict(global_=np.zeros(len(a),int),anatomy=(~soma).astype(int),bands=bands,
                  shuffled=np.random.default_rng(60501).permutation(bands),
                  sections=np.asarray(geo["section"]))
    groups["global"] = groups.pop("global_")
    assert [len(np.unique(groups[k])) for k in POOLS]==[1,2,4,4,134]
    random = np.random.default_rng(60502).permutation(len(a))[:5]
    masks = dict(soma=soma,apical=~soma,near=bands<2,far=bands>=2,
                 five=np.isin(np.arange(len(a)),anchors),
                 random5=np.isin(np.arange(len(a)),random))
    return a,groups,masks,anchors[nearest]


def pooled(values,labels,area):
    return (np.bincount(labels,weights=values*area)/np.bincount(labels,weights=area))[labels]


def reconstruct(arm,own,other,layout):
    area,groups,masks,lookup = layout
    if arm in ("sham","untouched"):
        out = own.copy()
    elif arm=="full":
        out = other.copy()
    elif arm in MASKS:
        out = np.where(masks[arm],other,own)
    elif arm in SHIFTS:
        labels = groups[arm.split("_")[1]]
        out = own + (pooled(other,labels,area)-pooled(own,labels,area))
    else:
        name,mode = arm.split("_")
        assert name in DECODERS and mode in ("self","cross")
        source = own if mode=="self" else other
        out = source[lookup] if name=="landmarks" else pooled(source,groups[name],area)
    if not (np.isfinite(out).all() and (out>0).all()):
        raise ValueError("invalid calcium")
    return out


def read_parent(path,manifest):
    if file_hash(path)!=manifest["hashes"][path.name]:
        raise ValueError("changed parent "+path.name)


def run(warm,donor):
    import network15  # Load native mechanisms before binding the morphology.
    stem = f"relay1-{warm}"
    tag = f"{warm}-{donor}"
    ref = json.loads(PARENT.read_text())
    assert ref["parent"]==file_hash(PARENT.with_name("d03.json"))
    old = d03.OUT/(stem+".json")
    read_parent(old,json.loads(PARENT.with_name("d03.json").read_text()))
    doc = json.loads(old.read_text())
    source = doc["rows"][donor]["branches"]["live3"]
    paths = [PREVIOUS/f"{phase}-{tag}.npz" for phase in range(2)]
    for path in paths:
        read_parent(path,ref)

    def branches(cells,points,rows,traces,restore,switch,trial,incoming):
        assert incoming==doc["edges"]
        groups = inventory(cells[2])
        geo = geometry(cells[2],groups["C"])
        layout = maps(geo)
        states = {}
        for h in H:
            restore(points[h])
            states[h] = snapshot(groups)
            assert digest(states[h])==ref["states"][str(warm)][h]
            assert rows[h]["prior"]==doc["rows"][h]["prior"]
        records = {}
        with np.load(paths[0]) as native,np.load(paths[1]) as transfer:
            for h in H:
                np.testing.assert_array_equal(traces["h"+h],native["h"+h])
                own = np.array(states[h]["C"])
                other = np.array(states["0" if h=="1" else "1"]["C"])
                baseline = native[h+"untouched"]
                for arm in ARMS:
                    key = h+"_"+arm
                    restore(points[h])
                    switch(True,"EI"+donor)
                    assert snapshot(groups)==states[h]
                    ca = reconstruct(arm,own,other,layout)
                    if arm!="untouched":
                        for (obj,attr),v in zip(groups["C"],ca,strict=True):
                            setattr(obj,attr,float(v))
                    before = snapshot(groups)
                    assert before==dict(states[h],C=ca.tolist())
                    trace,events = trial(220,3,100,"EI"+donor,source)
                    snapshot(groups)
                    np.testing.assert_array_equal(trace[3:,1:],baseline[3:,1:])
                    if arm in CONTROLS:
                        expected = transfer[h+"C"] if arm=="full" else baseline
                        np.testing.assert_array_equal(trace[:3],expected[:3])
                    traces[key] = trace
                    traces["write_"+key] = np.array(before["C"])
                    records[key] = events
        with (OUT/(tag+".npz")).open("xb") as f:
            np.savez_compressed(f,**traces)
        data = dict(warm=warm,donor=donor,geometry=geo,records=records)
        with (OUT/(tag+".json")).open("x") as f:
            json.dump(data,f,allow_nan=False)
    d03.run("relay1",warm,branch_panel=branches)


def worker(job):
    warm,donor = job
    with (OUT/f"{warm}-{donor}.log").open("x") as log:
        subprocess.run([sys.executable,__file__,str(warm),donor],check=True,stdout=log,stderr=log)


if __name__=="__main__":
    if len(sys.argv)==1:
        OUT.mkdir()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker,[(w,d) for w in WARMS for d in H]))
    else:
        run(int(sys.argv[1]),sys.argv[2])
