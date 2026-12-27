"""D11 checks using only the committed schedules and public counts."""
import json
import unittest

from report_d11 import PUBLIC, SCHEDULE, analyze, design, file_hash, summarize


def evidence(name):
    return json.loads(PUBLIC.with_name(name+".json").read_text())


class PreviousPort(unittest.TestCase):
    def test_single_exchange(self):
        jobs = evidence("d11_schedule")
        self.assertEqual(jobs,design())
        self.assertEqual([(j["block"],j["trial"]) for j in jobs],
                         [(b,n) for b in range(4) for n in range(2,17)])
        source = evidence("p03_schedule")
        for job in jobs:
            s = source[job["block"]]
            n = job["trial"]
            self.assertEqual(job["graph"],s["graph"])
            self.assertEqual(job["actions"],s["actions"])
            self.assertEqual(job["drive"],[(1.2,1.2,2.4)[i] for i in s["actions"]])
            self.assertEqual(job["times"],[t["times"] for t in s["trials"][:n]])
            ports = [s["ports"][t["cue"]] for t in s["trials"][:n]]
            ports[-2] = {2:3,3:2}[ports[-2]]
            self.assertEqual(job["ports"],ports)

    def test_orientation(self):
        # Silence lost after 2 -> 3 exchange, gained in the reverse direction.
        silent = [[1,1],[0,0]]
        active = [[1,1],[2,1]]
        rows = [dict(ports=[2,2],original=silent,exchanged=active),
                dict(ports=[3,2],original=active,exchanged=silent)]
        d = summarize(rows)
        self.assertEqual((d["lost"],d["gained"]),(1,1))
        self.assertEqual((d["silence_2_minus_3"],d["margin_2_minus_3"]),(2,-2))
        self.assertEqual((d["silence_changed_same_counts"],d["margin_changed_same_counts"]),(2,2))

    def test_counts(self):
        d = evidence("d11")
        self.assertEqual(d["schedule_sha256"],file_hash(SCHEDULE))
        self.assertEqual(d["simulated_trials"],540)
        rows = d["rows"]
        self.assertEqual(d["summary"],analyze(rows))
        with self.assertRaises(AssertionError):
            analyze(rows[:-1])
        with self.assertRaises(AssertionError):
            analyze(rows[:-1]+[rows[0]])
        pairs = {(r["block"],*r["ports"]):r["counts"] for r in evidence("d10")["rows"]}
        frozen = [r for r in evidence("p03")["blocks"] if r["arm"]=="frozen"]
        for block in frozen:
            b = block["block"]
            part = [r for r in rows if r["graph"]==block["graph"]]
            p,c = part[0]["ports"]
            self.assertEqual(part[0]["original"],pairs[b,p,c])
            self.assertEqual(part[0]["exchanged"],pairs[b,5-p,c])
            for left,right in zip(part,part[1:]):
                self.assertEqual(left["original"][1],right["original"][0])
            counts = [part[0]["original"][0]]+[r["original"][1] for r in part]
            self.assertEqual(list(map(sum,zip(*counts))),block["spikes"])
            for transition,expected in block["exploratory_transitions"].items():
                if transition.startswith("start"):
                    continue
                subset = [r for r in part if "->".join(map(str,r["ports"]))==transition]
                self.assertEqual(len(subset),expected["n"])
                self.assertEqual(sum(sum(r["original"][1])==0 for r in subset),expected["silent"])
        for k,s in d["summary"].items():
            self.assertEqual(sum(s[f] for f in ("gained","lost","retained","active_both")),s["n"],k)

    def test_direction_and_previous_activity(self):
        rows = evidence("d11")["rows"]
        def margin(pair):
            return pair[0]-pair[1]

        flips = equal_margin = equal_counts = 0
        for r in rows:
            two,three = r["original"],r["exchanged"]
            if r["ports"][0]==3:
                two,three = three,two
            same = margin(two[0])==margin(three[0])
            equal_margin += same
            equal_counts += two[0]==three[0]
            if bool(sum(two[1]))!=bool(sum(three[1])):
                self.assertEqual(two[1],[0,0])
                self.assertGreater(sum(two[0]),sum(three[0]))
                flips += 1
        self.assertEqual((flips,equal_margin,equal_counts),(18,36,26))
        matches = [r for r in rows if margin(r["original"][0])==margin(r["exchanged"][0])]
        s = summarize(matches)
        self.assertEqual((s["lost"]+s["gained"],s["margin_changed"]),(10,3))
