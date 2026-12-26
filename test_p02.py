"""P02 public checks from counts, independent of native recordings."""
import unittest
from itertools import product
from collections import Counter
from report_p02 import PUBLIC, GAINS, schedule, json, scripted


class Recruitment(unittest.TestCase):
    def test_assignments(self):
        graphs = set()
        for offset in [0,4]:
            panel = [schedule(i+offset) for i in range(4)]
            graphs.update(s["graph"] for s in panel)
            self.assertEqual(Counter(tuple(s["ports"]) for s in panel),{(2,3):2,(3,2):2})
            self.assertEqual(sum(s["actions"][0]<s["actions"][1] for s in panel),2)
            for t in (0,8):
                first = [s["trials"][t] for s in panel]
                self.assertEqual({(r["cue"],r["target"]) for r in first},set(product(range(2),repeat=2)))
                for s in panel:
                    phase = s["trials"][t:t+8]
                    self.assertEqual(Counter((r["cue"],r["sign"]) for r in phase),
                                     {(i,j):2 for i in range(2) for j in (-1,1)})
        self.assertEqual(len(graphs),8)

    def test_verdict(self):
        d = json.loads(PUBLIC.read_text())
        self.assertEqual(d["pair"],[300,600])
        self.assertLessEqual(d["drift"][0],.05)
        self.assertEqual([r["nA"] for r in d["screen"]],list(GAINS))
        self.assertEqual(len(d["hashes"]),27)
        for r in d["screen"]:
            counts = r["counts"]
            self.assertEqual(len(counts),4)
            active = silent = changes = 0
            for (a,b),(c,e) in counts:
                active += min(a+c,b+e)>0
                silent += (a+b==0)+(c+e==0)
                changes += a-b!=c-e
            stable = counts[0]==r["extended"]
            self.assertEqual((active,silent,changes,stable),
                             (r["active_blocks"],r["silent"],r["changes"],r["stable"]))
            self.assertEqual(r["passed"],active==4 and silent<=1 and changes>0 and stable)
            self.assertFalse(r["passed"])
        self.assertIsNone(d["selected_nA"])
        self.assertEqual(d["blocks"],[])
        self.assertEqual(d["scripted"],scripted())
        self.assertFalse(d["passed"])
