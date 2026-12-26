"""Public evidence and synthetic transfer checks."""
import unittest
from types import SimpleNamespace
from report_d04 import (H, WARMS, PHASES, PUBLIC, PARENT, file_hash, json,
                        projected, summarize)
from d04 import transplant, snapshot, digest


class Transfers(unittest.TestCase):
    def test_write_scope(self):
        for arm in PHASES[0]+PHASES[1]:
            refs = {k:[(SimpleNamespace(x=1.),"x")] for k in "SVCG"}
            own = snapshot(refs)
            other = {k:[2.] for k in refs}
            edited = transplant(refs,own,other,arm)
            self.assertEqual(edited,digest(snapshot(refs)))
            keys = {k for k,v in snapshot(refs).items() if v!=own[k]}
            self.assertEqual(keys,projected(arm))
        self.assertEqual(projected("S"),{"S"})
        self.assertEqual(projected("VG"),set("SVG"))

    def test_direction_and_stability(self):
        rows = []
        for w in WARMS:
            for d in H:
                n = 1 if w==2400 and d=="0" else 2
                rows.append(dict(warm_ms=w,EI=d,outcomes={
                    "1":{a:dict(count=0 if a=="untouched" else n) for a in ("untouched","S","V","VC")},
                    "0":{a:dict(count=n if a in ("untouched","S") else 0) for a in ("untouched","S","V","VC")}}))
        result,minimal = summarize(rows,["S","V","VC"])
        self.assertFalse(result["S"]["reciprocal"])
        self.assertEqual(minimal,["V"])
        self.assertEqual(result["V"]["count_matches"]["1"],4)
        self.assertFalse(result["V"]["stable_count_match"]["1"]["0"])
        with self.assertRaises(AssertionError):
            summarize(rows[:-1],["S"])

    def test_public_controls(self):
        doc = json.loads(PUBLIC.read_text())
        self.assertEqual(doc["parent"],file_hash(PARENT))
        self.assertEqual(doc["version"],"E06-D04-B")
        self.assertLess(doc["max_error_uS"],1e-10)
        self.assertEqual(doc["size"],dict(S=1,V=1106,C=574,G=6056))
        self.assertEqual(doc["phase"],int(doc["advance"]))
        self.assertEqual(len(doc["hashes"]),8*(1+doc["phase"]))
        parent = json.loads(PARENT.read_text())["panels"]["relay1"]
        arms = PHASES[0]+(PHASES[1] if doc["advance"] else ())
        for r in doc["rows"]:
            old, = [p for p in parent["runs"] if p["warm_ms"]==r["warm_ms"]]
            for h in H:
                samples = r["outcomes"][h]
                self.assertEqual(set(samples),set(arms))
                v = old["history"][h]["3"]["EI"+r["EI"]]
                self.assertEqual(samples["untouched"],dict(count=v["counts"][2],first_ms=v["first_ms"][2]))
                self.assertEqual(samples["untouched"],samples["sham"])
                for s in samples.values():
                    self.assertTrue(0<=s["first_ms"]<100 if s["count"] else s["first_ms"] is None)
        self.assertEqual((doc["results"],doc["minimal"]),summarize(doc["rows"],arms[2:]))

    def test_observed_transfers(self):
        data = json.loads(PUBLIC.read_text())
        self.assertEqual(data["minimal"],["C"])
        for arm,summary in data["results"].items():
            self.assertEqual(summary["reciprocal"],"C" in arm)
        for row in data["rows"]:
            states = row["outcomes"]
            for h in H:
                other = states["0" if h=="1" else "1"]["untouched"]
                self.assertEqual(states[h]["C"]["count"],other["count"])
                if other["count"]:
                    self.assertLessEqual(abs(states[h]["C"]["first_ms"]-other["first_ms"]),.050001)
        self.assertFalse(data["results"]["C"]["stable_count_match"]["1"]["0"])
