"""Recompute the E04 cost tables without loading NEURON."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from itertools import product

from analyze_e04 import PUBLIC, E03, summarize, verify, csv_data
from bench_e04 import MODELS, MODES, FIXTURES, plan
from state_e04 import max_queue


class Protocol(unittest.TestCase):
    def test_denominator(self):
        jobs = list(plan())
        self.assertEqual(len(jobs),288)
        self.assertEqual(sum(b["workers"] for b in jobs),672)
        self.assertEqual(sum(b["workers"] for b in jobs if b["rep"]),560)
        self.assertEqual([b["workers"] for b in jobs],[1]*96+[2]*96+[4]*96)
        self.assertEqual(Counter(tuple(j[k] for k in ("model","fixture","mode","workers","rep"))
                                 for j in jobs),
                         Counter(product(MODELS,FIXTURES,MODES,(1,2,4),range(6))))

    def test_arrivals(self):
        self.assertEqual(max_queue([(1,4),(3,5),(4,8)]),2)
        self.assertEqual(max_queue([]),0)

    def test_warmup_and_throughput(self):
        rows = []
        for n in (1,2,4):
            for rep,t in enumerate([100,3,4,2,1,5]):
                worker = dict(setup=.1,advance=.2,other_loop=.01,recording=.01,
                              evaluation=.01,total=.33,peak_bytes=1024,
                              trace_bytes=1,event_bytes=1)
                rows.append(dict(workers=n,mode="lean",model="reference",rep=rep,
                                 fixture="cell1",batch_s=t,children=[worker]*n))
        serial,parallel = summarize(rows)
        self.assertEqual(serial[0]["wall_per_sim_s"],3/.248)
        self.assertEqual([p["throughput_vs_one"] for p in parallel],[1,2,4])
        self.assertEqual(parallel[-1]["batch_q1_s"],2)
        self.assertEqual(parallel[-1]["batch_q3_s"],4)
        self.assertEqual(parallel[-1]["actual_batch_total_s"],15)
        self.assertAlmostEqual(parallel[-1]["forecast_100_h"],75/3600)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((PUBLIC/"plan.json").read_text())
        cls.batches = [json.loads(row) for row in (PUBLIC/"batches.jsonl").read_text().splitlines()]

    def test_raw_and_tables(self):
        verify(self.batches,self.meta)
        serial,throughput = summarize(self.batches)
        self.assertEqual(len(serial),16)
        self.assertEqual(len(throughput),48)
        self.assertEqual(csv_data(serial),(PUBLIC/"serial.csv").read_text())
        self.assertEqual(csv_data(throughput),(PUBLIC/"throughput.csv").read_text())

    def test_report(self):
        from report_e04 import render
        self.assertEqual(render(),(PUBLIC/"report.md").read_text())

    def test_failed_gate(self):
        for key,bad in (("field_digest","invalid"),("threads",[2]),("advance",9999)):
            altered = [deepcopy(self.batches[0]),*self.batches[1:]]
            altered[0]["children"][0][key] = bad
            with self.assertRaises(ValueError):
                verify(altered,self.meta)
        with self.assertRaises(ValueError):
            verify(self.batches[:-1],self.meta)

    def test_state(self):
        data = json.loads((PUBLIC/"state.json").read_text())
        e03 = json.loads((E03/"receipts.json").read_text())
        self.assertEqual(set(data["cases"]),{m+"-"+f for m,f in product(MODELS,FIXTURES)})
        for name,record in data["cases"].items():
            expected = e03[name]["stepped"]
            self.assertEqual(record["run_id"],expected["run_id"])
            meta = expected["metadata"]
            if name.endswith("cell1"):
                meta = [meta]
            else:
                edge = record["edges"]
                self.assertEqual(edge["stored_deliveries"],expected["deliveries"])
                self.assertEqual(edge["learned_weights"],6)
                self.assertEqual(edge["pretrace"],6)
                self.assertEqual(record["buffers"]["pp"],821*6*8)
            for i,(cell,m) in enumerate(zip(record["cells"],meta,strict=True)):
                states = cell["states"]
                self.assertEqual(states["voltage"],m["segments"])
                self.assertEqual(states["reservoir"],0 if name.startswith("reference") else [195,429,140][i])
                self.assertEqual(states["gates"]+states["bulk_ca"],
                                 sum(len(data["mechanisms"][k])*v for k,v in cell["mechanisms"].items()))
