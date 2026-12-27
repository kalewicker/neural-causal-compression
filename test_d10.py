"""Public checks for frozen second-trial port contrasts."""
from itertools import product
import unittest

from report_d10 import PUBLIC, SCHEDULE, contrasts, design, json, file_hash


class MatchedPorts(unittest.TestCase):
    def test_schedule(self):
        panel = json.loads(SCHEDULE.read_text())
        self.assertEqual(panel,design())
        source = json.loads(SCHEDULE.with_name("p03_schedule.json").read_text())
        for b,s in enumerate(source):
            jobs = [j for j in panel if j["block"]==b]
            self.assertCountEqual([tuple(j["ports"]) for j in jobs],product((2,3),repeat=2))
            for job in jobs:
                self.assertEqual(job["graph"],s["graph"])
                self.assertEqual(job["actions"],s["actions"])
                self.assertEqual(job["drive"],[(1.2,1.2,2.4)[i] for i in s["actions"]])
                self.assertEqual(job["times"],[t["times"] for t in s["trials"][:2]])

    def test_public_counts(self):
        d = json.loads(PUBLIC.read_text())
        self.assertEqual(d["schedule_sha256"],file_hash(SCHEDULE))
        self.assertEqual(d["contrasts"],contrasts(d["rows"]))
        self.assertEqual((d["matched_prefixes"],d["p03_replays"]),(8,4))
        probes = json.loads(PUBLIC.with_name("p03.json").read_text())["probes"]
        source = json.loads(SCHEDULE.with_name("p03_schedule.json").read_text())
        for r in d["rows"]:
            b = r["block"]
            s = source[b]
            ports = [s["ports"][t["cue"]] for t in s["trials"][:2]]
            if r["ports"]==ports:
                self.assertEqual(r["counts"],probes[b]["standard"])
            expected = probes[b]["standard"][0] if r["ports"][0]==ports[0] else probes[b]["exchange"]
            self.assertEqual(r["counts"][0],expected)
        with self.assertRaises(AssertionError):
            contrasts(d["rows"][:-1])

    def test_contrast_orientation(self):
        rows = [dict(block=j["block"],ports=j["ports"],counts=[[0,0],counts])
                for j,counts in zip(design(),[[0,0],[2,1],[1,3],[4,1]]*4)]
        first = contrasts(rows)[0]
        self.assertEqual(first["silence"],dict(previous=[1,0],current=[1,0],interaction=1))
        self.assertEqual(first["margin"],dict(previous=[2,-2],current=[-1,-5],interaction=4))
