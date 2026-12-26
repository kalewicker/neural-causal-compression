"""M01 public audit and synthetic fixtures only. Never open held inputs."""
import json
import unittest
from collections import Counter
from unittest.mock import patch

from e05.design import PANEL, branch, collision, contrast, generate, number, root_id, slots, upper
from e05.gate import count_gate, history
from e05.lock import PUBLIC, verify
from ncc.registry import digest


class Design(unittest.TestCase):
    def test_ownership(self):
        keys = {k:"test-"+k for k in PANEL["splits"]}
        roots = list(generate(keys))
        self.assertEqual(len({r["input_id"] for r in roots}),120)
        self.assertEqual(roots,list(generate(dict(reversed(list(keys.items()))))))
        pair = collision(roots[0],roots[1])
        self.assertEqual([a["root"] for a in pair],[r["id"] for r in roots[:2]])
        with self.assertRaises(ValueError):
            collision(roots[0],roots[8])
        for r in roots:
            starts = [min(k[0] for k in r["knots_nA"] if k[j+1]) for j in (0,3)]
            self.assertEqual(starts[1]-starts[0]==3,r["split"]!="transfer")
            parent = branch(r,"sham",0)
            for kind in ("branch","intervention","replay","ablation","collision"):
                parent = branch(parent,kind,1)
                self.assertEqual(parent["root"],r["id"])
                self.assertEqual(parent["split"],r["split"])
                self.assertEqual(parent["input_id"],r["input_id"])
        with self.assertRaises(ValueError):
            list(generate(dict.fromkeys(keys,"same")))
        with patch("e05.design.drive",return_value=[[3,0]]):
            with self.assertRaises(ValueError):
                list(generate(keys))

    def test_addressing(self):
        x = number("seed","action",4)
        number("seed","reward",2)
        self.assertEqual(x,number("seed","action",4))
        self.assertNotEqual(x,number("seed","reward",4))
        self.assertNotEqual(x,number("seed","action",5))

    def test_gate(self):
        self.assertGreater(upper(0,28),.10)
        self.assertLess(upper(0,29),.10)
        self.assertAlmostEqual(upper(0,40),1-.05**(1/40))
        self.assertGreater(upper(1,40),.10)
        self.assertEqual(contrast(4,5,3,2)["gap"],-2)
        rows = [dict(id=root_id("confirmation",1,i),valid=True,raw=[4,5,4,5]) for i in range(40)]
        self.assertEqual(count_gate(1,rows)["status"],"pass")
        rows[0]["raw"] = [4,5,4,4]
        self.assertEqual(count_gate(1,rows)["status"],"inconclusive")
        rows[0]["raw"] = [4,4,4,5]
        self.assertEqual(count_gate(1,rows)["status"],"fail")
        for r in rows:
            r["raw"] = [4,4,4,4]
        self.assertEqual(count_gate(1,rows)["status"],"inconclusive")
        rows[0]["valid"] = False
        self.assertEqual(count_gate(1,rows)["status"],"invalid")
        for invalid in (rows[:-1],rows[1:]+[rows[1]],rows[1:]+[dict(rows[0],id=root_id("selection",1,0))]):
            with self.assertRaises(ValueError):
                count_gate(1,invalid)


class Reservation(unittest.TestCase):
    def test_commitments(self):
        verify()
        data = json.loads((PUBLIC/"manifest.json").read_text())
        self.assertEqual(Counter((r["split"],r["cell"]) for r in data),
                         {(s,c):n for s,n in (("pilot",4),("selection",8),("confirmation",40),
                                               ("transfer",8)) for c in (1,3)})
        for key in ("id","commitment","input_id","slot_digest"):
            self.assertEqual(len({r[key] for r in data}),120)
        ids = set()
        for r in data:
            self.assertEqual(set(r),{"id","commitment","split","family","cell","input_id","slot_digest","index"})
            self.assertEqual(r["id"],root_id(r["split"],r["cell"],r["index"]))
            arms = list(slots(r))
            self.assertEqual(digest(arms),r["slot_digest"])
            self.assertEqual(Counter(a["status"] for a in arms),{"reserved":16,"conditional":8})
            self.assertEqual(set(Counter(a["pair_id"] for a in arms).values()),{2})
            for a in arms:
                self.assertEqual(a["attempts"],0)
                self.assertNotIn(a["id"],ids)
                ids.add(a["id"])
                sham, = [s for s in arms if s["id"]==a["sham_id"]]
                for k in ("root","role","dt_ms","split","input_id"):
                    self.assertEqual(a[k],sham[k])
        self.assertEqual(len(ids),2880)

    def test_history(self):
        data = json.loads((PUBLIC/"historical.json").read_text())
        self.assertEqual(data,history())
        for result in data.values():
            self.assertFalse(result["anchor_pass"])
            for r in result["rows"]:
                self.assertEqual(r["initial"]["gap"],-1 if r["arm"]=="primary" else 0)
                self.assertEqual(r["delayed"]["gap"],0)
