"""Public D01 checks from physical spike counts and synthetic cases."""
import unittest
from report_d01 import (PUBLIC, BRANCHES, GAINS, CONTEXTS, classify, verdict,
                        verify_events, design, np, json)


class BranchChecks(unittest.TestCase):
    def test_mapping(self):
        self.assertEqual(len(BRANCHES),6)
        for order,label,port in BRANCHES:
            self.assertEqual(port,0 if label=="none" else 2+(order ^ int(label=="Y")))
        self.assertEqual([design(c)[1] for c in CONTEXTS],
                         [[0,1,2],[1,2],[2,0],[1,0]])

    def test_open_endpoint(self):
        v = np.full((3,21),-70.)
        v[0,1:3] = -10
        v[2,-1] = 0
        verify_events(v,[[.05],[],[]],1)
        with self.assertRaises(ValueError):
            verify_events(v,[[.05],[],[1.]],1)

    def test_common_mode(self):
        x = [[0,0,0],[2,2,2],[1,1,1]]
        self.assertTrue(all(classify("isolated",x,x)["qualify"]))
        self.assertFalse(classify("relay1",x,x)["qualify"])
        x[1][1] = 3
        self.assertTrue(classify("relay1",x,x)["qualify"])
        y = [[0,1,0],*x[1:]]
        self.assertFalse(classify("relay1",x,y)["qualify"])
        self.assertEqual(classify("isolated",x,y)["qualify"],[True,False,True])

    def test_evidence(self):
        d = json.loads(PUBLIC.read_text())
        self.assertEqual(len(d["hashes"]),48)
        panels = d["panels"]
        self.assertEqual(d["decision"],verdict(panels))
        for panel in panels.values():
            for row in panel["rows"]:
                for record in [row["short"],row["long"]]:
                    self.assertEqual(record["nA"],row["nA"])
                    for counts,times in zip(record["counts"],record["first_ms"],strict=True):
                        for n,t in zip(counts,times,strict=True):
                            self.assertTrue(t is None if n==0 else 0<=t<100)
        panels["relay1"]["rows"].pop()
        with self.assertRaises(ValueError):
            verdict(panels)
