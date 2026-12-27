"""Audit D10 native records and compute paired contrasts from counts."""
from d10 import OUT, SCHEDULE, JOBS, ROOT, design, json, schedule
from ncc.registry import file_hash

PUBLIC = SCHEDULE.with_name("d10.json")


def contrasts(rows):
    counts = {(r["block"],*r["ports"]):r["counts"][1] for r in rows}
    assert len(rows)==len(counts)==16 and set(counts)==set(JOBS)
    result = []
    for b in range(4):
        entry = dict(graph=schedule(b)["graph"])
        for name,measure in (("silence",lambda x:int(sum(x)==0)),
                             ("margin",lambda x:x[0]-x[1])):
            def value(p,c):
                return measure(counts[b,p,c])
            previous = [value(2,c)-value(3,c) for c in (2,3)]
            current = [value(p,2)-value(p,3) for p in (2,3)]
            entry[name] = dict(previous=previous,current=current,
                               interaction=previous[0]-previous[1])
        result.append(entry)
    return result


def prefix(data,end):
    return [[s for s in train if round(s,6)<end] for train in data["spikes"]]


def check(data,job):
    length = len(job["ports"])
    assert data["job"]==job and len(data["states"])==length
    assert data["states"][0] and all(len(state)==len(data["states"][0]) for state in data["states"])
    assert len(data["spikes"])==3
    for train in data["spikes"]:
        assert train==sorted(train) and all(0<=s<=1200+220*length for s in train)
    expected,counts = [],[]
    for t,start in enumerate(range(1200,1200+220*length,220)):
        for i in job["actions"]:
            expected.extend([start+52,i,p,.0065] for p in (2,3))
            expected.extend([start+k,i,job["ports"][t],.0065] for k in job["times"][t])
        counts.append([sum(start<=round(s,6)<start+100 for s in data["spikes"][i])
                       for i in job["actions"]])
    assert sorted(expected)==sorted(data["events"]) and counts==data["counts"]


def report():
    assert design()==json.loads(SCHEDULE.read_text())
    assert {p.name for p in OUT.glob("*.json")}=={f"{i}.json" for i in range(16)}
    records, rows = {}, []
    for i,job in enumerate(design()):
        path = OUT/f"{i}.json"
        data = json.loads(path.read_text())
        check(data,job)
        records[JOBS[i]] = data
        rows.append(dict(block=job["block"],ports=job["ports"],counts=data["counts"],
                         sha256=file_hash(path)))
    p03 = json.loads(PUBLIC.with_name("p03.json").read_text())
    for b in range(4):
        spec = schedule(b)
        path = ROOT/"E06-P03"/f"{b}-frozen.json"
        assert file_hash(path)==p03["hashes"][path.name]
        original = json.loads(path.read_text())
        ports = [spec["ports"][t["cue"]] for t in spec["trials"][:2]]
        paired = records[b,*ports]
        assert paired["counts"]==[r["counts"] for r in original["rows"][:2]]
        assert prefix(paired,1640)==prefix(original,1640)
        rest = paired["states"][0]
        assert [x[1] for x in rest]==[v for cell in original["rest"] for v in cell]
        for p in (2,3):
            left,right = (records[b,p,c] for c in (2,3))
            assert left["states"][0]==right["states"][0]==rest
            assert left["states"][1]==right["states"][1]
            assert prefix(left,1420)==prefix(right,1420)
    return dict(version="E06-D10",schedule_sha256=file_hash(SCHEDULE),
                matched_prefixes=8,p03_replays=4,rows=rows,contrasts=contrasts(rows))


if __name__=="__main__":
    result = report()
    with PUBLIC.open("w") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
