"""Recompute A3 coverage, pairing and endpoints without the simulator."""
import csv
import json
import unittest
from itertools import product
from collections import Counter

from a3_analysis import OUT, effects, screen, brackets, change, wilson
from a3_design import midpoints, schedule, CELLS, MODELS, ON, DOSE, parameters


class Design(unittest.TestCase):
    def test_schedule(self):
        plans = schedule()
        self.assertEqual({k:len(v) for k,v in plans.items()},
                         dict(anchors=8,grid=140,controls=48,screen=128,trigger=16))
        rows = sum(plans.values(),[])
        seen = set()
        for r in rows:
            self.assertNotIn(r["id"],seen)
            seen.add(r["id"])
            self.assertIn(r["sham"],seen)
        for cell,i in product(CELLS,range(8)):
            a,b,j = parameters(cell,f"j{i}")
            self.assertTrue(.95<=a<=1.05 and .95<=b<=1.05 and -2<=j<=2)

    def test_nonmonotone_union(self):
        counts = dict.fromkeys(product(MODELS,CELLS,ON,DOSE),3)
        self.assertEqual(list(midpoints(counts)),[])
        counts["pop19",1,134,.5] = 2
        counts["reference",1,134,.5] = 4
        self.assertEqual(Counter((x["onset"],x["dose"]) for x in midpoints(counts)),
                         {(133,.5):2,(135,.5):2,(134,.375):2,(134,.625):2})

    def test_small_sample_interval(self):
        self.assertAlmostEqual(wilson(0,8)[1],.3244,places=4)
        self.assertAlmostEqual(wilson(8,8)[0],.6756,places=4)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((OUT/"records.json").read_text())

    def test_tables(self):
        pairs = list(effects(self.rows))
        for name,values in (("effects",pairs), ("screen",screen(pairs)),
                            ("brackets",brackets(self.rows))):
            with (OUT/(name+".csv")).open() as f:
                self.assertEqual(list(csv.DictReader(f)), [
                    {k:"" if v is None else str(v) for k,v in r.items()} for r in values])

    def test_anchors_and_drives(self):
        with open("fine.json") as f:
            fine = json.load(f)
        drives = json.loads((OUT/"drives.json").read_text())
        self.assertEqual(len(drives),20)
        for r in self.rows.values():
            d = drives[f"c{r['cell']}-{r['drive']}"]
            self.assertEqual(d["current_sha256"],r["current_sha256"])
            self.assertEqual(d["parameters"],list(parameters(r["cell"],r["drive"])))
            self.assertLess(d["max_current_error_nA"],1e-8)
            self.assertLess(r["max_mass_error_uS"],1e-8)
            if r["drive"]=="p26" and (r["family"]=="sham" or
                 (r["family"]=="grid" and r["onset"] in (134,159) and r["dose"] in (.5,1.))):
                tag = "sham" if not r["dose"] else f"{r['onset']}-{r['dose']}-cond"
                a = fine[f"{r['model']}-c{r['cell']}-dt0.0125-{tag}"]
                self.assertEqual(r["spikes"],a["initial"]+a["delayed"])

    def test_transition(self):
        for m,c in product(MODELS,CELLS):
            rows = [r for r in self.rows.values() if r["model"]==m and r["cell"]==c]
            grid = [r for r in rows if r["family"]=="grid"]
            self.assertEqual(len(grid),36)
            for r in grid:
                gain = m=="reference" and r["dose"]>=.75 and r["onset"]<=(134 if c==1 else 140)
                self.assertEqual(change(self.rows,r),int(gain))
            for r in rows:
                if r["family"]=="mid":
                    self.assertEqual(change(self.rows,r),int(m=="reference"))

    def test_clock_and_screen(self):
        rows = self.rows
        trials = [r for r in rows.values() if r["family"]=="trigger"]
        self.assertEqual(len(trials),12)
        for r in trials:
            self.assertIsNotNone(r["command_ms"])
            gain = (r["model"],r["cell"],r["delay"])==("reference",3,.5)
            self.assertEqual(change(rows,r),int(gain))
            self.assertEqual(r["spikes"][0],rows[r["sham"]]["spikes"][0])
        for r in rows.values():
            self.assertEqual(r["delayed"],0)
            self.assertGreaterEqual(change(rows,r),0)
            if r["family"]=="clock":
                original = rows[r["id"].replace("-clock-","-grid-")]
                self.assertEqual(r["spikes"],original["spikes"])
            if r["family"]=="screen":
                gain = r["model"]=="reference" and r["dose"]>=.75
                self.assertEqual(change(rows,r),int(gain))
