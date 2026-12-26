import unittest
from collections import Counter
from report_e06 import schedule, advance, learn, scripted, evaluate, ROOT, np, json

RESULTS = ROOT.parent/"results/e06"


class Pilot(unittest.TestCase):
    def test_schedule(self):
        blocks = [schedule(i) for i in range(4)]
        self.assertEqual(len({b["graph"] for b in blocks}),4)
        self.assertEqual({i for b in blocks for i in set(range(3))-set(b["actions"])},{0,1,2})
        self.assertEqual(sum(b["trials"][0]["cue"] for b in blocks),2)
        for b in blocks:
            for start in (0,8):
                phase = b["trials"][start:start+8]
                self.assertEqual(Counter((r["cue"],r["sign"]) for r in phase),
                                 {(c,s):2 for c in range(2) for s in (-1,1)})
                self.assertEqual(sum(r["target"] for r in phase),4)
            self.assertNotEqual(b["trials"][0]["target"],b["trials"][8]["target"])

    def test_order_and_decay(self):
        x,e = np.zeros(2),np.zeros((2,2))
        advance(x,e,[(2,1,1),(2,0,0),(1,0,0)],120)
        self.assertAlmostEqual(e[0,1],(1+np.exp(-1/20))*np.exp(-118/150))
        e.fill(0)
        advance(x,e,[],100)
        self.assertAlmostEqual(x[0],(1+np.exp(-1/20))*np.exp(-218/20))
        self.assertFalse(e.any())
        self.assertGreater(scripted()["active_eligibility"],0)

    def test_clip(self):
        w = np.array([[.039,.0011],[.005,.005]])
        new,_,_ = learn(w,np.full((2,2),1000.),np.array([.5,.5]),0,1)
        np.testing.assert_allclose(new,[[.04,.001],.005*np.exp([.35,-.35])])

    def test_legacy_and_delivery(self):
        legacy = json.loads((RESULTS/"legacy.json").read_text())
        self.assertEqual(legacy["counts"],[5,5,2,2])
        self.assertEqual(sum(r["arrivals"] for r in legacy["edges"]),24)
        for r in legacy["edges"]:
            self.assertEqual(len(r["log_ratio"]),6)
            self.assertAlmostEqual(r["initial_uS"]*np.exp(sum(r["log_ratio"])),r["final_uS"])
        delivery = json.loads((RESULTS/"delivery.json").read_text())
        self.assertEqual([r["peaks_two_trials"] for r in delivery],[5]*4)

    def test_verdict(self):
        pilot = json.loads((RESULTS/"choice.json").read_text())
        rows = pilot["blocks"]
        self.assertEqual(pilot["gates"],evaluate(rows,pilot["warmup_counts_match"]
                                                 and pilot["warmup_relative_max"]<=.05))
        self.assertFalse(pilot["passed"])
        self.assertEqual(sum(r["silent"] for r in rows),256)
        with self.assertRaises(AssertionError):
            evaluate(rows[:-1],True)
