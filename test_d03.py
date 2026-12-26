"""D03 public evidence audit and synthetic fixtures."""
import unittest
from report_d03 import (PUBLIC, PARENT, file_hash, PANEL, PORTS, ARMS, H, json, np,
                        conductance, effect, summarize)


class Replay(unittest.TestCase):
    def test_count_and_binary(self):
        self.assertEqual(effect([2,1],[0,0]),dict(count=None,firing=1))
        self.assertEqual(effect([1,2],[2,3]),dict(count=None,firing=0))
        self.assertEqual(effect([0,1],[1,1]),dict(count=None,firing=None))
        self.assertEqual(effect([0,0],[2,2]),dict(count=-2,firing=-1))
        with self.assertRaises(ValueError):
            effect([1],[1,1])

    def test_conductance(self):
        edge = dict(site=2,w=.01,delay=3.)
        g = conductance([216],edge)
        self.assertEqual(np.flatnonzero(g>1e-12)[0],4382)
        self.assertGreater(g[4400],0)
        self.assertAlmostEqual(g.max(),.01,places=5)
        np.testing.assert_allclose(conductance([216,216],edge),2*g)
        self.assertFalse(conductance([],edge).any())
        self.assertGreater(conductance([216],dict(w=.01,delay=3.))[4700],g[4700])

    def test_inventory_and_replay(self):
        data = json.loads(PUBLIC.read_text())
        self.assertEqual(data["parent"],file_hash(PARENT))
        parent = json.loads(PARENT.read_text())
        self.assertEqual(set(data["panels"]),set(PANEL))
        self.assertEqual(len(data["hashes"]),8)
        n = 0
        for ctx,panel in data["panels"].items():
            self.assertEqual(panel["effects"],summarize(panel["runs"]))
            with self.assertRaises(ValueError):
                summarize(panel["runs"][:1])
            for run,ref in zip(panel["runs"],parent["panels"][ctx]["runs"],strict=True):
                self.assertEqual(run["warm_ms"],ref["warm_ms"])
                self.assertLess(run["max_error_uS"],1e-10)
                for h in H:
                    for i,p in enumerate(PORTS):
                        arms = run["history"][h][str(p)]
                        self.assertEqual(set(arms),set(ARMS))
                        self.assertEqual(arms["live"],ref["arms"][h+"1"][i])
                        for tag in ("E","EI"):
                            self.assertEqual(arms[tag+h],arms["live"])
                        for v in arms.values():
                            n += 1
                            self.assertEqual(len(v["counts"]),3)
                            for count,t in zip(v["counts"],v["first_ms"],strict=True):
                                self.assertTrue(t is None if not count else 0<=t<100)
        self.assertEqual(n,144)

    def test_nexus_and_cut(self):
        panels = json.loads(PUBLIC.read_text())["panels"]
        primary = panels["relay1"]["effects"]["3"]["H0_minus_H1"]
        self.assertEqual(primary["EI1"],dict(count=2,firing=1))
        self.assertEqual(primary["EI0"],dict(count=None,firing=1))
        for ctx,port,expected in [("relay1","2",1),("relay2","2",1),("relay2","3",2)]:
            contrast = panels[ctx]["effects"][port]["live_minus_cut"]["1"]
            self.assertEqual(contrast,dict(count=expected,firing=1))
