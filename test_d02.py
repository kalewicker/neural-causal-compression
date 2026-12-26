"""Public audit of D02 counts and synthetic delivery checks."""
import unittest
from itertools import product
from report_d02 import (ARMS, D01, PUBLIC, PANEL, PORTS, WARMS, check_g, effects,
                        file_hash, json, np, rescue, summarize)


class Recurrence(unittest.TestCase):
    def test_interaction(self):
        counts = dict(zip(ARMS,[0,1,2,4]))
        self.assertEqual(effects(counts),dict(history=1,decision=2,history_given_decision=2,
                                              decision_given_history=3,interaction=1))
        for h,d,label in [(0,0,"both required"),(0,1,"decision sufficient"),
                          (1,0,"history sufficient"),(1,1,"either")]:
            self.assertEqual(rescue(dict(zip(ARMS,[0,h,d,1]))),label)

    def test_gate_and_delay(self):
        edges = [dict(src=0,delay=3,w=.01)]*6
        history = dict(history=0,prior=[[10],[],[]])
        branch = dict(decision=0,spikes=[[1],[],[]])
        g = np.zeros((6,6401))
        self.assertEqual(check_g(edges,history,branch,g),0)
        branch["decision"] = 1
        with self.assertRaises(AssertionError):
            check_g(edges,history,branch,g)
        t = np.maximum(np.arange(6401)/20-224.05,0)
        peak = 6*np.log(12)/11
        g[:] = .01*(np.exp(-t/6)-np.exp(-2*t))/(np.exp(-peak/6)-np.exp(-2*peak))
        self.assertLess(check_g(edges,history,branch,g),1e-10)
        with self.assertRaises(AssertionError):
            check_g(edges,history,branch,np.roll(g,1,axis=1))

    def test_public_panel(self):
        d,parent = json.loads(PUBLIC.read_text()),json.loads(D01.read_text())
        self.assertEqual(d["parent"],file_hash(D01))
        self.assertEqual(set(d["panels"]),set(PANEL))
        self.assertEqual(len(d["hashes"]),12)
        self.assertEqual(tuple(d["ports"]),PORTS)
        for ctx,panel in d["panels"].items():
            self.assertEqual(panel["nA"],PANEL[ctx])
            old, = [r for r in parent["panels"][ctx]["rows"] if r["nA"]==PANEL[ctx]]
            runs = panel["runs"]
            self.assertEqual(panel["summary"],summarize(ctx,runs))
            for r,t in zip(runs,("short","long"),strict=True):
                self.assertLess(r["max_error_uS"],1e-10)
                self.assertEqual(set(r["arms"]),set(ARMS))
                self.assertEqual(r["conditioning"]["1"]["onset"],old[t]["onset"])
                for name in ("counts","first_ms"):
                    self.assertEqual([o[name] for o in r["arms"]["11"]],old[t][name])
                for arm,i in product(ARMS,range(3)):
                    row = r["arms"][arm][i]
                    for count,time in zip(row["counts"],row["first_ms"],strict=True):
                        self.assertTrue(time is None if not count else 0<=time<100)
            with self.assertRaises(ValueError):
                summarize(ctx,runs[:1])

    def test_unstable_count_excluded(self):
        panel = json.loads(PUBLIC.read_text())["panels"]["relay1"]
        self.assertIsNone(panel["summary"]["outcomes"][2]["cells"][2])
        self.assertIsNone(panel["summary"]["action_contrast"])
