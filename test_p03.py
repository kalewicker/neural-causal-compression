"""Public schedule, phase probabilities and decision checks for P03."""
from collections import Counter
import math
import unittest

from report_p03 import (ARMS, JOBS, PUBLIC, SCHEDULE, file_hash, json, schedule,
                        scripted, summarize)


class PhysicalDrive(unittest.TestCase):
    def test_schedule(self):
        panel = json.loads(SCHEDULE.read_text())
        self.assertEqual(panel,[schedule(b) for b in range(4)])
        self.assertEqual([s["graph"] for s in panel],list(range(60301,60305)))
        for b,s in enumerate(panel):
            self.assertEqual(set(s["actions"]),set(range(3))-{b%3})
            for i in (0,8):
                phase = s["trials"][i:i+8]
                self.assertEqual(Counter((r["cue"],r["sign"]) for r in phase),
                                 {(c,k):2 for c in range(2) for k in (-1,1)})
                for r in phase:
                    self.assertEqual(r["cue"] ^ r["target"],b//2 ^ (i//8))
        for i in range(16):
            trials = [s["trials"][i] for s in panel]
            self.assertEqual(len({(t["cue"],t["target"]) for t in trials}),4)
            self.assertEqual(Counter(s["ports"][t["cue"]] for s,t in zip(panel,trials)),
                             {2:2,3:2})

    def test_evidence(self):
        d = json.loads(PUBLIC.read_text())
        self.assertEqual(d["schedule_sha256"],file_hash(SCHEDULE))
        self.assertEqual(set(d["hashes"]),{f"{b}-{a}.json" for b,a in JOBS})
        self.assertEqual(d["decisions"],262)
        self.assertEqual(d["scripted"],scripted())
        for r in d["blocks"]:
            self.assertIn(r["arm"],ARMS)
            self.assertEqual(len(r["target_margins"]),2)
            for j,margins in enumerate(r["target_margins"]):
                self.assertEqual(len(margins),4)
                self.assertAlmostEqual(r["scores"][j],sum(1/(1+math.exp(-m)) for m in margins)/4)
        self.assertEqual([p["block"] for p in d["probes"]],list(range(4)))
        for key,value in summarize(d["blocks"],d["probes"],d["warmup_relative_max"]).items():
            self.assertEqual(d[key],value)

    def test_transitions(self):
        d = json.loads(PUBLIC.read_text())
        for r in d["blocks"]:
            groups = r["exploratory_transitions"]
            s = schedule(r["block"])
            ports = [s["ports"][0 if r["arm"]=="blind" else t["cue"]] for t in s["trials"]]
            expected = Counter(f"{a}->{b}" for a,b in zip(["start"]+ports,ports))
            self.assertEqual({k:v["n"] for k,v in groups.items()},expected)
            self.assertEqual(sum(v["silent"] for v in groups.values()),r["silent"])
            self.assertTrue(all(0<=v["silent"]<=v["n"] for v in groups.values()))
